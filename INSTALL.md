<!-- RELEASE: v2.5.0 -->
# Nexus Q Reloaded -- Install Guide

**This guide describes release `v2.5.0`** (device **r147**, `nexusqd` **r29**,
`nexusq-control` **r86**, `nexusq-btagent` **r10**, `nexusq-mqtt` **r21**,
`nexusq-alsa-vol` **r3**, kernel-ota **r12**, rootfs-ab **r7**, `nexusq-setup`
**r3**, `nexusq-setupd` **r9**, `nexusq-sgx` **r2**, `nexusq-sgx-mesa` **r0**,
WiFi/BT firmware r3, `shairport-sync` **5.5.2-r103**, `librespot`
**0.8.0-r102**, `sendspin-cli` **1.0.1-r0**, kernel **`6.18.48-r34`**, 80 patches
through `0082`, with 0004 and 0032 dropped -- upstream fixed both).

> **v2.5.0: one volume everywhere, finer where you listen.** The volume percent
> is spread evenly in dB, so low levels have usable steps. **The same number is
> quieter than before:** the old 14 % is 25 %, the old 50 % is 75 %; a Q keeps its
> loudness through the update, but an automation that sets a fixed number needs a
> new one. The Spotify app and a Bluetooth sender follow the dome and the other way
> round, the ring shows the real level, and an update cut short by a power cut
> restores what it lost. **Coming from v2.3.x or v2.4.0** take the app's Nexus Q
> update and then its System update. To flash instead, write **both** `boot` and
> `userdata`; `userdata` alone is enough only if `uname -r` already says
> `6.18.48-r34`, because a System update does not install a kernel. Coming from
> anything older, flash both, or update as described under v2.3.1 below.

> **v2.4.0: Roon plays every track, steadier AirPlay, and Music Assistant.**
> 44.1 kHz tracks are no longer silent in Roon (if one still is, switch Roon off
> and on once), AirPlay no longer drops out about 20 times a minute (a short
> dropout can still happen in the first seconds), a malformed AirPlay stream no longer crashes the
> player, and Sendspin, Music Assistant's own protocol, can be switched on in
> the app (off by default). **Coming from v2.3.x** take the app's System
> update. To flash instead, write **both** `boot` and `userdata`; `userdata`
> alone is enough only if `uname -r` already says `6.18.48-r34`, because a
> System update does not install a kernel. Coming from anything older, flash
> both, or update as described under v2.3.1 below.

> **v2.3.1: the image release of v2.3.0 -- Ethernet without Wi-Fi, and a switch for each radio.** A Q on a
> cable with the Wi-Fi off is found by the app, AirPlay, Spotify Connect and
> Roon; the app (1.29.0) and Home Assistant switch the Wi-Fi and Bluetooth
> radios; the Ethernet port keeps its factory MAC, so the cable address stays
> the same across restarts; a volume drag no longer clicks. It also carries
> v2.1.2 to v2.2.0, which were System updates only: the local setup wizard
> (`nexusq-setup`), a 30 % first speaker volume, and the December system update
> (systemd 263, wpa_supplicant 2.12). **Coming from v2.1.x or v2.2.0** take the
> app's System update and then the kernel through `nq-kernel-ota` (§2), or
> flash **both** `boot` and `userdata` -- the kernel changed.

> **v2.1.1: back to normal after a power cut.** The volume ring no longer types
> into the HDMI console, the clock no longer falls back to 2000 after a mains
> cut, and the first health sample after one is kept. **Coming from v2.1.0**
> take the app's system update and then the kernel through `nq-kernel-ota`
> (§2), or flash **both** `boot` and `userdata` -- the kernel changed.

> **v2.1.0: the desktop on the GPU, and the GPU at 384 MHz when it must.** The
> HDMI desktop renders on the PowerVR SGX540, whose clock now scales like
> stock's (153.6 MHz idle, 384 MHz at a VDD_CORE of 1.25 V under load); app
> updates no longer fail on postmarketOS's broken mkinitfs trigger. **Coming
> from v2.0.2** take the app's system update and then the kernel through
> `nq-kernel-ota` (§2), or flash **both** `boot` and `userdata` -- the kernel
> changed.

> **v2.0.2: AirPlay security fixes, and an idle Q that stays idle.** AirPlay
> moves to Shairport Sync 5.5.2, with upstream's fix for its classic-AirPlay
> decoder, and our build of it no longer polls while nothing plays. **Coming
> from v2.0.1** take the app's system update, or flash `userdata` -- the kernel
> did not change.

> **v2.0.1: a clean log on every USB plug, tidier kernel updates, a memory
> watch.** Plugging or unplugging the USB cable no longer logs a power-chip
> error; a kernel update removes the drivers of kernels nothing can boot any
> more (and keeps the ones a rollback needs, see §2); and the health monitor
> records which service holds how much memory, for weeks. **Coming from v2.0.0**
> update over the air (the app's system update, then `nq-kernel-ota` for the
> kernel), or flash BOTH `boot` and `userdata` -- the kernel changed.

> **v2.0.0: quieter, a smarter ring, one volume, and it tells you what's new.**
> Spotify, AirPlay, the app, the dome and Home Assistant move one volume (if you
> use Roon, set the zone to *Fixed volume* in Roon). The LED ring dims with the
> daylight and switches off on a schedule. The USB audio input dozes through the
> silence a TV sends, and the idle Q does half the work it did. Every Q gets A/B
> rootfs slots, so an update that fails to boot rolls itself back; everything
> the app sets survives a reflash; each unit derives its own WiFi MAC and
> Bluetooth address on first boot; and the Q checks for new releases by itself,
> with the companion app saying what is new. **Two things change for you:** the
> USB network gadget moved to **172.16.43.1** (§4), and **coming from v1.19.0
> flash BOTH `boot` and `userdata`** -- the kernel changed -- or update over the
> air: the app's system update, then `nq-kernel-ota` for the kernel. See the
> changelog.

> **v1.19.0 lets the Q sleep, and keeps it on the network.** Both CPUs now power
> off when idle (C2/C3, stock's own table, on by default): 86 % of idle time in
> C3 overnight, 54 % while playing, with WiFi, Bluetooth and audio unaffected.
> And the Q runs stock's own BCM4330 WiFi firmware, which ends the drops where
> the box stayed associated but stopped receiving unicast (Home Assistant
> "offline", Spotify skips). A flash also no longer makes the Q a new device in
> Roon. **Coming from v1.18.0 flash BOTH `boot` and `userdata`** -- the kernel
> changed -- or update over the air: the app's system update, then
> `nq-kernel-ota` for the kernel. See the changelog.

> **v1.18.0 gives the HDMI port a voice.** HDMI audio had never actually been
> selectable: the output row existed in the control bridge but was dropped
> whenever PulseAudio had no sink for the card -- and the card is deliberately
> ignored by PulseAudio, so there never was one. The hardware had worked all
> along. HDMI is now a real output, offered when the attached sink's EDID says it
> accepts audio, and selecting it lights the HDMI video output (black, no
> desktop) because HDMI carries audio only inside a running video stream. The Q
> also finally speaks CEC. See GitHub issue #5 and
> `docs/2026-09-20-hdmi-audio-the-output-that-was-never-offered.md`.

> **v1.17.0 starts the clock.** The TWL6030 RTC had never run on any boot of this
> port: the PMIC write-protects its RTC block while MSECURE is low, and our DTS
> muxed the wrong pad for it. Three lines of DTS, ported verbatim from stock's
> board init, and the Q keeps time across a reboot — `dmesg -l err,warn` is now
> **empty**. Also here: the two out-of-box steps this guide never documented
> (§1b, §1d), and a kernel OTA that no longer reports agreement it has not
> reached. **Coming from v1.16.0 flash BOTH `boot` and `userdata`** — the kernel
> changed. See the changelog.
>
> **v1.16.0 was a fix release on kernel `6.18.48-r1`**: a health monitor that had
> been opening a PAM login session every five minutes (~830 of them in 2 d 21 h,
> and a 645 MB journal), plus five more fixes found in the same sweep. Idle CPU
> dropped from **1.60 % of a core to roughly 0.05 %**. See the changelog.
>
> **v1.15.2 was a bug-fix on `6.18.48-r0`**: the WiFi
> watchdog reconnects a wlan0 its own heal left stranded (one unit sat dark for six
> days on a healthy box), and a kernel OTA now carries the unit's own WiFi MAC / BT
> address onto the new kernel instead of the first unit's. See the changelog.
>
> **v1.15.1 was a bug-fix on `6.18.48-r0`**: an input
> whose PulseAudio loopback could be dragged onto another source, which made USB
> audio or Roon silent while every check still passed. See the changelog.
>
> **v1.15.0 moves the kernel to mainline 6.18 LTS**, up from 6.12.12. Supported
> by upstream until December 2028. The kernel is now built cross-native, which
> took a full kernel build from 33 minutes to 108 s.
>
> ⚠️ **The boot image GREW by ~200 KB.** Like for like (same 958 080-byte
> initramfs): 6.12 packed 6 506 496 B, 6.18 packs **6 709 248 B**. That is still
> under the ~6656 KB U-Boot caution and well under the 8192 KB partition, but the
> headroom fell from 302 KB to 104 KB — and has kept shrinking since: v1.16.0
> packed 6 719 488 B (94 KB) and **v1.17.0 packs 6 721 536 B, leaving 92 KB**.
> Quote the *staged* size, never the
> ramdisk-less boot.img, when judging this.
> Not verified on 6.18: **ethernet after a cold power-cycle**, HDMI, fastboot-
> over-ssh and USB Audio. See `docs/2026-08-31-kernel-6.18-lts-and-the-rollback-
> that-disarmed-itself.md`.

> The version lives in the `<!-- RELEASE: ... -->` marker on the first line, and
> `scripts/package-release.sh` **refuses to cut a release that this guide does not
> name**. That gate exists because this file went four releases stale while
> looking maintained: it kept gaining correct new sections (§1c, the key-drift
> note) bolted onto a v1.11.0-era spine, because nothing in the release process
> owned it. Update the marker and the artifact names below in the same change
> that cuts the tag.


Flashing postmarketOS onto a Google Nexus Q ("steelhead") using the release
images. Takes ~10 minutes. The device is **unbrickable** as long as you never
touch the `bootloader` partition -- everything else can always be reflashed.

## What you need

- Google Nexus Q
- micro-USB cable (data-capable)
- power cable for the Q
- `fastboot` on your PC (`apt install android-sdk-platform-tools` or
  `android-tools`). **Use a Linux PC.** Every release has been flashed from
  Linux. On Windows the 2012 bootloader enumerates as `18d1:2c10` "Tungsten"
  with no driver, and a user who bound WinUSB to it still got an empty
  `fastboot devices` (platform-tools 37.0.4, GitHub #11). A Linux live USB
  stick is the reliable way to flash from a Windows machine.
- optional: micro-HDMI cable + display (to watch it boot)
- release artifacts: `nexusq-boot-v2.5.0.img` (6.47 MiB), `nexusq-rootfs-v2.5.0-sparse.img.zst`
  (**678 MiB** compressed, **2.84 GiB** decompressed; install `zstd` to decompress it, see §2), `sha256sums-v2.5.0.txt`
  - _(History, kept because the upgrade advice still applies — the CURRENT kernel is
    `6.18.48-r0`; see the top of this guide.)_
    **The v1.11.0 kernel bumped to `6.12.12-r45` (`#46`; 44 patches through 0044)** --
    the only kernel change from v1.10.1's r44 is **patch 0044**, which restores the stock
    reboot-reason write (`omap44xx_restart()` → SAR RAM `0x4A326A0C`) so the device can be
    put into **fastboot over ssh** (see §1a) -- on top of the 0043 factory-WiFi-MAC pin,
    the 0041/0042 crackle fixes, the 0040 BT UART `max-speed` fix, and the `conservative`
    default-governor defconfig. v1.11.0 is the **step-3 streaming** release over v1.10.1:
    **AirPlay** (shairport-sync), first-boot **rootfs resize**, **Roon Bridge**
    (glibc/bwrap sandbox), a **Settings screen** with per-service toggles + logs, and
    fastboot-over-ssh (device **r56**, kernel **r45**; app on its own track).
    At ~5.3 MiB the boot image is still **well under the 8 MB boot partition**. Because
    the kernel changed, **coming from v1.10.1 flash BOTH `boot` and `userdata`** (a
    userdata-only flash would keep the r44 boot.img and miss patch 0044); coming from any
    earlier release flash both regardless. Flashing both is always safe. Verify against
    `sha256sums-v2.5.0.txt`.
  - _(Dev builds past v1.11.0 — v1.11.1/1.11.2/**v1.11.3** … **v1.11.9**, and
    **v1.12.0** (built 2026-08-10: MQTT health telemetry `nexusq-mqtt`, device
    r67; gates PASS, not yet flashed) — are **not
    tagged/released**: they add the WiFi watchdog (`roamoff=1` + the `nogw` heal),
    **USB Audio input** (the Q as a toggleable USB DAC, kernel r46 `#47`),
    **device (daemon) OTA** and **full-system OTA** + the **glibc-rt split** (§1c).
    Not part of this guide until tagged.)_

### 1c. Updating without a reflash (post-v1.11.0)

> **First install? Skip this whole section** — it is about a Q that is already
> running ours. Go straight to **§1 Enter fastboot mode**, then **§1d** (unlock,
> once per factory unit) and **§2**.

A full reflash (the steps below) is only needed for a first install *(and was
needed for a kernel change until 2026-08-18 — since kernel-OTA Phase 2 a kernel
can be applied over the air too, via `nexusq-kernel-ota`'s trial-slot flow:
attended-only, because the stock u-boot has no fallback if a trial kernel fails
to boot; since `nexusq-kernel-ota` **r5** (2026-09-05) the flow also carries the
unit's own WiFi MAC / BT address onto the new kernel — on r3/r4 a kernel OTA on
any unit but the first renamed it to the first unit's identity, see
`docs/2026-09-05-six-days-dark-and-the-ota-that-renamed-the-cottage.md`)*.
Since the post-v1.11.0 dev line, the Q **can be updated over the air via the app** —
no fastboot, no cable — from a **signed apk repo on GitHub Pages**
(`petronijus.github.io/nexusQ-reloaded/nexusq`, the `gh-pages` branch); the device
already trusts the `pmos@local` build key baked in `/etc/apk/keys`, so `apk` installs
our signed packages straight from it. Two Settings items in the companion app:

⚠️ **A Q flashed from v1.13.0, v1.14.0, v1.14.1 or v1.14.2 cannot OTA at all** (found
2026-08-29/30). v1.13.0 baked `pmos@local-6a913e9e` and the three v1.14.x images
were cut on a machine whose build key is `pmos@local-6a93112c`, while the published
repo is signed `pmos@local-6a42e957`, so every `apk update` answers `UNTRUSTED
signature` and no update is ever offered — the app just keeps saying "up to date".
Repair over ssh, no reflash needed (done on the last affected box 2026-09-05):

```bash
scp pmos/ota-signing-key.rsa.pub \
    root@<device>:/etc/apk/keys/pmos@local-6a42e957.rsa.pub
```

(or reflash from an image built on the machine holding that key). Since 2026-08-30
a release can no longer ship the mismatch: `scripts/package-release.sh` publishes the
OTA repo and then gates on the image's baked key being the key that signed the index
(`scripts/verify-ota-parity.sh`). See CHANGELOG `[1.14.2]` and
`docs/2026-08-30-release-reaches-nobody-and-the-flag-the-gadget-had.md`.

- **App update** — the phone app **and** the four device daemons (`nexusq-control` ·
  `nexusqd` · `nexusq-btagent` · `nexusq-setupd`), versioned together. On the device
  side this calls `checkNexusUpdate`/`installNexusUpdate` (PROTOCOL §12a); the ring shows
  a progress bar and the install restarts the daemons (the app link drops briefly and
  reconnects — that is **expected**).
- **System** — the whole-appliance *apt upgrade* (`checkSystemUpdate`/
  `installSystemUpdate`, PROTOCOL §12b): `apk upgrade --available` for **every** package
  (base musl/systemd/python + our config + daemons) **minus the kernel**. It **reboots**
  when base libc/init churns (musl/systemd/…). The **`device-google-steelhead` config
  package is now OTA'd too** — the ~180 MB glibc-rt Roon base was **split** into its own
  flash-only package (`nexusq-glibc-rt`), dropping the config apk from ~191 MB to 58 KB.

⚠️ **The glibc-rt split needs ONE reflash to adopt.** A **pre-split** device (any image
≤ the first split build, v1.11.9) can't OTA the config package — it would need the
flash-only `nexusq-glibc-rt` and `apk` refuses the unsatisfiable dependency. Reflash
once (the steps below, or fastboot-over-ssh) to establish the split layout; after that,
System OTA of the config is incremental. **`nexusq-glibc-rt`** itself is **never**
OTA'd — it always needs the fastboot flash below. *(The kernel was in that
sentence too until 2026-08-18: kernel-OTA Phase 2 — the `nexusq-kernel-ota`
trial-slot updater, kernel apk published to the repo since 2026-08-23 — now
applies a kernel without a cable, as a deliberate attended action; fastboot
remains the bootstrap + rescue path.)*

## 1. Enter fastboot mode

### 1a. Over ssh (v1.11.0+, no power-cycle) — preferred if the device is booted

On a **booted, reachable v1.11.0+** device just reboot it into the bootloader:

```bash
ssh root@<device> systemctl reboot --reboot-argument=bootloader
```

The device enters fastboot in **~15 s**; the LED ring turns **solid red**.
`fastboot reboot` afterwards returns it straight to Linux (no reboot loop —
u-boot clears the flag). This spares the device its mains power-cycle, which
stresses the integrated ~35 W SMPS and its single slow-blow fuse.

> ⚠️ It **must be `systemctl reboot --reboot-argument=bootloader`** — the plain
> busybox/util-linux `reboot` command does **not** forward the argument. (Kernel
> patch `0044`, new in v1.11.0, writes the stock reboot-reason string to SAR RAM
> where the stock u-boot reads it; pre-v1.11.0 images cannot do this and must use
> the power-cycle below.)

### 1b. Mute-sensor power-cycle — fallback + first-time bootstrap

The only route on a fresh/unbooted device, on any pre-v1.11.0 image, or when you
have no shell. **Power the Q up first, then touch it** — the ordering matters and
this guide had it backwards until 2026-09-16 (reported in issue #4 by someone
flashing a never-unlocked unit, who could not get a red ring at all the old way):

1. Unplug power. Keep your hands **off** the dome.
2. Plug power in with the dome still **untouched**.
3. The moment the **centre mute LED lights**, put a flat palm on the centre of
   the dome. The window is roughly a second, so be ready before you plug in.
4. Hold until the ring goes **solid red** -> you are in fastboot.
5. **Lift off promptly** once it is red. See the warning below.
6. Connect micro-USB to your PC and check: `fastboot devices`

> **Why palm-first does not work.** The sensor is capacitive and the ring's AVR
> microcontroller calibrates its baseline when *it* powers up. A palm already
> resting on the dome is calibrated **into** that baseline and is never seen as a
> touch. The stock U-Boot then asks the AVR for a queued key event
> (`board_fbt_key_pressed()` -> `avr_get_key()`), gets "nothing queued", and boots
> normally. So the touch has to land *after* the AVR is alive — which is exactly
> what the centre LED lighting tells you. (U-Boot even waits up to 2 s and
> re-probes if the AVR is not answering yet: `avr not detected` / `delaying 2000
> milliseconds until we try again`.)

> ⚠️ **Do not keep holding once the ring is red.** While in fastboot the
> bootloader keeps polling the mute key every 100 ms, and a press held for **more
> than 10 seconds** takes you to **recovery** instead
> (`board_fbt_key_command()`: `mute key down more than %u seconds, starting
> recovery`). Red ring -> lift your hand off.

_(Both behaviours are read out of the stock bootloader itself —
`bootloader-phantasm-steelheadb4h0j.img` in `reverse-eng/factory/tungsten-ian67k/`
— not inferred from the symptom. See
`docs/2026-09-16-out-of-box-unlock-palm-gesture-and-the-rtc-that-never-ticks.md`.)_

### 1d. Unlock the bootloader — once, on a unit that has never been unlocked

A Nexus Q as it left the factory is **locked**, and a locked bootloader refuses
every `fastboot flash`:

```
Sending 'boot' (6554 KB)      OKAY [  0.733s]
Writing 'boot'                (bootloader) fbt_handle_flash: failed, device is locked
FAILED (remote: 'device is locked')
```

Check first — you are looking for the `unlocked:` line:

```bash
fastboot getvar all 2>&1 | grep -E 'unlocked|secure|version-bootloader'
# (bootloader) version-bootloader: steelheadB4H0J
# (bootloader) secure: yes
# (bootloader) unlocked: no        <- this one. "yes" -> skip the rest of §1d.
```

If it says `no`, unlock. It is **two commands with a 5-second window between
them** — the second one is the confirmation, and there is no prompt to answer:

```bash
fastboot oem unlock
# (bootloader) oem unlock requested:
# (bootloader)    Unlocking forces a factory reset and could
# (bootloader)    open your device up to a world of hurt.  If you
# (bootloader)    are sure you know what you're doing, then accept
# (bootloader)    in 5 seconds via 'fastboot oem unlock_accept'.

fastboot oem unlock_accept        # <- within 5 s, or start over
# (bootloader) Erasing userdata partition
# (bootloader) Setting device to unlocked
# OKAY [  4.846s]
```

Have the second command typed and waiting before you run the first. Miss the
window and the bootloader just says `unlock pending expired` / `FAILoem unlock
not requested`; re-run `fastboot oem unlock` and try again. The 5 s is
hard-coded in the stock bootloader, so no amount of retrying widens it.

- It **erases userdata**, which costs you nothing here: §2 overwrites that
  partition anyway.
- The device **stays in fastboot** afterwards — no re-entry, no power-cycle,
  go straight to §2.
- This is a **one-time** step. The unlock is stored in the bootloader
  environment and survives reflashes; it is only undone by `fastboot oem lock`.
- `fastboot oem unlock` on an already-unlocked unit is a harmless no-op
  (`already unlocked`).

### 1e. `fastboot devices` lists the Q, but every command hangs (some Linux hosts)

On some USB 3 (xHCI) host controllers the 2012 bootloader stalls the USB
`SET_CONFIGURATION` request. `dmesg` on the PC then says `usb X-Y: can't set
config #1, error -32`, the Q still shows up in `fastboot devices`, and
`getvar`/`flash` wait forever. It depends on the host: the Intel xHCI
controller the releases are flashed from has never done it, while a
reporter's Ubuntu 26.04 PC did it every time (GitHub #11). Asking the host
kernel to configure the device again fixes it. Run this **each time** the Q
enters fastboot, before the first command:

```bash
for d in /sys/bus/usb/devices/*; do
  [ "$(cat "$d/idVendor" 2>/dev/null):$(cat "$d/idProduct" 2>/dev/null)" = 18d1:2c10 ] &&
    echo 1 | sudo tee "$d/bConfigurationValue"
done
```

After that everything works, including `fastboot -S 100M flash userdata`.

## 2. Flash

> **First time on a factory unit? Do §1d first.** A locked bootloader accepts
> `fastboot devices` and `fastboot getvar` perfectly happily and then fails the
> very first `flash` with `device is locked`. One `fastboot getvar all | grep
> unlocked` tells you in a second.

```bash
# Boot image (kernel + appended DTB; ramdisk-less through the v1.12.0 line —
# dev builds since 2026-08-20 carry the small A/B-slot initramfs, still well
# under the limit) -> 8 MB boot partition.
# It MUST stay under 8 MB or U-Boot rejects the write (error=-27).
# v2.5.0's boot image is kernel 6.18.48-r34 -- 80 patches through 0082, the same
# as v2.3.0 to v2.4.0 (r33 in v2.1.1 to v2.2.0, r32 in v2.1.0). Flashing boot is always safe, and is
# REQUIRED unless `uname -r` already says 6.18.48-r34: a System update brings the
# packages of a release, not its kernel.
# (This comment described the v1.11.0 kernel, r45 on 6.12.12 at ~5.3 MiB, until
#  2026-09-16 -- four kernel revisions after it stopped being true.)
fastboot flash boot nexusq-boot-v2.5.0.img

# Root filesystem -> userdata partition. The -S 100M chunking is REQUIRED:
# the 2012 U-Boot has a ~150 MB download buffer and fails silently without it.
# As of v1.6.0 the sparse rootfs is all-RAW (byte-exact): EVERY block is written,
# zeros included, so the flash is correct even though U-Boot never erases userdata.
# (A previous DONT_CARE-chunked sparse skipped zero blocks and left STALE eMMC data
#  behind, which re-corrupted libpython and crashed python3 -- see CHANGELOG 1.6.0.)
# The rootfs ships zstd-compressed (678 MiB -> 2.84 GiB sparse) -- decompress it first:
zstd -d nexusq-rootfs-v2.5.0-sparse.img.zst   # -> nexusq-rootfs-v2.5.0-sparse.img
fastboot -S 100M flash userdata nexusq-rootfs-v2.5.0-sparse.img
```

Expect boot + userdata to take **~3 minutes** total (the chunked userdata flash
is ~23 chunks, each reporting OKAY — measured 2026-07-03).

**Boot alone, without userdata** (going back to an older kernel on a unit that
otherwise works) is safe only for a kernel whose modules are still on the unit:
the WiFi and Bluetooth drivers are modules, and a kernel without its
`/lib/modules/<release>` tree comes up with neither. Since `nexusq-kernel-ota`
r11 each kernel OTA removes the trees no kernel here needs any more; it keeps
the running kernel's, slot A's, the backup's (`nq-kernel-ota restore`) and the
two newest releases before those. `nq-kernel-ota status` ends with the trees that are
there (`module trees  6.18.48-r19 6.18.48-r20 …`): if the release of the image
you are about to flash is not in that line, flash userdata too.

**A unit running from rootfs slot B needs one more step.** `fastboot flash
userdata` writes slot A (p13). The initramfs boots the *committed* slot, and a
unit that took a whole-rootfs update may have committed slot B (p14): after the
flash it boots the new kernel on the old rootfs in B, which has no
`/lib/modules` for that kernel — no WiFi, no nftables, no zram (Prague Q,
2026-10-12). Before entering fastboot, check over ssh:

```bash
ssh root@<device> nq-rootfs-ab status | grep 'committed slot'
# committed slot : b  -> point the next boots at the slot you are about to flash:
ssh root@<device> nq-slot set a
```

Do `nq-slot set a` and the flash in one sitting, with the unit within reach:
once set, a slot A that does not boot has no automatic way back to B, only
another fastboot flash -- never on a unit nobody can get to.

Already flashed and up on slot B? Over USB (`root@172.16.43.1`): `nq-slot try
a && systemctl reboot`, check the new system (`findmnt -no SOURCE /` shows
`/dev/mmcblk0p13`), then `nq-slot promote a`. A trial that does not come up
falls back to B by itself.

**What a flash keeps (device r103+, 2026-09-19):** `boot` and `userdata` are
the only partitions written, and the unit's own state lives on the `cache`
partition (`/var/lib/nexusq/persist`, `nq-persist status`), which a flash — and
`fastboot oem unlock` — never touch. So a reflashed unit comes back with its
**source toggles, name, WiFi profile, Bluetooth bonds, ssh host keys and site
NTP server** intact, and the app's toggles do not need re-doing. Since device
**r116** the app's **LED theme, LED ring switch + schedule, EQ and EQ presets**
are kept too, and so is the brightness slider with its ambient switch
(`/etc/nexusq/{theme,ring,eq,eq-presets,brightness}.json` are symlinks into
the store's `settings/`). The MQTT broker login (`mqtt.json`) is **not** — it
still has to be re-provisioned from the app after a flash. Its ssh
fingerprint does not change either: the old "**after any reflash** run
`ssh-keygen -R 172.16.43.1` (and `10.42.0.2` / the WiFi IP)" applies only to a
unit that has never run r103, whose keys still live on the rootfs.

**What a flash keeps, since device r112 (2026-09-26):** the unit's **MQTT
configuration** too (`/etc/nexusq/mqtt.json` links into the store), so a
reflashed unit reports to the same Home Assistant under the same prefix.

**Never run** `fastboot flash bootloader` or touch `xloader` -- that is the
only way to brick the device.

## 3. First boot

> **The first boot after a flash takes a minute or two longer (device r112+):**
> it splits the eMMC into the two rootfs slots A/B (p13 `userdata` and p14
> `userdata_b`, ~6.6 GB each) before it grows the root filesystem. That is
> what later lets a whole new rootfs be installed into the slot that is not
> running and tried with a way back. Nothing to do; do not cut the power while
> it runs. `nq-rootfs-ab status` shows both slots afterwards.
>
> **Units already in use get their slot B over the air, and every update checks
> it.** After each system update (`nexusq-rootfs-ab` r4+), and ten minutes
> after each boot, the Q runs a storage check. It makes sure the eMMC is split
> into slots A and B and that the root filesystem fills its slot, and fixes
> whichever is missing. A unit whose root already fills the whole old
> partition needs its filesystem shrunk first. It does that once per update,
> only while nothing is playing: it reboots into a small maintenance image,
> shrinks the root into slot A, creates slot B and comes back. That takes about
> two minutes offline and two reboots, and settings are kept. Keep it plugged
> in while it runs. If it is refused (the rootfs does not fit slot A with room
> to spare), nothing is changed, `nq-rootfs-ab status` says why, and the next
> update tries again. `nq-rootfs-ab ensure` runs the check by hand.

1. Unplug power, wait 5 s, plug back in **without touching the dome**.
2. Watch HDMI: Tux logo -> kernel log -> a console. The **desktop is not started
   on boot** — it is on demand since v1.10.0, toggled from the companion app's
   Devices screen (it idles the GPU/display path and heats the sphere).
   _(This step said "LightDM login screen (XFCE4)" until 2026-09-01; the desktop
   has been LXQt/Wayland since v1.6.12 and on-demand since v1.10.0.)_

_(A "known quirk" saying roughly 1 in 3 boots hangs with a black screen stood here
until 2026-09-01. It described the v1.5-era U-Boot behaviour and **no longer
applies** — confirmed by the person who power-cycles this device. Removed rather
than softened: a first-boot instruction that tells you to expect failure teaches
you to retry past a real one.)_

Login: user `user`, password `147147` (root has the same password --
**change both** after first login: `passwd`). SSH host keys are generated on
first boot — into the persist store on r103+, so they are the unit's from then
on.

> ⏰ **The clock before the first network sync.** On images up to and including
> **v1.16.0 (kernel `6.18.48-r1`)** the TWL6030 RTC never runs — the PMIC dropped
> every write to it because the board's MSECURE line was never driven high
> (found 2026-09-16, **fixed in kernel `6.18.48-r2`**, DTS-only, shipped in
> **v1.17.0**). Until a unit takes that kernel, every boot starts at systemd's
> compiled-in build date —
> weeks in the past — and `journalctl` stamps the early lines there until
> `systemd-timesyncd` syncs. Those dates are not evidence of anything shipped in
> the image (the rootfs carries no machine-id, journal or ssh host keys — the
> release gate asserts it). On r2 the RTC keeps time across warm reboots after
> one NTP sync; there is still no backup cell, so a **mains unplug** resets it to
> 2000-01-01 (dmesg `twl_rtc … Power up reset detected.`, expected) and the same
> build-epoch window applies until NTP lands again. See
> `docs/2026-09-16-out-of-box-unlock-palm-gesture-and-the-rtc-that-never-ticks.md`.

## 4. Getting a shell (no keyboard needed)

The Q runs an RNDIS network gadget on its micro-USB port. Since v2.0.0
(device r120) it lives at **172.16.43.1**, not postmarketOS's usual
172.16.42.1: every other pmOS device's gadget uses that one too, and with two
plugged into one PC the address reaches only one of them. Releases up to
v1.19.0 still use 172.16.42.1 / .2 in the steps below.

1. Connect micro-USB to your PC. A new network interface appears, with the
   fixed MAC `02:1a:11:00:00:02`. The Q hands it 172.16.43.2 over DHCP.
   If no interface appears and the PC's `dmesg` says `RNDIS init failed`
   (`-110`, a timeout), unplug the cable and plug it in again. This was seen
   once, on a first boot (GitHub #11).
2. Better, give your PC side a static profile bound to that MAC, one that
   never becomes the default route:
   `nmcli con add type ethernet ifname '*' con-name nexusq-usb ethernet.mac-address 02:1A:11:00:00:02 ipv4.method manual ipv4.addresses 172.16.43.2/24 ipv4.never-default yes ipv6.method link-local`
3. `ssh user@172.16.43.1`

## 5. WiFi

### 5a. The normal path -- app-driven onboarding (since v1.9.0)

An **unprovisioned** device arms setup mode on its own at boot: the ring spins
blue, and the adapter goes discoverable + pairable. Then, from the companion app:

1. **Tap the phone on the dome** (NFC). The app jumps straight into the setup
   wizard. (No NFC? Use "Set up new device" and pick the Q from the BT list --
   that list is only the fallback.)
2. Confirm the pairing colour -> the phone bonds (Just-Works, no PIN -- **nothing
   attached to the Q can answer a prompt**, so any PIN/confirm dialog means
   something is wrong; see the blueman note below).
3. Pick your SSID, enter the password -> the Q joins. **Wrong password -> the ring
   turns red.**
4. Name / room / theme -> outro. The Q closes its pairing window automatically.

The BT setup link is **bonded and encrypted** (`RequireAuthentication=True`), so
the WiFi PSK never crosses the air in cleartext, and it is never logged.

> ⚠️ **First-time setup needs the ANDROID app.** The wizard's transport is
> Bluetooth Classic RFCOMM, which iOS has no public API for (SPP is MFi-gated) —
> the iOS app (runs since 2026-08-03) shows a note instead of the wizard. Once
> the Q is on WiFi, the iOS app controls it fully.

> ⚠️ **A fresh flash of a DEV image does NOT arm setup mode.** `docker-build.sh`
> bakes `private/access/wifi.nmconnection` into dev images, so the device
> **self-provisions** and `nexusq-setup-needed` correctly reports "not needed".
> **`PUBLIC_RELEASE=1` images do not bake it and DO run onboarding.** To exercise
> onboarding on a dev image you must currently delete the baked profile by hand --
> a `NEXUSQ_NO_WIFI=1` build flag (skip only the wifi bake, keep the ssh keys) is
> an **open task, not yet written**.

> The pairing window **fails CLOSED** (setupd r4 / btagent r1): only a
> *successful* nmcli listing no WiFi profile counts as unprovisioned, so a
> transient NetworkManager wobble can no longer drop a **provisioned** device into
> a discoverable + pairable setup mode.

> ⚠️ **Do not start `blueman-applet` by hand** -- its **DisplayYesNo** agent forces
> SSP into Numeric Comparison, raising a confirm dialog on the HDMI desktop that
> nothing attached to the Q can click, and **every bond then times out**. It is
> suppressed by default since device r47 (the *package* stays for
> `blueman-manager` on demand).

To **re-provision** an already-configured Q (new SSID, moved house), call
`startSetupMode` over the LAN bridge from the app -- it re-arms setup mode
without a reflash. Tested + passing 2026-07-15.

### 5c. On the Q itself -- screen + keyboard, or any terminal (nexusq-control r74+)

No phone needed. `nexusq-setup` is the same onboarding as a wizard on the Q:
Wi-Fi (or keep Ethernet), name, LED ring, output, volume, MQTT (anonymous
brokers welcome). Details: `userspace/nexusq-setup/README.md`.

- **HDMI console + USB keyboard.** Plug the keyboard into the micro-USB port
  through an **OTG adapter** (the port switches to host mode; unplugging gives
  you the USB network back; not yet tried with a real keyboard: if it gets no
  power, use a powered OTG Y-cable). A **fresh** Q shows the wizard on the HDMI screen
  instead of the login prompt.
- **HDMI desktop.** On a fresh Q the wizard opens fullscreen. Later it is
  **Nexus Q Setup** in the menu (Settings) and on the desktop.
- **Any terminal** (ssh, USB serial, a terminal on the desktop): run
  `nexusq-setup`. It always starts the wizard, prefilled with the current
  settings on a Q that is already set up.

A Q is **fresh** until a setup has finished anywhere: the app, the console, the
desktop or a terminal. Whichever finishes first ends the others, and the Q
remembers it across flashes.

### 5b. Fallback / recovery -- join by hand

Still fully supported, and handy for a dev image that self-provisioned (the
wizard in 5c does the same with less typing):

```bash
ssh user@172.16.43.1          # 172.16.42.1 on v1.19.0 and older
sudo nmcli dev wifi connect "YOUR_SSID" password "YOUR_PASSWORD"
```

> Note (2026-07-02, updated 2026-07-03): on the **v1.6.5 release image** connect
> as `user@`, not `root@` — `ssh root@172.16.42.1` fails (root's authorized key
> is not baked in; escalate with `sudo`). The fix — the build bakes
> `private/access/authorized_keys` into `/root/.ssh` + `/etc/skel/.ssh` — is
> **verified on device 2026-07-03** (key-based `root@` works over gadget AND
> WiFi) and ships in v1.6.6. Public builds without the private overlay still
> have no baked key.

The connection persists across reboots. From then on the USB cable is
optional -- find the device on your LAN as hostname `steelhead`.

> Note (2026-07-02, updated 2026-07-03): on the v1.6.5 image the WiFi **IP
> changes every boot** — NetworkManager uses a randomized locally-administered
> MAC, so each boot pulls a fresh DHCP lease. Find the current IP in your
> router's leases by hostname `steelhead`. **Fixed + verified on device
> 2026-07-03** (`wifi-stable-mac.conf`, `cloned-mac-address=permanent`) — ships
> in v1.6.6; the stable on-air MAC is the WiFi chip's **OTP MAC** (on the
> reference unit `14:7d:c5:3a:35:b5`), not the factory-label MAC — brcmfmac
> never reads the factory calibration MAC (a live driver-reload test proved it
> ignores the nvram `macaddr=` too).
>
> ✅ **FIXED in v1.10.1: the factory MAC is now pinned in the DTS.** On **v1.10.1+**
> images wlan0's PERMANENT MAC is the factory `f8:8f:ca:20:48:e1` again — kernel patch
> **0043** adds `local-mac-address` to the DTS `wifi@1` node (exactly as the BT node
> pins `local-bd-address`), and brcmfmac programs it over the chip OTP MAC.
> `ethtool -P wlan0` confirms it, and your DHCP lease now carries the `steelhead`
> hostname — **find it by hostname or the factory MAC**. On **≤ v1.10.0** images wlan0
> ran the chip **OTP MAC `14:7d:c5:3a:35:b5`** (Murata OUI) with an **empty hostname**
> (the earlier NM `cloned-mac-address=F8:8F:CA:20:48:E1` pin only reached the baked dev
> profile, not the profile onboarding created — so on air it fell back to OTP; found
> 2026-07-15). Look those leases up by the OTP MAC. (The **BT** MAC has always been
> fine — pinned in the DTS via `local-bd-address`.)
>
> **Why the DTS is the only route:** stock sourced the WiFi MAC from the bootloader
> cmdline (`androidboot.wifi_macaddr=`, from the efs/factory partition) — a path we
> cannot reproduce (our U-Boot doesn't pass it, `CONFIG_CMDLINE_FORCE=y` discards it);
> nvram carries a generic Broadcom placeholder that brcmfmac ignores because the chip
> has a MAC in OTP. The DTS `local-mac-address` is the only on-device source, and it
> also fixes the onboarding profile (NM `permanent` == the factory MAC now, no clone
> needed). Tracked under CHANGELOG [1.10.1].

## What works

| Subsystem | Status |
|-----------|--------|
| HDMI video + **LXQt / Wayland** desktop (labwc + Pixman) | ✅ **on demand since v1.10.0** — toggle it from the app's Devices screen (`setDesktop`); it idles the GPU/display path and heats the sphere, so it is on-request. Audio survives a desktop stop (device **r48** bakes the `user` linger — without it, stopping the desktop would kill PA + librespot). _(This row said "XFCE4" until 2026-07-15; the desktop has been LXQt/Wayland since v1.6.12.)_ |
| **BT pairing from the app — both directions** | ✅ **v1.10.0** — the Q has no screen or input device, so **the app is its Bluetooth settings panel**. **Inbound**: pair a phone for music. **Outbound**: the Q scans for and pairs a **mouse / keyboard** (verified on a Logitech MX Master 4 + MX Keys — Just Works, no passkey; HID reaches `/dev/input` via uhid). Pair a keyboard + mouse and switch the desktop on → the appliance is a computer |
| WiFi (BCM4330, original calibration) | ✅ working (factory MAC `f8:8f:ca:20:48:e1` **pinned in the DTS since v1.10.1** — patch 0043, `local-mac-address`, mirrors the BT node; `ethtool -P wlan0` PERMANENT and the lease hostname is `steelhead`, so find it by hostname or the factory MAC. ≤v1.10.0 ran the chip **OTP MAC** `14:7d:c5:3a:35:b5` with an empty hostname — the old "factory MAC pinned at the NM layer" only reached the baked profile). **Characterized 2026-07-07: 5 GHz is healthy, not flaky** (0 % loss, 2.6 ms jitter); bulk **~34 Mbit/s is a HW ceiling** of the 1×1 802.11n chip, not a bug — use ethernet (`10.42.0.2`) for bulk transfers |
| App-driven onboarding (NFC → BT → WiFi) | ✅ **v1.9.0** — an unprovisioned device arms setup mode itself; tap the phone on the dome → bonded/encrypted BT RFCOMM → WiFi join → name/room/theme. See §5a. ⚠️ a **dev** image self-provisions (baked WiFi) and will NOT onboard; `PUBLIC_RELEASE=1` images do |
| Bluetooth (BCM4330, A2DP sink) | ✅ **reliable A2DP since v1.8.0** — root-caused 2026-07-09: the DTS had no BT UART `max-speed`, so hci_bcm never synced the host UART to the BCM4330 firmware baud → HCI frame corruption (`Frame reassembly failed (-84)`), phantom "Connected", dropped links, garbled audio. Fixed by pinning `max-speed = 3000000` (stock value; kernel patch 0040). Pair the phone → the Q is an A2DP sink (phone → BT → PulseAudio → TAS5713) |
| SSH (USB gadget + WiFi) | ✅ |
| TMP101 temperature sensor | ✅ |
| RTC (TWL6030) | ✅ **runs since kernel `6.18.48-r2`** (v1.17.0, DTS-only — MSECURE driven high via gpio_wk6, pad `0x054`; not yet in a release or the OTA repo). On **≤ v1.16.0 / r1** the counter never runs, so the clock is systemd's build epoch until NTP and pre-NTP journal timestamps are weeks off _(this row said "🔴 stopped — queued, not fixed" on 2026-09-16)_. No backup cell on any kernel: a mains unplug resets the RTC until the next NTP sync — see §3 and the 2026-09-16 note |
| TAS5713 25 W speaker amp | ✅ working (48 kHz; PulseAudio resamples) — the v1.6.0 2× speed bug was fixed in v1.6.1 (kernel patch 0022); the residual playback crackle was CLOSED in v1.8.1 (kernel patches 0041 sDMA read-priority + 0042 DPLL_ABE sys_clkin relock, hardware-verified 2026-07-12) |
| Spotify Connect (librespot) | ✅ working, **baked into the build** (v1.6.1) — advertises "Nexus Q", discovery + auth + streaming over WiFi |
| LED music visualizer | ✅ working (v1.6.2) — reacts to Spotify playback via the `nexusq` audio tee → snd-aloop loopback → nexusqd FFT/beat; v1.6.5 adds a 1 Hz idle AVR keepalive (the ring no longer goes dark after long idle) |
| Companion app / remote control | ✅ working (v1.6.3) — volume, LED theme + brightness, now-playing; via the on-device `nexusq-control` LAN bridge (TCP 45015, mDNS `_nexusq._tcp`, reachable over WiFi since v1.6.5) + a Flutter phone/desktop app (built separately, **not** in the image) |
| HDMI audio | 🟠 needs a sink with audio EDID (TV/AVR) — the omap-hdmi-audio card is a dummy-DAI, so as of v1.6.9 PulseAudio ignores it (`PULSE_IGNORE` udev rule); no more boot-log noise |
| NFC (PN544) | ✅ **fixed 2026-07-03, ships in v1.6.6** — the chip was never dead: the DTS muxed the wrong pads (dpm_emu debug pads instead of `usbb2_ulpitll_dat1/2/3`), found via a stock RAM-boot probe; clean `nfc_en` polarity detect + `nfc0` registers on the v1.6.6-candidate kernel. On v1.6.5 the node is still disabled |
| TOSLINK / SPDIF | ✅ brought up in v1.6.13 (mainline `davinci-mcasp` DIT/IEC958); a selectable PulseAudio output since v1.6.15, pinned to 48 kHz |
| Ethernet (LAN9500A) | ✅ **works from a cold boot since v1.6.8 (task #17 fully closed)** — the "enumeration intermittency" was a pinmux miss (`gpio_1` NENABLE on an unmuxed pad `0x186`, so the chip was never powered); fixed by a DTS pad mux in kernel `#33`, gold-validated from a true cold power-cycle (`eth0` 100Mbps/Full, 0 failed units). NM layer also resolved (baked `eth-lan` DHCP + `eth-direct` static `10.42.0.2` for a direct PC↔Q cable). Note: the chip has no MAC EEPROM, so the hw MAC (and a LAN DHCP lease) is random per boot. On a **pre-v1.6.8 image** `eth0` may be absent on cold boots — power-cycle or use the USB gadget/WiFi |
| TWL6040 codec (headset) | ⚪ not populated/unused on steelhead (corrected 2026-07-03 — the stock kernel never drove it; no headset path by design, was wrongly "dead hardware") |
| SMP (2nd CPU core) | ✅ dual-core works (v1.2.0; `nproc=2`) |

(The 🔴 items are specific to the project's reference device -- your unit
may be healthier. The table above predates the current release; see `CHANGELOG.md`,
`PLAN.md` and `HANDOFF.md` for the up-to-date status.)

## Building from source

Hard requirements discovered the painful way (details in `HANDOFF.md`):

- **Toolchain:** the shipping kernel is now built with **Alpine GCC 15.2** via the
  pmbootstrap pipeline (`docker-build.sh`) and **boots fine** (verified on device
  2026-06-28: `/proc/version` = `cc (Alpine 15.2.0) 15.2.0`). The earlier
  "Arm GNU Toolchain 13.3.Rel1 only; GCC 15.x silently does not boot" rule applied
  to a hand-cross-compiled out-of-tree build and is **superseded** for this path.
  If you hand-build out of tree and hit a black screen, the 13.3 toolchain
  (`arm-none-linux-gnueabihf-`) is still a known-good fallback.
- **Size ceiling:** zImage + DTB must stay **<= 8 MB** (the boot partition; U-Boot
  rejects a larger write with `error=-27`). LZMA compression keeps the dual-core
  SMP image comfortably under it.
- Kernel: mainline **6.18.48** + the patches in `kernel/patches/` (**44 as of
  kernel `6.18.48-r2`**, shipped in v1.17.0 — the r2 bump is DTS-only, patch 0003
  regenerated with the MSECURE fix for the RTC; v1.16.0 shipped `6.18.48-r1`, a
  defconfig-only bump over `r0` of 2026-08-31 —
  `CONFIG_CGROUP_PIDS` + `CONFIG_PSI`; the set is unchanged since r0, numbered
  through 0046, with **0004 and 0032 absent because upstream carries them now**),
  config `kernel/configs/steelhead_defconfig`.
  ⚠️ A patch applying with zero fuzz does **not** mean it compiles: three of them
  (0005, 0029, 0007) applied cleanly against 6.18 and did not build. Pre-flight a
  full local kernel build before booking the shared build volume.
  ⚠️ The steelhead DTS enters the kernel tree **via those patches** (0003 +
  follow-ups) — `kernel/dts/omap4-steelhead.dts` is the reference copy; editing it
  alone does NOT change the built DTB. Regenerate 0003 with
  `scripts/regen-dts-patch.sh` (since 2026-09-17 it reverse-applies the later
  DTS patches and verifies the series reproduces the source); never hand-edit it.

```bash
# kernel + dtb
export ARCH=arm CROSS_COMPILE=arm-none-linux-gnueabihf-
cp kernel/configs/steelhead_defconfig .config && make olddefconfig
make -j$(nproc) zImage dtbs

# boot image
cat arch/arm/boot/zImage arch/arm/boot/dts/ti/omap/omap4-steelhead.dtb > zImage-dtb
python3 make-bootimg.py zImage-dtb boot.img

# on a running device you can skip fastboot entirely:
ssh root@<ip> 'cat > /tmp/boot.img && dd if=/tmp/boot.img of=/dev/mmcblk0p9 bs=1M conv=fsync && systemctl reboot' < boot.img
```

For the full rootfs build, see `docker-build.sh` (pmbootstrap pipeline).
