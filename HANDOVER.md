# Cross-machine handover

Steps that were done on ONE machine but have to be done on the others before the
project works there, and what each unit still owes. Delete an item once its step
is done; the history stays in git, `HANDOFF.md` (the session log) and the
CHANGELOG. Engineering work in the tree lives in `PLAN.md`, not here.

Rewritten 2026-11-15: every section before it described finished work (v2.0.0
to v2.1.1, the 6.18 bump, the persist store, the fleet key) and was deleted;
what was still open in them is below.

---

## State of the units — 2026-12-13

| | Prague Q (`steelhead`, cable `nexusq.home.arpa` = 192.168.20.230) | Cottage Q (`nexus-q-sumperak`, cottage LAN only) |
|---|---|---|
| release | **v2.4.0** image (slot b, 2026-12-19) + the volume curve and the ring's overlay (device r146, control r85, alsa-vol r2, mqtt r21, nexusqd r29) by `apk add` 2026-12-28 (full diag `nq-captures/20261228-110358/`), librespot r102 and alsa-vol r3 by `apk add` 2026-12-29 (full diag clean, `nq-captures/20261229-122259/`); before it device r144, control r84, btagent r9 by `apk add` 2026-12-26 (not rebooted since; full diag `nq-captures/20261226-190326/`); before it **v2.3.0**: device r139, control r80, mqtt r20 and kernel-ota r12 by `apk add` 2026-12-13 (the same builds the repo carries); before it v2.2.0 by a System update 2026-12-04 (device r138, control r76, systemd 263); before it v2.1.2 + its first OTA job (2026-11-15 23:00: 254 packages, apk-tools 3.0.9, systemd 262.2) with control r73, mqtt r18, rootfs-ab r7 by hand; device r133 and librespot 0.8.0-r100 by hand 2026-11-16 18:52 (full diag clean, `nq-captures/20261116-185433/`); device r134 by `apk add` 2026-11-22 14:23; rootfs slot B committed | device r146, control r85, mqtt r21, nexusqd r29 by `apk add` 2026-12-28, librespot r102 and alsa-vol r3 2026-12-29 (full diag `nq-captures/20261229-122300/`, clean but for the GPU clock the old kernel sets); before it device r144, control r84, btagent r9 by `apk add` 2026-12-26; before it r142 / r83 by a System update 2026-12-23; before it v2.1.2, upgraded 2026-11-14 from r117 (the upgrade the 600 s timeout cut, then finished by hand) |
| kernel | 6.18.48-r34 by `nq-kernel-ota` 2026-12-13 (eth0 keeps `f8:8f:ca:20:3e:97`; full diag clean, `nq-captures/20261213-223319/`) | 6.18.48-r17 (read 2026-12-26); wants r34 through `nq-kernel-ota` |
| reach | cable (Kea reservation, Wi-Fi switched off in the app while it is in), USB gadget `172.16.43.1`, eth-direct `10.42.0.2` | only from the cottage LAN; the Tailscale hop wants a password not in 1Password |

**v2.4.0 (2026-12-19): the next full release** (image, OTA repo): device r142,
`nexusq-control` r83, `shairport-sync` 5.5.2-r103, `sendspin-cli` 1.0.1-r0; the
kernel (r34) and the app (1.29.0) do not change. The cottage Q takes it in place
of v2.3.1, in the order of its section below. The Prague Q runs the v2.4.0 image: rootfs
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
- [ ] **Publish device r147:** `nq-apk-restore --trigger` took about 7 min at
      the end of the cottage Q's update (2026-12-23), before apk wrote its
      database. Fixed in r147 (5.4 s there against a stale database, run by
      hand); not built or published yet. Read how long it takes in the next
      large System update (`/var/log/apk.log`, the job's `stalled`).
- [ ] **Publish librespot r102 and nexusq-alsa-vol r3:** Spotify hears about the
      dome (`docs/2026-12-29-spotify-hears-the-dome.md`). Both units have them by
      `apk add`; the OTA repo does not yet.
- [ ] **Publish nexusq-btagent r10:** it turns a reversed Bluetooth link round
      (`docs/2026-12-29-bluetooth-reversed-link.md`). Tested on the host only, not
      built or run on a unit. On the cottage Q afterwards: wake the projector a few
      times, sound each time, and read `direction:` in
      `journalctl -u nexusq-btagent`.
- [ ] **Publish nexusq-control r86** with device r147: an update that ends
      early (power cut, shutdown, failed trigger) no longer forgets a file it
      lost (`docs/2026-12-02-udevadm-lost-in-the-bin-merge.md`). Fixed and
      tested on the host, not built or run on a unit yet. Each unit: App update
      first (it brings r86), then the System update. On the Prague Q once:
      `systemctl stop nexusq-ota@system` during an install, then check that
      `/var/lib/nexusq/ota/ota-missing.json` has no `unverified` and that the
      resumed job ends `done`.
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
      was off both times. The next time it plays, check that remote and Q still
      move together, and whether a press (about 0.5 dB) is too small a step.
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
