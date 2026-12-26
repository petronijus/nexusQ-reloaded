# nexusq-control — companion LAN control bridge

The device-side daemon the Flutter companion (`companion/app`) talks to. It is the single
LAN endpoint that implements the v1 control protocol (`../../companion/PROTOCOL.md`) and fans
the work out to the subsystems that already run on the device:

| Concern | Backend |
|---|---|
| audio output | PulseAudio default sink via `pactl` — `set-default-sink` + `move-sink-input` for every stream (input-agnostic); class-D amp toggled for safety. PA runs in the uid-10000 `user` session, reached from root with `PULSE_SERVER`/`PULSE_COOKIE` |
| volume / mute | `pactl set-sink-volume`/`set-sink-mute` on the **active output's** PA sink (input-agnostic, follows the output) |
| one volume with a Bluetooth sender _(2026-12-26, r84)_ | `BluetoothVolumeFollow`: `nexusq-btagent` reports the sender's AVRCP level on `/run/nexusq-control.sock` (`kind: bt_volume`) and writes ours back (`setPeerVolume`). The level named on connect is answered, not taken; nothing is followed unless PulseAudio runs with `avrcp_absolute_volume=0`. `tests/test_bt_volume.py`; `../../docs/2026-12-26-bluetooth-one-volume.md` |
| LED ring on/off + schedule _(2026-09-22, r52)_ | `setRing` / `setRingSchedule` / `getRing`, the `Ring` class: nexusqd `dark 0\|1` (re-asserted every 30 s), `/etc/nexusq/ring.json`, the schedule waits for timesyncd. `companion/PROTOCOL.md` §4 "LED ring on/off"; `tests/test_ring.py` |
| brightness + ambient _(2026-09-23, r53)_ | `setBrightness` (now persistent, `/etc/nexusq/brightness.json`) / `setAmbient` / `getAmbient`, the `Brightness` class: the slider is the maximum, the level follows the sun's elevation at the Q's time-zone location (`sun_elevation`, NOAA; `zone_location` from tzdata's `zone.tab`), set when it next changes (the scheduler sleeps until then, at most 30 min) and re-asserted on the ring's 30 s beat (r57). `companion/PROTOCOL.md` §4 "Ambient brightness"; `tests/test_ambient.py` (solar maths checked against the seasons and Prague's published sunrise/sunset) |
| per-unit settings survive a flash _(2026-09-22, r52 · device r116)_ | `theme.json`, `ring.json`, `eq.json`, `eq-presets.json`, `brightness.json` under `/etc/nexusq` are **symlinks into the persist store** (`/var/lib/nexusq/persist/settings/`); every writer goes through `write_json_through()`, which renames over the link's target (as `write_identity()` has since r46). `getState.theme` is read from the file, because setupd writes it too. `tests/test_settings_persist.py` (seen failing against a writer that replaces the link) |
| LED theme / brightness | `nexusqd` control socket `/run/nexusqd.sock` (`breathe R G B` / `off` per theme, `brightness <0-255> [fade ms]`). **The theme is persistent** _(2026-09-06, r37)_: `setTheme` writes `/etc/nexusq/theme.json` atomically after nexusqd took the command, the bridge reports it from the file at start, and `theme_restore_thread` re-sends it to nexusqd at boot (retrying while nexusqd's socket comes up). A box never themed has no file and keeps nexusqd's stock idle look. Host tests `tests/test_theme.py` |
| now-playing | `librespot --onevent /usr/bin/nexusq-onevent` pushes track/volume changes to the bridge's local socket `/run/nexusq-control.sock` (read-only metadata + transport state) |
| **connection chime** _(2026-09-28, r59)_ | The `Chime` class plays `/usr/share/nexusq-control/polaris.ogg` (`paplay`, default sink, 100 % of the sink: as loud as the music, silent when muted) when something takes the Q. **Spotify**: librespot's `session_connected`, forwarded by `nexusq-onevent` (0.8 emits it only from `handle_activate()`, i.e. a client made the Q its active device, never on its own re-authentication). **Bluetooth**: a `bluez_card.*` appearing (`pactl subscribe` "'new' on card"). **AirPlay / Roon**: their audio arriving (shairport's sink-input, `roon_in` running) after `CHIME_GAP_S` (10 min) without them, so a pause-and-resume stays quiet; a source already running when the bridge starts is not announced. One chime at a time; a duplicate within 10 s is dropped. `tests/test_chime.py` |
| discovery | mDNS `_nexusq._tcp` via `avahi-publish-service` (best-effort); TXT carries `name=` + `room=` from the identity file |
| device identity _(2026-07-13, r9)_ | `/etc/nexusq/device.json` `{"name","room"}` — written by `nexusq-setupd`'s `setName`, read via `load_identity()` (fallback `NEXUSQ_NAME` env → "Nexus Q"); feeds `getDeviceInfo`, the mDNS TXT, and the librespot wrapper's Spotify name. _(2026-09-19, r46)_ Since device r103 that path is a **symlink into the per-unit persist store** (`/var/lib/nexusq/persist/identity/device.json`, the `cache` partition a flash never writes); `write_identity()` renames the temp file over the link's **target** — the old `os.replace(tmp, link)` would have replaced the link with a plain file and lost the name at the next flash. Same function, byte for byte, in `nexusq-setupd` r5. Pinned by `tests/test_set_name.py` (seen failing against the old writer). `../../docs/2026-09-19-the-flash-that-forgot-the-unit.md` |
| setup re-entry _(2026-07-13, r9)_ | `startSetupMode` method: arms `/run/nexusq-setup.force` + `systemctl start nexusq-setupd.service` (re-provisioning while already on WiFi); every failure shape maps to error `unavailable`. See `../nexusq-setupd/` + `../../companion/PROTOCOL.md` §8 |
| **Bluetooth** _(2026-07-15, r10)_ | **`nexusq-btagent`'s control socket** `/run/nexusq-btagent.sock` (0600, newline-JSON) — this daemon is **stdlib-only by standing rule** and cannot speak D-Bus, so **all** of it forwards: `startPairing`/`stopPairing`/`getPairingState`, `startBtScan`/`stopBtScan`/`listBtScanResults`, `pairBtDevice`/`removePairedDevice`/`connectBtDevice`/`disconnectBtDevice`, `listPairedDevices`; events `pairingChanged`, `pairedDevicesChanged`. btagent's error codes already speak this protocol (`not_found`/`pair_failed`/`unavailable`/`unknown_method`) and pass through; an unreachable socket = `unavailable`. See `../nexusq-btagent/` + PROTOCOL §9 |
| **HDMI desktop on demand** _(2026-07-15, r10)_ | `setDesktop {on}` / `getDesktop` → `systemctl start/stop/is-active **tinydm.service**`; event `desktopChanged`. See PROTOCOL §10 |
| **OTA — App update (daemons)** _(2026-08-02, r17→r20)_ | `checkNexusUpdate` / `installNexusUpdate` → `apk update`/`upgrade` the four daemons from the signed GitHub-Pages repo (`pmos@local` key, baked). LED-narrated: mute-LED amber `mblink` = available (since r63 also for a pending release, `UpdateLed`); determinate ring `progress` bar while installing; green on success; changed daemons (incl. this bridge) restart off-thread. `_nexus_install_lock` → `Err "busy"` on a concurrent install. See PROTOCOL §12a |
| **OTA — full System** _(2026-08-02, r21→r25)_ | `checkSystemUpdate` / `installSystemUpdate` → the "apt upgrade" of the whole appliance: `apk upgrade --available` for every package **minus the kernel** (`linux-google-steelhead`), + the running `uname -r` read-only. `_apk_changed()` parses **stdout+stderr** (apk logs upgrades to stderr); **reboots** when base libc/init churns (musl/systemd/kmod/eudev/busybox/openrc); narrates with the **indeterminate `spin`** (not the bar). Same install lock. _(r36, 2026-09-05)_ the restart tail is a pure `_systemctl_plan(daemons, systemd_changed)`: **`daemon-reexec` first when the transaction touched `systemd`/`systemd-*`** (`_systemd_changed`; `postmarketos-base-systemd` & co. do not count) — a freshly installed systemd left the old PID 1 unable to exec any service (`status=127`, silent) until re-exec — else `daemon-reload` when there is something to restart, then `restart` in `_RESTART_ORDER` (control never in it; restarted last, `--no-block`). Result gains `systemdChanged`. See PROTOCOL §12b |
| **Release watch** _(2026-09-30, r64)_ | `getUpdateStatus {refresh?}` + event `updateStatusChanged` — `ReleaseWatch` fetches the OTA repo's `release.json` (ETag, 3 min after start, then every 6 h, 30 min after a failure; the wait is clamped against a clock that has not been set by NTP yet), compares its packages with `apk info -v` / `apk version -t` (the kernel never counts), keeps `/var/lib/nexusq/release-status.json`, and lights the mute LED through `UpdateLed` (two reasons, held during installs, re-asserted on the ring beat). `getDeviceInfo` gains `id` (`nexusq_<wlan MAC>`) and `hostname`. Host tests `tests/test_release_watch.py`. See PROTOCOL §12c |
| **Diagnostics mode** _(2026-09-26, r51)_ | `getDiagnostics` / `setDiagnostics {enabled, hours}` + event `diagnosticsChanged` — verbose librespot/shairport logging for 24 h (max 72) that **ends by itself**; state `/var/lib/nexusq/diagnostics.json` (0644, read by the launchers via `nq-diag`). A running service is restarted into the new mode only when it is not playing; its mode is read from `/proc/<pid>/environ` (`NEXUSQ_DIAG=1`), never remembered. Host tests `tests/test_diagnostics.py`. See PROTOCOL §16 |
| **MQTT telemetry provisioning** _(2026-08-10, r28)_ | `setMqttConfig` / `getMqttStatus` + event `mqttStatusChanged` — **the companion app is the only provisioner** of `nexusq-mqtt`'s broker credentials: validate → **atomic 0600** write of `/etc/nexusq/mqtt.json` (tempfile+rename, never world-readable even transiently; password **verbatim, never logged/returned**) → `systemctl restart nexusq-mqtt` (Condition* evaluated at start — the restart arms the first provision). Host tests `tests/test_mqtt_config.py`. See PROTOCOL §13 |

Pure Python 3 (stdlib only — the device ships `python3`). Threaded: TCP accept loop, a unix
accept loop for the librespot hook, one handler thread per client; shared state under a lock;
device events broadcast to all clients (ack precedes async events).

## Files
- `nexusq-control` — the daemon (`/usr/bin/nexusq-control`).
- `nexusq-onevent` — the librespot event hook (`/usr/bin/nexusq-onevent`).
- `nexusq-control.service` — systemd unit (enabled via the aport).
- `sounds/polaris.ogg` — the connection chime (`/usr/share/nexusq-control/polaris.ogg`): the stock Nexus Q's own "pairing complete" sound, from `HubBroker.apk` `res/raw/polaris.ogg` (Google's; shipped by Petr's decision, 2026-09-28).

Packaged by `pmos/nexusq-control/APKBUILD`; pulled into the image by the device meta-package
(`depends=nexusq-control`); staged + built by `docker-build.sh` (Phase 6 + Phase 7c2).

## Run / test on the host
```sh
NEXUSQ_BIND_HOST=127.0.0.1 NEXUSQ_PULSE_SERVER=unix:/run/user/1000/pulse/native ./nexusq-control
```
Config via env: `NEXUSQ_BIND_HOST/PORT` (0.0.0.0:45015), `NEXUSQ_MIXER_CARD` (NexusQSpeaker,
for the amp toggle), `NEXUSQ_AMP_CTRL` (Speaker), `NEXUSQ_PULSE_SERVER`
(unix:/run/user/10000/pulse/native), `NEXUSQ_PULSE_COOKIE` (/home/user/.config/pulse/cookie),
`NEXUSQD_SOCK` (/run/nexusqd.sock), `NEXUSQ_HOOK_SOCK` (/run/nexusq-control.sock),
`NEXUSQ_IDENTITY` (/etc/nexusq/device.json), `NEXUSQ_NAME` ("Nexus Q" — fallback
when the identity file is absent).

## Bluetooth + desktop (r10, 2026-07-15) — three things that bite

**The app is the Q's Bluetooth settings panel.** The device has no screen and no
input device, so there is no other way to pair anything to it. Two *different*
flows, not variants: **inbound** (a phone pairs to us for A2DP — `startPairing`,
then the phone does the rest) and **outbound** (the Q discovers and calls `Pair()`
on a mouse/keyboard — `startBtScan` → `pairBtDevice`).

- **`bonded`, not `paired`.** `pairBtDevice` returns `{paired, bonded, connected}`.
  **`paired` alone LIES**: `paired: true` + `bonded: false` is a device that pairs,
  connects, genuinely types — and is **gone on reboot** (no keys on disk). Only
  `bonded` answers "will this survive a restart?". Root cause + the `Pairable` →
  `HCI_BONDABLE` → SMP bonding bit → `store_hint` chain: `../nexusq-btagent/README.md`.
- **`pairBtDevice` is slow by nature** — the btagent call gets a **100 s** deadline
  (peer + agent + SMP + btagent's own 25 s re-discovery), `connect`/`disconnect` 45 s.
  Do not "tighten" these into false failures.
- **The `user` linger is a PREREQUISITE of `setDesktop`,** baked by
  `device-google-steelhead` **r48** (`/var/lib/systemd/linger/user`). PA + librespot
  are user units under `user@10000.service`; the desktop is `tinydm` → labwc in
  `session-c1.scope`. **Without linger the user manager exists only because of the
  graphical session — stopping the desktop would kill the music.** Verified live
  2026-07-15: with linger, `systemctl stop tinydm` leaves pulseaudio + librespot
  active, both sinks present.
- **`set_desktop` allows 60 s.** Stopping the desktop churns logind hard enough that
  ssh auth (`pam_systemd`) hung for ~a minute during testing; it recovered on its own.

## v1 limitations
- **Transport (play/pause/next/previous) is `unavailable`** — librespot is a Spotify-Connect
  receiver with no local transport API; control happens from the Spotify app. A future backend
  (e.g. go-librespot's HTTP API) could fill this in (PROTOCOL.md §5).
- Volume/mute follow the **active output's PA sink**; if PulseAudio isn't up yet (no sinks), the
  bridge reports a default volume and reconciles on the first event / a later `setOutput`.
- **TAS5713 gain is very hot/steep** (app ~8% ≈ deafening); v1 sends plain linear pactl % — a
  usable-range gain cap on the TAS5713 `Master`/`Speaker` control is a known follow-up tuning.

## Device verification (verified live — v1.6.3, 2026-07-01)
Verified on hardware from a clean v1.6.3 flash: the bridge auto-starts (`active`, no boot
ordering cycle), answers every protocol method, volume works (the `nexusq_soft` softvol over
the v1.6.2 tee, shared with librespot), and the LED visualizer still tracks playback.

Boot enablement gotcha (now fixed): the unit must carry **no `After=`** — an
`After=nexusqd.service` formed a boot ordering cycle (`nexusq-control` → `nexusqd` →
`multi-user.target` → `nexusq-control`) that systemd broke by **deleting the bridge's start
job**, so it was enabled but never auto-started (manual `systemctl start` masked it). It is
enabled durably via the `95-nexusq.preset` systemd preset (a `/usr/lib` vendor wants and a bare
`/etc` symlink were both stripped by the image build's `preset-all` + pmOS's `disable *`).

Re-verify after a reflash: `systemctl status nexusq-control`, `pactl list short sinks` (as the
uid-10000 user, or from root with `PULSE_SERVER`/`PULSE_COOKIE`), then point the app at the
device (`flutter run --dart-define=NEXUSQ_HOST=<ip>`) and check output switching + volume/theme/
brightness + now-playing. **Still needs a live device test** (output selection + volume/mute on
PA sinks landed as repo code only): confirm `setOutput` moves a currently-playing stream, that
the amp toggle silences the banana terminals on `spdif`, and calibrate the TAS5713 gain range.
