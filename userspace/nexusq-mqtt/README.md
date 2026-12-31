# nexusq-mqtt — MQTT health telemetry publisher

Pushes the Nexus Q's health picture to the home MQTT broker so **Home
Assistant** (via MQTT discovery) and the **companion app** (subscribing to the
same feed) get a live health panel without a direct link to the device:

```
Q ──publish──▶ Mosquitto broker
                 ├──▶ Home Assistant   auto-created sensors, dashboards,
                 │                     automations (MQTT discovery)
                 └──▶ companion app    subscribes nexusq/health/#
```

Pure Python 3 **stdlib only** (like nexusq-control / -setupd / -btagent): the
MQTT 3.1.1 subset a non-subscribing QoS-0 publisher needs is tiny (CONNECT with
auth + Last Will, PUBLISH, PINGREQ, DISCONNECT), so there is no paho dependency
to ship on the armv7 image. Retained messages don't need QoS>0, and on a LAN a
lost publish means a dead TCP connection — which the reconnect loop answers by
republishing everything.

## What it publishes

Every `interval_s` (default 30 s), one retained JSON document:

| Topic                  | Payload                                        |
|------------------------|------------------------------------------------|
| `nexusq/<node_id>/health/state` | the full state JSON (below), retained — **this is what HA discovery points at** |
| `nexusq/<node_id>/status` | `online` / `offline` (retained; the LWT lives here, SIGTERM publishes `offline` explicitly) |
| `nexusq/health/state`  | the same JSON, retained — **legacy**, for the companion app |
| `nexusq/status`        | `online` / `offline`, retained — **legacy and best-effort**: no Will (MQTT allows one per connection and it belongs on the per-device topic), so after an ungraceful death this can read `online` until the box comes back |
| `homeassistant/…/config` | retained HA discovery configs, republished on every connect |

`<node_id>` is `nexusq_<factory WiFi MAC>` (pinned by kernel patch 0043, so it
survives reboots and reflashes) — the same string that keys the HA device
registry entry and every `unique_id`.

State JSON fields (a field whose source is unavailable is **omitted**, never
null — HA templates guard with `| default('unknown')`, the app can distinguish
"absent" from a value):

- from **nq-healthd**'s latest `health.jsonl` sample (only when fresh, ≤60 s):
  `temp_c`, `freq_mhz`, `governor`, `load1`, `mem_avail_mb`, `nexusqd_alive`,
  `led_stall`, **`led_stalled`**, `dmesg_err`, `pstore`
  > `pstore` counts the kernel crash dumps (`dmesg-*`) archived under
  > `/var/lib/systemd/pstore/`. Until 2026-09-20 it counted `/sys/fs/pstore`,
  > which `systemd-pstore.service` empties at boot, so it could never be
  > non-zero (`docs/2026-09-20-sleep-states-design.md` §4i). Since device r114
  > the archive is a bind mount from the persist store, so the count survives
  > a reflash: non-zero means "this unit has crashed at some point".
- **Deep idle (r8, 2026-09-26)**, also from the healthd sample:
  - `cstate_armed`: the deep C-states the governor may pick (`C2,C3`);
  - `cpu_latency_limit_us`: the CPU-latency PM QoS limit, **only while some
    driver holds one** (absent = unconstrained);
  - `deep_idle_blocked_pct`: the share of this daemon's samples over the
    rolling hour in which no deep state could run — none armed, or the QoS
    limit below every armed state's exit latency (read from cpuidle, 1100/1200
    µs on steelhead);
  - `deep_idle_blocked`: the verdict, true when that share is ≥ 90 %, the
    rule `nq-health-report` applies to a capture. A short block is ordinary
    (the BT UART pins 170 µs while it streams). **Absent until the window
    spans 10 min** (`NQMQTT_VETO_MIN_SPAN_S`), so one sample after a start
    cannot be 100 % of the hour; absent means healthy.
- **`led_stalled` (bool) is the LED VERDICT — consumers must read this, never
  `led_stall`** (added **r2**, 2026-08-13):

  ```
  led_stalled = led_stall >= LED_STALL_MIN(6)
                AND (nq_resp falsy OR nq_progress falsy)
  ```

  `led_stall` counts consecutive samples whose frame **CONTENT** is identical —
  which the screensaver does **by design** (locks at `SS_LOCK_S`=300 s, blanks at
  `SS_BLANK_S`=600 s) while the 1 Hz AVR keepalive re-commits the same bytes. So
  the raw counter climbs without bound on a healthy idle device (7142 over an
  11.81 h episode in the 2026-08-11 capture), and thresholding it in a UI made
  **every idle Q permanently report "LED ring frame is stalled"** ~10 min after
  the music stopped. r2 therefore makes the judgement **on-device**, using the
  same distress co-signal `nq-healthd` itself uses to choose crit `led_frozen`
  over info `led_static` — daemon and telemetry agree **by construction**.
  `led_stall` stays in the payload as a **diagnostic number only**.
  Contract for consumers: **an absent `led_stalled` means healthy**, not unknown
  and never an alarm (an older device simply doesn't send it; a genuinely dead
  daemon still surfaces via `nexusqd_alive`). See
  `docs/2026-08-13-led-stall-verdict-and-progress-window.md` and
  `docs/2026-08-11-overnight-telemetry-analysis.md` §6.
- sampled live by this daemon (things healthd does not record):
  - `opp350_pct` `opp700_pct` `opp920_pct` `opp1200_pct` — per-OPP share
    ("podíl frekvencí") from `time_in_state` deltas over a **rolling 1 h
    window** (`NQMQTT_OPP_WINDOW_S`, default 3600 — r1; was publish-to-publish
    30 s in r0, which swung wildly: one governor burst = tens of percent,
    Petr: "lítá to úplně jak se to zlíbí"). Until an hour of history exists
    the window is honestly shorter (since daemon start); a kernel counter
    reset discards the history rather than poisoning an hour of readings
  - `opp350_24h_pct` … `opp1200_24h_pct` (r17) — the same over a **24 h**
    window, from the same counters (a snapshot kept every 5 min). An hour says
    what the Q is doing now, a day what it costs. In memory, so after a
    restart it covers the time since. Not a mean of the hourly sensor in
    Home Assistant: HA records a sensor only when it changes, so a mean of its
    points is not a mean over time
  - `idle_c1_pct` `idle_c2_pct` `idle_c3_pct` (r8) — share of **wall time**
    each CPU spent in each C-state over the same rolling hour, from the
    kernel's cumulative `cpuN/cpuidle/stateM/time` (both CPUs, averaged).
    They do not add up to 100: the rest is busy time. Measured on the cottage
    Q at idle: C3 95 %, C1 2 %.
  - `diagnostics` (r8) — the diagnostics mode is on (`nexusq-control`
    `setDiagnostics`, PROTOCOL §16; read from `/var/lib/nexusq/diagnostics.json`),
    with `diagnostics_until` (ISO-8601 UTC) while it is
  - `wifi_rssi_dbm`, `wifi_ssid` — `iw dev wlan0 link`
  - `volume_pct`, `muted` — **since r4 (2026-08-20) asked from
    `nexusq-control` over loopback first** (it holds a persistent `pactl
    subscribe` bridge, so it knows the value without forking — one round trip,
    no processes; 6 tests cover the bridge down/closing early/answering
    garbage, telemetry never depends on it being healthy). Fallback = the old
    mixer probes: TAS5713 hardware mixer while USB-audio's alsaloop bridges
    the gadget straight to the amp (same `pgrep -x alsaloop` detection as
    `nq-vol`), the uid-10000 PulseAudio default sink otherwise.
    *(This closed the 2026-08-13 follow-up — the last idle `pactl` forker,
    ≈0.09 % of a core; measured system fork rate 0.75 → 0.71/s. See
    `docs/2026-08-13-idle-opp-residency-measurement.md`.)*
  - `services` — `{spotify, airplay, roon, usbaudio}` booleans (instant
    cgroup.procs read, the nexusq-control pattern)
  - `uptime_s`, `healthd_fresh`, `healthd_age_s`
  - **WiFi repairs (r7, 2026-09-23)**: from `/run/nexusq/wifi-watchdog.json`,
    which `nexusq-wifi-watchdog` rewrites after every heal or reconnect:
    - `wifi_repairs`: repairs this boot;
    - `wifi_repaired_recently`: the verdict, true for 24 h after a repair;
    - `wifi_last_repair`: ISO-8601 UTC, only once the wall clock is set;
    - `wifi_last_repair_kind`: `heal` or `reconnect`;
    - `wifi_last_repair_ok`: whether the link came back usable.

    Recency is computed from the two uptimes, so it is right even before the
    clock is set (the RTC does not tick). All absent when the watchdog is not
    running. Since firmware r3 fixed the BCM4330 wedge the heals were built
    for, a repair is a failure that happened; it is published instead of
    being fixed quietly in a log (`docs/2026-09-23-wifi-unicast-wedge-firmware.md`).
    ⚠️ `healthd_fresh:false` with `nq-healthd.service` active is not proof of
    a dead sampler: device **r77–r79** (fixed **r80**, 2026-08-23) had a
    healthd rotation bug that renamed `health.jsonl` without closing the
    stream — the daemon wrote into a growing `health.jsonl.1` forever and
    never recreated the path this daemon stats. Check
    `ls -la /var/log/nq-health/` first.
    `docs/2026-08-23-healthd-rotation-and-ota-holdback.md`

## Home Assistant entities

Discovery creates one device ("Nexus Q" / the name from
`/etc/nexusq/device.json`, keyed by the factory WiFi MAC) with:

- sensors: die temperature, CPU frequency, governor, load, memory available,
  uptime, WiFi RSSI, 4× per-OPP residency over an hour and 4× over a day
  (**Time at X MHz (24 h)**, r17), 3× C-state residency
  (**Time in C1/C2/C3**), **CPU latency limit**, **Deep idle blocked** (%),
  **WiFi repairs**
  (`total_increasing`, so a reboot's reset to 0 is not a decrease and an
  automation can fire on any rise) and **Last WiFi repair** (timestamp)
- binary sensors: Spotify Connect / AirPlay / Roon / USB Audio (running),
  **Diagnostics mode** (diagnostic; ON while the services log verbosely),
  LED daemon + Health sampler + **LED ring** + **WiFi link** + **Deep idle**
  (problem class — ON means something is wrong; WiFi link is ON for 24 h after
  a watchdog repair, Deep idle while the deep C-states are blocked ≥ 90 % of
  the hour)
- switches: **Wi-Fi** and **Bluetooth** (r20), through the bridge's
  `setWifiEnabled` / `setBluetoothEnabled`, so under the same rule: Wi-Fi goes
  off only while the cable carries the home network

The problem-class binaries are **inverted** — `off` = healthy. The **LED ring**
entity (key `led`, `device_class: problem`, `entity_category: diagnostic`, added
**r2**) renders as

```jinja
{{ 'OFF' if (not (value_json.led_stalled | default(false))) else 'ON' }}
```

so a device too old to publish `led_stalled` reads **healthy** rather than
inventing an alarm out of a missing signal. Live since 2026-08-13:
`binary_sensor.nexus_q_led_ring = off` with `led_stall=17, led_stalled=False`.

### LED ring control (r9, 2026-09-23) — writable entities

With a bridge that reports a ring (`nexusq-control` r52+), the same device also
gets entities Home Assistant can **drive**:

| Entity | Topic (`<prefix>/<node_id>/ring/…`) | Bridge call |
|---|---|---|
| `light` **LED ring** — on/off + brightness (json schema, `brightness_scale` 255) | `light/set` | `setRing` (only when the on/off state really changes) + `setBrightness` |
| `switch` **LED ring schedule** (config) | `schedule/set` | `setRingSchedule {enabled}` |
| `text` **LED ring off at** / **on at** (config, `HH:MM`) | `off_at/set`, `on_at/set` | `setRingSchedule {enabled: current, off\|on}` |
| `switch` **Ambient brightness** (config, bridge r53+) | `ambient/set` | `setAmbient` |
| `sensor` **LED ring level** (diagnostic, % of the maximum) | — | — |
| `select` **LED ring theme** _(r11, 2026-09-28)_ — options = the bridge's `listThemes` labels (Blue, Warm, Cool, Rose, Smoke, Off) | `theme/set` | `setTheme` (a label, or the bridge's name typed in an automation) |
| `select` **LED ring visualization** _(r11)_ — options = `listScenes` labels (Waveform, Solid Wave, Circles, Morph, Starfield) | `scene/set` | `setScene` |

- **One mechanism, two front ends.** Every command is one of the bridge's own
  methods — the ones the app calls — so HA gets the app's rules: a manual
  switch disables the schedule, ambient never dims on an unsynced clock. The
  light's brightness is the app's slider, i.e. the **maximum** when ambient is on.
- **HA sends `state: ON` with every brightness move.** Forwarding that as
  `setRing` would count as a manual switch and silently turn the schedule off,
  so `setRing` is sent only when the requested state differs from the current one.
- **State is pushed, not polled.** A persistent connection to the bridge's TCP
  API receives its `ringChanged` / `ambientChanged` / `brightnessChanged`
  broadcasts and republishes the retained `ring/state` JSON at once — a change
  in the app, or the schedule at 23:00, is in HA within a second, not at the
  next 30 s telemetry tick.
- **Availability** is `all` of the Q's status topic and `ring/available`, which
  goes `offline` while the bridge link is down (restart, OTA) — HA greys the
  controls instead of accepting commands nothing will carry out.
- **Theme and visualisation for automations** (r11, Petr 2026-09-28). The
  selects' options are fetched from the bridge (`listThemes` / `listScenes`) once
  per bridge connection, on the ring's worker thread — never on the shared
  BridgeFeed thread, where a slow answer would hold up the volume's state too.
  Without the lists there are no selects, rather than options the Q may not
  have. `themeChanged` / `sceneChanged` push a choice made in the app at once.
- **Only what the bridge supports is announced.** The entities appear with the
  first `getState` that carries `ring` (and the ambient pair with `ambient`);
  missing ones are deleted with an empty retained config.
- Commands are accepted only on this node's own `ring/…/set` topics and mapped
  to a fixed set of calls; a malformed payload maps to nothing. A refused call
  republishes the real state so the entity does not keep showing the wish.
- Disable with `NQMQTT_RING=0`.

### Volume and mute (r10, 2026-09-27) — writable entities

| Entity | Topic (`<prefix>/<node_id>/volume/…`) | Bridge call |
|---|---|---|
| `number` **Volume** (0–100 %, slider) | `set` | `setVolume` |
| `switch` **Mute** | `mute/set` | `setMuted` |

- **The Q's one volume** (device r117): the PulseAudio sink, which the app,
  the knob, Spotify and AirPlay all move. HA calls the app's own methods, so it
  is one more front end, and it hears every change from the bridge's
  `volumeChanged` broadcast within a second.
- **One bridge connection for the ring and the volume** (`BridgeFeed`): a
  single `getState`, then the broadcasts fanned out to both links.
- A slider drag in HA is a burst of commands; only the last value is sent.
- The read-only **Volume** sensor (`sensor.*_volume`, from the telemetry tick)
  is retired with an empty retained config: it showed the same number every
  30 s and could not set anything. `volume_pct` stays in the telemetry payload
  for the app.
- Disable with `NQMQTT_VOLUME=0`.

### System update (r10, 2026-09-27) — install from Home Assistant

| Entity | Topic (`<prefix>/<node_id>/update/…`) | Bridge call |
|---|---|---|
| `update` **System update** (config, `device_class: firmware`) | `state` (JSON), `install` | `checkSystemUpdate`, `installSystemUpdate` |
| `button` **Check for updates** (config) | `check` | `checkSystemUpdate` |

- **The app's own "Update system"**, PROTOCOL §12b: the same bridge methods, so
  the same rules. apk upgrades everything except the kernel, the bridge restarts
  what changed and reboots when libc/init changed. The kernel OTA stays with
  `nq-kernel-ota`.
- **Versions.** This system has no single version, so `installed_version` is
  the device package's (`1.0-r116`), which every image and most OTAs move.
  `latest_version` is the device package's new version when it moves, with
  ` + N updates` when other packages move too. That string is deliberately not
  a version: HA cannot order it, and it reads a differing pair it cannot order
  as an update. `release_summary` lists each package's `installed → available`.
- **Honest progress.** `in_progress` goes true before apk starts, and stays true
  while the app is installing (the bridge answers `busy`). When the bridge
  reports that a reboot follows, the summary says the Q is rebooting and stays
  in progress. The Will then marks the device offline, and the new process
  publishes the new versions 30 s after start.
- **Cost.** A check is `apk update` against the OTA repo. It runs 30 s after
  start, then every 6 h (`NQMQTT_UPDATE_EVERY_S`), and on the button, never on
  the telemetry tick.
- Only this node's `update/install` with the payload `install` installs.
  Until r17 the payload arrived as bytes and was compared with a string, so
  every Install press was logged as ignored; only the app's update worked.
  Anyone who can publish there can update the Q, exactly as anyone who can
  reach the bridge's port can; the broker's credentials are the gate.
- Disable with `NQMQTT_UPDATE=0`.

### Discovery guard (r17, 2026-10-02)

The retained configs under this unit's node_id are its identity in Home
Assistant, and anyone who can publish there can take it over. On 2026-10-01
the cottage broker's bridge replayed 19 stale configs carrying the Prague Q's
node_id (left over from the 2026-08-29 cloned-MAC night,
`docs/2026-08-29-mqtt-at-the-cottage-and-a-cloned-mac.md`), and HA showed the
cottage's frozen numbers under the Prague Q's name until a diagnostic sweep
noticed.

After its own discovery is out, the daemon subscribes to
`<discovery_prefix>/+/<node_id>/+/config` (`DiscoveryGuard`): a config it
publishes, arriving with other contents, is published again; a config it never
published under its node_id is cleared (an empty retained message, which also
removes the entity in HA); its own echo is ignored.

It is bounded, because the other writer may be a unit that thinks the same of
its own version (two units with one node_id, as on 2026-08-29):
- a write inside the holdoff is deferred, never dropped (a stale config and
  its removal 8 s apart once left an entity deleted);
- the holdoff doubles with each answer, from 60 s up to an hour, and after six
  answers the guard stops on that topic and logs `discovery: GIVING UP on …`
  once: something else keeps writing it (a node_id collision, or a broker
  replaying a stale config); in a fight between two units one of them gives
  up and the other's version stands, within about half an hour;
- an hour without a foreign write ends the episode, so a stale replay at the
  next bridge reconnect is answered at once again;
- with the fallback node_id `nexusq_000000000000` (wlan0 unreadable at start)
  the guard is off.

What changes for a user:
- **Deleting the device in HA does not stick** while the Q runs: HA clears the
  retained configs and the guard publishes them again. Remove it by stopping
  `nexusq-mqtt` (or removing `/etc/nexusq/mqtt.json`) first.
- **`NQMQTT_RING=0`, `NQMQTT_VOLUME=0`, `NQMQTT_UPDATE=0` now remove those
  entities from HA**, and a unit's first r17 connect clears every config an
  older revision left under its node_id (the cottage Q's included): an entity
  that disappears then is one this revision no longer publishes.

### Retained commands are ignored (r17)

The client now sees the RETAIN bit, and a retained message on a command topic
(ring, volume, update install/check) is dropped with `ignored a retained
command on …`. A retained message is the broker replaying what it holds at
every subscribe, not someone pressing something: obeyed, a stray
`mosquitto_pub -r …/update/install` would install at every reconnect, and a
retained volume would set the volume at every reconnect. (Until r17 this was
hidden for Install by the bytes bug above; for the ring and the volume it was
there all along.)

## Configuration (NOT baked into the image — provisioned by the companion app)

Broker credentials are per-home secrets — the (public) image ships **no**
config and the unit has `ConditionPathExists`, so an unprovisioned device
skips the service cleanly.

**The companion app is the provisioner** (since 2026-08-10, `nexusq-control`
r28 / app 1.13.0 — Petr's direction: "appka to musí nexusu provisionovat"):
saving the app's **"Connect to MQTT" dialog** calls `setMqttConfig`
(`companion/PROTOCOL.md` **§13**) on the control bridge, which validates,
**atomically writes** `/etc/nexusq/mqtt.json` (0600 tempfile + rename — never
world-readable, even transiently; password verbatim, never logged or returned)
and restarts this service (Condition* is only evaluated at unit start, so the
restart is what arms the first provision). `getMqttStatus` reports the
password-less state + the unit's active state.

Manual fallback / file format reference (ssh):

```sh
cat > /etc/nexusq/mqtt.json <<'EOF'
{
  "host": "mqtt.home.arpa",
  "port": 1883,
  "username": "…",
  "password": "…",
  "interval_s": 30,
  "prefix": "nexusq",
  "discovery_prefix": "homeassistant"
}
EOF
chmod 600 /etc/nexusq/mqtt.json
systemctl restart nexusq-mqtt   # Condition* is only evaluated at start
```

Only `host` is required; the rest defaults as shown. `interval_s` is clamped
to 10–600. (In Petr's home the Q logs in with the household broker user — a
dedicated device user was rejected + deleted 2026-08-10.) For an anonymous
broker (`allow_anonymous true`) leave `username` and `password` out (since r19,
GitHub issue #7): the CONNECT then carries no credential flag at all. A
`password` without a `username` is refused, as MQTT 3.1.1 refuses it. In the
app, leave both fields of the dialog empty.

### Two Qs on one broker — fixed in r5, and what the warning here used to say

This section used to tell you to give each additional device its own `prefix`,
because the state topic had no device component. The cottage Q *was* set up that
way (`nexusq-sumperak`) and it still went wrong: on 2026-09-06 Home Assistant's
`sensor.nexus_q_*` — Prague's device — carried the **cottage's** numbers for
about seven hours (verified by the uptime counter continuing across both entity
sets), while on the broker each box was publishing to its own prefix the whole
time. So the mix-up was not on the wire; it was that a topic naming no device
gives Home Assistant nothing to disambiguate with when discovery is republished.
Advice you have to remember, and that one tap in the app can undo (the app
provisions `prefix` from a single stored setting, whichever Q you open), is not
a defence.

Since **r5** the topics carry the `node_id`, so two Qs on one prefix no longer
collide: `<prefix>/<node_id>/health/state` and `<prefix>/<node_id>/status`, and
HA discovery points at those. Prague's entities returned to Prague within one
publish of that shipping. Separate prefixes still work and are still fine; they
are no longer required, and no longer load-bearing.

The flat `<prefix>/health/state` and `<prefix>/status` are still published
because the companion app still subscribes to them. They keep the old, shared,
ambiguous semantics for exactly as long as that is true — **do not point
anything new at them**. The bridge reports the `node_id` as `getDeviceInfo.id`
(control r64), so closing this out needs the app to subscribe per device; until
then the app's health screen with two Qs live shows whichever box published
last.

If the telemetry crosses an MQTT bridge, the forwarding rule needs the extra
level (`topic <prefix>/# out 1` still covers it) — discovery rides
`homeassistant/#`, the state does not, and the failure mode is entities that
exist but never update.

Two devices sharing a `node_id` is worse and less obvious: they share the HA
device registry entry and every `unique_id`, and they overwrite each other's
retained discovery configs on every reconnect. That is a **MAC** problem, not an
MQTT one — verify with `ethtool -P wlan0` against
`cat /sys/class/net/wlan0/address` before blaming this daemon. Both traps, hit
on the same evening: `docs/2026-08-29-mqtt-at-the-cottage-and-a-cloned-mac.md`.

## Enablement

The aport ships both the `multi-user.target.wants` symlink (covers a live OTA
`apk add nexusq-mqtt`) and its own `96-nexusq-mqtt.preset` (survives the image
build's `systemctl preset-all` + 99-default `disable *`). The unit deliberately
carries **no `After=`/`Wants=` ordering** — an `After=` on an enabled peer
forms the boot ordering cycle that deletes the start job (see
nexusq-control.service), and the reconnect loop rides out a late network or
broker anyway.

## Tests

Host tests (fake TCP broker, fixture files — no device needed):

```sh
python3 -m unittest discover -s userspace/nexusq-mqtt/tests -v
```

Covered: MQTT wire encoding (CONNECT flags/Will/auth, retain bit,
remaining-length boundaries, CONNACK refusal, dead-broker detection), config
validation, health-tail parsing (torn lines, staleness), OPP residency math
(rolling-window pruning + since-boot fallback + counter-reset discard),
discovery payload contract (unique_ids, shared topics, device block),
identity fallbacks, WiFi-repair state (recency, unset clock, garbage, the HA
entity contract), deep idle and the diagnostics mode (r8), and (r9) the LED ring
control: command mapping, state/discovery payloads, the bridge link against a
fake bridge (`tests/test_ring_ha.py`), and (r10) the system update: payload
versions and summary, check timing, install/reboot/busy/failure paths,
discovery (`tests/test_update_ha.py`), and the volume entities over the shared
bridge connection (`tests/test_volume_ha.py`).
