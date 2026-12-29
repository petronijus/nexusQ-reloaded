# Cross-machine handover

Steps that were done on ONE machine but have to be done on the others before the
project works there, and what each unit still owes. Delete an item once its step
is done; the history stays in git, `HANDOFF.md` (the session log) and the
CHANGELOG. Engineering work in the tree lives in `PLAN.md`, not here.

Rewritten 2026-11-15: every section before it described finished work (v2.0.0
to v2.1.1, the 6.18 bump, the persist store, the fleet key) and was deleted;
what was still open in them is below.

---

## State of the units — 2026-12-29

| | Prague Q (`steelhead`, cable `nexusq.home.arpa` = 192.168.20.230) | Cottage Q (`nexus-q-sumperak`, cottage LAN only) |
|---|---|---|
| release | **v2.5.0** image: rootfs in A/B slot a (committed 2026-12-29 18:43, full diag clean, `nq-captures/20261229-185119/`); slot b holds v2.4.0 brought to the same packages by an App and a System update the same day (full diag `nq-captures/20261229-164720/`) | v2.1.2 image, upgraded by packages to **v2.5.0** from the published repo 2026-12-29 (App update 2 min, System update 153 packages in 12 min, rebooted by itself; `nq-apk-restore --check` clean, full diag `nq-captures/20261229-191808/`, clean but for the GPU clock the old kernel sets) |
| kernel | 6.18.48-r34 by `nq-kernel-ota` 2026-12-13 (eth0 keeps `f8:8f:ca:20:3e:97`; full diag clean, `nq-captures/20261213-223319/`) | 6.18.48-r17 (read 2026-12-26); wants r34 through `nq-kernel-ota` |
| reach | cable (Kea reservation, Wi-Fi switched off in the app while it is in), USB gadget `172.16.43.1`, eth-direct `10.42.0.2` | only from the cottage LAN; the Tailscale hop wants a password not in 1Password |

**v2.5.0 (2026-12-29): the current full release** (image, OTA repo): device r147,
`nexusq-control` r86, `nexusqd` r29, `nexusq-btagent` r10, `nexusq-mqtt` r21,
`nexusq-alsa-vol` r3, `librespot` r102, `nexusq-sgx` r2 (CHANGELOG `[2.5.0]`); the
kernel (r34) and the app (1.29.0) do not change. Tried on the Prague Q as an owner's
unit takes it (App update, then a System update stopped on purpose,
`docs/2026-12-02-udevadm-lost-in-the-bin-merge.md`), then the image itself in slot a.
The slot was written from the draft release's asset, downloaded by the Q: over ssh
from the cottage it goes through a Tailscale relay at 0.5 MB/s.

- [x] **Both units on v2.5.0 from the published repo** (2026-12-29). The Prague Q's own
      System update on the new image: one Alpine package, 56 s.
- [ ] **A Bluetooth sender is not told the Q's level as it connects:** on the cottage Q,
      twice on 2026-12-29 (projector), `could not tell the sender the volume: ... Socket
      not connected`, 3 s before the link was ready, and nothing tries again. The hold that keeps
      the Q from taking the sender's remembered level is also 3 s, from the same moment, so a
      level named later would move the Q. Not seen happening: that evening's 9 % to 17 % was
      Petr on the remote, so the keys work on v2.5.0 after a reboot. Retry the write when the
      transport is ready and start the hold there (`BluetoothVolumeFollow`).
- [ ] **A resumed update leaves its download cache** (233 MiB on the Prague Q) until
      the next update that installs something: `run()` in nexusq-control returns before
      `_purge_cache()` when nothing is left to install. Next control revision, with a test.
- [ ] **Prague Q's cable had no address** from 2026-12-26 until the reboot of
      2026-12-29, though it was plugged in and carried the link; Wi-Fi served it. Find why.

**v2.4.0 (2026-12-19)** (image, OTA repo): device r142,
`nexusq-control` r83, `shairport-sync` 5.5.2-r103, `sendspin-cli` 1.0.1-r0; the
kernel (r34) and the app (1.29.0) do not change. The Prague Q ran the v2.4.0 image: rootfs
in A/B slot b (committed 2026-12-19 22:48, written over ssh with
`scripts/deploy-rootfs-slot.sh`, root's `authorized_keys` copied in by hand);
full diag clean (`nq-captures/20261219-224956/`) except the CPU peaking at
105-106 °C under load and throttling as it should, higher than the 92-96 °C of
earlier captures, with a USB audio host streaming in at the time. Before, it ran
its packages from 2026-12-17
(device r141; full diag clean, `nq-captures/20261217-011352/`).
GitHub #9, #11, #14, #15 and #16 are closed (2026-12-20).

- [ ] **Prague Q:** play one 44.1 kHz track from Roon without turning Roon off and
      on first (the r140 hold is verified with a test writer only).
- [ ] **Sendspin:** play from a real Music Assistant (verified against the
      reference server only).

**v2.3.1 (2026-12-14): the image release.** The v2.3.0 candidate image was
silent (no `audio` group for `user`, pmaports 2026-12-01) and was never
published; v2.3.1 is it fixed, with `nexusq-control` r82 and `librespot`
0.8.0-r101 (Spotify's first connection no longer sets the start-up level). The Prague Q runs
the v2.3.1 image itself: rootfs in A/B slot a (committed 2026-12-14 10:11,
written over ssh with `scripts/deploy-rootfs-slot.sh`, root's
`authorized_keys` copied in by hand because the persist store does not carry
it yet), kernel from the release boot.img through `nq-kernel-ota`; full
diag clean after 12 h 48 min (`nq-captures/20261214-225827/`), speaker 15 %.

**v2.3.0 released 2026-12-13** (OTA-only on the v2.1.1 image):
device r139, `nexusq-control` r80, `nexusq-mqtt` r20, `nexusq-kernel-ota` r12
and the kernel 6.18.48-r34 (CHANGELOG `[2.3.0]`); app 1.29.0+74 on Android
(`app-v1.29.0`, offered in-app). iOS 1.29.0 is not on TestFlight yet (the
nexusq-ios-release agent, VM 108). The cottage Q takes it as in its section
below: the System update first, then the kernel.

**v2.2.0 released 2026-12-04** (OTA-only on the v2.1.1 image):
`device-google-steelhead` r138, `nexusq-control` r76, `nexusq-mqtt` r19,
`nexusq-setupd` r9, `nexusq-setup` r3 (CHANGELOG `[2.2.0]`); app
1.28.2+72 on Android (`app-v1.28.2`, offered in-app; 2026-12-04). iOS: build 72
on TestFlight (VALID, internal group "Druzina") the same evening; VM 108 now
runs at 8 GB, trimmed to Keynote + the build (changes listed in the agent's
report, `.claude/agents/nexusq-ios-release.md`). The Prague Q took it by a
System update on 2026-12-04 (systemd 263, wpa_supplicant 2.12.1; full diag
clean, `nq-captures/20261204-123113/`). The cottage Q takes it next, the
order in `PLAN.md`: the Prague Q first, never the cottage Q first.

- [x] **Cottage Q, before its System update:** run `nq-apk-restore --check`
      and confirm `/usr/sbin -> bin` and `/sbin/init` as on the Prague Q
      (`docs/2026-12-02-udevadm-lost-in-the-bin-merge.md`). Its update brings
      systemd 263 and wpa_supplicant 2.12 at once; r137/r138 cover both.
      Done 2026-12-23: updated to device r142 / control r83, rebooted by
      itself, `nq-apk-restore --check` clean afterwards.
- [x] **Published with v2.5.0** (2026-12-29): device r147 (the trigger took about 5 s of
      a 204-change System update, about 7 min before), control r86, librespot r102,
      alsa-vol r3, btagent r10.
- [ ] **Bluetooth link the wrong way round** (`docs/2026-12-29-bluetooth-reversed-link.md`):
      btagent r10 has turned a link round on the host only. The projector connected the
      right way both times after the cottage Q's update (2026-12-29), with sound. Look for
      `direction:` in `journalctl -u nexusq-btagent` there after some days.
- [ ] **Prague Q:** the direct cable (`eth-direct`, 10.42.0.2) on r138 is
      untested; plug a cable in once and confirm the profile comes up.
- [ ] **USB OTG keyboard:** never plugged in. OTG adapter + keyboard once:
      `dmesg` for a new low-speed device, VBUS on the connector
      (`docs/2026-12-01-local-setup-wizard.md`, device verification).

## Prague Q

- [ ] **Not yet checked: AirPlay on shairport-sync 5.5.x.** The next time
      AirPlay is used, confirm from data: a `shairport-sync` sink-input appears,
      no XRUN in dmesg, Now Playing in the app, a volume move lands where
      `airplay_attn_cdb` predicts.
- [ ] Do not read `/proc/tty/driver/*` on a unit: it hung the Prague Q hard
      (RCU stall on CPU0, 2026-10-12) and is not understood yet.

## Cottage Q (needs someone on the cottage LAN)

- [x] Record its apk state for the OTA install gate (done 2026-12-23):
      `scripts/capture-unit-apk-state.sh root@<its address> nexus-q-sumperak`
      (into the gitignored `private/units/`; the gate then simulates its own
      System update before every publish). Until then only the Prague Q and
      the newest image are checked.
- [x] **Ring overlay (nexusqd r29, device r146) from packages** (2026-12-28
      11:05), no reboot. Turned through the keys' evdev node: ring and Q agree at
      every step and after a fast turn (before: ring 52, Q 22).
- [x] **Volume curve (r145) from packages** (2026-12-28 10:26): device r145,
      control r85, alsa-vol r2, mqtt r21 by `apk add`, no reboot. The saved 14 %
      became 25 % at the same level; every path but Bluetooth was tried on the
      unit; full diag without a fault of theirs (`nq-captures/20261228-102851/`).
- [x] **Bluetooth volume (r144) from packages** (2026-12-26 23:30): device r144,
      control r84, btagent r9 by `apk add`, rebooted (back in 51 s), full diag
      without a fault of theirs (`nq-captures/20261226-233344/`; its `gpu_clock`
      warning is the old kernel, below). The hand-made copies are in the trash.
- [ ] **Bluetooth volume after that reboot, and on the new curve:** the projector
      was off both times. On v2.5.0 (2026-12-29) both stood at 17 % after a change.
      Open: whether a press (about 0.5 dB) is too small a step.
- [ ] **`default.pa` and `main.conf` stay old on upgrades:** our trigger edits
      them, so apk leaves each new version as `.apk-new` (seen on this unit; the
      fault avahi's file had until r143). Merge them the same way.
- [ ] Kernel: `uname -r`; if it is older than r34, first the System update
      (it brings `nexusq-kernel-ota` r12; check `apk info -v nexusq-kernel-ota`),
      THEN `nq-kernel-ota stage-latest && nq-kernel-ota try` with someone in
      reach. An older kernel-ota refuses r34 ("expected exactly one 6-byte
      local-mac-address, found 2"): that means "upgrade kernel-ota first",
      never `NQ_KOTA_NO_IDENTITY=1`, which would give this unit the Prague Q's
      WiFi, BT and Ethernet addresses. Afterwards `ip link show eth0` must show
      the unit's own factory MAC (its `device_info`), not the Prague Q's
      `f8:8f:ca:20:3e:97`. Then read `journalctl -u nexusq-kernel-ota-promote`
      (the first real run of kernel-ota's `prune` at promote).
- [ ] Delete Prague's `wifi-svatovitske-internety-5g.nmconnection` and the two
      `.bak` copies of its own profile from the persist store
      (`/var/lib/nexusq/persist/nm-connections/`, via the trash) — once the
      Prague PSK is rotated (Todoist AI-handover, p1) this copy is stale anyway.
- [ ] Home Assistant: the Šumperák section of the "Nexus Q" dashboard has no
      theme / visualisation selects; its mqtt was r10 then. The unit runs v2.1.2
      now, so the entities exist: add them like Prague's.

## Needs a phone at a Q (never run, not testable from a desk)

- [ ] **The one-volume test** (Petr wants to drive it): the Prague Q at
      10-30 %, Petr drives Spotify, the app, the dome and an iPhone over
      AirPlay; watch the sink, the bridge's events and the librespot /
      shairport / `AirPlayVolumeFollow` logs. Spotify against the dome is
      done (cottage Q, 2026-12-29, `docs/2026-12-29-spotify-hears-the-dome.md`);
      AirPlay is what is left.
- [ ] AirPlay from an iPhone: the iPhone slider moves the Q; the app's slider
      moved during the session moves the iPhone's after ~1 s (MPRIS SetVolume
      → DACP) and the Q does NOT move on the echo (`airplay: SetVolume failed`
      in `journalctl -u nexusq-control` if not).
- [ ] Spotify **control** end to end (Settings → Spotify account → Connect,
      then pause from the phone; Premium, allow-listed account).
- [ ] iOS: a background refresh (Xcode: Debug → Simulate Background Fetch)
      posts the release notification.

## The companion app in the stores

- [ ] **Google Play** (developer account on Petr's gmail): closed release 69
      was submitted for review 2026-10-11. Once approved, Petr gathers testers
      into "Nexus Q Reloaded testers" and sends the opt-in link; a **closed
      test with 12 testers for 14 days**, then apply for production. Petr
      confirms each submission.
- [ ] **Android developer verification** (Play Console, left menu): register
      the GitHub APK's package name and our signing key, or certified devices
      stop installing the sideloaded app where it applies.
- [ ] **iOS** to the App Store through VM 108 (`nexusq-ios-release`), Petr's call.
- F-Droid is on hold: it refuses the original Google assets; the fdroid flavor
  needs free art first, then an `fdroiddata` merge request (Petr's GitLab).

## Machines

- [ ] **Ubuntu (petronijus-PC) and the MacBook, the first time a Q is on the
      cable** (the gadget is `172.16.43.1` since device r120; `172.16.42.1` is
      the Lumia): `git pull`; on Ubuntu the `nmcli con add` of INSTALL.md §4; on
      macOS give the RNDIS/ECM interface `172.16.43.2/24` (or rely on the Q's
      DHCP); `ssh-keygen -R 172.16.42.1` if that entry was the Q's. Omarchy
      (desktop): done.
- [ ] **Windows:** rerun `scripts/install-gadget-rndis.ps1` elevated (picks the
      adapter by the Q's MAC, assigns `172.16.43.2`). The checks (`just`) are not
      set up there.
- **Any machine that will publish OTA**, once and after a long gap:
  `scripts/install-fleet-signing-key.sh --check` (signing key and trust), then
  `scripts/seed-ota-volume.sh` before the first `publish-ota-repo.sh`. The
  desktop and the MacBook are release machines.

## Decisions and loose ends without a home in PLAN

- [ ] **Runtime hardware watchdog**: not armed on the units
      (`RuntimeWatchdogUSec=0`); a kernel-side GPU hang would not recover.
      Petr's decision.
- [ ] **Prague's NTP**: since device r102 the gateway is out of the fleet-wide
      list; a per-site drop-in needs runtime site detection first (the private
      overlay bakes into the one fleet package). Only costs the WAN-down case.
- [ ] **Release tooling**: `publish-ota-repo.sh` ships the newest build of every
      listed package on the volume; nothing expresses "built, not approved"
      (it published an unapproved control r37 on 2026-09-06, rolled back).
      `docs/2026-09-06-two-spheres-one-topic-and-a-log-that-cried-wolf.md`.
- [ ] **The app cannot offer a kernel update** (`checkSystemUpdate` filters
      it, correctly); a kernel reaches a unit only through `nq-kernel-ota`
      over ssh. Fix: give the kernel its own track (`_KERNEL_PKG` in
      nexusq-control).
- [ ] Unexercised on 6.18: ethernet after a cold power-cycle (patches
      0006/0008/0012), HDMI, fastboot-over-ssh (0044), and kernel-ota's
      rollback module-restore path (runs only when a trial kernel fails).
- [x] Test nits from `just ci` (no fault): `companion/app/test/eq_card_test.dart:954`
      taps "Reset to flat" at an off-screen offset;
      `pmos/device-google-steelhead/tests/test_uac2_silence_producer.py:190`
      leaves a file open (ResourceWarning).
- [ ] Upstream: mainline `tas571x_coefficient_info()` still sets
      `max = 0xffffffff` (`-1` in a 32-bit long), our patch 0046 — worth a post
      to ASoC; ask Petr before posting.

## For the next kernel LTS bump (due around Nov/Dec 2026)

From the 6.18 bump (`docs/2026-08-31-kernel-6.18-lts-and-the-rollback-that-disarmed-itself.md`):

- A clean `patch` apply says nothing about compiling: 0005, 0029 and 0007
  applied with zero fuzz and did not build against 6.18 (constified sysfs
  `bin_attribute`, clk `.round_rate` → `.determine_rate`, a 3-way merge that
  planted the old body into the new signature). Pre-flight in ~100 s without
  docker or the build volume:

  ```sh
  cd ~/nexusq-build/kstack/linux            # the patch stack, branch `steelhead`
  export ARCH=arm CROSS_COMPILE=~/Documents/Dev/nexusQ-reloaded/build/\
  arm-gnu-toolchain-13.3.rel1-x86_64-arm-none-linux-gnueabihf/bin/arm-none-linux-gnueabihf-
  cp ../../../Documents/Dev/nexusQ-reloaded/kernel/configs/steelhead_defconfig .config
  make olddefconfig && make -j"$(nproc)" all
  ```

  It is an API-drift gate only (arm-gnu 13.3, glibc headers); the shipped
  kernel is Alpine gcc 15.2 for musl and must still build and boot.
- Trim `sha512sums` together with `source=` (abuild aborts on a count mismatch).
- `CONFIG_CGROUP_PIDS` is missing from `steelhead_defconfig` (the systemd
  `pids.max` noise); fold it into the bump.
- One build at a time on the shared volume, across all sessions: `docker ps` first.

## Measuring the USB audio delay

Only with `usb_in` RUNNING (`pactl list short sources`) and
`/proc/asound/card2/pcm0p/sub0/status` RUNNING: a suspended source reports a
large static latency nobody hears, which produced two wrong answers in
September. Shipped configuration measured 56 ms (2026-09-07), near the optimum.
Nothing is open unless the degradation comes back; then measure it while
degraded.
