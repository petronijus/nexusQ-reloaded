# 2026-12-01 — Local setup wizard (issue #10) and the OTG keyboard

## Why

GitHub issue #10: a user with an ssh shell on the Q found no documented way to
configure it without the companion app. In the end they typed the JSON protocol
into telnet on 45015. Petr's direction:

- The Q must be configurable **locally, with a display and a keyboard**.
- This must work on the HDMI console (the desktop is off after a flash) **and**
  on the HDMI desktop.
- The desktop needs a shortcut, and a terminal command must always start the
  wizard.
- A **fresh** Q (no setup ever finished: not in the app, not on the console,
  not on the desktop) must start the wizard by itself.

## What was built

The user-facing description is in `userspace/nexusq-setup/README.md` and the
protocol in `companion/PROTOCOL.md` §17. The design decisions behind them:

- **The wizard is a client, not a daemon.** It runs as whoever sits at the
  keyboard (uid 10000 on the desktop, anyone over ssh, root on tty1 under a
  unit with every capability dropped). Everything privileged goes through
  `nexusq-control` on loopback.
  - The new methods are **loopback only**. A LAN client gets `forbidden`: the
    LAN already has `setName`, but nothing on the LAN may change the Q's Wi-Fi.
- **One Wi-Fi implementation.** The bridge loads `nexusq-setupd`'s `SetupCore`
  from `/usr/bin/nexusq-setupd` instead of growing a third copy of the nmcli
  logic (`write_json_through` and `sanitize_hostname` already exist twice).
  The app's Bluetooth setup and the local one join networks identically, with
  the same error codes.
- **One dialogue, two faces.**
  - `flow.py` asks an abstract UI five kinds of question: choose, ask, level,
    info, busy.
  - curses (`tui.py`) and GTK 3 (`gui.py`) each implement them in about 200
    lines.
  - The whole dialogue is tested with a scripted UI. The GTK face is also
    driven for real on a private Xvfb.
- **The fresh marker** is `/etc/nexusq/setup.json`, which links into the
  persist store like `theme.json`. Who touches it:
  - **Writers:** setupd (`via: app`) and the bridge (`console` / `desktop` /
    `terminal`).
  - **Migration:** Units set up before the marker existed have a Wi-Fi profile;
    the bridge records them as `migrated` the first time it is asked.
  - **Readers:** `nexusq-setup --needed`, `nexusq-setup-needed` (the Bluetooth
    window), and setupd's 15 s idle check.

## Decisions taken on the way

- **GTK 3, not Qt.** PyQt6 was the first choice, because Qt 6 is on the image
  for LXQt. Alpine edge has **no `py3-pyqt6` for armv7** (APKINDEX of
  community/armv7, 2026-12-01). `py3-pyside6` exists, but it depends on every
  Qt6 module.
  - The dependency closure was computed against the image's LXQt base from the
    armv7 APKINDEX: PySide6 would add **+33 packages, ~307 MB**; GTK 4 +86 MB;
    **GTK 3 +0 MB**. GTK 3 is already pulled in by blueman, and PyGObject is
    already there for setupd.
  - Petr chose GTK 3.
- **XDG autostart, not the labwc autostart.** An APKBUILD note says
  `pulseaudio.desktop` did not fire in this session. That entry is
  `X-GNOME-HiddenUnderSystemd`, though, and onboard and blueman *did* fire:
  both had to be suppressed with `Hidden=true`. A plain entry in
  `/etc/xdg/autostart` belongs to the package and reaches every home.
  `/etc/skel/.config/labwc/autostart` reaches only homes created from now on,
  and two packages' install scripts would race on it.
- **tty1 handover.** The console unit is `Before=getty@tty1`, and a getty
  drop-in skips the login prompt while the wizard holds a flag in `/run`
  (see the device verification below for why that is a flag and not a
  question to systemd). The unit's
  `ExecStopPost` starts getty again. This is not `Conflicts=`: two jobs in one
  boot transaction that conflict make systemd drop one. It is not a blocking
  oneshot either, because that would hold `multi-user.target` until someone
  typed.
- **An Ethernet-only Q.** Before this change, `nexusq-setup-needed` meant "no
  Wi-Fi profile". A Q set up locally on a cable would have kept its Bluetooth
  setup window, discoverable and pairable, for good. The marker now ends it.

## Fleet-safety review (2026-12-01) and what it changed

The first version had one blocker and four major findings; all are fixed with
tests seen red:

- **Blocker: the marker must never strand a Q.** It used to close the
  Bluetooth window by itself. A set-up Q could then lose its only way back
  onto the network: a wrong password in a local re-join (setupd deleted the
  old profile first), a failed app re-provision followed by a reboot, or a
  pulled Ethernet cable.
  - The marker now counts only together with a Wi-Fi profile or an Ethernet
    carrier.
  - `setWifi` joins under a staging profile (`wifi-new`) and replaces `wifi`
    only once the new one is up; a failure re-activates the old profile with
    `nmcli -w 0`.
- **Major: the desktop could not start while the console wizard ran.**
  tinydm `Conflicts=getty@tty1`, so the wizard's ExecStopPost starting getty
  would stop the desktop. It now leaves tty1 alone while tinydm is active or
  activating.
- **Major: boot latency.** The console unit's ExecCondition asked the bridge
  (up to 60 s, inside the start job that `multi-user.target` and the login
  prompt wait for). It now reads only the file; `--if-needed` decides after
  the fork.
- **Major: package skew.** Versioned `depends=` are refused by pmbootstrap
  (r103 note), so it is solved at run time instead:
  - the bridge checks setupd's API and answers `unavailable` ("too old");
  - the wizard treats any bridge error as "not needed".
- **Major: MQTT edits logged the Q out.** A save without a `password` key for
  the same user now keeps the stored password; `""` or `null` clears it.
- **Minor:**
  - a `migrated` marker no longer ends the app's Bluetooth session;
  - the volume cap never un-mutes (`Mixer.set_volume(unmute=False)`);
  - the icon install script never follows a symlink in the user's home;
  - the console wizard wakes every 3 s instead of every second;
  - `verify-rootfs.sh` gates the new files and the marker's persist link.

## The OTG keyboard — stock audit

The stock-parity auditor compared `reverse-eng/vmlinux.bin` (3.0.8) with our
DTS and defconfig, and with the 6.18.48 drivers. 14 MATCH, 0 MISMATCH. Points
in order:

1. **Stock does host mode on the micro-USB port.** The MUSB board data is
   `mode = 3` (OTG), UTMI, 500 mA.
2. **The role is decided by twl6030-usb's ID interrupt** (STS_HW_CONDITIONS
   bit 2), which notifies the omap2430 glue. There is no extcon and no GPIO.
3. **VBUS for the device comes from the TWL6030 charger in boost mode**
   (CHARGERUSB_CTRL1 = 0x40).
4. **Ours is the same chain.** The DTS has `mode = <3>`, the twl6030
   `usb-comparator` with irqs 4/10, and `usb-supply = <&vusb>`. The defconfig
   has `USB_MUSB_DUAL_ROLE`, `TWL6030_USB`, `USB_HID` and `HID_GENERIC`.
   Mainline writes the same registers.
5. **So no kernel change is needed for parity.**
6. **Stock and mainline both switch to host only while a gadget driver is
   bound** (`omap2430`: `if (musb->gadget_driver)`). Our gadget binds late
   (`nexusq-usb-gadget.sh`), and the RNDIS→ACM swap unbinds the UDC for a
   moment. An adapter plugged in during those windows may need a re-plug.

**Not verified yet:**

- that the TWL6030 boost really puts 5 V on the connector of this board; if
  not, a powered OTG Y-cable is needed;
- that twl6030-usb probes cleanly on our kernel.

These are the device checks below.

## First read-only look at the Prague Q (2026-12-01 22:20)

Over Wi-Fi (`hostname` = `steelhead`, kernel 6.18.48-r33, up 10 days):

- twl6030-usb is bound (`Initialized TWL6030 USB module`), its ID and VBUS
  interrupts exist (twl6030 4: 9 events, 10: 17 events), musb-omap2430 is
  bound and the MUSB host bus is registered (`usb2`). The chain the audit
  describes is alive on our kernel.
- The gadget is bound to the UDC (`musb-hdrc.0.auto`), state `not attached`.
- **But the comparator's `vbus` attribute reads `id`:** its last event was a
  grounded ID pin, not VBUS. There is no device on `usb2`, and this desktop
  sees no gadget (172.16.43.1 timed out). What is plugged into the micro-USB
  port right now, and whether this state is stale, is the first thing to
  establish at the device verification below.

## Device verification on the Prague Q (2026-12-01/02)

No cable was in the micro-USB port, so the r135 packages went on over Wi-Fi
the way an OTA does: `apk add --no-network` of the five signed apks (control
r74, mqtt r19, setupd r9, setup r0, device r135); a `--simulate` run first
showed that nothing but our five packages would change. The keyboard was
virtual: a uinput device (`nexusq virtual test keyboard`, registered by the
kernel as `input1`), and the screen was read from `/dev/vcs1`. The script
lived only in the session's scratch space.

- **LAN gate:** `getSetupState` from the desktop answers `forbidden`.
- **Migration:** the Q had no marker after the upgrade. The first question
  wrote `{"done": true, "via": "migrated"}`, and `nexusq-setup --needed` and
  `nexusq-setup-needed` both report "set up".
- **The whole console dialogue on tty1**, driven by the virtual keyboard:
  welcome, network (the scan lists the networks with signal; Esc goes back),
  name, LED ring, output, volume (read correctly as 15 %), MQTT ("Keep it"
  showed the current broker and user), the summary and "All set". The marker
  became `via: console` and the ring played its confirmation. Nothing was
  changed, because every step was kept.
- **Upgrade boot:** with the marker moved aside, a reboot ran the console
  unit (593 ms in the critical chain), which migrated the Q and exited in 3 s.
  The login prompt came back, and `multi-user.target` was reached at 20.6 s.
- **Found: the getty drop-in killed the wizard.** With the unit held open (a
  runtime drop-in without `--if-needed`), starting getty@tty1 next to it,
  together or later, ended the wizard with SIGHUP 0.34 s in
  (`ExecMainCode=2`, `ExecMainStatus=1`). systemd applies getty's
  `TTYVHangup=yes` to its `ExecCondition` as well, so asking "is the wizard
  running?" hung tty1 up. At boot, getty is `Type=idle` and its condition runs
  after the 5 s idle wait, which is when a fresh Q would have lost its wizard.
  Fixed in r1 with a flag file and `ConditionPathExists=!`.
- **r1 on the Q:** the held-open wizard survived getty started in the same
  transaction and started again later (getty stayed inactive, the flag was
  in `/run/nexusq-setup-console/tty1`). Quit on the virtual keyboard dropped
  the flag and brought the login prompt back. It also showed that Quit (exit
  1) left the unit `failed`; r2 adds `SuccessExitStatus=1`.
- **Fleet-safety review of r2 (2026-12-02), fixed in r3:** "left" shared exit
  1 with a Python crash, so `SuccessExitStatus=1` would have hidden a
  crashing first-run wizard (now 4); starting the desktop while the wizard
  ran left tty1's reset to land under labwc (now `Conflicts=`/`Before=`
  tinydm); `release-tty` could cancel a queued desktop start and ran on every
  boot (now skipped without the flag or with a tinydm job). Open from the
  same review: a separate getty fallback if the hook itself dies, and
  `scripts/build-rescue-initramfs.sh` naming `/usr/sbin` tools (works through
  the `usr/sbin -> bin` link).
- **r2 on the Q:** the same held-open run, then Quit: the unit ends
  `inactive` with `Result=success`, getty is back, `systemctl --failed` is
  empty.
- **Terminal over ssh**, as the unprivileged `user`: the wizard opens with the
  current settings; Ctrl-C prints "left before the end" and exits 1; the
  marker is untouched.
- **The GTK face on the Q's own stack** (armv7, Python 3.14.10, GTK 3.24):
  no HDMI monitor was connected, so it ran fullscreen in a headless labwc
  (`WLR_BACKENDS=headless`, pixman, as `user`) and was captured with `grim`,
  installed for the test as a virtual package and removed afterwards. It
  rendered the welcome page against the live bridge. Headless labwc has no
  input device, so the GTK pages were not stepped through on the Q; the
  dialogue they show is the one the console run went through.

## Device verification (open)

1. `hostname`, then read-only:
   - `dmesg | grep -iE 'twl6030|musb|omap2430'`
   - `/proc/interrupts` (twl6030_usb ID/VBUS)
   - `cat /sys/kernel/config/usb_gadget/*/UDC` (must be non-empty)
2. **Petr's hands, once:** OTG adapter + keyboard. Watch `dmesg` for "new
   low-speed USB device", check `/proc/bus/input/devices`, and measure VBUS on
   the adapter. If there are no 5 V, repeat on the stock RAM boot
   (`fastboot boot output/stock-adb-boot.img`, no flash).
3. **r3 on the console:** Quit must leave the unit inactive, not failed; the wizard held open next to a getty start must
   survive, and the login prompt must come back when it ends.
4. **Desktop, with an HDMI monitor:** `setDesktop on`. The fresh wizard must open fullscreen. The
   launcher must work on a set-up Q. Check whether pcmanfm-qt asks to trust
   the desktop icon.
5. The gadget network must come back after the OTG adapter is unplugged.
6. Full nexusq-diag sweep, CPU frequency and VDD_MPU included.
