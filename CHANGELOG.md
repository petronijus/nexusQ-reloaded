# Changelog

All notable changes to Nexus Q Reloaded. Format follows
[Keep a Changelog](https://keepachangelog.com/). Versioning is tag-only
(milestone-based) — there is no version string in the source.

## [Unreleased]

### Fixed — a Bluetooth sender cannot move the Q's volume as it connects (`nexusq-btagent` **r11**)

- **A projector or a phone that connects slowly no longer sets the Q to the level
  it remembers.** The Q answers that level with its own for the first 3 s, but
  counted them from the audio stream; the channel that carries the volume can open
  later than that. Played back against a stand-in for BlueZ, a Q at 9 % went to
  94 %. The 3 s now start when the channel opens, and the sender is told the Q's
  level then, not before it can hear it
  (`docs/2026-12-26-bluetooth-one-volume.md`).
- The dome turned quickly no longer risks being set back by the agent's own
  message to the sender.

## [2.5.0] — 2026-12-29 — One volume everywhere, finer where you listen

Device r147, `nexusq-control` r86, `nexusqd` r29, `nexusq-btagent` r10,
`nexusq-mqtt` r21, `nexusq-alsa-vol` r3, `librespot` 0.8.0-r102 and
`nexusq-sgx` r2. The kernel stays 6.18.48-r34, the app 1.29.0.

**The volume numbers mean something else now:** the old 14 % is 25 %, the old
50 % is 75 %. A Q keeps its loudness through the update; a Home Assistant
automation that sets a fixed number needs a new one.

### Fixed — the Spotify app follows the dome (`librespot` **r102**, `nexusq-alsa-vol` **r3**)

- **Turning the volume down on the Q and then in Spotify no longer makes it louder
  first.** The Spotify app kept the level it had last set and stepped from there.
  librespot now tells Spotify about every change made elsewhere: the dome, Home
  Assistant, the app, a remote. It takes about half a second after the last one
  (upstream's open PR #1851, `docs/2026-12-29-spotify-hears-the-dome.md`).
- The `nexusq_vol` control gets a listening player its changes back after
  PulseAudio was restarted.

### Fixed — a projector that connects as the Q's speaker is turned round (`nexusq-btagent` **r10**)

- **A Bluetooth link the wrong way round no longer stays silent.** BlueZ 5.88
  connects every profile of a device that has no audio after 2 s, and could end up
  with the Q playing into the projector instead of the projector into the Q: both
  said "connected" and nothing was heard. The agent now notices and turns the link
  round (`docs/2026-12-29-bluetooth-reversed-link.md`). A device that is only a
  speaker is left alone.

### Fixed — an update that ends early no longer forgets a file it lost (`nexusq-control` **r86**)

- **The Q does not restart over a file an earlier update lost.** An update that
  was cut short (a power cut, a shutdown during the install, a failed package
  trigger) left no note of what it had deleted. The next one took the missing
  file for an old gap and could restart without it, in the worst case without
  udev and so without a network. What was missing beforehand is now recorded
  before the install starts, and the next update judges by that.
- After a shutdown during the install, or a failed trigger, the lost files are
  restored at once, before the Q can go down
  (`docs/2026-12-02-udevadm-lost-in-the-bin-merge.md`).
- A shutdown waits up to 25 minutes for a running install; it was 20, and the
  cottage Q's last large one took 19.5.

### Fixed — a large System update no longer sits at its last step (device **r147**)

- **The check for files apk deleted through a link takes seconds, not minutes.**
  `nq-apk-restore --trigger` unpacked the cached package of everything that had
  dropped a file: 104 packages and about 7 minutes on the cottage Q on
  2026-12-23, with the update shown as stalled and apk's database not yet
  written. It now looks only at files the old version listed under a linked
  directory (`/bin`, `/sbin`, `/lib`, `/usr/sbin`), where it can restore one:
  5.4 s on the same Q against a stale database, plus the packages of any file
  really lost (`docs/2026-12-02-udevadm-lost-in-the-bin-merge.md`).
- A file that moved from `/bin` to `/usr/bin` between two versions is restored
  in the transaction too, not only by the update job's check after it.

### Changed — finer volume steps where a room listens (`nexusq-alsa-vol` **r2**, `nexusq-control` **r85**, `nexusq-mqtt` **r21**, device **r145**)

- **The volume percent is spread evenly in dB**, 0.6 to 0.7 dB a point, instead of
  PulseAudio's cubic scale with 2.5 dB a point at 10 %. The maximum is the same.
  **The same number is now quieter:** the old 14 % is 25 %, the old 50 % is 75 %.
  A saved volume is carried over at its loudness. Home Assistant automations that
  set a fixed number need a new one.
- **The curve is in one file** (`nexusq_vol_curve.h`). The app, the ring, Home
  Assistant, Spotify, AirPlay and Bluetooth all go through it, by the new
  `nexusq-volume` command or the `nexusq_vol` ALSA control.
- A detent of the ring is 2 points (1.2 dB); it was 3 (5 dB at 14 %).

### Fixed — the ring's volume overlay shows the real volume (`nexusqd` **r29**, device **r146**)

- **Turning the ring lights it to the level the Q is at.** It drew a number of its
  own, which started at 50 % and only counted detents, whatever the app, Home
  Assistant, a player or a remote had set. It now draws what the volume step
  answers with.
- **A fast turn loses no detents.** Steps ran side by side, and two that read the
  same level made one. They run one at a time and catch up.
- A turn that PulseAudio does not answer lights nothing, instead of a level that
  was never set.

### Fixed — a Bluetooth sender's volume keys move the Q's volume (device **r144**, `nexusq-control` **r84**, `nexusq-btagent` **r9**)

- **One volume over Bluetooth, both ways.** A phone's or projector's volume was
  applied to the Bluetooth input, in series with the Q's own and shown nowhere.
  It now sets the Q's volume, and the app, the dome and Home Assistant move the
  sender's. The level a sender remembers from last time is not taken on connect:
  the Q keeps its own and the sender follows
  (`docs/2026-12-26-bluetooth-one-volume.md`).
- **The Q no longer reconnects to a sender as its source.** After a lost link it
  could turn a projector, which is both, into its speaker, and the projector
  then played its own sound itself.

### Fixed — small faults on first boot and in recovery (device **r143**, `nexusq-sgx` **1.17.4948957-r2**)

- **The Wi-Fi watchdog's chip reset takes wlan0 down before it unloads
  brcmfmac.** Unloading under a live connection left five `bus is down` /
  `wsec_key error (-5)` / `xmit rejected` lines in the kernel log. Measured on
  the Prague Q on 2026-12-20, one reset each: five lines before, none after, and
  Wi-Fi associated again both times.
- The watchdog no longer logs `can't open .../wifi-watchdog.jsonl` on a first boot.
- **An avahi upgrade is taken.** Our `allow-interfaces` line made apk treat
  `avahi-daemon.conf` as edited and leave every new version as `.apk-new`. The
  package trigger now carries the list into the new file and keeps the replaced
  one in `/var/lib/nexusq/avahi-daemon.conf.old`; other hand edits are not carried over.
- **The first-boot A/B split** writes its marker to the disk before the new
  partition table, stops when the table has a slot B the kernel does not, and
  says so when the table cannot be read.
- **The SGX licence file has a second origin.** Only TI served it, so one failed
  download held back the whole set. A GitHub mirror of TI's repository at the
  same commit now backs every file; the pinned sha256 still decides.

### Fixed — tools

- `nq-health-report`: the span no longer goes negative when the log joins two boots.
- **Builds read Alpine's index again.** Alpine splits long dependency lists over
  several lines since December 2026, and pmbootstrap 3.11.0 stopped at the first
  such package (`Key provides specified twice in block`). `docker-build.sh`
  carries upstream's fix from 3.13.1.
- **`install-fleet-signing-key.sh` works on a fresh build volume.** It left the
  key out of the trusted ones, expecting pmbootstrap to add it, and the first
  build stopped with `UNTRUSTED signature`.
- `deploy-rootfs-slot.sh --reboot`: a public image, which carries no ssh keys, is
  reported as answering but refusing the login (exit 3), not as dead. `--try` now
  refuses a slot without root's `authorized_keys` unless `--keyless` is given: a
  healthy trial commits itself and would leave the unit without ssh access.

### Changed — the image is on Python 3.15 (`docker-build.sh`)

- **The base system brings Python 3.15.3** (3.14 before), to a flashed image and
  through the System update alike. The Q's daemons were compiled and their imports
  resolved with the image's own python, and the host tests now run on 3.15.
- **The build no longer calls a healthy image broken.** Its last check looked for
  `libpython3.14` by name and refused the first image after Alpine's move. It now
  takes the name from the installed python.
- **A build that fails after its packages can be taken up again:**
  `NEXUSQ_RESUME=1` keeps the packages of the last full build if every input file
  and every package is byte for byte what that build recorded, and refuses
  otherwise. Four minutes instead of two hours on the MacBook.

## [2.4.0] — 2026-12-19 — Roon's silent tracks, steadier AirPlay, Sendspin

Device r142, `nexusq-control` r83, `shairport-sync` 5.5.2-r103 and the new
`sendspin-cli` 1.0.1-r0. The kernel stays 6.18.48-r34, the app 1.29.0.

Thanks to Eric Saletel (@Es-ci) for the Roon fix and the realtime-priority
analysis (GitHub #15, #16), and to Jarrett V (@jarrettv) for the Sendspin player
(GitHub #14) and the AirPlay field report (#11).

### Added — Sendspin, Music Assistant's own protocol (device **r141**, `sendspin-cli` **1.0.1-r0**, `nexusq-control` **r83**)

Music Assistant could reach the Q only over AirPlay 1: 44.1 kHz/16-bit ALAC,
shairport-sync at ~20 % of a core, and a blip at the start of every stream.
The Q now runs `sendspin-cli` as a third PulseAudio input beside librespot and
shairport-sync: a user unit (`sendspin.service`, `/usr/bin/sendspin-nexusq`)
that advertises `_sendspin._tcp` on 8928 (`63_sendspin.nft`, Wi-Fi and
Ethernet like the other players), takes its name from `device.json` and moves the one volume
through `nexusq_vol`. The new `pmos/sendspin-cli` aport carries one patch so
`--alsa-mixer` accepts a CTL device such as `nexusq_vol`. The bridge lists
`sendspin` as a service the app can switch on (off by default: the player wakes
the CPU 100 times a second even when idle) and restarts it
after an update once it holds no stream. Measured on a contributor's Q on
Ethernet, player started by hand against Music Assistant 2.10.16: FLAC
44.1 kHz/24-bit at ~7 % of a core, no underrun, no start blip, one player
entry across reboots. Open: pairing (`--allow-unpaired`, the trust AirPlay 1
and Spotify zeroconf already have), the app, and
the idle wakeups. The player's identity is in the persist store, so
a reflash keeps it the same player. Contributed by Jarrett V (GitHub #14); the
Ethernet rule, the persist store and the off default were added in review. Note: `docs/2026-12-12-sendspin-player.md`.

### Fixed — AirPlay pops and a crash on a bad stream (device **r141**, `shairport-sync` **5.5.2-r103**)

- AirPlay ran dry ~20 times a minute with shairport's default 0.2 s buffer while
  the CPU sat at 350 MHz. The buffer is now 1.0 s: no underrun once a stream has
  settled. A few can still occur in its first seconds, with any buffer
  (GitHub #11).
- A malformed AirPlay stream crashed the player: the ALAC decoder trusted two
  lengths from the stream and wrote past its buffers. Both are now bounded
  (patch 0003), and an ANNOUNCE with an unusable format falls back to the
  standard one.
- The persist store handles each entry on its own. Before, one that could not be
  seeded (a file where a directory belongs, a full store) stopped all of them,
  which after a flash meant no Wi-Fi profile, hostname or ssh keys. Seeding is now
  atomic and does not follow symlinks.
- Corrected: `LimitRTPRIO=50` never gave Roon realtime priority, as our notes
  claimed; RAATServer asks for 95. The limit stays, because the measurement shows
  no gain from raising it (GitHub #16).
- Note: `docs/2026-12-17-airplay-and-roon-underruns.md`.

### Fixed — the first boot after a flash could leave the storage half set up (device **r142**)

The first boot cuts the eMMC into the two rootfs slots, formats slot B and grows
the root. udev watches the disk and can add slot B to the kernel before our
`partx` does; `partx` then failed on a partition that was exactly right and the
script stopped, so slot B stayed unformatted and the root at the image's ~3 GB
until the storage check ten minutes later, or the next boot, finished the job. Found as a docker test
that failed about once in 14 runs on a loaded desktop; not seen on a unit.

- A failed `partx` no longer stops the split. What the kernel ends up with
  decides: both sizes, and now slot B's start too.
- Found in review, older than this change: after a split the kernel had not
  taken, a second run in the same boot (the storage check runs ten minutes after
  boot) grew the root to its old size, over slot B, and the next boot would not
  have mounted it. It needs `resizepart` to fail, which no unit has been seen to
  do. Every run now compares the kernel with the table on disk before it splits,
  formats or grows, and stops if the partition it is about to change differs.
- Tests: `tests/test_ab_split.sh` section 5 (slot B already added), section 6
  (slot B at a wrong size), and second runs in the same boot in 3 and 6; each
  seen failing without its part of the fix.

### Fixed — Roon shows a track playing and the Q is silent (device **r140**)

Every 44.1 kHz track (most CD rips, Tidal and Qobuz) was silent through Roon,
while Roon showed it playing; 48 kHz material played. Found on a unit on
2026-12-15: Roon's loopback ran at 44100 Hz while PulseAudio's `roon_in`
source, loaded at 48 kHz, logged `Resume failed, couldn't restore original
sample settings` 791 times in 16 minutes, and the idle guard's resume of it
failed once a second.

- Cause: snd-aloop makes each side of a cable follow the format of the other.
  `roon-nexusq` relied on `roon_in` holding the capture side at 48 kHz before
  Roon opened its side, but the idle guard (`nexusq-roon-idle`, 2026-08-28)
  suspends `roon_in` whenever Roon is idle, which closes the capture side.
  Roon then probed a device taking 8–768 kHz in any format and opened it at
  the track's own rate.
- Fixed in the idle guard (`nq-uac2-silence`, producer mode, `NQ_HOLD_RATE`):
  once PulseAudio has let go of the capture side, the guard opens it itself at
  `roon_in`'s s16le/2ch/48 kHz and never starts it — no reads, no wakeups —
  and releases it before every resume. Its own hold is told apart from
  PulseAudio's by `owner_pid`, so the reconciliation does not fight it. On by
  default in producer mode at `NQ_UAC2_RATE` (`NQ_HOLD_RATE=0` turns it off;
  USB audio's silence mode never holds), and taken only once PulseAudio has
  been seen holding the capture side, so a first Roon enable that loads
  `roon_in` late is not refused with EBUSY. A refused device is retried after
  1 s, a missing libasound after 30 s.
- The guard repairs a lost hold by itself: awake and idle with the source
  suspended for 1 s, it resumes the source, so PulseAudio pins 48 kHz again
  and the next sleep holds it. Without this a guard killed while asleep, or
  restarted while Roon already had the loop at 44.1 kHz, did not hold again
  until a 48 kHz track happened to play. Tries that PulseAudio does not answer
  back off from 1 s to 30 s.
- The upgrade restarts a running guard (`.post-upgrade`), so it takes the new
  script without a reboot; music playing at the time is not touched. Roon
  itself keeps running: if it remembered the old format range, a 44.1 kHz
  track needs Roon turned off and on once (not yet checked on a unit).
- SIGTERM is held back while the guard opens or closes the device, so a stop
  can never resume PulseAudio against a device the guard still has open.
- Short windows remain where nothing holds the capture side: up to ~1.2 s
  after the source is suspended (PulseAudio closes it within a second), the
  86–173 ms between release and PA's reopen, and a guard restart. A 44.1 kHz
  open inside one still plays silent until Roon closes the device; about 1 s
  after that the format is pinned again.
- While Roon is idle the guard owns `hw:RoonLoop,1,0`, so loading `roon_in`
  by hand fails with EBUSY: restart `roon.service` instead.
- Checked on the unit: with the hold, Roon's side is offered 48000–48000 Hz,
  S16_LE only, and RAAT's probe lists only `48000/16`; the guard resumed
  `roon_in` 86 ms after Roon opened its side.
- Not an ALSA rate pin inside the Roon sandbox: tried live, the sandbox's
  alsa-lib 1.2.8 then failed RAAT's format probe (`snd_pcm_hw_params_any:
  Operation not permitted`) and RAATServer restarted every ~35 s.
- Found, measured and fixed by Eric Saletel (GitHub #15); the self-repair, the
  restart on upgrade and the signal handling were added in review.
- Tests: new cases in `tests/test_uac2_silence_producer.py` (hold
  taken only once PA has been seen and has let go, released before every
  resume and on shutdown, closed once when a signal interrupts the release,
  backed off after a failure, on by default in producer mode only, our own
  hold never read as a resume behind our back, the self-repair, the exact
  libasound calls, a signal during open and close) and in
  `tests/test_oomd_off.sh` (the restart on upgrade), each seen failing with
  its part of the fix removed.

## [2.3.1] — 2026-12-14 — the image release of 2.3.0, with its sound

The flashable image of v2.3.0, plus `nexusq-control` r82 and `librespot`
0.8.0-r101 by System update.
The v2.3.0 candidate image was never published: flashed onto the Prague Q
(rootfs into A/B slot a over ssh with `scripts/deploy-rootfs-slot.sh`, the
release `boot.img` through `nq-kernel-ota`), it booted, kept everything in
the persist store, and played into nothing.

### Fixed — a freshly flashed Q is silent (image build)

pmbootstrap adds the user to pmaports.cfg's `install_user_groups`, and since
the pmaports pin of 2026-12-01 that list is `netdev,plugdev,wheel`:
postmarketOS now leaves device access to systemd-logind's uaccess ACLs, which
only a seat session gets. The Q's PulseAudio and players run in a lingering
user manager with no seat, so without `audio` PulseAudio could open no ALSA
device and its only sink was `auto_null`; Spotify and AirPlay played into it,
Roon hit its start limit. Units in the field kept the groups from their
older install, so only a fresh image had it.

- `docker-build.sh` adds `user` to `audio` and `video` in the image (next to
  pmaports.cfg, which stays upstream's) and refuses to emit an image where
  that did not happen; `verify-rootfs.sh` checks it as section 12 (red on
  the v2.3.0 candidate image, green on the old rootfs).

### Fixed — a PulseAudio that comes up late leaves the speaker at 100 % (`nexusq-control` **r81**)

The bridge steers to the saved output and puts back its saved volume once
PulseAudio is up, and gave up after ~90 s. A PulseAudio later than that (the
silent image above, a slow first boot) came up with every sink at its
default, 100 % and unmuted, on the 25 W amplifier, and nothing put the saved
level back. Measured on the Prague Q: once the groups were fixed, the speaker
sink said 100 % against a saved 15 %.

- The boot output is owed from the bridge's start until one attempt
  succeeds; `pa_watch_thread` tries it whenever it subscribes and whenever a
  sink appears, so there is no moment between the boot thread giving up and
  the watch looking in which a PulseAudio arrival is missed. Attempts are
  serialised and the switch happens once.
- An output or a level the user chooses meanwhile (`setOutput`, a volume or
  mute command) cancels it: a late boot output never switches, unmutes or
  raises over the user's choice.
- While PulseAudio is away, the watch backs off from 1 s to 30 s between
  subscribes instead of running several `pactl` every second.
- Caught by the fleet-safety review before the release: the first version
  armed the retry only after the last failed attempt, and let a late run
  override a mute made meanwhile.

### Fixed — Spotify's first connection puts the speaker back to 100 % after a flash (`librespot` **0.8.0-r101**)

librespot builds its Spotify Connect loop (the Spirc) on the first Discovery
login, which on the Q is when a phone first picks it in Spotify, often hours
after the start, and `Spirc::new` sets the mixer to `--initial-volume`. The
wrapper gives it the sink's level read when librespot starts, and after a
flash that is before the bridge has put the saved level back: PulseAudio's
default of 100 %. Seen on the Prague Q's v2.3.1 trial boot: librespot logged
`starting at the sink's 100%` at 01:23:42, the bridge restored the speaker at
01:23:43, so the first Spotify connection would have set the 25 W amplifier
to full volume. Our patch 0007 already made a *rebuilt* Spirc take the
mixer's current volume (r100); it now does so for every Spirc, the first
included, so building one never moves the volume. Applied to the Prague Q by
restarting librespot at 15 % until the image carries r101.

Still open: on the Prague Q's slot A, after the bridge put the speaker back
at 15 % (2026-12-14 00:29:10), something set the sink to 100 % within the
minute and the bridge saved it; the next boot then restored 100 %. No log
names the writer: no Spirc was built then, the TV box only sends relative
steps, Home Assistant sent nothing logged. `nexusq-control` **r82** closes
that gap: a rise of the sink by 20 points or more in one event that no bridge
command made is logged with both levels and the output (`volume: the sink
went 15% -> 100% (speaker) without a bridge command`); the knob's steps and
any fall are not.

### Known issues

- First boot after a flash logs two errors that recover by themselves (both
  in 2.3.0 already): `nq-sgx-fetch` fails when git.ti.com does not deliver
  the DDK's LICENSE, for which it has no second origin (its timer retries
  and succeeds), and `nexusq-wifi-watchdog` line 420 lets ash's own
  "can't open" for the not-yet-written log escape its `2>/dev/null`.
- The keypad's `l4-wkup-clkctrl:0058` enable timeout (about 2 boots in 23,
  docs/2026-10-11-keypad-clkctrl-enable-failure.md) is still open.

### Fixed — every package checksum fails with abuild 3.19 (image build)

Alpine edge moved abuild in the build's native chroot from 3.18.0 to
3.19.0_rc1 between two builds on 2026-12-14. Its `abuild checksum` rewrites
the APKBUILD through `mktemp` + `mv`, so the file comes back mode 0600 and
owned by the chroot user (uid 12345), and pmbootstrap 3.11.0 (and 3.13.0,
its newest release) copies it back to pmaports as the container's user,
which cannot read it: `Permission denied` on all 19 aports, and the build
died at crossdirect. `docker-build.sh` Phase 6b patches pmbootstrap's
`checksum.update()` to make the file readable before the copy-back, next to
its other pmbootstrap patches; the patch is idempotent, compile-checked, and
stops the build when the line it anchors on is gone (a miss would otherwise
surface hundreds of lines later). To be reported upstream to pmbootstrap.
Every package of 2.3.1 was built by that abuild.

## [2.3.0] — 2026-12-13 — Ethernet without Wi-Fi, and a switch for each radio

OTA-only on the v2.1.1 image: `device-google-steelhead` r139,
`nexusq-control` r80, `nexusq-mqtt` r20, `nexusq-kernel-ota` r12 and the
kernel 6.18.48-r34 (staged by `nq-kernel-ota` after the System update; every
other package as in 2.2.0). Tested on the Prague Q: the cable-only setup
with the Wi-Fi off, the Wi-Fi fallback after the cable was pulled and its
return, the kernel OTA to r34 with its trial boot and a further reboot (the
same Ethernet MAC and lease both times), and a full diagnostic sweep
(`nq-captures/20261213-223319/`). With it the companion app 1.29.0+74
(Android): the Network section with the switches, and the volume slider
that holds still while it is dragged (1.28.3).

### Fixed — eth0 keeps its factory MAC instead of a new random one every boot (kernel **r34**, `nexusq-kernel-ota` **r12**)

The LAN9500A has no EEPROM on this board, so smsc95xx made up a random MAC
at every boot. The Q got a new DHCP lease and a new cable address each time
(the Prague Q went from .227 to .228 on one reboot), and anything that had
learned the address lost the Q.

Stock never had this problem. Its U-Boot reads the unit's factory data from
the `device_info` partition (`mmcblk0p5`: `Info`, a little-endian count, then
`name=value` lines, among them `smsc95xx.mac_addr=`) and puts it on the kernel
cmdline. `CONFIG_CMDLINE_FORCE` discards that, and mainline smsc95xx has no
such parameter. Mainline does read `local-mac-address` from the USB device's
DT node, and the `ethernet@1` node was already bound to the chip; it just had
no MAC.

- Kernel patch **0082** pins the Prague Q's factory MAC (`f8:8f:ca:20:3e:97`)
  on `ethernet@1`, the way 0043 pins the WiFi MAC, and corrects the node's
  compatible to the LAN9500A's `usb424,9e00`.
- `nq-kernel-ota` treats the Ethernet MAC as a third part of the unit's
  identity (`wifi=… bt=… eth=…`). Because it shares its property name with the
  WiFi MAC, `fdt_tool` tells the two apart by node. A DTB from before r34 has
  no Ethernet MAC, and every mode treats it as absent, not as an error.
- `personalize` takes the unit's Ethernet MAC from its record, else from its
  own `device_info`, else from what its boot slot carries (unless that is the
  apk's Prague value on another unit), else derives it from the eMMC CID. The
  WiFi and BT rules are unchanged on purpose: a unit's MQTT node, its Home
  Assistant entities and its Bluetooth bonds are keyed on them.
- The Ethernet MAC is recorded in a file of its own, `identity/eth` in the
  persist store, and `identity/radio` is left byte for byte as it was. Every
  `nq-kernel-ota` since r8 reads that first line verbatim as the identity. An
  older one, brought back by a rootfs A/B fallback or an older image, would see
  an `eth=` it cannot hold, stage a trial it can never clear, and block
  `nq-rootfs-ab` (fleet review, 2026-12-13).
- The first kernel OTA onto r34 comes from a boot slot that has no Ethernet
  MAC. `stage-apk` then writes the unit's own value and never the apk's, which
  belongs to the Prague Q. If no value can be found, it refuses to stage.

Measured on the Prague Q (2026-12-13):
- The parser read `f8:8f:ca:20:3e:97` from the real `device_info`, and
  `personalize` recorded it in `identity/eth`. `identity/radio` stayed as it was.
- `stage-apk` of r34 carried all three addresses ("0 properties patched", the
  apk already holds Prague's). The trial booted, autopromote promoted it after
  0 s of the health gate, and `nexusq-identity` then reported `identity ok`
  with `eth=`.
- eth0 came up as `f8:8f:ca:20:3e:97` with `addr_assign_type` 0, not 1
  (random). After a further reboot it had the same MAC and the same lease
  (192.168.20.230).
- OPNsense now has a Kea reservation for that MAC at .230 and the name
  `nexusq.home.arpa` (A and PTR).
- Full diag on r34 (`nq-captures/20261213-223319/`): no failed units, 1.2 GHz
  at 1380 mV per the OPP, 92.3 °C after 11 s of load on both cores, BT, NFC,
  RTC and the LED ring all OK. The only boot error lines are the open keypad
  clkctrl timeout (`docs/2026-10-11-keypad-clkctrl-enable-failure.md`). It
  showed on both r34 boots, against 1 of 6 on r33. Patch 0082 touches only
  the USB Ethernet node, so this is being watched, not blamed on it.

Order on a unit: the System update first (`nexusq-kernel-ota` r12), then the
kernel. An older `nq-kernel-ota` refuses r34 ("expected exactly one 6-byte
local-mac-address, found 2"). That means "upgrade kernel-ota first". Never
override it with `NQ_KOTA_NO_IDENTITY=1`: that stages the apk's DTB as it is
and gives the unit the Prague Q's WiFi, BT and Ethernet addresses.

Known issue: a rootfs fallback to a pre-r12 rootfs while the boot slot holds
r34 makes the old `nq-kernel-ota identity` report `wifi=?`, so
`nexusq-identity.service` fails on every boot and every later kernel stage is
refused. Nothing is renamed and nothing is stranded; the next System update
(r12) ends it.

### Added — Wi-Fi and Bluetooth switches in the app and in Home Assistant (`nexusq-control` **r80**, `nexusq-mqtt` **r20**, device **r139**, app **1.29.0+74**)

On a Q that sits on a cable, its Wi-Fi was a second link nobody needed, and
there was no way to switch it off. Bluetooth had no switch either.
Settings → Network now shows the cable's state and two switches, and Home
Assistant gets the same two as config switches. Both go through the new
bridge methods `getNetwork`, `setWifiEnabled` and `setBluetoothEnabled`
(PROTOCOL §18). The bridge guards the Q, so it cannot be cut off:

- Wi-Fi off is refused unless the cable carries the home network (link up and
  the default route through `eth0`; eth-direct does not count). The app first
  checks that this phone reaches the cable's address. The radio goes off a
  second after the reply, which may travel over that Wi-Fi; switching it on
  again within that second cancels it.
- When the cable stops carrying the home network for 3 minutes, Wi-Fi comes
  back by itself (`fallback`). It goes off again a minute after the cable is
  back.
- Every boot starts with Wi-Fi on: a NetworkManager drop-in (device r139)
  resets the switch NetworkManager would otherwise keep across reboots. Only
  a running bridge that sees the cable takes Wi-Fi off again. While the wish
  is on, the bridge also turns back on a Wi-Fi switched off behind its back.
- Bluetooth off is undone by every new bluetoothd, and the bridge powers the
  adapter off again. An open Bluetooth setup keeps it on until the setup is
  over.
- The wish lives in `/etc/nexusq/radios.json`, in the persist store (device
  r139 adds the link, and pre-upgrade moves a plain file written by r80 before
  it). It is written before it counts: a failed write changes nothing.
- One lock covers every decide-and-apply step (a switch, the delayed off, a
  guard pass). The fleet review found an off-then-on within a second that left
  Wi-Fi off with the wish on, and a guard pass that took Wi-Fi off before the
  reply had left.
- The guard ticks every 30 s while a radio is wished off and every 5 minutes
  otherwise. A tick reads sysfs and `/proc` only (wlan0's IFF_UP follows
  NetworkManager's switch, measured on the Q); `nmcli` and `busctl` run when
  it acts.
- The app's TCP client knows every address of the Q (from `getNetwork`), and a
  failed dial moves on to the next one. After Wi-Fi goes off it dials the
  cable's address, and a Q whose cable died is found again on its Wi-Fi.

Measured on the Prague Q (2026-12-13):
- A Wi-Fi off sent over that Wi-Fi was answered in 0.41 s, and the radio went
  off after the reply.
- After a reboot with the wish off, NetworkManager started with Wi-Fi on and
  the bridge switched it off at 53 s.
- bluetoothd restarted with Bluetooth wished off; the adapter was powered off
  again about 25 s later.
- With Wi-Fi off, nexusq-control used 0.13 % of one core and switched context
  1.5 times a second, all its timers included.
- Cable pulled with Wi-Fi wished off: Wi-Fi came back at 3 min 28 s (180 s
  plus the 30 s guard tick) and the Q answered over it. Cable back in: Wi-Fi
  went off again 82 s later (60 s plus the tick). No kernel warnings.

With Wi-Fi off, anything that reaches the Q by its Wi-Fi address loses it.
On 2026-12-13 that was the Xiaomi box's remote relay (`nqvolwatch`), which had
`192.168.20.246` pinned: volume and mute on the remote stopped working. It now
connects to `steelhead.local` (mDNS), which follows the Q to whichever link it
is on. Address the Q by name, never by IP: eth0 still comes up with a random
MAC, so even its cable address changes on every boot (open).

Known issue: every Bluetooth power-off makes bluetoothd 5.88 log
`btd_adv_monitor_power_down() Unexpected NULL btd_adv_monitor_manager object
upon power down`. This is upstream, and bluez master still has it.
`adapter.c` calls the adv-monitor power-down although the manager exists only
under `--experimental`. It is harmless, and it was always reachable from
`bluetoothctl power off`. A one-line fix (check the manager in the caller) is
drafted for bluez and not yet sent. Turning on experimental mode only to
silence the line is not worth what it changes.

### Fixed — dragging the app's volume slider clicks every player (`nexusq-control` **r79**, GitHub #12, PR #13)

The app sends a `setVolume` for each step of a drag, ~30 a second, and the
bridge wrote each one at once: two `pactl` processes, and two more for every
sink event that write caused, when `pa_watch_thread` read the sink back. That
took both cores, and the playing stream underran; Sendspin logged 15 hard
resyncs in a 4 s burst. Contributed by jarrettv (PR #13): `setVolume` and
`adjustVolume` now queue the level for one writer thread that writes only the
newest (`Mixer.set_volume_soon`, at most one write per ~50 ms plus the write
itself); the reply and the `volumeChanged` broadcast stay immediate.
`_reconcile_volume` stands aside while a level is queued, so it does not take
the older level still in PulseAudio back over the app's, and reads the sink
once the queue drains (on a thread of its own, so a stalled client cannot hold
up the writer). A mute or any direct write first writes what is queued, so a
queued level does not unmute over it. Measured on the contributor's Q: 0
resyncs in the same burst. On top of it:

- `pa_watch_thread` handles `pactl subscribe` a burst at a time
  (`pa_event_batches`): the several events one write fires cost one read of
  the sink, not one each.
- A level is written without `set-sink-mute 0` when the sink is known to be
  unmuted: one `pactl` per write instead of two. An unmute asked for by a step
  the drag has already replaced is still written.
- Every write is the only one running, in request order: a mute or a direct
  write (the first-volume cap, a restore) waits for the writer and the writer
  for it. Before, a step that arrived while a mute wrote the queued level ran
  beside it, so mute and unmute could land in either order.
- A sink read that a write overtook is thrown away: `_reconcile_volume` runs on
  `pa_watch_thread` and on the writer's idle thread, and a read from before a
  mute could otherwise be taken into the state and the saved volume (which
  `_restore_volume` would then apply, unmuted, at the next start).
- A batch of PulseAudio events is at most 0.25 s old, so a knob spun without a
  pause still reaches the app; a batch that fails is logged and the watch goes
  on instead of ending until the bridge restarts.
- The volume path reads the sink list from a cache (at most 5 s old, dropped
  whenever a sink comes or goes or the bridge loads a sink module). Resolving
  the active output's sink ran `pactl list short sinks` for every step, and a
  `pactl` is ~33 ms of an A9 core; on the Prague Q the bridge itself was the
  biggest CPU user during a drag, ahead of PulseAudio (2026-12-13).

### Fixed — the volume slider's thumb jumps back while it is dragged (app **1.28.3+73**, GitHub #12)

The app wrote every `volumeChanged` into the slider, and during a drag those
were the bridge's late answers to steps the thumb had already left, so it
snapped back and forth. While a drag is on, and until the Q confirms the
level it ended on (at most 1.5 s after the last step), the slider's own value
stands; mute from events still applies, and after that the Q leads again
(the dome knob, Home Assistant): a level an event brought during the hold is
applied when the hold runs out, and a drag that never reports its end (the
slider gone mid-drag) lets go by itself. Steps go out at most every 100 ms
instead of ~30 a second, and the release is sent at once.

### Fixed — a Q on Ethernet with the Wi-Fi off is on the network (device **r139**, GitHub #11)

Everything the Q offers its home network assumed Wi-Fi: the nftables
drop-ins (companion bridge, Spotify Connect, AirPlay, Roon) accepted only
`wlan*`, avahi had `allow-interfaces=wlan0`, and `librespot-nexusq` waited
for a wlan0 address and pinned its zeroconf to it. On a cable with the Wi-Fi
off the Q answered nothing. The LAN is now wlan0 and eth0, named once in
`/usr/lib/nexusq/nq-lan.sh`; the USB gadget (usb0) stays out of all of it,
which was the reason for the pinning in the first place. eth0 counts as the
home network only with the default route through it (the `eth-lan` DHCP
profile): `eth-direct`, the point-to-point cable to one PC at 10.42.0.2, is
never advertised to phones, any more than usb0 is.

- The four drop-ins accept `iifname { "wlan0", "eth0" }`; a test holds every
  drop-in and avahi's line to the list in `nq-lan.sh`.
- avahi: `allow-interfaces=wlan0,eth0` on a new image; `.post-upgrade`
  widens exactly the old `allow-interfaces=wlan0` line on units in the field
  (a value set by hand is kept) and restarts avahi; it reloads nftables too,
  so the new drop-ins apply without a reboot (one nft transaction: a ruleset
  that fails to load leaves the running one).
- librespot: pinned to every LAN address that has one, comma-separated
  (librespot's `--zeroconf-interface` takes a list of addresses);
  `85-nexusq-zeroconf-rebind` re-pins it when the set changes — a cable
  plugged in or pulled, not only a wlan0 DHCP move. The wrapper reads the
  list again right before it starts librespot: on a cabled Q eth0 has its
  address long before wlan0 associates, and the PulseAudio wait in between
  would otherwise pin it to eth0 alone. On a Q with both links, a Wi-Fi drop
  (and the watchdog's reconnect) restarts librespot twice, cutting a Spotify
  stream even if it ran over the cable.
- The Wi-Fi watchdog leaves wlan0 alone when NetworkManager has no Wi-Fi
  profile: on an Ethernet-only Q it would otherwise climb reconnect → chip
  reset, power-cycling the BCM4330 every few minutes for nothing. That state
  is logged as `"st":"noprofile"`, thinned like `ok`; so is a radio switched
  off (NetworkManager state 10/20), now `"st":"off"` instead of a `down` line
  every 30 s.
- Checked on the Prague Q (2026-12-13, cable in LAN 3 of the ASUS AP, then
  the Wi-Fi radio off): the cable joined librespot's pin within a second of
  link-up, the radio-off dropped wlan0's address from it, the bridge (45015),
  AirPlay (5000) and Spotify Connect (37879) answered and were advertised on
  the cable's address, and the watchdog never tried a repair; Wi-Fi back on
  re-pinned both addresses.
- The NFC tap hands the app the eth0 address when wlan0 has none, and reports
  a Q whose setup finished as set up while it is on a wired home network —
  the rule `nexusq-setup-needed` follows, so a Q that lost its cable still
  leads the app to the Bluetooth setup (`companion/PROTOCOL.md` §7).

### Fixed — the bridge stays in mDNS across an avahi restart (control **r79**)

The bridge advertises `_nexusq._tcp` with one long-lived
`avahi-publish-service`. That process exits when avahi-daemon restarts, and
nothing started it again: the Q dropped out of the app's discovery until
`nexusq-control` itself restarted. Any avahi restart did it — an avahi
upgrade in a System update, and device r139's post-upgrade, which restarts
avahi to widen its interfaces (found on the Prague Q after installing r139:
the publisher sat as a zombie child of the bridge). It now runs with
`--no-fail`, which reconnects and re-registers by itself (measured on the Q
across `systemctl restart avahi-daemon`).

### Docs — flashing from other hosts (GitHub #11)

`INSTALL.md`: Linux is the host to flash from (Windows fastboot does not see
the bootloader); §1e covers USB 3 hosts whose controller the 2012 bootloader
stalls (`can't set config #1, error -32`) with a loop that re-configures it;
§4 notes the one-off `RNDIS init failed -110` on a first boot.

## [2.2.0] — 2026-12-04 — Set up the Q from its own screen, and a quieter first sound

OTA-only on the v2.1.1 image: `device-google-steelhead` r138,
`nexusq-control` r76, `nexusq-mqtt` r19, `nexusq-setupd` r9 and the new
`nexusq-setup` r3 (kernel 6.18.48-r33 and every other package as in 2.1.4).
Tested on the Prague Q by a real System update (systemd 263, wpa_supplicant
2.12.1) and a full diagnostic sweep (`nq-captures/20261204-123113/`); Wi-Fi
with the handshake on the host ran 4 h without a disconnect or a watchdog
repair before the release. Not in this release: the companion app 1.28.2+72
(anonymous MQTT in the app; the device side ships here) and a hardware check
of the USB OTG keyboard, which matches stock but has not been plugged in yet.

### Fixed — the on-board Ethernet is eth0 again after a System update (device **r138**)

systemd 263 (Alpine edge since 2026-12-02) names USB NICs on a platform bus
by path, so its `99-default.link` renamed the Q's on-board LAN9500A from
`eth0` to `enu1` on the first boot after the update. The baked
NetworkManager profiles `eth-lan` and `eth-direct` and
`eth-no-auto-default.conf` all name `eth0`: the profiles never attached, the
direct cable at 10.42.0.2 was gone, and NetworkManager made a runtime
"Wired connection 1" instead. `10-nexusq-onboard-eth.link` (in
`/usr/lib/systemd/network`, sorting before `99-default.link`) matches the
smsc95xx on EHCI port 1 (on the 6.18 and the 6.12 kernels) and keeps the
name `eth0`. Checked live on the Prague Q: after a driver rebind udev chose
this file and left the NIC as `eth0`. A unit on r137 needs a reboot for it
(a `.link` applies when the device appears). Test:
`tests/test_onboard_eth_name.py`.

### Fixed — no Wi-Fi after a System update that brings wpa_supplicant 2.12 (device **r137**)

The System update of 2026-12-02 on the Prague Q upgraded `wpa_supplicant`
2.11 → 2.12.1 (Alpine edge). After the reboot the Q associated with its access
point and then failed every connection with `Authentication with <AP> timed
out` (connect rejected, status 16): it stayed offline, and the Wi-Fi watchdog
restarted it every ~25 minutes. brcmfmac advertises `4WAY_HANDSHAKE_STA_PSK`
for the BCM4330 (firmware feature FWSUP), so wpa_supplicant (since 2.7) passes
the PSK to the firmware, which runs the 4-way handshake. That path worked for
months and broke with this update; what in it broke the firmware handshake is
not known yet. `brcmfmac-no-p2p.conf` now disables FWSUP along with P2P
(`feature_disable=8208`), so the handshake runs in wpa_supplicant on the host,
as on stock (the stock kernel's bcmdhd has no `sup_wpa`). Reloading brcmfmac
with that value on the Prague Q connected at once. A unit whose file was
edited by hand would get the new one as `.apk-new`; the post-upgrade takes it. Test: `tests/test_brcmfmac_options.py` (one
`feature_disable` value, P2P and FWSUP bits set). Note:
`docs/2026-12-04-wpa-supplicant-2.12-fwsup.md`.

### Fixed — a System update would have rebooted the Q into a boot without udev (device **r136**, `nexusq-control` **r76**)

On 2026-12-02 postmarketOS edge moved systemd to 263_rc1. Upgrading
`systemd-udevd` 262 → 263 on a unit whose `/bin` links to `usr/bin` deletes
`/usr/bin/udevadm`: 262 listed the file twice, as `bin/udevadm` and as
`usr/bin/udevadm`; 263 drops the `bin/` entry, and apk's removal of that
obsolete path follows the link and unlinks the file the new package has just
installed. `systemd-udevd` is a link to `udevadm`, so the next boot has no udev
(no modules, no firmware, no network). apk reports the transaction as
committed; only the mkinitfs trigger fails, which the runner tolerates. After a
systemd upgrade the runner reboots by itself, so a unit would have been gone
before anyone saw it. Reproduced in an armv7 chroot of the v2.1.1 image with
the exact System update sequence (`nq-captures/2026-12-02-split-layout-ota-test/`,
`nq-captures/2026-12-02-udevadm-restore-test/`). The base packages come from
edge directly, so this did not depend on our OTA repo or on a release.

- **device r136:** a new tool, `/usr/libexec/nexusq/nq-apk-restore`, run by the
  device trigger at the end of every transaction that touches `/usr/bin`,
  `/usr/sbin`, `/bin`, `/sbin`, `/lib`, `/usr/lib` or `/usr/lib/systemd`. It
  finds files the apk database lists under the merged directories but the
  disk lacks, and restores them from the package the transaction installed,
  still in the job's cache.
  - **Which version:** the one whose other files on disk all match their
    checksums, because apk has not rewritten its database when triggers run.
    If two cached versions disagree on the file, it restores nothing rather
    than guess.
  - **How a file goes back:** only when its content matches the package's
    checksum. Never over an existing path, and never through an alias link
    such as `/bin -> usr/bin`. Owner and group are set by name, as apk does.
    Binary xattrs come back byte for byte. The rename is fsynced.
  - **Confirmed in the chroot:** the trigger that runs is that of the device
    package upgraded in the same transaction (r0 → r1 alongside systemd 263).
    `udevadm` 263 came back, and nothing was missing after the transaction.
  - python3 is now a direct dependency of the device package.
- **nexusq-control r76** (r75 was built once from an earlier draft and never
  published). The runner checks for missing files before the job, so it knows
  what was already missing, and again after the install. A file this job
  removed, or one an earlier job left missing (`ota-missing.json`), is first
  restored from the job's cache, then `apk fix`ed. That `apk fix` uses the
  runner's own apk path, which never kills apk on a timeout. If the file is
  still missing, the job fails instead of rebooting, and the Q stays up on
  what it runs. The rest:
  - A retry with nothing to install still fails while such a file is
    missing.
  - A gap that was there before and is not ours is logged, not a reason to
    fail every job from now on.
  - The check's verdict "missing" is exit 3. A check that crashes (exit 1),
    times out or cannot start fails the job without a reboot; it is never
    read as "nothing missing".
  - This only takes effect from the job after r76 is installed. For the jump
    to systemd 263 itself, the device trigger is what saves the unit.
- The check scans only the merged directories (`bin`, `sbin`, `lib`,
  `usr/bin`, `usr/sbin`, `usr/lib`): 5.5 s at `nice 19` on the Prague Q,
  against 23 s for the whole database, four fifths of which is `usr/share`.

Not fixed by this: a unit that takes systemd 263 by a hand-run `apk upgrade`
without a package cache. The trigger has no copy to restore from, and says so.
Run `nq-apk-restore --check` after it, and `apk fix systemd-udevd` before
rebooting. The upstream packaging bug is not reported yet.

### Added — set the Q up from its own screen and keyboard (`nexusq-setup` **r3**, `nexusq-control` **r74**, `nexusq-setupd` **r9**, device **r135**)

GitHub issue #10: until now a Q without the companion app could only be
configured by typing the JSON protocol into port 45015. `nexusq-setup` is a
wizard on the Q itself, with two faces:

- **Console:** curses, on the HDMI console with a USB keyboard on an OTG
  adapter, over ssh, or on the serial console.
- **Desktop:** a GTK 3 window on the HDMI desktop, with a **Nexus Q Setup**
  launcher in the menu and on the desktop.

It walks through Wi-Fi (or keeping Ethernet), name, LED ring, output, volume
and MQTT, and on a set-up Q it doubles as local settings. Run `nexusq-setup`
in any terminal to start it at any time.

A **fresh** Q is one that has never finished a setup anywhere: the app, the
console, the desktop or a terminal. On a fresh Q:

- the wizard replaces the tty1 login prompt (`nexusq-setup-console.service`);
- it opens fullscreen on the desktop (XDG autostart);
- whichever setup finishes first ends the others.

The setup-done marker `/etc/nexusq/setup.json` lives in the persist store, so a
flash keeps it.

What changed in each package:

- **nexusq-control r74:** five loopback-only methods (PROTOCOL §17) that reuse
  `nexusq-setupd`'s own `SetupCore` for Wi-Fi.
- **nexusq-setupd r9:** writes the marker when the app's setup finishes, closes
  a Bluetooth setup window once a local setup has finished, and opens none on
  a set-up Q. This also covers an Ethernet-only Q, which would otherwise stay
  discoverable and pairable for good.
- **Units already set up by the app:** recorded as set up the first time
  anyone asks, so an update never greets them with a first-run wizard. A
  public unit that was only ever used on Ethernet has no Wi-Fi profile to
  prove it was set up, so it gets the wizard once after the update. That is
  intended.
- **The marker alone never closes the Bluetooth window.** A set-up Q gets no
  window only while it has a Wi-Fi profile or an Ethernet cable with carrier.
  Without either, the window opens again at boot, because that is its only way
  back onto the network.
- **Wi-Fi changes no longer delete the old network first** (setupd r9, both
  the app and the local wizard). A new network is joined under a staging
  profile and replaces the old one only once it is up, so a wrong password
  leaves the old network in place.
- **The console unit never slows the boot.** Its condition only reads the
  marker file; the rest happens after it has started. When the wizard ends,
  the login prompt comes back on tty1, unless the desktop has taken tty1.
- **The login prompt waits for the wizard without touching tty1**
  (`nexusq-setup` r1). r0 kept getty@tty1 away with an `ExecCondition` that
  asked whether the wizard was running. systemd runs every command of
  getty@tty1 with getty's `TTYVHangup=yes`, so that question itself hung tty1
  up and killed the wizard with SIGHUP, about 5 s after boot on a fresh Q
  (seen on the Prague Q on 2026-12-02 with a virtual keyboard). The getty
  drop-in is now only a `ConditionPathExists=!` on a flag the console unit
  creates in `ExecStartPre` and drops in `ExecStopPost`. PID 1 evaluates it
  without running anything.
- **Leaving the wizard is not a failed unit; a crash still is**
  (`nexusq-setup` r2, r3). Quit was exit 1, which left
  `nexusq-setup-console.service` in `systemctl --failed`. "Left" is now its
  own exit code 4 and the unit has `SuccessExitStatus=4`, so a Python crash
  (1) and an unreachable or too-old bridge (3) still fail it.
- **The desktop and the console wizard never fight over tty1** (r3). The
  console unit `Conflicts=` and is `Before=` tinydm: starting the desktop
  stops the wizard first, and systemd's TTY reset on its way out is done
  before labwc takes tty1. `release-tty` also leaves a queued desktop start
  alone, and on a set-up Q (no flag) it returns at once instead of calling
  `systemctl` inside every boot's getty start job.

The desktop face is GTK 3 rather than Qt because Alpine has no PyQt6 for
armv7, and PySide6 would have added about 300 MB. GTK 3 and PyGObject are on
the image already.

The OTG keyboard needs no kernel change: our DTS and defconfig already match
stock's host-on-ID chain (TWL6030 ID interrupt → MUSB, VBUS from the TWL6030
boost). That was established by audit; it has not been verified on a unit yet.
`docs/2026-12-01-local-setup-wizard.md`.

### Fixed — the image build after upstream's bin-merge (pmaports pin `34bb06b4`)

The first build of 2026-12-01 stopped in mkinitfs: `stat /sbin/udevd: no such
file or directory`. The binary repo floats, the pmaports pin did not: upstream
finished its bin-merge after r134 (postmarketos-base 79 on 2026-11-15,
systemd "remove split-bin" on 2026-11-23, so `systemd-udevd` 262.2-r3 ships
`/usr/bin/udevd`). The old pin `11e89dfb` (2026-08-16) does not set
`supported_bin_merge`, so pmbootstrap 3.11.0 still laid out a split `/usr/sbin`
and `/sbin/udevd` resolved to nothing. `docker-build.sh` now pins upstream HEAD
`34bb06b4` (2026-12-01); the chroots built on the old layout had to be deleted
once. The rootfs is bin-merged (`sbin -> usr/bin`), its python3 is 3.14.10-r1,
and `verify-rootfs.sh` passes 74/74. Upstream gitlab now redirects to
`gitlab.nura.eco` (postmarketOS was renamed "Nura").

Units in the field are not stranded by the new layout: they `apk upgrade`
against the floating edge repo, so upstream's own migration reached them
before this pin did. The Prague Q, flashed with a split layout, has
`/usr/sbin -> bin` since an OTA on 2026-11-15, and its `/sbin/init` and
`/sbin/modprobe` resolve to systemd and kmod. Check the cottage Q the same way
before its next OTA.

### Added — anonymous MQTT brokers (`nexusq-control` **r74**, `nexusq-mqtt` **r19**, app **1.28.2+72**)

GitHub issue #7. The broker's username and password are now optional, in the
app's "Connect to MQTT" dialog, in `setMqttConfig` (PROTOCOL §13.2) and in
`/etc/nexusq/mqtt.json`. Without them the CONNECT carries no credential flag
at all (an empty user name would still be a user name to the broker); a
password without a username is refused, as MQTT 3.1.1 refuses it. A device
older than r74 answers the app's credential-less call with `bad_request`, and
the app then asks for a system update. A save without a `password` key for the
username already stored keeps the stored password. The password is never handed
back, so another phone or the local wizard editing only the host would
otherwise have logged the Q out of the broker. An explicit empty password
clears it.

### Fixed — the first sound after a fresh install was far too loud (`nexusq-control` **r74**)

GitHub issue #8. A freshly installed Q has no saved volume, so the speaker
started at PulseAudio's default of 100 %, and the first connection chime (a
phone connecting during setup) came out of the 25 W amplifier far too loud. A
speaker output the volume store has never seen now starts at 30 %
(`NEXUSQ_FIRST_VOLUME`), and that level is kept for the next flash. It is only
ever lowered, never raised, and the optical and HDMI outputs are left alone:
they feed a receiver with its own volume.

## [2.1.4] — 2026-11-22 — Wi-Fi that brings itself back

OTA-only: `device-google-steelhead` r134 on the v2.1.1 image (kernel
6.18.48-r33 and every other package as in 2.1.3). Tested on the Prague Q by
`apk add` and a full diagnostic sweep (`nq-captures/20261122-142459/`); the
reboot rung is covered by the host tests only.

### Fixed — a wedged Wi-Fi chip kept a Q offline for three days (device **r134**)

On 2026-11-18 the BCM4330 on the Prague Q stopped answering on its SDIO bus
(`brcmf_sdio_bus_rxctl: resumed on timeout`, then -110 on every command). The
Wi-Fi watchdog noticed within two minutes, but its only repairs were
`nmcli` bounces, which cannot reach a chip the driver cannot reach: ~1 200 of
them failed over three days until the Q was power-cycled by hand.
`nexusq-wifi-watchdog` now climbs a ladder, one rung per failed repair: the
nmcli repair, then a chip reset (unload brcmfmac, unbind and rebind the SDIO
host so its pwrseq pulses the reset line, reload), then a reboot — the last only
when no other interface reaches the box, after 10 min of uptime, and at most 3
times in a row (the count is kept on the persist partition). A reboot shows up
in Home Assistant's "WiFi repairs" counter. Measured on the Prague Q: a forced
chip reset is back on the network in 37–39 s. The Prague Q took the
package by `apk add` on 2026-11-22; the cottage Q gets it with its next
system update. Why the firmware hung is still
unknown. `docs/2026-11-21-wifi-sdio-wedge-escalation.md`.

## [2.1.3] — 2026-11-16 — updates you can watch, and Spotify that keeps playing

OTA-only: `nexusq-control` r73, `nexusq-mqtt` r18, `nexusq-rootfs-ab` r7,
`device-google-steelhead` r133 and `librespot` 0.8.0-r100 on the v2.1.1 image
(kernel 6.18.48-r33 unchanged), with app 1.28.1+71. The first publish through
the install gate below. Tested on the Prague Q by `apk add` and a full
diagnostic sweep (`nq-captures/20261116-185433/`); librespot riding out a
dropped Spotify connection is still to be seen in real listening.

### Fixed — a publish could leave out a listed package without a word (`scripts/publish-ota-repo.sh`)

The publish copies the newest build of each package in `pmos/ota-packages.list`
from the build volume and skipped one with no build silently. librespot entered
the list with r100 (2026-11-14) but was never built on the publishing volume;
device r133, which depends on it, was ready to go out without it. A unit would
then have taken Alpine's own librespot 0.8.0-r0, the build the override replaces.
For a package no upstream carries, `apk` would have held the device package back
and still exited 0.

A new install gate, `scripts/ota-repo-gate.sh`, now runs before anything is
pushed. It refuses the repo when:
- an upstream repository a unit uses does not answer (apk 3 only warns and
  resolves without it, which would blind the next checks);
- a listed package is missing from it;
- it cannot be installed from scratch (`apk add --simulate` on an armv7 root
  against a unit's own upstream repositories, read from the Prague Q);
- upstream carries a newer build of one of our packages than we do;
- for each unit: its own System update (`upgrade --available --ignore
  linux-google-steelhead` over the unit's real apk database) fails, or leaves
  one of our packages anywhere but at the published version. A held-back
  package with `apk` exiting 0 is exactly this case, and the test reproduces
  it. A package the update would remove, or roll back because the build volume
  is behind the unit or the unit carries an unpublished test build, is refused
  too. The same update runs against upstream alone as a baseline: when edge by
  itself breaks a unit, the gate still refuses any error the repo adds, but not
  upstream's own. It warns that the unit was not judged, and the publish
  repeats that warning at its very end, so upstream churn never stops a
  publish (a hotfix included).

The unit states come from `scripts/capture-unit-apk-state.sh <ssh-target>
<hostname>`, which reads the hostname first and then records the unit's
`/lib/apk/db/installed`, `/etc/apk/world` and `/etc/apk/repositories` in
`private/units/<hostname>/` with a dated label; each unit is simulated with
its own upstream repositories. Every index is fetched once, into a cache all
simulations share. The capture runs on macOS too. The Prague Q was recorded on 2026-11-16; the cottage Q
waits for someone on its LAN (HANDOVER). The last image built on the volume is
checked as one more state, named as a fresh flash.

The packages a unit has from its image but the repo does not carry (today
`nexusq-glibc-rt`) are listed in `pmos/image-only-packages.list`, pinned to the
oldest version still in the field. The from-scratch simulation starts with them
installed. `tests/test_aports.py` checks that every aport is in exactly one of
the two lists. The container's apk-tools is brought up to edge's first
(`alpine:edge` still shipped 3.0.7; the units run 3.0.9).

Covered by `scripts/tests/test-ota-repo-gate.sh` (docker lane, offline, 14
cases) and `scripts/tests/test-capture-unit-apk-state.sh` (fake ssh, 3 cases).
Each refusal was watched failing with its check removed.
Found reviewing the gate (fleet-safety review), and fixed in it: the
unreachable-repo pass, the image-only version read from the volume (wrong for
the field, and a false red on a volume seeded for OTA only), and the
from-scratch simulation being blind to a unit's installed packages; then, in
a second round, judging "a unit" by the build volume's own image, which after a
full build already holds the published versions and so proves nothing; and,
in a third, the edge cases of that unit check.

On the same day, building librespot r100 without crossdirect hit a pmbootstrap
3.11 bug. Alpine edge's armv7 rust (1.99.1) is behind the host's (1.100.0), so
librespot had to build under qemu, and a qemu-only rust build there sets
`RUSTC_WRAPPER=sccache` without installing sccache. The build went through
with `--no-ccache`.

### Fixed — a version the fetch took against the plan went unnoticed (`nexusq-control` **r73**)

Since r72 the download fetches by name, so it takes the highest version the
repositories carry. Where the plan wants another one (a System update going
down to the repository's, a tagged repository, a pin), that file sat in the
cache unused. The install's `--cache-predownload` then fetched the right one,
counted by no room check and without the stall guard, so a big package could
fill `/` before apk gave up. After the fetch the job now drops every `.apk` the
plan does not name. When a plan package is missing, it checks the room again
before the install starts. Found in the fleet-safety review of r72.

### Fixed — after a System update the app still showed the old `nexusq-control` (app **1.28.1+71**)

When a job ended, the app read only the check of the job's own kind. A System
update (`upgrade --available`) moves our daemons too, so the line "device
nexusq-control …" kept the old revision until Settings was opened again (the
Prague Q, 2026-11-15: r70 shown, r72 running). The device check is now read
after either kind.

### Fixed — the download of every update job failed: "the download failed: apk exited 99" (`nexusq-control` **r72**)

With the plan fixed (r71), the second job on the Prague Q (2026-11-15) failed
7 s into its download. The download fetched the plan's packages as
`name=version`. A non-recursive `apk fetch` looks its arguments up as names only,
so every one of them was "unable to select package" (apk 3.0.8 and 3.0.9
both, tried on the unit). The tests had a fake apk that took the constraint. It
now refuses one the way apk does, and with it every job test went red. The
download fetches by name. That is the plan's version except where a System
update's `--available` goes down to the repository's, and there the install's
`--cache-predownload` fetches the right one before any file changes. apk's
"unable to select" line, which has no ERROR prefix, is now the job's reason
instead of the exit code.

### Fixed — the first update job failed before it started: "could not work out the update: apk exited 1" (`nexusq-control` **r71**)

The first real System update on the Prague Q (2026-11-15, r70) failed in its
plan step, 20 s in. apk still remembers the failed trigger of
`postmarketos-mkinitfs` 2.12.0-r1 (`f:s` in `lib/apk/db/installed`; the trigger
calls `/usr/sbin/mkinitfs`, which the package moved to `/usr/bin`). So every
apk run ends "1 error" and exits 1 with no ERROR line, the plan's `--simulate`
included, even an empty `apk add`. The install step already accounted for that
(`_apk_failed`: the error count against the inert triggers apk keeps flagged).
The new plan step took any non-zero exit as a failure, so on any unit with the
flag no job could ever start; the cottage Q is expected to carry it too. The
plan now uses the same judgement. A real plan error (an ERROR line, a count
nothing accounts for) still fails the job, and now says which. The download
(`apk fetch`) does not count remembered errors and needed no change. The plan
itself upgrades `postmarketos-mkinitfs` to 2.12.2-r0.

### Added — an update you can watch, and one that cannot be killed half-way (`nexusq-control` **r70**, `nexusq-mqtt` **r18**, `device` **r133**, `nexusq-rootfs-ab` **r7**, app **1.28.0+70**)

On 2026-11-14 the cottage Q's first update in two months (393 packages) was
SIGKILLed at package 260 by the bridge's 600 s timeout, leaving new files
under an old apk database; the app said "apk upgrade did not respond" after
60 s, the ring spun for twenty minutes, and a second press finished it.
docs/2026-11-15-ota-jobs.md; PROTOCOL §12d.

- **An install is a job** in its own unit (`nexusq-ota@system` /
  `nexusq-ota@daemons`, `nexusq-control --ota-run`), not inside the bridge, so
  the bridge's own restart cannot stop it. The install methods take
  `async: true` and answer at once with the job; without it they wait for the
  job and answer as before (no timeout kills apk any more).
- **Plan, download, install: three apk processes.** `apk upgrade --simulate
  -vv` says what changes, what to fetch and how much the system grows;
  `apk fetch` downloads exactly those packages into the job's cache with
  nothing changed (under apk's cache names); `apk upgrade` installs from the
  cache. Only the job's `apk update` refreshes the package lists. Only the download is ever stopped (no progress for 5 minutes, a
  shutdown); the install is never signalled, only reported stalled after 10
  minutes, and a shutdown waits for it (`KillMode=mixed`,
  `TimeoutStopSec=20min`). The runner never returns while apk runs, even when
  the disk fails under it. Room (download + growth + 192 MiB) is checked
  before the download. `apk update` is tried six times, and a cache that
  holds lists goes on with them. A start that comes late (queued at boot)
  never begins an uncounted job, and a queued start is not taken for an
  interrupted one.
- **Interrupted jobs finish themselves.** A job a power cut or a reboot cut
  short is started again by the next bridge and finishes from the cache (at
  most three attempts); one interrupted by its own reboot is done.
- **Real progress, from apk itself** (`--progress-fd`): the phase, an overall
  percent that never goes back, the package count and name, the download in
  MB, and an estimate of the time left. The two pipes apk writes are read in
  whatever order they come; the phase only moves forward.
- **The ring shows it**: the download fills it in deep blue, the install
  fills it again in bright cyan, green when done, red when it failed, then
  the theme (it used to spin, or ease to a fake cap).
- **The app shows it**: a progress card in the same colours as the ring, with
  the phase, the percent, MB or packages, the package it is at and the time
  left; it says when the Q is away (the bridge restarting, a reboot) and
  picks the job up again on reconnect, after the app was closed, or after a
  power cut. The home screen's indicator fills with the percent. A failed job
  says why.
- **Home Assistant shows it**: the update entity carries `update_percentage`
  and the phase in words, at most every 2 s.
- `getUpdateJob`, events `updateProgress` / `updateFinished`; `checkSystemUpdate`
  and `checkNexusUpdate` answer `busy` while a job runs.
- **Diagnostics** (device r133): the snapshot's `UPDATE_JOB` section;
  `nq-health-report` reports a running job, warns about a stalled one, one
  that has run for an hour and a cache left over, and reports a failed one.
- **A/B** (nexusq-rootfs-ab r7): the slot copy and the split skip and clear
  the job's cache, as they do apk's.

The first update **to** r70 still runs on the old bridge's code; every update
after it is a job.

### Fixed — an update left Spotify and AirPlay running their old binary (`nexusq-control` **r69**)

A system update restarts our system daemons, but librespot and shairport-sync
are units of the appliance user's manager, which it never touched: they took
the new binary and went on running the old one until the next reboot, while
the app reported the update done. Found in the review of the librespot fix,
which would otherwise have reached no unit. The bridge now restarts such a
service (`StaleUserServices`): a process whose binary was replaced shows
`/proc/<pid>/exe` as "… (deleted)", so it is found at the bridge's start and
after every successful install with nothing remembered (never after a failed
or killed one, which can leave a new binary without its libraries). It is
restarted only when its source is idle by the bridge's memory and by
PulseAudio: right after the update restarted the bridge, only PulseAudio knows
a track is still playing (a sink-input owned by the unit's processes; no
answer counts as busy). It is woken when playback goes idle, polls every 5
minutes only while a service waits, and shares one restart record with the
diagnostics mode, so a unit is never restarted twice within two minutes.
`tests/test_stale_services.py` checks `_proc_stale` against a real process
whose binary was renamed over; every new rule was seen failing.

### Fixed — Spotify stopped and the volume went to 0 when Spotify dropped the connection (`librespot` **0.8.0-r100**)

On 2026-11-14 the cottage Q lost Spotify for three minutes and came back at
0 % volume. Spotify's access point closes librespot's connection anywhere
from minutes to an hour apart; librespot 0.8.0 then invalidates the session,
but its Spotify Connect loop notices only at its next event, so the Q stayed
in Connect unable to load the next track until someone touched it in the app.
The Connect loop it then built from scratch stopped playback and set the
volume to the `--initial-volume` of the program's start (0 % that day).

librespot is now an override of Alpine's package (`pmos/librespot/`), like
shairport-sync: 0.8.0 with upstream's open PR #1871 (the session reconnects
its access point and stays valid, so playback carries on through the drop),
PR #1787 (when the session does end, the Connect loop notices at once) and a
patch of ours (a rebuilt Connect loop keeps the mixer's current volume). It
is in the OTA set. upstream's own tests pass on the patched tree (23 in
`librespot-core`, six of them #1871's).

The override does not freeze in the build: `scripts/check-overrides.py`
compares it with Alpine's APKBUILD and with librespot's releases and pull
requests. An image build stops on a new pkgver at Alpine, a conflicting Alpine
change or versions that disagree; an OTA publish (`--strict`) also on an
unmerged Alpine change or a newer upstream release; `just overrides` merges an
Alpine change three-way and bumps the pkgrel. A unit in the field can still
take a newer Alpine librespot between our builds, as shairport-sync's did on
2026-10-10; pinning the overrides on the units is open (PLAN).
docs/2026-11-14-spotify-connection-drop.md.

### Fixed — the app asked for storage, photo, video and audio access (app **1.27.1+69**)

Google Play stopped the first closed-testing release (68) on 2026-10-11:
"photo and video permissions" need a declared core use. The app never asked
for them; `open_filex`, which the github flavor's updater uses to open the
downloaded apk, declares `READ_EXTERNAL_STORAGE` and `READ_MEDIA_IMAGES` /
`_VIDEO` / `_AUDIO`, and the manifest merger put them in every flavor. The
apk sits in the app's own cache and goes through the plugin's FileProvider,
so none is needed: the app's manifest removes all four
(`tools:node="remove"`). `tool/check-permissions.sh` now fails a release
whose APK or bundle carries them again, or any other storage, background
location or advertising-ID permission; seen failing on build 68 and on every
APK built since 1.8.0.

### Fixed — the output picker spoke Czech (`nexusq-control` **r65**, app **1.27.1+68**)

Found on 2026-10-11 while taking the store screenshots: the home screen's
OUTPUT picker read "Reproduktor" and "Optický výstup". Every UI string is
English, but the bridge's output table had carried Czech labels since the
picker was built (v1.6.15), and the app showed whatever `listOutputs` sent.
Two fixes, so a Q that has not taken r65 yet still reads right:

- `nexusq-control` r65 labels the outputs "Speaker", "Optical" and "HDMI"
  (`OUTPUTS`; pinned by `test_outputs_are_labelled_in_english`).
- The app names the outputs it knows itself (`AudioOutput.name`, pinned by
  `test/output_name_test.dart`); a bridge's `label` names only an output id
  the app has no name for. Its defaults and the demo bridge are English too.

Also in the app: Settings had a "Sound" heading with nothing under it, left
behind when the equalizer moved to the home screen in 1.15.0 (fef4a56); it is
gone.

### Changed — a sharp launcher icon, and the Google Play listing (app **1.27.1+68**)

The launcher icon has been the original Nexus Q app's "Q" since 5671c63, but
that mark only ever shipped as a bitmap of at most 96x96: upscaled to the
launcher's sizes it was visibly soft. It is now a vector,
`companion/app/tool/store/q-mark.svg`, redrawn from that bitmap with its
geometry and colours measured on the 96-unit grid (ring 44.5/29.5 around
(48,48), the 45-degree tail, the cyan top face and edge).
`tool/make_icon_original.py` renders the launcher inputs from it, so it no
longer needs the private overlay; the Android, iOS, macOS and web icons are
regenerated.

For Google Play (Petr, 2026-10-10: the original Q and sphere stay, in every
flavor), `companion/app/fastlane/metadata/android/en-US/` holds the listing:
title, short and full description (it needs our firmware; not affiliated with
Google; Spotify control limited to 25 allowlisted accounts), the changelog for
68, the 512 icon and the 1024x500 feature graphic, both rendered by
`tool/store/make_store_art.sh`. F-Droid is on hold: it refuses the original
Google assets.

### Known issue — dbus-broker rejects shairport-sync's system-bus policies (`shairport-sync`)

Found on 2026-10-10 by the post-release sweep of the Prague Q, and recorded,
not changed. At boot and at every dbus reload (an apk transaction), dbus-broker
logs `Invalid user-name in /etc/dbus-1/system.d/shairport-sync-dbus.conf +11:
user="shairport-sync"` and the same for `-mpris.conf`, then `NSS returned no
entry for 'shairport-sync'`. The log reaches back to 2026-09-24, before 5.5.2.
`make install` with `--with-dbus-interface --with-mpris-interface` installs
system-bus policies for a user the Q never creates, and `shairport-nexusq` runs
the daemon on the session bus (`--dbus-default-message-bus=session`), so the
policies are dead config. The fix belongs in the aport's `package()` (drop the
two system.d files), with a pkgrel bump.

### Known issue — the release watch cannot see a kernel (`nexusq-control`, `release_manifest.py`)

Found on 2026-10-04, after cutting v2.0.1; recorded, not changed. A Q calls a
release PENDING when one of the packages `release.json` lists is installed
here at a lower version. The kernel is not among them: `release_manifest.py`
leaves `linux-google-steelhead` out (`NOT_APK_INSTALLED`, it is only
`nq-kernel-ota`'s payload) and `release_pending()` in nexusq-control skips it
too. So:

- a release that changes **only the kernel** would never be announced: every
  unit reads it as current, and neither the app nor Home Assistant offers it;
- after any release, a unit that took the packages through the app but not
  the kernel through `nq-kernel-ota` reads as current while it runs the old
  kernel (`uname -r` against the release's kernel is compared nowhere).

v2.0.1 is announced anyway, because device r126 and kernel-ota r11 moved with
the kernel. The fix needs the manifest to carry the released kernel apart from
the apk packages and the watch to compare it with the running kernel, with the
app saying that the kernel goes through `nq-kernel-ota` (it is not an apk
upgrade and needs someone in reach for the trial boot).

## [2.1.2] — 2026-11-01 — a red mute light and a calmer ring

OTA-only: `nexusqd` r28, `alsa-utils` r101, `device-google-steelhead` r132 on the
v2.1.1 image (kernel 6.18.48-r33 unchanged). Tested on the Prague Q by `apk add`
and a full diagnostic sweep; the USB-host play/stop cycle on the device is still
to be run.

### Fixed — alsaloop spun a core under SCHED_FIFO when the USB host stopped (`alsa-utils` **r101**, `device-google-steelhead` **r132**)

- alsaloop no longer spins when the USB host stops sending mid-stream. The UAC2
  gadget capture stays RUNNING with `hw_ptr` frozen, and the ready aloop playback
  fd made `poll()` return at once: `sched: RT throttling activated` (2026-10-31
  19:36), 14.7 s CPU/min in the `nexusq-uac2-in` cgroup measured 2026-11-01 13:14.
  - 0002: after a pass with nothing captured, wait on the capture alone (one
    period, backing off to 1 s) and leave the playback untouched.
  - 0003: the underrun recovery refills the playback to the target latency and no
    longer leaks the shared buffer's capture count (it underran every period and
    ended in a capture busy-poll).
  - Host test `tests/test_alsaloop_stall.py` runs upstream's poll loop on a
    simulated clock (fixture `tests/fixtures/alsa-utils-1.2.16/`, pinned to pkgver).
- `nexusq-uac2-in` follows the gadget's `Capture Rate` change events through one
  long-lived `alsactl monitor`: the bridge parks the moment the host closes its
  stream (not 12 s later) and is woken by the next open; the 12 s amixer poll
  while parked is gone. hw_ptr supervision stays for the open-but-silent wedge; a
  missed event or a dying monitor falls back to polling, loudly. While parked
  on events it still reads the flag once a minute, in case the host started
  without an event (then it stops trusting the monitor); after a monitor
  restart a parked wedge stays parked. Tests:
  `test_uac2_park_action.sh`, `test_uac2_rate_event.sh` (docker).
- RLIMIT_RTTIME comments corrected: soft == hard means SIGKILL, never SIGXCPU,
  and every wakeup resets the count, so it cannot bound a loop that spins but
  sleeps now and then.
- Known: device confirmation pending — the USB host plays, then stops; alsaloop's
  `poll()` must block instead of spinning.

### Changed — the mute LED is red while muted; the visualiser stops flapping (`nexusqd` **r28**)

- Muted, the dome's centre LED showed stock's `mColor × 0.2` (`#001E28`): the
  idle blue a little darker, which with the default theme reads as "the theme,
  dimmed" and not as mute. It is now red, `#B30000` (the unmuted LED's 0.7
  level), independent of the theme, the ring brightness and the ambient level.
  Unmuted stays stock's `#006B8E`; the volume overlay still blanks the LED and
  the amber update blink still waits for unmute, as before.
- A deliberate departure from stock, recorded in
  `docs/2026-06-19-volume-mute-RE.md` §2. Test: `test_reaction.c` `test_mute_led`.
- The music visualiser no longer flaps between "audio DETECTED" and "silent"
  (2924 transitions in one boot, up to ~200/min). Captured PCM is now cut into
  segments by the sample clock (one 1024-sample segment per 2400 frames,
  `audiocap_feed`) instead of a wall-clock rate limit that kept only the first
  segment of each ~130 ms `arecord -D pulse` burst (~7.7 instead of 20
  segments/s, ~83 % of the audio dropped — the beat tracker ran 2.6× slow).
  "Audio present" is decided from the raw level with hysteresis (on ≥1.5e-4,
  off <1e-4 for 0.75 s) instead of the AGC's −60 dBFS noise gate, which quiet
  USB-audio music straddled; the AGC gain stays applied through the hold. The
  music scene, the screensaver and the tap's quiet timer share that one
  decision; the no-data bound is 0.75 s instead of 0.15 s. The `audio` log line
  and `nexusled debug` report the raw level (`raw=`), debug also `segs=` and
  `audio=`. Analysis now runs 20×/s while playing (was ~7.7): playback CPU to
  be measured on the device. Tests: `test_audiocap.c` (five new, each seen red).

## [2.1.1] — 2026-10-14 — back to normal after a power cut

A hotfix for what a mains power cut on 2026-10-14 showed on the Prague Q:
nexusqd **r27**, device **r131**, kernel **6.18.48-r33** (patch 0081); every
other package as in v2.1.0. The kernel reaches a running Q through
`nq-kernel-ota` (INSTALL.md §2), the rest through the app's system update.
Tested on the Prague Q (apk upgrade + kernel trial boot, promoted): the
volume ring no longer types into the HDMI console, the RTC reads real time on
a warm boot. **Not yet verified on hardware:** the first boot after a real
mains cut on r33 (expected: `time invalid until set`, no jump back to 2000;
reading rules in `scripts/diag/README.md`).

### Fixed — the volume ring typed into the HDMI console (nexusqd **r27**, device **r131**)

Found on 2026-10-14, after a power cut had rebooted the Prague Q into its
default state (no desktop, a getty on tty1): turning the dome knob printed
`^[[26~` and fresh `steelhead login:` prompts on the HDMI monitor. The
kernel's console keyboard handler (kbd) is bound to `steelhead-avr-keys` as
well as the evdev node nexusqd reads, so every detent also went to the getty;
it only showed while no desktop held the VT. nexusqd now takes the node
exclusively (`EVIOCGRAB`); a failed grab closes the node and keywatch retries,
so it never reads a node another process owns (`test_keys.c`, seen failing
without the grab). The udev rule that handed the node to labwc as a seat
keyboard (`92-steelhead-avr-keyboard.rules`, v1.6.16) is gone: labwc's audio
keybinds were removed in nexusqd r12 and the grab would starve it anyway.

### Fixed — the clock jumped back to 2000 after a power cut (kernel **6.18.48-r33**, patch 0081)

The TWL6030 RTC has no backup battery: after a mains loss its counters restart
at 2000-01-01 and STATUS.POWER_UP is set. rtc-twl cleared the flag and reported
2000-01-01 as a valid time; built as a module, it registers at ~16 s, after
systemd has restored the time from timesyncd's clock file, and hctosys set
the clock back to 2000 until NTP synced (17 minutes on 2026-10-14, the router
booting after the Q). Stock did the same, but before `/init`. rtc-twl now keeps
POWER_UP set and returns `-EINVAL` from read_time while it is, the way ds1307
treats a stopped oscillator: hctosys skips with "unable to read the hardware
clock" and systemd's time stands. set_time clears the flag (the 11-minute
`RTC_SYSTOHC` write after the first NTP sync); `RTC_VL_READ` reports it.

### Fixed — a power cut no longer costs the next boot's first health sample (device **r131**, `nq-health-report`)

ext4 left the tail of `health.jsonl` written during the cut as 2664 NULs with
no newline, and nq-healthd appended the next boot's first sample to that same
line, so every reader dropped both. nq-healthd now seals a torn tail with a
newline before it appends to `health.jsonl`, `events.jsonl` or `mem.jsonl`
(`open_jsonl`, `test_logopen.c`); `nq-health-report` strips the leading NULs
so logs written before r131 give the sample back (`test_health_report_torn_log`).
Both tests were seen failing without their fix.

## [2.1.0] — 2026-10-14 — the desktop on the GPU, and the GPU at 384 MHz when it must

Kernel **6.18.48-r32** (preemptible, the SGX540 driver, a VDD_CORE regulator
and GPU DVFS), device **r130**, `nexusq-control` **r68**, `nexusq-sgx` **r1**,
`nexusq-sgx-mesa` **r0**; everything else as in 2.0.2 (`nexusqd` r26,
`nexusq-mqtt` r17, `nexusq-kernel-ota` r11, `nexusq-rootfs-ab` r6, WiFi/BT
firmware r3, `shairport-sync` 5.5.2-r102). Released 2026-10-14 from the Linux desktop
with `nexusq-boot-v2.1.0.img` (6.47 MiB) + `nexusq-rootfs-v2.1.0-sparse.img.zst`
(684 MiB), the OTA repo published beside it (parity gate 21/0); the companion
app is released on its own track.

The HDMI desktop now renders on the PowerVR SGX540 instead of the CPU, and the
GPU scales its clock like stock: 153.6 MHz idle, 384 MHz at 1.25 V under load
(glmark2 81 → 91 against a fixed 307.2 MHz), with Linux now owning VDD_CORE.
App updates no longer report a failure when only postmarketOS's broken
mkinitfs trigger complained. The image was tested on the Prague Q from rootfs
slot B (full diag clean) before the release build.

**Coming from 2.0.2:** take the app's system update, then the kernel (r20 →
r32) through `nq-kernel-ota` with someone in reach for the trial boot: the app
does not offer kernels yet ("the release watch cannot see a kernel" under Unreleased). A flash
needs `boot` and `userdata`; a unit running from rootfs slot B needs
`nq-slot set a` first (INSTALL.md).

### Fixed — app updates no longer fail on apk's remembered mkinitfs error (nexusq-control **r68**)

- After the postmarketos-mkinitfs 2.12.0-r1 trigger fails once, apk keeps the
  package flagged, and every later transaction -- even one that runs no
  trigger, such as upgrading nexusq-control alone -- ends "1 error" and exits
  1 without an `ERROR:` line. r67 called that a failed update (seen on the
  Prague Q, 2026-10-14). The daemon now asks `apk fix --simulate` which
  packages are flagged and tolerates the error count only when the inert
  trigger lines plus the flagged inert packages explain it.

### Added — GPU frequency scaling 153.6 / 307.2 / 384 MHz like stock (kernel **6.18.48-r32**, device **r130**)

- Patches 0078-0080: the SGX540 gets stock's three OPPs (153.6 / 307.2 /
  384 MHz, dividers of `dpll_per_m7x2_ck`) with VDD_CORE from the r30
  regulator (1250 mV at 384 MHz, 1127 mV below). The pvrsgx glue
  (`pvr-dvfs.c`) drives them with devfreq `simple_ondemand`; the load is the
  share of time the DDK reported the SGX busy, from the same hooks stock's
  `RequestSGXFreq` used. `dev_pm_opp_set_rate()` raises the rail before the
  clock and lowers it after. A runtime-suspended GPU parks at 153.6 MHz, so
  1.25 V is held only while the SGX runs at 384 MHz; a resumed GPU goes back
  to the OPP it ran at (devfreq alone would restart at 153.6 MHz). The DDK is
  told the highest OPP for its timers, so a lower OPP only lengthens its
  timeouts. glmark2 on the Prague Q: 81 at 307.2 MHz, **91 at 384 MHz and 91
  with DVFS** (die peak 89.4 °C, `docs/gpu-sgx540/performance-2026-10-13.md`).
- The VP force-update returns -ETIMEDOUT when TRANXDONE never sets (it
  returned 0), for VDD_MPU too, and the VDD_CORE regulator fails unless the VP
  reads back the voltage asked for: no clock goes up on a rail that did not.
  The r30 debugfs write knob is gone; `steelhead_vdd_core/vp` stays read-only.
  (r31 was the same without these review fixes; it ran the benchmark.)
- The GPU is a devfreq cooling device on the CPU's 100 °C passive trip (stock
  had no GPU cooling; the die is shared).
- Kernel config: `PM_DEVFREQ`, `DEVFREQ_GOV_SIMPLE_ONDEMAND`, `DEVFREQ_THERMAL`.
  The SGX binding allows the OMAP4 GPU a "core" clock, an OPP table, a
  `vdd-core` supply and `#cooling-cells` (patch 0078).
- Diagnostics (device r130): healthd logs `gpu_freq`, `gpu_freq_ms` (ms per
  OPP) and `gpu_trans`; `nq-diag-snapshot` shows the GPU devfreq device and
  reads VDD_CORE on both sides of the clock; `nq-health-report` accepts any
  OPP once DVFS is present, adds the residency to its `gpu` line and raises
  `gpu_vdd_core` (crit) for 384 MHz with VDD_CORE below 1.25 V; `nq-gpu-bench`
  reports the time per GPU clock.

### Added — a Linux regulator for VDD_CORE (kernel **6.18.48-r30**)

- Patch 0077 and a `regulator-vc-core` DTS node: a VC-bridge regulator for
  VDD_CORE (TWL6030 VCORE1 on the VC SR-I2C), like the VDD_MPU one. It scales
  the core voltage domain through the VP force-update and reports what the VP
  actually sent. Range: stock's CORE OPP100 .. OPP100-OV, 1127..1250 mV, the
  latter being what the SGX540 needs at 384 MHz. Nothing asks for more than the
  boot 1127 mV yet. A root-only debugfs directory `steelhead_vdd_core/` can
  request a voltage in that range and shows the VP readback and VLIMITTO, to
  measure whether the VP's 1202.7 mV VDDMAX clamps a force-update. **It does
  not** (Prague Q, 2026-10-14): a 1250000 µV request made the VP send vsel 0x2c
  = 1253380 µV, and 1127000 µV brought it back to 0x23 = 1139440 µV.
- The CORE boot voltage's failure line says the VC ON value "may" already be
  written (fleet-safety review of r29).

### Fixed — an update whose packages installed is no longer reported as failed (nexusq-control **r67**)

- apk exits non-zero both for a failed transaction and for a committed one in
  which a package's trigger failed. Since `postmarketos-mkinitfs 2.12.0-r1`
  (its trigger runs a binary the package moved; pmaports MR !9764) every apk
  transaction on the units did the second, so the app's daemon and system
  updates reported "apk upgrade failed" and skipped the daemon restarts while
  the new packages were installed. Now a failed trigger is tolerated only for
  packages whose trigger is inert on the Q (`postmarketos-mkinitfs`: it builds
  an initramfs the Q never boots); the result lists it in `triggerErrors`
  (PROTOCOL §12a/§12b). Any other failure -- our own device trigger, which pins
  the TAS5713 Speaker gain, above all -- still fails the update (r67, after the
  fleet-safety review of r66, which tolerated every trigger).
  `tests/test_apk_trigger_errors.py` uses the Prague Q's verbatim output.

### Changed — Linux sets VDD_CORE itself, at stock's OPP100 (kernel **6.18.48-r29**)

- Patch 0076: the 4460 VDD_CORE table carries stock's nominals, 962 / 1127 /
  1250 mV (mainline had 1025 / 1200), and the kernel drives VDD_CORE to
  1127 mV through the core VP at boot, as stock's `omap2_set_init_voltage`
  did. Before, nothing in Linux set the rail; it sat at the x-loader's value
  and could not be read back. The TWL6030 rounds 1127 mV to vsel 0x23
  (1 139 440 µV), the x-loader's own value, so the rail does not move; what
  changes is that `PRM_VP_CORE_VOLTAGE` now reads it back (vsel 0x23 on the
  Prague Q, trial boot of r28 2026-10-13) and a VDD_CORE regulator, the
  precondition for running the GPU at 384 MHz, has a known starting point.
  r29 (after the fleet-safety review) logs that readback, vsel and µV, instead
  of the requested voltage: the VP force-update returns 0 even when TRANXDONE
  never sets. r28 was a trial build only.

### Fixed — complex GL scenes no longer overflow the SGX540's parameter buffer (nexusq-sgx **r1**)

- nexusq-sgx installs `/etc/powervr.ini`, the DDK's application hints, with an
  8 MiB `ParamBufferSize` (the TI blobs stay untouched). glmark2's terrain
  overflowed the default ("SGXKickTA: TA went out of Mem and SPM occurred");
  with the hint it renders without it, and the full benchmark scores 83 (81
  before), the new `nq-gpu-bench` baseline. `tests/test_aports.py` guards it.
- `nq-gpu-bench` writes its 1 Hz monitor to its own file: sharing glmark2's
  stdout, its lines broke the per-scene FPS lines.
- Known issue, upstream: `postmarketos-mkinitfs 2.12.0-r1` (pmaports, built
  2026-10-12) moved the binary to `/usr/bin` but its trigger still runs
  `/usr/sbin/mkinitfs`, so every apk transaction that fires it ends with
  "1 error" (the app would report the update as failed). The fix is in
  pmaports MR !9764 (draft, 2026-10-13); nothing of ours to change.

### Added — the diagnostics watch the GPU (device **r129**; host tools)

- `nq-healthd` logs the SGX540 per sample: `gpu_drv`, `gpu_rpm`,
  `gpu_active_ms` (runtime-active ms in the interval), `hdmi_on`.
- `nq-diag-snapshot` gained a `GPU_SGX540` section (driver, runtime PM, genpd
  `prm_gfx`, `gfx_pwrdm` counters, clock, interrupt, fetched userspace, the
  desktop's renderer, GPU kernel log; no SGX register access).
- `nq-health-report`: `gpu` (info), `gpu_never_sleeps` and `gpu_awake_headless`
  (the GPU should be off whenever nothing renders) and `gpu_clock` (it must run
  at 307.2 MHz from `dpll_per_m7x2_ck`).
- `scripts/diag/nq-gpu-bench`: glmark2 on the SGX540 against the baseline
  (score 81 at 1280x720, 2026-10-13); fails a run that fell back to llvmpipe.
- `nqctl`: the host-identity probe no longer swallows the stdin of
  `nqctl run 'sh -s' <script`.
- Measured: `docs/gpu-sgx540/performance-2026-10-13.md` (score 81 against 5 on
  llvmpipe, GPU-bound, clock 307.2 MHz, GFX off when idle, die peak 88 °C).

### Fixed — the kernel apk's /boot layout no longer follows postmarketos-installkernel (kernel **6.18.48-r27**)

- `postmarketos-installkernel 3-r0`, pulled from the binary repo by the
  2026-10-12 image build (local pmaports pin 2-r0), makes `zinstall` write
  `boot/vmlinuz-<release>` and `boot/System.map-<release>` and no
  `boot/config`. The image build then shipped an **empty rootfs `/boot`** with
  a green exit (the on-device mkinitfs trigger fails on every apk transaction,
  the app reports every update as failed), and `nq-kernel-ota` would refuse
  such a kernel apk ("apk has no /boot/vmlinuz"). The kernel `package()` now
  pins `boot/vmlinuz`, `boot/System.map`, `boot/config` and dies on any other
  layout; `docker-build.sh` fails the build instead of warning when the
  payload is missing; `scripts/verify-rootfs.sh` gained the check (seen red on
  the defective image: 3 FAIL). The r26 apk built that evening is not
  published and must not be.

### Fixed — PID 1 hung after a USB cable pull until a host was plugged in again (device **r128**)

- `serial-getty@ttyGS0` gets `TTYReset=no` (drop-in
  `serial-getty@ttyGS0.service.d/10-nexusq-no-tty-reset.conf`). systemd 262's
  executor writes the TTY reset to the unit's tty while holding the
  `/dev/console` lock, and the USB gadget console takes no byte without a host
  (`gs_write_room()` is 0). After a cable pull the restarted getty's executor
  kept the lock forever; the next TTY reset in PID 1 — the HDMI desktop
  starting or stopping, getty@tty1 — blocked PID 1 in `flock()`, and with it
  logind, ssh logins and `systemctl`. This was the "8-minute stall" of the GPU
  bring-up; the GPU had nothing to do with it. Reproduced and verified without
  a cable by unbinding the gadget's UDC: PID 1 silent 30 s without the drop-in,
  answering throughout with it, for a getty@tty1 restart and for the desktop
  start and stop. `docs/gpu-sgx540/stall-and-panic-2026-10-12.md`.

### Added — the HDMI desktop renders on the SGX540 (nexusq-sgx **r0** · nexusq-sgx-mesa **r0** · device **r127**)

labwc and LXQt stay Alpine's, unpatched; the GPU reaches them through two new
packages and a session wrapper. Design and on-device measurements:
`docs/gpu-sgx540/route-a-musl-2026-10-12.md` and
`docs/gpu-sgx540/b1-b2-desktop-blockers-2026-10-11.md`.

- **nexusq-sgx r0**, the glue that runs TI's glibc DDK blobs, unmodified, in
  musl processes (`userspace/nexusq-sgx/`):
  - `ld-linux-armhf.so.3` (`nq-glibc-compat`): satisfies the blobs'
    `DT_NEEDED` without gcompat, supplies the nine fortify `__*_chk` entry
    points, and, preloaded, gives code linked against `libc.so.6` glibc's
    32-bit-offset `mmap@GLIBC_2.4` and GNU `strerror_r` while every musl
    caller keeps musl's own. Without it `PVRSRVMapDmaBuf` fails with `EINVAL`
    on every GBM buffer (measured). The `mmap` entry is assembly: a C version
    let GCC write the computed offset into a glibc caller's locals and crashed
    the DDK.
  - `pvrsrvinit` (ours, MIT) and Maemo's LGPL `libdbm`, built for musl.
  - `nq-sgx-fetch` + timer: **no TI binary ships in any image or the OTA
    repo**; each unit fetches the seven pinned libraries and TI's licence from
    TI's git (Maemo's mirror per file as fallback), verifies every sha256 and
    installs the set atomically in `/var/lib/sgx-ddk/lib`. Retries every
    15 min until complete, then never wakes again.
  - `nexusq-sgx.service` (modprobe + `pvrsrvinit`), not enabled: only the
    desktop pulls it in, so the module stays off on a unit that never starts
    the desktop.
- **nexusq-sgx-mesa r0**: Maemo's mesa-sgx `powervr-24.0.9` (`72c93be7`,
  sha512-pinned, `scripts/bump-sgx-mesa.sh` is the update path) with our two
  patches — dma-buf import back (B2: `EGL_EXT_image_dma_buf_import`, which
  wlroots requires; measured working on our kernel over 200 frames per buffer
  kind) and `GL_EXT_unpack_subimage` emulated in the GLES2 dispatch (B1; 15/15
  reference checks) — in a private prefix, `/usr/lib/sgx-mesa`. Alpine's Mesa
  is untouched.
- **device r127**: the default tinydm session becomes
  `lxqt-wayland-nexusq.desktop`. Its wrapper gives **labwc alone** the GPU
  (mesa-sgx, the DDK, the preloaded shim, `WLR_RENDERER=gles2`; the shim
  scrubs the variables for labwc's children, so nothing reaches the session or
  the systemd user manager) when the GPU is ready, and starts on Pixman
  otherwise: switched off with `/etc/nexusq/gpu-off`, blobs not fetched yet,
  init failed, or a GPU session that already failed to start (exit within
  30 s) on this kernel + mesa-sgx build. `tinydm.service` wants
  `nexusq-sgx.service` first. `.post-upgrade` moves only units still on the
  stock session; a hand-picked one stays. Depends on both packages; both are
  in `pmos/ota-packages.list`.
- **Release preflight**: an image carrying any TI SGX blob fails the gate.

### Added — a preemptible kernel and the SGX540 GPU driver, not loaded by default (kernel **6.18.48-r22** + **r23** + **r25** + **r26**)

The second and third kernel steps of the GPU work
(`docs/2026-10-11-gpu-sgx540-groundwork.md`, §8 "Decisions").

- **r22, `CONFIG_PREEMPT`.** The kernel was `PREEMPT_NONE`; the openpvrsgx DDK
  1.17 stops with an `#error` on a non-preemptible kernel (`osfunc.c`), and the
  stock 3.0.8 kernel was `SMP PREEMPT`. Full preemption rather than upstream
  omap2plus' `PREEMPT_VOLUNTARY`: stock parity, and the configuration the DDK
  is known to work with on OMAP4 (kc1, Maemo, Letux). Side effects in the
  defconfig: `PREEMPT_RCU`, `TASKS_RCU`, `UNINLINE_SPIN_UNLOCK`; module
  vermagic now carries `preempt`. About +45 KB of boot image (compile gate,
  2026-10-11); the SGX module adds nothing to the zImage. The r23 kernel
  stages at 6 774 784 B with the A/B ramdisk, 40 960 B under the
  6 815 744 B ceiling.
- **r23, the PowerVR SGX540 kernel driver** (`pvrsrvkm_omap4_sgx540_120.ko`,
  `CONFIG_SGX_OMAP=m`), built in-tree inside `linux-google-steelhead`, because
  `nq-kernel-ota` stages only `/lib/modules/<release>` out of the kernel apk —
  a separate package would miss every kernel OTA and every rollback. Not a
  copy in `kernel/patches`: the aport fetches openpvrsgx `pvrsrvkm-6.18-rc6` @
  `d2f1e031d58a` as a GitHub archive pinned by sha512 (checked in `unpack()`,
  because the build regenerates `sha512sums`), extracts only
  `drivers/gpu/drm/pvrsgx`, copies the 1.17.4948957 tree in `prepare()` and
  applies patches **0063–0073**: the DRM Kconfig/Makefile hook; runtime-PM
  autosuspend (Lindgren 2cd8d74ec61a, probe half) and the
  `blocking_fence_count` fix (ff422e4ab0bb) and the `sgxinfokm.h` warnings
  (3f5f503efcc6) from upstream; and ours — VMAP memory areas with
  `vmap(..., VM_MAP, prot)`, cached allocations through plain `__vmalloc()`
  (no core-mm export), an OMAP4 SGX540 sysconfig at stock timing (307.2 MHz,
  100 Hz recovery, 1000 Hz PDS, 100 ms APM latency, `PVR_NO_OMAP_TIMER`), an
  ordered `pvr_remove()` with balanced runtime PM, the `_unlocked` dma-buf
  helpers, the OMAP4470 SGX544 module only on request (`SGX_OMAP4470`, off),
  no `select DRM_LEGACY`. `build()` dies if `olddefconfig` drops an SGX
  symbol or the kernel is not preemptible; `package()` dies if the module is
  missing or the SGX544 one was built.
- **r24/r25, patch 0074: map only the SGX register window.** Both the DRM
  wrapper's `pvr_probe()` and the DDK's `SysLocateDevices()` ioremapped the
  whole DT resource, and `gpu@0` spans the 32 MB SGX target module. Right
  after boot the 248 MB vmalloc area has two such holes, so r23 loaded
  cleanly 11 times in a row; after an hour of uptime (HDMI connected, zram
  up) it did not: `vmalloc_node_range for size 33558528 failed` and
  `SysLocateDevices: Failed to map SGX registers`. Stock maps 64 KB (the
  `omap44xx_gpu` hwmod resource `0x56000000-0x5600FFFF`,
  `OSMapPhysToLin(base, 0xFFFF)` in `SysInitialise`; stock-parity audit
  2026-10-11), and the OCP registers the driver touches (`0xFE10`-`0xFE50`)
  are inside it. Both mappings are now capped at 64 KB (`resource_size()`,
  which also fixes the DDK's size being one byte short). r24 carried only
  the DDK half and was trial-booted on the Prague unit: `pvrsrvinit`
  passed and **kmscube ran on HDMI, rendered by the SGX540** (with an
  `LD_PRELOAD` shim for the sandbox kmscube, which passes
  `DRM_FORMAT_MOD_INVALID` to AddFB2 with `DRM_MODE_FB_MODIFIERS`); its
  `/proc/vmallocinfo` still showed the probe's 32 MB mapping, which r25
  removes.
- **r26, patch 0075: the driver stays loaded once it has created a fence.**
  A pvr fence goes into the reservation object of the buffer the client
  rendered to, which can be another driver's (omapdrm: labwc's scanout
  buffers) and outlive the module; `dma_fence_release` then reads the freed
  `fence_ops`. Seen on the Prague unit 2026-10-12: `PVRLinuxFenceDeInit: 1
  fences leaked` at rmmod, then an oops when PID 1 closed the buffer. The
  first fence pins the module; rmmod returns EBUSY until reboot. Built, not
  booted yet. Open next to it: an 8-minute PID 1 stall around the driver
  load/unload (`docs/gpu-sgx540/stall-and-panic-2026-10-12.md`).
- **Not loaded by default.** `modprobe.blacklist=pvrsrvkm_omap4_sgx540_120`
  is in `CONFIG_CMDLINE` (`CONFIG_CMDLINE_FORCE=y`), so it is part of the
  zImage and travels and rolls back with the kernel slot. A `modprobe.d` file
  in the kernel apk would not protect a kernel OTA's trial boot: `stage-apk`
  takes only `/lib/modules/<release>` and `/boot` out of the apk, and the
  package (with any file of its own) is installed only at `promote`. The
  blacklist stops udev's alias autoload; an explicit
  `modprobe pvrsrvkm_omap4_sgx540_120` still loads it for bring-up. `build()`
  refuses an SGX build without it; the revision that lets the module
  autoload removes both.
- **The update path:** `scripts/bump-pvrsgx.sh [<commit>|<branch>]` resolves
  a new upstream commit, hashes its archive, test-applies the whole series on
  a pristine tree with the aport's own `unpack()`/`prepare()`, checks that
  `olddefconfig` keeps the SGX symbols, and only then rewrites the pin;
  `--check` re-verifies the current one. Tested by
  `scripts/tests/test-bump-pvrsgx.sh` (a conflicting upstream commit, a
  tampered archive, a hook that misses, a kernel that ships its own pvrsgx).

### Changed — the SGX clock runs from DPLL_PER like stock (kernel **6.18.48-r21**)

First kernel step of the GPU work (`docs/2026-10-11-gpu-sgx540-groundwork.md`).
On the 4460 mainline left the SGX functional-clock mux on `dpll_core_m7x2_ck`
(266.67 MHz, live on r20); stock reparents `gpu_fck` to `dpll_per_m7x2_ck`
(`vmlinux.bin @0xc0075f40`) and every stock GPU OPP is a divider of DPLL_PER.
Patch 0062 adds the `&sgx_module` assigned-clocks block mainline carries only
for the 4430: parent `dpll_per_m7x2_ck`, 307.2 MHz (stock OPP100). Nothing uses
the GPU yet, so the clock runs only for ti-sysc's revision read at probe.
307.2 MHz needs VDD_CORE ≥ 1.127 V; the stock x-loader programs VCORE1 to
1.139 V on every boot (`docs/gpu-sgx540/power-clocks-pm.md` Addendum §7).
384 MHz needs 1.25 V and stays unused. DPLL_PER's other outputs (the TAS5713
MCLK included) do not move: the M7 divider already ran at 307.2 MHz and has no
`ti,set-rate-parent`.

## [2.0.2] — 2026-10-10 — AirPlay security fixes, and an idle Q that stays idle

`shairport-sync` **5.5.2-r102**; everything else as in 2.0.1 (kernel
6.18.48-r20, device r126, `nexusq-kernel-ota` r11, `nexusqd` r26,
`nexusq-control` r64, `nexusq-mqtt` r17, `nexusq-rootfs-ab` r6, WiFi/BT
firmware r3). Released 2026-10-10 from the Linux desktop with
`nexusq-boot-v2.0.2.img` (6.41 MiB) + `nexusq-rootfs-v2.0.2-sparse.img.zst`
(681 MiB), the OTA repo published beside it (parity gate 19/0); the companion
app is unchanged (1.27.0).

A maintenance release. AirPlay moves to Shairport Sync 5.5.2, which carries
upstream's security fix for the classic-AirPlay decoder the Q uses, and our
build of it no longer polls at idle. It
had to ship now: Alpine's 5.5.1 had started to outrank our 5.1 build, so the
next system update would have put the stock, polling build back on every Q.
**Coming from 2.0.1** take the app's system update; the kernel did not change,
so a flash needs only `userdata`.

### Fixed — shairport-sync re-based on 5.5.2 before Alpine's 5.5.1 replaced it (`shairport-sync` 5.5.2-r102)

The 2026-10-10 diagnostic sweep of the Prague Q found `apk version` offering
Alpine's `shairport-sync` 5.5.1-r0 over our 5.1-r100. Our override only wins
while its pkgver matches Alpine's, so the next system update would have put
back the stock build, with the 10 ms `keep_dac_busy` poll that is the idle Q's
largest single source of wakeups (91 idle exits/s, see the aport's header).

Upstream still polls, in 5.5.2, on `master` and on `development`, and there is
no upstream issue or PR about it. The patch is re-based onto 5.5.2, one release
ahead of Alpine, so their next bump does not overtake it at once. Three hunks
needed porting by hand: upstream renamed the monitor thread's lock helper
(`pthread_mutex_lock_and_cleanup_push` / `pthread_mutex_unlock`) and moved the
cleanup declarations in `common.h`. The build flags and dependencies match
Alpine's 5.5.1 aport, and the configuration the Q ships is unaffected by
5.2-5.5.2. 5.5 also brings upstream's security fixes. Most are in AirPlay 2
code, which the Q's build leaves out (no `--with-airplay-2`); the one that
reaches it is in the Hammerton ALAC decoder the Q uses (no `--with-apple-alac`):
one oversized UDP audio packet of an uncompressed classic-AirPlay session
could overflow the heap with the sender's data.

5.2 brought two pollers of its own. r100 (5.5.2 with the re-based patch
only), installed on the Prague Q, woke 12 times a second at idle against 5.1's
1, and 10 of those were the new `exit_manager` thread, which checks its exit
flag every 100 ms; `main()` now also ends in a one-second sleep loop. `0002`
fixes both: the thread blocks on a semaphore that `exit_request()` posts (a
semaphore because the SIGTERM handler requests the exit, and `sem_post` is
async-signal-safe where a condition variable is not), and `main()` waits in
`pause()`. The build fails if any of the three polls comes back. Upstream's
5.5.2 tarball still declares 5.5.1 in `configure.ac`, so `shairport-sync -V`
reported 5.5.1; the aport sets it to the real version.

The image build's SHIP CHECKs for the three overrides (speexdsp,
shairport-sync, alsa-utils) matched `*-r100`, which would have called our own
r102 "Alpine's build" and an old r100 of ours current. They compare the exact
version the aport builds now.

Verified on the Prague Q before the release: r101 (without the `main()` fix)
built, started, advertised AirPlay over mDNS, idled at 2 wakeups/s and stopped
on SIGTERM in 24 ms. An AirPlay stream on 5.5.2 was not played before the
release. After the release, r102 from the OTA repo idles at 1.52 wakeups/s
over 75 s: 1/s is 0001's one-second backstop in `alsa_buf_mon`, 0.5/s is the
`dacp` thread's two-second port scan, which 5.1 has too; `exit_manager` and
`main()` wake 0 times.

## [2.0.1] — 2026-10-04 — a clean log on every USB plug, tidier kernel updates, a memory watch

Kernel **6.18.48-r20** (patch 0061), device **r126**, `nexusq-kernel-ota`
**r11**; everything else as in 2.0.0 (`nexusqd` r26, `nexusq-control` r64,
`nexusq-mqtt` r17, `nexusq-rootfs-ab` r6, WiFi/BT firmware r3). Released
2026-10-04 from the Linux desktop with `nexusq-boot-v2.0.1.img` (6.41 MiB) +
`nexusq-rootfs-v2.0.1-sparse.img.zst` (687 MiB), the OTA repo published beside
it (parity gate 19/0); the companion app is unchanged (1.27.0).

A maintenance release. A USB plug or unplug no longer logs a TWL6030 error,
a kernel update cleans up the module trees nothing can boot any more, and the
health monitor now records whose memory grows, for weeks. **Coming from 2.0.0**
take it over the air (the app's system update, then `nq-kernel-ota` for the
kernel), or flash BOTH `boot` and `userdata` -- the kernel changed.

### Fixed — a USB cable event no longer logs a TWL6030 error (kernel **6.18.48-r20**, patch 0061)

`twl6030_irq: Unmapped PIH ISR 20 detected`, at every USB plug or unplug
(the known issue from v1.17.0). PIH bit 20 is CHRG_CTRL: `phy-twl6030-usb`
unmasks it because `twl6030_irq_thread()` copies it onto the VBUS bit to catch
a disconnect, and the copy reaches the USB driver as it should. Bit 20 itself
is dispatched too, and the linear irq domain only maps a hwirq a DT consumer
asks for; on a board with no charger nothing asks for CHARGER_INTR_OFFSET, so
an event that had been handled was logged as an error.

The stock-parity audit (`reverse-eng/vmlinux.bin`) found the vendor kernel
doing the same unmask and the same copy, and staying silent: its
`twl6030_init_irq` wired the whole `irq_base` range (368–387) to
`handle_simple_irq`, so an interrupt nobody requested ended on a descriptor
without an action. Patch 0061 does the same with the domain: every PIH hwirq
is mapped once the parent IRQ is requested (all lines are still masked
then), an unclaimed one reaches `handle_nested_irq()` and is dropped without
a message, and consumers still find their mapping on translation. Rejected:
silencing the `pr_err` (a mask, not stock), and not unmasking 0x10 (stock
unmasks it, and it is the only VBUS-disconnect source).

**On the Prague Q** (2026-10-03, staged with `nq-kernel-ota stage-apk`, trial
boot, promoted): on r19 one replug of the USB cable logged 12 `Unmapped PIH
ISR 20` lines (the plug bounces); on r20 the same replug logged none, the
gadget went through `ttyGS0` hangup and `usb0` carrier back to `configured`,
and `dmesg -l err,warn` is empty. `/sys/kernel/irq` holds all 20 twl6030
descriptors, with gpadc, usb ×2 and rtc on the ones they had, and hwirq 2
(CHRG_CTRL) without an action.

**Recheck this patch before enabling the TWL6030 charger** (mainline has
`twl6030_charger.c`, `CONFIG_CHARGER_TWL6030`, unset here) or any DT
consumer of hwirq 2. Each VBUS edge now leaves `IRQS_PENDING` on that
action-less descriptor, and a later `request_irq` would replay it through
`irq_sw_resend`, which for a nested IRQ resends the parent (the GIC line
behind wakeupgen) from a tasklet. Stock's `handle_simple_irq` range carried
the same latent state; nothing requests the line today.

The audit also noted, outside this fix: stock routes PIH bit 2 (BAT_VLOW) to
offset 6 (`twl6030_vlow_init`), mainline to PWR_INTR_OFFSET; with every hwirq
mapped, such an event is now dropped silently instead of logged, as stock
would for an unrequested line.

### Added — healthd records whose memory grows, for weeks (device **r126**, `nq-health-report`)

The 2026-10-03 sweep of the Prague Q (3 d 4 h up) found AnonPages climbing
linearly, 116.7 → 130.1 → 141.8 MB at 5 min, 40.7 h and 76 h of uptime, about
+0.33 MB/h with no plateau, and could not say whose it was: nothing recorded
memory per service over time, and an RSS diff over minutes sees only Roon's
GC churn. Harmless for weeks at that rate (756 MB still available), but
unattributable.

- **nq-healthd** writes `/var/log/nq-health/mem.jsonl` every 10 minutes
  (`NQ_MEM_EVERY` samples): the box's MemAvailable, AnonPages and Shmem, the
  `boot_id`, and the anonymous memory of every service under `system.slice`
  and under uid 10000's service manager, plus the two slices and
  `init.scope`. Services are found by readdir, not listed, because the leak
  that started this was in no list anyone would have written, and the walk
  descends into sub-slices: template instances live in one
  (`system-getty.slice`), and the user manager spreads its services over
  `app.slice`, `session.slice` and `background.slice`. r125, which read only
  the top level and left ~8 MB of `user.slice` unnamed, ran on the Prague Q
  only; the fleet-safety review caught it. The figure is the `anon` line of the
  cgroup's `memory.stat`, not `memory.current`, which counts page cache the
  kernel grows and drops as it likes. Its own file because `health.jsonl`
  holds about 14 h before it rotates; at ~840 B a line `mem.jsonl` holds
  about a month. `health.jsonl` gains `anon_kB` and `shmem_kB` per sample
  (appended; nexusq-mqtt and the app read nothing new).
- **nq-collect** pulls `mem.jsonl.1` + `mem.jsonl`; **nq-health-report**
  reports `mem_trend` for the newest boot: least-squares MB/h of
  MemAvailable, anon and shmem, per slice, and the services growing faster
  than 50 kB/h, each fitted since its last restart (a restart reads as a
  shrink and would hide a leak). Nothing is claimed under 3 h; `mem_growth`
  warns when the anon rate would empty MemAvailable within 14 days, over at
  least 6 h. Without `mem.jsonl` it falls back to `health.jsonl`, box only.
- Tests: `test_memory.c` (the `anon` line, not `inactive_anon`/`active_anon`;
  services found in both managers and in sub-slices; mounts, scopes and
  unaccounted units left out; a user service named like a system one kept as
  `user/<name>`) and
  `test_health_report_memory.py`; each seen failing under its mutation.

**On the Prague Q** (device r125 by `apk add`, nq-healthd restarted 22:08
CEST): the first `mem.jsonl` record lists 34 cgroups, Roon at 60.6 MB anon,
the services summing to 128.5 MB of the box's 141.6 MB. Its CPU cost is
unchanged (0.14–0.16 % of a core; the 10-minute walk does not show). Device
r126 replaced it at 23:02 CEST, on kernel r20 a quarter of an hour after a
reboot: 40 entries, now with `getty@tty1`, `serial-getty@ttyGS0`,
`unudhcpd@usb0`, `gvfs-daemon` and `user/dbus-broker`; the services account
for 105.9 MB of the slices' 117 MB, the rest being scopes (ssh sessions, the
user manager itself). The box's anon read 118 MB fresh from that boot,
against 141.6 MB after 3 d 4 h on the one before.

### Fixed — the kernel OTA removes module trees nothing can boot (`nexusq-kernel-ota` **r11**)

The post-boot sweep of kernel r20 (2026-10-03) found five trees in
`/lib/modules` on the Prague Q, r16 to r20, 8.2 MB each. apk owned r20 and
r19 was kept on purpose for `restore` (the slot-A backup boots it); r16–r18
were owned by nothing, and nothing in `nq-kernel-ota` ever removed a tree
once its kernel had left both slots and the backup. 8 MB more with every
kernel OTA.

`nq-kernel-ota prune`, run by `promote` after it reconciles the package
database, removes a tree only when it belongs to none of: the running kernel,
slot A's, the backup's, a pending trial's (named in the marker when the field
is a release, else read from the trial slot), or a package that owns files in
it (an `F:` line in apk's database, matched on the whole release). It also
keeps the trees of the two newest kernels before those
(`NQ_KOTA_KEEP_PREVIOUS`; newest by release number, the tree's mtime only
breaking ties, because the Q has no RTC and a stage before NTP stamps the
newest tree as the oldest): the
fleet-safety review pointed out that INSTALL.md's boot-only reflash of an
older release boots a kernel outside every slot, and without its tree that
kernel has no WiFi. On the Prague Q that means r16 goes and r17–r20 stay; at
most four trees (~33 MB) from here on. INSTALL.md §2 now says when a
boot-only flash is safe, and `nq-kernel-ota status` lists the trees. The release of an image is read from
the image itself, the "Linux version" banner in the zImage's LZMA payload,
found the way the kernel's `scripts/extract-vmlinux` finds it, so it cannot
drift from what a slot holds; about 4.6 s per image on the Q, cached by the
image's md5. When slot A, the backup, a pending trial or apk's database cannot be
read, nothing is removed: a guess there could delete the modules `restore`
needs, and a kernel without them has no WiFi (2026-08-31). A decoy LZMA header
claiming a dictionary the 32-bit Q cannot map costs that candidate only
(`memlimit`, `MemoryError`), and only a string shaped like a release is
accepted. Every command that writes a slot, the marker or a module tree now
takes a lock (`flock` on the state dir): `stage-apk` installs the new tree
well before it writes the marker, and a prune in between would have taken it.
The lock needs util-linux `flock` (busybox's cannot wait), so the package now
depends on `flock`, and says so plainly if it finds the busybox one;
`autopromote` exits at once with nothing pending and clears the reboot reason
before it takes the lock, so nothing can stand between a trial boot and its
disarm. The suites run in Alpine off Linux, as the unit's busybox would.

The rootfs A/B slots each carry their own `/lib/modules` and their own
backup, and `prune` only touches the running rootfs, trusting its own backup;
after a `restore` from the other rootfs the boot slot may hold a kernel this
one's backup never saw. The two newest previous trees cover the usual case;
the structural fix, state shared between the rootfs slots, is not part of
this. The trial slot is not
consulted without a pending trial: nothing boots it then but `rescue`, which
leaves the rootfs unmounted, and on a unit that never took a kernel OTA it
still holds stock recovery. 24 host tests on real boot images with LZMA
payloads (`test_prune_modules.sh`, also through `promote`), each safety rule
seen failing under its mutation; `test_personalize.sh`, which reaches
`promote` through `autopromote`, no longer points it at the host's own
`/lib/modules`.

**On the Prague Q** (2026-10-03, r11 by `apk add`; util-linux `flock` 2.42.4
already there through `nexusq-rootfs-ab`): `prune` read slot A as r20 and the
backup as r19, kept r17 and r18 as the two previous kernels and removed r16
(8.4 MB). The first run took 27 s at nice 19, two image decodes; the second,
from the cache, no time at all. `nexusq-kernel-ota-promote` and
`nexusq-identity` both ran to success under the lock, the identity unchanged.
Not yet exercised on a unit: `prune` at the end of a real kernel OTA's
`promote`, which the next kernel OTA will do (the host suite runs it through
`promote`).

### Resolved upstream — `systemd-tmpfiles` and the unknown user `systemd-network`

The known issue recorded with v1.17.0 is gone, and not by anything here.
Alpine's `systemd-262` (the image has carried 262-r1 since 2026-09-23, the
unit runs 262-r2) moved `tmpfiles.d/systemd-network.conf` into a separate
`systemd-networkd` subpackage, together with the `sysusers.d` entry that
creates the user; this image does not install it, so neither is on the unit.
No `systemd-network` line in `systemd-tmpfiles-setup` or in any
`systemd-tmpfiles-clean` run across the five boots the journal still holds
(checked 2026-10-03).

## [2.0.0] — 2026-10-02 — quieter, a smarter ring, one volume, and it tells you what's new

Kernel **6.18.48-r19** (patches 0059–0060), device **r124**, `nexusqd` **r26**,
`nexusq-control` **r64**, `nexusq-mqtt` **r17**, `nexusq-kernel-ota` **r10**,
`nexusq-rootfs-ab` **r6**, `nexusq-setupd` r8, `nexusq-btagent` r8, the new
`nexusq-alsa-vol` r1 and `shairport-sync` 5.1-r100 in the OTA set; WiFi/BT
firmware r3 unchanged. Released 2026-10-02 with `nexusq-boot-v2.0.0.img`
(6.41 MiB) + `nexusq-rootfs-v2.0.0-sparse.img.zst` (682 MiB), cut on the
Linux desktop; companion app **1.27.0+67** released beside it (`app-v1.27.0`).

A major version, because it changes how a Q lives in the field. Every unit gets
A/B rootfs slots and its own radio identity; everything the app sets survives a
reflash; the Q checks for releases by itself and the app says what is new. And
it plays nicer: one volume for Spotify, AirPlay, the app, the dome and Home
Assistant (**Roon users: set the zone to *Fixed volume***), a ring that follows
the daylight and a schedule, a USB audio input that dozes through a TV's
silence, half the idle work. **Coming from v1.19.0 flash BOTH `boot` and
`userdata`** (the kernel changed), or take it over the air: the app's system
update, then `nq-kernel-ota` for the kernel. The USB network gadget is now
**172.16.43.1**.

### Fixed — the release script stopped after a good OTA publish (`publish-ota-repo.sh`)

Cutting this release, `package-release.sh` published the OTA repo (live on
Pages after 24 s) and then exited 128 before its parity gate. The publish
script removes its gh-pages worktree at the end, and its EXIT trap removed it
again; under `set -e` the failing `git worktree remove` aborted the trap and
became the script's status. The trap now tolerates it and is narrowed once the
worktree is gone (reproduced standalone: rc 128 before, 0 after). The parity
gate was run by hand: 19 passed, 0 failed.

### Fixed — Home Assistant showed the cottage under the Prague Q's name (`nexusq-mqtt` **r17**)

The two-day health check before v2 (2026-10-02, `nq-captures/20261002-100501/`)
found the Prague Q itself calm (40.7 h, no restart anywhere, C3 72-73 % of idle,
2.7-2.9 % busy, VDD_MPU on the OPP in all 10 007 samples), and Home Assistant
wrong: since 2026-10-01 14:11 CEST its "Nexus Q" device was named "Nexus Q
Šumperák" and showed frozen numbers (uptime 47 479, 38.1 °C).

- **Cause.** The cottage broker still held 19 retained discovery configs with
  the Prague Q's node_id, pointing at the cottage's old flat topic: a leftover
  of the 2026-08-29 cloned-MAC night. Its bridge (`homeassistant/# out`)
  replays them into the home broker at every reconnect, and one happened at
  14:11:54. nexusq-mqtt published discovery only at its own connect, so the
  Prague Q never healed.
- **Cleared at the source** (2026-10-02): an empty retained publish on each of
  the 19 topics on the cottage broker, then a restart of the Prague Q's
  nexusq-mqtt. HA shows the Prague Q's live numbers under its own name again.
- **Guarded in r17** (`DiscoveryGuard`, README): the unit subscribes to its own
  discovery configs and answers a foreign one, so this cannot persist again.
  `tests/test_discovery_guard.py`, each rule seen failing under a mutation.
  Tried on the Prague Q by replaying the hijack on the cottage broker (a stale
  uptime config, then its removal 8 s later): the first version republished
  ours at once but dropped the removal inside its one-minute holdoff, leaving
  the entity deleted in HA. A write inside the holdoff is now deferred and
  answered once it is over (r15 and r16 were the test builds).
- **The fleet-safety review of r16** found no blocker and two majors, both
  fixed in r17: two units with one node_id (the 2026-08-29 cloned MAC) would
  have answered each other forever, once a minute; the holdoff now doubles up
  to an hour, six answers end it (`GIVING UP`, logged once), an hour of quiet
  starts a new episode, and the fallback node_id turns the guard off; a test
  wires two guards to one simulated broker for two days and the fight is
  over in about half an hour. And with Install now working, a RETAINED
  `install` would have installed at every reconnect: the client now passes the
  RETAIN bit, and retained commands (ring, volume, install, check) are
  dropped. No retained command was found on either broker. Also: the guard
  decides and sends under one lock with every discovery publish, so it cannot
  send an older ring config over a newer one. Behaviour changes: deleting the
  device in HA does not stick while the Q runs, and a unit's first r17 connect
  clears configs an older revision left under its node_id.
- **Found on the way: Install in Home Assistant never worked** (r10-r14). The
  receive path hands over bytes and `UpdateLink.submit` compared them with the
  string `"install"`, so every press was logged as ignored (the Prague Q's
  journal had two). The tests passed strings. Fixed, with a test that sends
  bytes, seen failing.
- **"Time at X MHz (24 h)".** The dashboard's frequency chart showed the last
  hour only, because the sensors are a rolling hour. r17 adds the same
  residency over 24 h, from the kernel's counters, as four more sensors; a mean
  of the hourly sensor in HA would not be a mean over time (HA stores a sensor
  only when it changes: 37 points in 24 h).
- **Still open: the cottage Q has published nothing since 2026-09-28 01:54.**
  Its retained status still says `online` and its last state carries uptime
  47 479; the cottage plug went unavailable at 01:42 and 01:54 that night, so a
  power cut is the likely cause, with the broker going down at the same moment
  and never sending the Will. The Q did not come back on the network since.
  It cannot be reached from Prague (the cottage Pi wants a password that is
  not in 1Password); it needs a look on site.

### Added — the Q says when a new release is out, and what it brings (`nexusq-control` **r64**, `nexusqd` **r26**, app **1.26.0+65**)

Petr, 2026-09-30: the Q should check for updates by itself and tell its owner
with a notification, with a short, clear "what's new" in the app. The phone app
is not part of it; it updates through its store.

- **What a release says.** `pmos/release-notes.json` is written for each
  release: a headline and one to five items (an icon, a title, one sentence),
  in the words an owner reads, not the CHANGELOG's. `scripts/release_manifest.py`
  checks it and, at publish, adds the version of each of our packages from the
  signed index; `publish-ota-repo.sh` writes the result as `release.json` beside
  the repo's `armv7/`. It refuses to republish a version with other packages (a
  unit that has it would read it as pending again), and `package-release.sh`
  refuses a release whose notes are for another version. The v2.0.0 notes are
  a draft for Petr to approve with the release.
- **The Q checks by itself** (control r64, PROTOCOL §12c; r62 and r63 were test builds on the Prague Q). 3 min after start,
  then every 6 h: one HTTPS GET of `release.json` with its ETag (unchanged =
  304, no body), then `apk info -v` and `apk version -t`; no `apk update`, so no
  edge indexes are pulled for it. A release is pending when any of its packages
  is installed at a lower version. Only our releases count: Alpine's daily
  base churn never announces itself. The answer is kept in
  `/var/lib/nexusq/release-status.json`, so a restart or a reboot knows it
  without the network; a failed or malformed check keeps the last good release
  and says why. New method `getUpdateStatus {refresh?}`, event
  `updateStatusChanged`; `getDeviceInfo` also carries `hostname`. The mute LED's
  amber blink has two reasons now, a pending release and a pending daemon
  update, and is held dark while an install runs (`UpdateLed`).
- **The app tells its owner** (1.26.0+65). A banner under the home app bar
  ("Nexus Q 2.0.0 is ready") opens the notes in a sheet with Update now;
  Settings' System card shows them inline; once the Q runs a release it was
  seen waiting for, "What's new" appears once. In the background (WorkManager
  every 6 h on Android, BGTaskScheduler on iOS when the system allows) the app
  asks every Q it has talked to, by its last address and then `<hostname>.local`,
  and posts one local notification per release; a release already seen in the
  app does not ring. The permission is asked once, at the first Q; Settings has
  a switch. No server and no push service: it works while the phone is on the
  Q's network.
- Tests: `test_release_watch.py` (28; every review fix seen failing against the
  old behaviour), nexusqd `test_control.c` (the no-op repeat),
  `scripts/tests/test_release_manifest.py` (the notes gate, the build from an
  index, what it builds the Q accepts, the icon list equal in tool, device and
  app), `test/release_alerts_test.dart` (18) and `test/release_banner_test.dart`,
  each seen failing under a mutation. `flutter analyze --fatal-infos` clean, the
  whole app suite (210) green, a debug APK builds with the new plugins.
- **The fleet-safety review of the first version** found no blocker, and
  what r64 / nexusqd r26 / app 1.26.0 now do differently:
  - the next check was `last + 6 h - now` from a clock the RTC does not keep:
    before NTP a boot's clock sits weeks behind, so a reboot could push the
    next check weeks away; the wait is now clamped, and a last check "in the
    future" is due now;
  - every OTA publish would have shipped the unapproved v2.0.0 draft: notes
    carry `"draft": true` until approved, a publish meanwhile keeps the
    published `release.json`, and `package-release.sh` refuses a draft;
  - the app's background check filed whatever answered at a remembered address
    under that Q (an address can move to another Q, and every Q is called
    `steelhead` by default): `getUpdateStatus` carries the unit's `id`, and an
    answer from another Q is dropped;
  - a damaged state file (`[]`, `null`, wrong types) would have crashed the
    bridge at start, and a truncated HTTP answer or a too-deep JSON escaped the
    check: both now end in a fresh start or a recorded error;
  - a failed `apk version -t` read as "installed": it is an error now;
  - two checks could run at once and a LAN client could drive fetches: one
    check at a time, and a refresh within 60 s gets the last one;
  - after an install the LED could relight for what the install just brought,
    and a restarted nexusqd lost the blink for up to 6 h: the release is
    compared again before the LED may speak, and the blink is re-asserted on
    the ring's 30 s beat, which nexusqd r26 treats as a no-op when nothing
    changed (it used to restart the blink and shift its phase);
  - a manifest naming the kernel would have been pending forever: the device
    skips it too, not only the publish tool.
  - The blink's cost: while it is live nexusqd's idle cap is 0.5 s instead of
    1 s (one more wakeup a second, and two mute-LED writes a second) when the
    ring is static; with a theme or the visualiser the ring renders at 20/s
    anyway. Against ~1000 interrupts a second at idle that is small, and it is
    an estimate, not a measurement: the Prague Q's ring breathes, so it cannot
    show the static case.
- **On the Prague Q** (control r62/r63 by `apk add`, the watch pointed at a
  test server on the desktop that answers with an ETag and 304 like GitHub
  Pages, through a drop-in in `/run`): a manifest with nexusqd at r26 read as
  `available: 2.0.0` with its five items and pushed one `updateStatusChanged`;
  with the unit's own versions it read as `current: 2.0.0`, one event; the next
  check got a 304 and pushed nothing; with the server stopped, the release
  stayed and `error` said "Connection refused". `getDeviceInfo` answers
  `id: nexusq_f88fca2048e1` (r63+; `serial` is "unknown" on every Q, which is
  why the app does not key by it). The drop-in and the test state were removed
  afterwards.
- **r64 + nexusqd r26 on the Prague Q** (rebooted 17:22): the first check ran
  3 min after the bridge started (a 404 until the v2 publish writes
  `release.json`, logged every 30 min, expected), `getDeviceInfo` answers the
  `id`, and the full nexusq-diag sweep reads OK for the boot
  (`nq-captures/20260930-172722/`): 1.2 GHz at 1380 mV, 350 MHz at 1025 mV,
  peak 88.8 °C under load, no failed unit, none of the four boot-log messages.
  The ring beat's three re-asserts every 30 s (`dark`, `brightness`, `mblink`)
  left nexusqd's render rate at 20.0/s, no-ops as intended.
- **On Petr's phone** (Pixel 9 Pro Fold, 2026-09-30): the banner, the sheet and the
  Settings card against the Prague Q ("perfektní"), and the background task posted
  the notification for a test release while the app was closed. WorkManager will
  not run the task before its first slot (15 min after it is scheduled), even when
  forced with `cmd jobscheduler run -f`. **App 1.26.1+66**: the title said "Nexus Q:
  Nexus Q 2.0.1 is ready" for a Q never renamed; it now names the Q only when it
  has a name of its own. Built on the desktop with the key from 1Password
  (`build-apk.sh`, below) and installed over the app.
- **The app's signing key is in 1Password** ("nexusQ companion Android signing
  key", the keystore the MacBook and the desktop already shared); `build-apk.sh`
  fetches it to a private temp file and gradle signs debug and release with it,
  so any machine with `op` builds an APK that updates the phone's app, and
  `--release` refuses to run without it.
- ⚠️ `workmanager_android` 0.10.9 still applies the Kotlin Gradle Plugin, which a
  future Flutter will refuse; check it before the next Flutter upgrade. The iOS
  half (Info.plist, AppDelegate) is written from the plugins' documentation and
  has not been built yet: it needs the macOS VM (nexusq-ios-release).

### Fixed — the diag's two false warnings (device **r124**, `nq-health-report`)

The full sweep of the four-fixes set (below) was clean on the device, and its
report still read WARN, twice for nothing:

- **`governor_not_scaling` during an install.** The verdict took the spot
  `freq` (one instant per 5 s sample) and all of `busy_ms`. In the `apk add`
  window of 2026-09-30 the spot reading said 350 MHz while `opp_ms` had the
  CPU at 1.2 GHz for 93 % of the same sample, and the rest of the busy time
  was niced work, which `ignore_nice_load=1` keeps at 350 MHz on purpose.
  **nq-healthd (device r124)** now appends `nice_ms`, the niced part of
  `busy_ms` (a gap with it); **nq-health-report** judges the time spent at
  350 MHz from `opp_ms` (>= 90 % of the sample), takes niced time out of the
  busy time, reads 1.2 GHz bursts from `opp_ms` too, and reports residency in
  ms where the samples have it. On samples from before r124 it says that
  niced work cannot be told apart. Five tests, each seen failing under its
  mutation.
- **A `vdd_mismatch` put in the wrong boot.** Events carried only `t_mono`,
  which restarts at every boot, while `events.jsonl` outlives boots: the
  sweep attributed a mismatch from 2026-09-29 01:37 (the healthd before the
  50 ms re-read, device r120) to that day's install. Events now carry `wall`
  as well (r124), and `--since`/`--until` place them by it; older events
  without it are left out of a window and counted, never guessed in.

**On the Prague Q** (device r124 and mqtt r14 by `apk add`, rebooted
15:25 CEST): all 127 samples of the boot carry `nice_ms` (never above
`busy_ms`), nq-healthd ran without a restart, and the full nexusq-diag sweep
with `--since` for the boot reads OK (`nq-captures/20260930-153539/`):
1.2 GHz at 1380 mV, VDD_MPU on the OPP in every sample, peak 89.4 °C under
12 s of dual-core load, no failed unit, none of the four boot-log messages.
No event fired in the boot, so an event's `wall` has been seen in the binary
and the host test, not yet in `events.jsonl` on the unit.

### Fixed — four boot-log findings (kernel **6.18.48-r19**, nexusqd **r25**, nexusq-control **r61**, nexusq-btagent **r8**, nexusq-setupd **r8**, nexusq-mqtt **r14**, device **r123**, alsa-utils **1.2.16-r100**)

Every one of these was in each boot's journal on the Prague Q (kernel r18,
device r121), and each is now fixed at the source:

- **systemd-coredump's manager never started** (kernel r19, patch **0060**).
  systemd 262 moved core handling from the `|systemd-coredump` pipe to a
  socket manager whose `--check-requirements` needs
  `PIDFD_INFO_SUPPORTED_MASK` and `PIDFD_INFO_COREDUMP_SIGNAL` (Linux 6.19,
  036375522be8). On 6.18 the manager skipped itself and its Kernel Core
  Pattern Register unit logged "Dependency failed" on every transaction that
  touched sysinit.target: 71 times in one 1 h 17 min boot. The patch backports
  the two pidfs features (uapi `struct pidfd_info` VER3, 88 bytes,
  `supported_mask` at offset 80, as systemd 262 vendors it; signal and code
  stored before the release of the coredump mask). Cores were caught all along
  by the legacy pipe helper (a RoonBridgeHelper SIGSEGV of 2026-09-28 is on
  the unit), so what changes is the path, not whether crashes are kept.
  **Device r123** sets the bounds explicitly
  (`/etc/systemd/coredump.conf.d/20-nexusq-coredump.conf`: 384 MiB per core,
  which keeps the 184 MiB Roon core whole, 256 MiB store, 1 GiB kept free)
  instead of systemd's 32-bit defaults.
- **nexusq-control raced nexusqd's socket at boot** ("nexusqd send failed:
  No such file or directory", four times, 22.9 s). nexusqd.service had been
  `After=multi-user.target` since its first commit, which made any ordering
  between it and a `WantedBy=multi-user.target` peer a cycle (systemd then
  deletes a start job: nexusq-setupd in v1.9.0-rc1). nexusqd now starts like
  any service and carries `Before=nexusq-control nexusq-setupd
  nexusq-btagent` itself. The ordering lives in nexusqd's unit, not as
  `After=` in the peers, on the fleet-safety review's finding: an OTA
  interrupted halfway can leave new peers next to an older nexusqd, and an
  `After=` there would be that cycle again, able to delete nexusq-control's
  start job, the path that re-runs the update.
  `tests/test_unit_order.py` builds the ordering graph of every unit we ship
  (with the target's implied `After=` edges systemd adds) and fails on a
  cycle, in the tree and next to an older nexusqd; seen failing on both
  shapes.
  Starting earlier, nexusqd may now run before steelhead-avr has probed
  (udev coldplug), and it found the front-panel keys only once at start. It
  now keeps looking (0.5 s doubling to 8 s), drops the node on
  POLLERR/POLLHUP (an evdev fd whose device is gone would otherwise spin the
  loop), and re-sends the mute LED when the keys appear, since that means the
  AVR has (re)probed. `tests/test_keys.c`, five mutations seen failing.
- **nexusq-mqtt logged "connection lost: [Errno -3] Try again" at every boot**
  for its first attempt, made before the resolver was up. `LinkReport` now
  says nothing about failures in the first 60 s before the first connect
  ("connected (attempt 2, 11 s after start)" instead), reports a broker that
  stays unreachable once per outage and again only when the error changes,
  and every loss of an established link as before. Five tests, seen failing
  under three mutations.
- **alsaloop warned "Scheduler getparam failed." at every start.** It asked for
  real-time scheduling with `sched_getparam()`/`sched_setscheduler()`, which
  are process-wide in POSIX and ENOSYS stubs in musl. New override aport
  **pmos/alsa-utils** (Alpine's 1.2.16 build, their four patches vendored,
  pkgrel 100, `-openrc` dropped) with patch 0001: the scheduler is read and
  set per thread with the pthread API, and an inherited SCHED_FIFO/SCHED_RR
  policy is kept. The second half matters: with a working request, alsaloop
  would otherwise lift itself from the FIFO 10 that nexusq-uac2-in gives it
  (under an RLIMIT_RTTIME) to Round Robin 99, above the IRQ threads and
  PulseAudio. `tests/test_alsaloop_sched.py` builds the patched function from
  the patch against a fake pthread API; seen failing without the keep rule
  and without the SCHED_RESET_ON_FORK mask. docker-build.sh builds it in
  Phase 7c8 and ship-checks it; `ota-packages.list` carries alsa-utils and
  its -systemd and -udev subpackages. Version-pinned like speexdsp and
  shairport-sync: an Alpine pkgver bump wins again and must be re-based.

**On the Prague Q** (packages by `apk add`, kernel by `nq-kernel-ota
stage-apk` + `try`, auto-promoted), 2026-09-30:

- `core_pattern` is `@@/run/systemd/coredumpd/kernel`, both coredump units
  active, `--check-requirements` exits 0, no "Dependency failed" in the boot;
  a `sleep` killed with SIGSEGV is in `coredumpctl`.
- No ordering cycle; nexusqd started at 20.84 s, nexusq-control at 20.95 s,
  btagent at 21.30 s; no "nexusqd send failed"; nexusqd logged "front-panel
  keys up" at 21.08 s.
- Unbinding and rebinding steelhead-avr: "keys lost", then "keys up", and the
  `spin` counter stayed at 34 throughout.
- alsaloop runs SCHED_FIFO 10, no "getparam" in the journal.
- After a second, plain reboot with device r123: none of the four messages,
  no failed unit, and the full nexusq-diag sweep clean
  (`nq-captures/20260930-143508/`, verdict OK for the boot): 1.2 GHz at
  1380 mV and 350 MHz at 1025 mV, VDD_MPU on the OPP throughout, peak 89.4 °C
  under 11 s of dual-core load, nexusqd loops = renders with `spin` flat,
  the USB audio doze at ~100 musb interrupts/s, `dmesg -l err,warn` empty.
  The unit ran mqtt r13; r14 changes only a comment in its unit file.

### Added — the USB audio input dozes while the host sends silence (kernel **6.18.48-r18**, device **r121**)

With the TV box as the USB audio host, the Q took ~2000 musb interrupts a
second around the clock and spent 13-15 % of its idle time in C3 (below). New
kernel patch **0059** lets the UAC2 gadget doze instead:

- After `doze_idle_ms` of exact digital zeros, `u_audio` stops queueing its
  isochronous requests and the feedback request. musb then keeps the packet it
  holds and drops the host's next ones without interrupting (MUSB datasheet
  24.1.2: OverRun set, no interrupt); isochronous OUT has no handshake, so the
  host cannot tell, and snd-usb-audio keeps its last feedback value.
- A soft hrtimer, every `doze_probe_ms`, writes the zeros the host would have
  sent into the capture ring at the stream's rate, so `nexusq-uac2-in`,
  alsaloop and PulseAudio see an unbroken stream (a stalled `hw_ptr` is
  exactly what their wedge handling treats as a dead host), and lets the
  held-back requests through once. The first packet that is not all zeros
  wakes the stream; at most one probe period of the sound's start is lost.
- Off in the kernel by default. `nexusq-usb-gadget.sh` (device r121) sets
  5000 ms and 50 ms at boot when the kernel has the parameters, and logs once
  that it does not otherwise.
- **Measured on the Prague Q**, TV as host, with the patch's first version
  built as r17 (same vermagic; its `usb_f_uac2.ko` byte-identical to the
  unit's) and its `u_audio.ko` loaded into the running kernel:

  | | musb interrupts | C3 share of idle |
  |---|---|---|
  | stock u_audio | 2004/s | 13.1 % |
  | patched, doze off | 2008/s | 14.6 % |
  | doze, 20 ms probe | 251/s | 41.6 % |
  | doze, 50 ms probe | 101/s | 56.5-58.3 % |

  The gadget capture kept its 48 kHz throughout. Petr played sound on the TV
  twice: `nq-uac2-silence` saw it return in 2-3 ms, he heard nothing wrong,
  and 5 s after it stopped the stream dozed again. No kernel message on that
  path.
- The decisions (when to doze, when to wake, how many frames of silence) live
  in `u_audio_doze.h`, free of kernel headers: `tests/test_u_audio_doze.py`
  extracts it from the patch and runs `tests/u_audio_doze_test.c` against it.
  Five mutations were each seen failing. The patch is `checkpatch`-clean and
  builds without warnings at `W=1`; the series applies with GNU patch.
- `set_alt` stops the stream in interrupt context, so the stop never cancels
  the timer synchronously: held-back requests are taken off their list and
  queued with interrupts off under a flag the stop waits on, the tick ends
  itself once the stream is stopping, and `g_audio_cleanup()` cancels it for
  good.
- **The overnight soak** (Prague Q, TV as host, the first version; 01:15-09:57
  CEST, 8.7 h of idle; `nq-captures/20260930-095819/`), against the night
  before with the same host and no doze:

  | | doze | no doze |
  |---|---|---|
  | interrupts, whole box | 1044/s | 2983/s |
  | C3 share of idle | 60.6 % | 15.2 % |
  | busy, both cores | 3.81 % | 4.98 % |
  | `nexusq-uac2-in`, % of a core | 3.34 | 3.87 |
  | temperature, peak / average | 68.1 / 52.9 °C | 71.0 / 55.5 °C |

  It held in every hour (1019-1061 interrupts/s, C3 56-70 %), 350 MHz was
  98.9 % of the samples, `nq-uac2-silence` never changed state, and the
  kernel logged nothing. nexusqd kept its 20.04 renders/s. The report's
  `governor_not_scaling` warning is its own false positive: the one-minute
  load average touched 1.0 twice (07:08, 09:09) at ~16 % utilization, which
  the conservative governor rightly ignores. Fixed in `nq-health-report`: a
  stall is now the CPU busy >= 80 % of a core for 3 samples in a row at
  350 MHz, not a load average (`test_health_report_governor.py`, 5 tests,
  seen failing against a zero threshold); the soak's verdict is now OK.
- **The fleet-safety review of the first version** (no blocker) found, and
  the patch now fixes: a stream closed while dozing made musb log "request
  not queued" three times (the stop now frees the held-back requests itself);
  a repeated SET_INTERFACE of a running alt setting reset the doze and left
  every request stranded (the reset now follows a successful endpoint enable);
  a configuration without capture would have cancelled an uninitialized
  timer; the request that starts a doze was held back before its data was
  copied out; and `doze_idle_ms=0` did not wake a dozing stream.
- **The fixed version on the Prague Q** (2026-09-30, built as r17 like the
  first): it dozes the same (100 musb interrupts/s, C3 ~60 %, 48 kHz kept).
  Unbinding the gadget while dozing -- the same stop path a host closing the
  stream or a pulled cable takes -- made the first version log `request ...
  not queued` three times (ep6in, ep3out twice), seen on the unit; the fixed
  one logs nothing, re-enumerates and dozes again 5 s later.
  `doze_idle_ms=0` wakes a dozing stream at once (2007/s), and 5000 puts it
  back to sleep. Not tested physically: a host that closes the stream on its
  own (the TV never does) and a pulled cable, which share that stop path.
- **Installed as packages on the Prague Q** (2026-09-30 12:12, not published):
  fleet-signed apks from a full build of 6ee1814 (`output/ota-v2test-2026-09-30/`,
  rootfs gate 62/62); device r121, control r60, mqtt r12, btagent r7, setupd
  r7, kernel-ota r10 and rootfs-ab r6 with `apk add`, kernel r18 through
  `nq-kernel-ota stage-apk` + `try`. It booted, was healthy at once and
  promoted itself; the package database agrees on r18 and the r17 modules are
  kept for `restore`. `nexusq-usb-gadget.sh` set 5000/50 at boot by itself.
  The full diag (`nq-captures/20260930-121517/`) is clean, verdict OK: no
  failed unit, empty dmesg err/warn, musb 100/s, C3 73 % of idle in a quiet
  30 s window, the gadget capture at 47 968 frames/s, 1.2 GHz reached with
  VDD_MPU exact at every OPP, no Python traceback in any daemon after the
  reformat, and nq-healthd r121 with no `vdd_mismatch` since boot. Its
  once-per-stretch `led_static`, checked by switching the ring off for ~12 min
  (12:36-12:48, ~144 samples; the old writer would have logged it twice): one
  line, at 60 samples. The ring was switched back on as it was.
- Details: `docs/2026-09-30-usb-audio-doze.md`.

### Found — the 1 ms USB audio interval is the host's floor, not musb's (2026-09-29)

The second soak showed what the TV as USB audio host costs: 2 × 1001 musb
interrupts/s around the clock, and C3 down from 72.6 % to 15.2 % of idle. The
lever that looked obvious, a longer isochronous interval, was closed on
2026-08-26 with bInterval 5 (2 ms) collapsing the stream to ~3000 of 48 000
frames/s, and blamed on musb's ISO scheduling. That cause was an inference
(PLAN.md said so), and it was wrong:

- Linux `snd-usb-audio`, which the TV box's Android runs as well, accepts a
  high-speed data interval of bInterval 1-4 only: `snd_usb_parse_datainterval()`
  returns 0 for anything else. The host then sizes each packet for 125 µs,
  6 frames at 48 kHz, while the endpoint carries one packet per 2 ms:
  500 × 6 = 3000 frames/s, exactly what was measured. The `Data packet
  interval: 125 us` the host printed in August was this same fallback.
- So 1 ms is the floor any Linux or Android host sets for a high-speed UAC2
  device; upstream f_uac2 caps the interval at 4 for the same reason. Nothing
  on the Q can lengthen it, and with a packet every 1 ms C3 (target residency
  1100 µs) stays out of reach -- unless the Q stops taking the packets, which
  is the doze above.
- On the Q's side musb's Inventra DMA handles each packet with two interrupts
  (the endpoint's, then the DMA's). Its multi-packet mode 1 batches only
  fixed-size bulk transfers; the isochronous packets vary (192/196 B). PIO for
  that one endpoint would save the DMA interrupt but copy the packet through
  32-bit FIFO reads instead, which costs about the same: not pursued.
- The part that is still ours to decide is userspace: `nexusq-uac2-in` costs
  3.87 % of a core with the TV as host, mostly `nq-uac2-silence` and its
  `arecord`, kept running for the wake latency (the R0 latency budget in
  docs/2026-09-20-sleep-states-design.md).

The August closure in PLAN.md Step 6 and the comment in
`nexusq-usb-gadget.sh` now name the host as the cause (comment only, no
behaviour change).

### Fixed — healthd reports a mismatch or a static ring once, not every sample (device **r121**)

From reading the second soak (below, under r120):

- **`vdd_mismatch` is confirmed before it is recorded.** A single reading can
  straddle an OPP transition: `policy->cur` changes only after the clock and
  the regulator have both moved, so two equal frequency reads can bracket the
  next OPP's voltage. A mismatching reading is now taken again 50 ms later,
  and only a mismatch that is still there counts. That catches a real fault at
  any OPP, including a 1.2 GHz burst shorter than one 5 s sample (a first
  version that waited for two consecutive samples would have missed it; the
  fleet-safety review caught that). It works for `--once` too, and costs
  nothing while the voltage is right. The event is written once per run of
  mismatching samples.
- **`led_static` once per static stretch**, after 5 minutes, instead of every
  5 minutes: an idle day logged ~190 of them.
- **`led_frozen` once per distress episode**, instead of every 5 s for as long
  as nexusqd hangs; the header of that block already promised "never every
  sample".
- `userspace/nq-healthd/tests/test_judgements.c`: the soak's racing sample,
  alternating races, a held mismatch, a day-long static frame, a hang, and a
  hang that clears and returns; the VDD readers are injected, so the test
  plays both transition races, a held undervolt and a 1.2 GHz one. Six
  mutations were each seen failing: no re-check, the re-check ignored, no
  pause, a report every sample, the old every-60, a crit every sample.

### Added — a developer harness: `just check`, git hooks, agent rules (device **r121**, `nexusq-control` **r60**, `nexusq-mqtt` **r12**, `nexusq-btagent` **r7**, `nexusq-setupd` **r7**, `nexusq-kernel-ota` **r10**, `nexusq-rootfs-ab` **r6**)

The repo gets the standard harness (`/project-setup`, harness version 2):
`just check` is the fast lane (~25 s: formatters and linters, the app's
analyzer, the Python, C, Dart and host shell tests), `just ci` the full gate
(plus the docker shell suites, the ALSA integration test and the app builds).
lefthook runs the formatter and gitleaks before a commit, Conventional Commits
on the message and `just check` before a push. `AGENTS.md` holds the rules
every coding agent follows, `CLAUDE.md` the Claude Code hooks and agents
(new: `test-runner`, `fleet-safety-reviewer`), `docs/development.md` the
toolchain, lanes and troubleshooting. The guard hook refuses any write to the
`bootloader` or `xloader` partition outright, since `Bash(fastboot *)` is allowed.

**The seven revisions carry no behaviour change** — only the reformat below,
explicit exception chaining and shellcheck comments (device r121 also carries
the healthd fix above). They are bumped anyway
because `docker-build.sh` rebuilds every OTA package with `--force`: the new
bytes would otherwise ship under the old revision, and `apk upgrade
--available` (the app's System update) would reinstall them on units that
report "up to date". Owed on the device: a full build, `apk upgrade` on the
Prague Q (device r120 → r121 runs `.post-upgrade`), the full diagnostic sweep.

- **One-off reformat**: all Python with ruff (120 columns, target py39), all
  Dart with `dart format` (tall style), Kotlin with ktlint. The Python is
  AST-identical apart from lint fixes: 36 protocol errors raised inside an
  `except` now chain explicitly (`raise … from e` / `from None`; the reply
  text is unchanged), unused imports and variables are gone.
- **Found by the new checks**: `scripts/build-kernel-boot.sh` wrote its
  pmbootstrap config through an unquoted heredoc whose comment held
  backticks, so every kernel-only build ran `systemd = default` as a command.
  `docker-build.sh` run on the host found nothing at `/src`, built nothing and
  exited 0; it now refuses with the right `docker run`, and README and
  `.release.yml` show that command instead of `./docker-build.sh`.
- **Two red test suites made honest**: `test_oomd_off.sh` failed because its
  `printf … | grep -q` check SIGPIPEd under `pipefail` on the large APKBUILD
  (the same helper is fixed in four more suites), and `test_identity_carry.sh`
  compared GNU `stat -f` output, which prints free-block counts on Linux.
  On the Mac, `test-verify-ota-parity.sh` never ran: it used `mapfile`,
  which macOS's bash 3.2 lacks; it reads with `while read` now.
- **The C tests run on the Mac too**: the daemons use Linux APIs
  (`SOCK_CLOEXEC`), so off Linux `tools/dev/test-c.sh` builds them in an
  Alpine image — the device's musl — instead of with Apple clang.
- **New tripwires** (`tests/test_aports.py`): every kernel patch is in
  `source=`, every file next to an APKBUILD is in its `source=`, and the
  nq-healthd the device ships is byte-identical to the one the C tests test.
- A host-built x86-64 `userspace/nq-healthd/nq-healthd` and the personal
  `.claude/settings.local.json` are no longer tracked (its permissions moved
  to `.claude/settings.json`).

### Changed — everything the app sets survives a flash (device **r120**, `nexusq-control` **r59**)

Petr, 2026-09-28: "všechno co je v appce za settings by mělo jít do
persistant". An audit of every setting the app changes on the Q found four
still outside the persist store:

- **The visualisation was not saved at all.** It is now `scene.json`,
  written after nexusqd has taken it and re-sent at boot
  (`scene_restore_thread`). A new bridge reports it from the file. Until now
  a reboot lost it, and a restart of the bridge alone made the app and Home
  Assistant show Waveform over another scene.
- **The volume and mute, per output**, in `volume.json`.
  - PulseAudio keeps them across a reboot, but on the rootfs and in files
    named by the machine-id. The image ships no `/etc/machine-id` (checked in
    the r109 rootfs), so a flash generates a new one, and PulseAudio would not
    find the old files even in the store.
  - The bridge notes each change from any front end: the app, the knob, a
    player through `nexusq_vol`, Home Assistant.
  - A drag is one write, at most every 2 s (`VolumeStore`, a `threading.Timer`).
  - The saved value is put back when the bridge first sees an output's sink.
    On a normal reboot the sink already agrees and nothing is written to it.
  - Nothing is noted for an output before that. pa_watch_thread's first
    reading can come before `_boot_output`, and after a flash it is
    PulseAudio's default, which would overwrite the saved value just before
    it is restored.
  - Mute now survives a bridge restart too. Before, the switch to the speaker
    at every start unmuted it.
- **The output**, in `output.json`. Boot goes to the saved output when it is
  available (HDMI: a sink that takes audio on the cable, `_list_outputs`'s
  rule), else the speaker. Only the user's `setOutput` is saved; a boot
  fallback (the TV off) keeps the choice.
- **The diagnostics mode** (`/var/lib/nexusq/diagnostics.json`, read by the
  launchers as uid 10000). `diag_write` replaced the path with `os.replace`;
  it now writes through the link and keeps the fsync and 0644.

**Device package r120:**
- links `scene.json`, `output.json` and `volume.json` in `/etc/nexusq`, and
  `/var/lib/nexusq/diagnostics.json`, into `persist/settings/`;
- the `.pre-upgrade` moves a plain diagnostics file (and any hand-placed new
  one) into the store, keeping 0644;
- `verify-rootfs.sh` section 11 checks all nine setting links.

**On the Prague Q since 2026-09-28 23:28:** installed from apks, not hand-placed:
- fleet-signed (`pmos@local-6a42e957`, verified against
  `pmos/ota-signing-key.rsa.pub`), built on omarchy from 0529c43 in a fresh
  `nexusq-workdir`, in `output/ota-r120/`;
- `apk add`: device r120, control r59, mqtt r11, kernel-ota r9, with no
  `.apk-new`.

After a reboot the full diag passed (`nq-captures/20260928-233959`):
- the links, and `volume.json` = the sink's 28 %;
- the LED fingerprint live;
- no musb card in PulseAudio, and alsaloop opened at the first try;
- the HA selects;
- no failed units, and dmesg err/warn empty.

The unit has no Bluetooth bonds, since at least 2026-09-27 and not from this
build.

**The second soak** (Prague Q, r120 / control r59 / mqtt r11, one boot from
2026-09-28 23:29; `nq-captures/20260929-225353/`). It was idle from 23:48 until
the TV box's app connected at 20:21 the next evening, but it was read at 22:53,
and health.jsonl held only 09:30 onwards. The window is therefore 09:30–20:21,
10.8 h of daytime idle; the night itself is gone.

- **Retention shrank.** A row carries ~790 bytes since r120 (the LED fields),
  so the two 4 MB files hold ~13.4 h, not the 18.7 h of r119. Read a soak
  within ~13 h of its start.
- **Whole box: busy 4.98 % of both cores, 129 forks/min, 2983 interrupts/s,
  C3 15.2 % of idle** (first soak: 4.10 %, 95, 862, 72.6 %). 350 MHz is 98 % of
  the samples, 1.2 GHz is reached (24 samples), peak 71.0 °C, average 55.5 °C.
- **The difference is the TV as the USB audio host.** The TV keeps the UAC2
  stream running, so the gadget's two musb interrupts fire 1001/s each; omarchy,
  the host in the first soak, let it idle. That is +2000 interrupts/s, and a
  wakeup every millisecond also keeps cpuidle out of C3 (83 % of idle in C1).
  `nexusq-uac2-in` costs 3.87 % of a core (3.17 % with omarchy). The other
  services match the first soak: user.slice 5.82 %, system.slice 2.08 %,
  nexusqd 0.93 % at 20.01 renders/s, roon + roon-idle 1.75 %, mqtt 0.23 %,
  nq-healthd 0.14 %; nexusq-control stays under the list's cut-off.
- **The r120/r59 code costs nothing at idle.** nexusq-control logged nothing
  in the window, and `volume.json` was last written at 20:22, by the TV box's
  change after the window.
- **The LED ring:** its frame did not change for ~15.8 h with nexusqd healthy,
  so healthd reported `led_static` (info) every 5 minutes and never
  `led_frozen`. That is the design, but 190 info events a day is noise in
  events.jsonl.
- **Ambient:** switched off on 2026-09-28 22:32 (`brightness.json`: max 151).
  Off, the scheduler sleeps its 1800 s cap, so the model is 2 wakes an hour;
  the counter shows 21 in 10.8 h (1.94/h). `tap_fixes` is 0.
- **One `vdd_mismatch` at 01:35 (outside the retained window):** 1.025 V at
  700 MHz. Every retained sample matches its OPP. It is a sampling race, not an
  undervolt. healthd reads `scaling_cur_freq`, the regulator, then the
  frequency again, and judges only when the two frequencies agree. But
  `policy->cur` changes only at the end of a transition, after both the clock
  and the regulator have moved. A step down lowers the voltage while both reads
  still say 700 MHz. The earlier boots' opposite reports (1.203 V at 350 MHz)
  are the same race on the way up. Fixed in device r121: a mismatching reading
  is taken again 50 ms later before it counts.

Already in the store before this: the name and room, theme, ring and
schedule, brightness and ambient, EQ and presets, MQTT, the source toggles,
WiFi, Bluetooth bonds and Roon. The HDMI desktop switch stays out: it starts
or stops the desktop for now, and off is the appliance's default.

**Tests:**
- `test_settings_persist.py` +19: each file written through its link, boot
  restore of the output and the volume, fallback, debounce, garbage. Eight
  mutations were each seen failing: scene not saved, output not saved, boot
  ignoring it, no restore, noting before the restore, the knob not noted,
  `diag_write` replacing the link, and every note writing. Bridge suite
  323/323.
- `test_persist.sh` section 12 (+7): four mutations of the `.pre-upgrade`
  seen failing.
- **On omarchy the harness's loop devices are grabbed by the desktop's
  `udiskie --automount`**, which mounts each under `/run/media/…` on the
  host. The devices stay attached after the container exits, the next run's
  `nq-persist` finds the stale `nq-persist`-labelled image, and four
  flash-scenario checks fail on an unchanged HEAD as well (71/75, twice).
  Free them with `udisksctl unmount -b /dev/loopN` (they autoclear). Making
  udiskie ignore loop devices is Petr's desktop decision.

### Added — the light theme and the visualisation in Home Assistant (`nexusq-mqtt` **r11**)

Petr, 2026-09-28, after testing the rest in Home Assistant: the theme and the
visualisation belong there too, so automations can pick them.

- Two `select` entities on the Q's device, **LED ring theme** and **LED ring
  visualization**.
  - Their options are the bridge's own lists (`listThemes` / `listScenes`), shown
    by label (Blue, Warm, … / Waveform, Solid Wave, …). HA can therefore never
    offer something the Q lacks.
  - A command is `setTheme` / `setScene`, the app's methods. It accepts a label,
    or the bridge's name typed into an automation; anything else maps to
    nothing.
  - `themeChanged` / `sceneChanged` push a choice made in the app into the
    retained `ring/state` at once.
- The lists are fetched once per bridge connection, on the ring's worker
  thread. The first version fetched them on the shared BridgeFeed thread, and
  the volume tests caught the cost: a bridge that is slow to answer held up the
  volume's state as well. Without the lists there are no selects.
- Tests (`tests/test_ring_ha.py`, +9):
  - the command mapping and the state payload;
  - discovery with and without the lists;
  - the whole path against the fake bridge on a real TCP socket: HA → bridge
    → echo, and a change made in the app → HA.

  Five mutations were each seen failing: the app's event ignored, any text
  passed through, lists never fetched, commands not routed, the theme missing
  from the state. Suite 119/119.
- **The test suite aborted at interpreter exit** (four SIGABRT cores,
  2026-09-28 22:35–22:38, diagnosed by a crash-diagnosis session): CPython's
  `_enter_buffered_busy` with 29 threads parked.
  - The HA link tests stopped their threads by setting the module-level
    `_shutdown` for 50 ms and clearing it again. No thread saw it:
    - the worker polls once a second;
    - the listener sits in `recv()`, and by the time it returned the test's
      port patch had been undone.
  - So every test left a worker and a listener behind, the listener
    reconnecting forever to the **real** bridge port on localhost. One of them
    printing at exit aborted the run.
  - Now every worker and listener has its own `stop` Event, defaulting to the
    process's `_STOP`, which SIGTERM sets. Each has a `close()` that wakes it
    at once; `BridgeFeed.close()` shuts its socket down, so a quiet `recv()`
    returns, and the retry wait is `stop.wait()`.
  - The tests close and **join** their threads before the patches are undone
    and fail on any thread that survives. The fake bridge's accept thread is
    woken by `shutdown()`, since `close()` alone does not wake `accept()` on
    Linux.
  - New tests: `close()` ends both threads on a quiet bridge and during the
    retry wait. Each was seen failing, with the socket left open and with
    `time.sleep` in the retry wait.
  - Result: 121/121 in eight consecutive runs, no abort, no connection
    attempt to the real port, and 0 threads alive after the suite (14 before
    the accept fix).
- On the Prague Q since 2026-09-28 evening, hand-placed; r10 was kept as
  `/root/nexusq-mqtt.r10`. On the broker, both select configs are retained
  with the bridge's options, and `ring/state` carries `theme` / `scene`.
  Petr sees both entities in Home Assistant.
- **Verified by Petr in Home Assistant, 2026-09-28** (Prague Q), before this
  change: the Volume number, and the LED ring's on/off (nexusq-mqtt r9/r10,
  whose entries above still say "not yet run against the real broker").

### Added — the connection chime: the Q greets whatever takes it (`nexusq-control` **r59**)

Petr, 2026-09-28: when something connects, the Q should make a sound. It uses
the stock Nexus Q's own chime, `polaris.ogg`. That file is HubBroker's
"pairing complete" sound (`BluetoothPairingMonitor2`, `mCompletionSoundId`),
2.4 s long. It is Google's; Petr decided to ship it publicly.

- **When:**
  - **Spotify** — librespot's `session_connected`, which `nexusq-onevent` now
    forwards. librespot 0.8.0 emits it from `handle_activate()` only (checked
    in `connect/src/spirc.rs`): on a transfer, a Play, an Activate, or a
    context load while inactive. Those all mean a client made the Q its
    active device. It is not emitted when librespot re-authenticates on its
    own; the journal shows that happening after a session ends (2026-09-28
    00:05) and on dealer resets, and a chime there would sound at midnight.
  - **Bluetooth** — a `bluez_card.*` appearing in PulseAudio (`pactl
    subscribe` "'new' on card"), i.e. a phone connecting for A2DP.
  - **AirPlay and Roon** announce no connection; all the Q sees is their
    audio starting (shairport's sink-input, `roon_in` running) and stopping,
    and a pause stops it too. So a start chimes only after 10 min
    (`CHIME_GAP_S`) without that source.
  - A source already running when the bridge starts is a restart, not a
    connection, and stays quiet. So do cards that exist when the watcher
    subscribes.
- **How loud:** `paplay` into the default sink, so the chime follows the Q's
  volume and is silent when muted. With flat-volumes off (checked on the
  unit) it can never raise the sink.
  - The first version played at 100 % of the sink. In Petr's first listening
    test (Spotify connect, sink at 30 %) it was "děsně nahlas": a bright bell
    out of silence, peaking at −4.4 dBFS (mean −19.2 dB).
  - Stock is no guide here. It played the chime at 1.0 on Android's separate
    system-sound volume, not the music's.
  - The chime now sits `CHIME_DB` = **−15 dB** under the sink: `paplay
    --volume=36854`, because PulseAudio's software volume is cubic
    (`pa_volume_from_db`, never a boost). `NEXUSQ_CHIME_DB` tunes it without
    a release.
  - Seen failing with the attenuation removed.
- One chime at a time. A duplicate from the same source within 10 s is
  dropped.
- Packaging: `sounds/polaris.ogg` →
  `/usr/share/nexusq-control/polaris.ogg`, staged by `docker-build.sh`;
  `verify-rootfs.sh` requires it.
- Tests `tests/test_chime.py` (23) cover:
  - the rules;
  - `paplay` and the overlap guard;
  - the wiring of all four sources;
  - the hook script against a real socket.

  Eight mutations were each seen failing: no gap, no dedupe, no start grace,
  overlap allowed, AirPlay or Roon unwired, any card chiming, and the hook
  dropping `session_connected`. The existing tests' fake bridges carry an
  inert `Chime`. Suite 303/303.
- Not yet on a unit; the listening test is Petr's.

### Changed — the app's home screen has one LIGHTS category (app, unreleased)

Petr, 2026-09-28: everything that decides what the LED ring shows belongs
together. The four separate sections (BRIGHTNESS, LED RING, LIGHT THEME,
VISUALIZATION) are now one LIGHTS category, in this order: LED ring,
schedule, brightness, ambient brightness, light theme, visualisation.

- The ring switch comes first because it overrides everything below it.
- The ring controls lost their grey card and sit flat on the page, aligned
  with the ambient switch.
- The slider and the two pickers get a white row label, the same as the
  switches, so they read as rows of the category rather than as categories
  of their own.
- `lib/widgets/lights_section.dart`. The ring and ambient rows still appear
  only when the bridge reports them.
- `test/lights_section_test.dart` covers the order, no grey background, and
  a pre-ring bridge. The order check was seen failing with the ring moved
  under brightness, and the background check with the card put back.
- Full suite 191/191 and `flutter analyze` clean on Flutter 3.47.5.

### Fixed — PulseAudio no longer takes the USB Audio input's card at boot (device **r120**)

The known issue from 2026-09-19 happened again after the 2026-09-28 17:00
reboot. PulseAudio's module-udev-detect loaded `module-alsa-card` on the UAC2
gadget card. The result was a source,
`alsa_input.platform-musb-hdrc.0.auto.stereo-fallback`, that nothing reads.
nexusq-uac2-in's first `alsaloop` then failed to open `hw:UAC2Gadget` with
`Resource busy`, and USB Audio came up ~6 s late. It healed only when PA's
suspend-on-idle released the card. Any client that un-suspended that source
would have taken the gadget from `alsaloop` for good.

- `91-pulseaudio-hdmi-ignore.rules` gets a fourth `PULSE_IGNORE`, for any
  sound card whose parent is the configfs gadget (`SUBSYSTEMS=="gadget"`).
  It is the only USB gadget on the board, so the rule depends on no card
  index or instance name. HDMI, Loopback and RoonLoop are unchanged; the
  file's name is historical.
- Nothing refers to PA's gadget source: the input reaches PA only through
  the aloop hop (`usb_in`).
- `verify-rootfs.sh` section 10 checks the rule. The r119 file fails it.
- On the Prague Q: `udevadm test` tags only UAC2Gadget besides the three
  cards it already tagged; the speaker and S/PDIF stay PA's. After a reboot:
  - PA holds only the tas5713 and S/PDIF cards;
  - `alsaloop` opened `hw:4` at the first try at 36 s, with no `Resource
    busy` in the boot's journal;
  - it parked 12 s later with no host streaming, as designed.

### Fixed — health.jsonl could not see the LED ring move, since the C rewrite (device **r120**)

Found by the full diag after the gadget move (2026-09-28). The live frame
changed three times in a second, while `led_sum` was 0 in all 9 427 samples
of the previous boot and `led_changed` had been set once.

- **nq-healthd looked for the frame in two places that do not exist:**
  - `/sys/class/leds/steelhead:rgb:ring/device/frame` — the driver registers
    `steelhead:rgb:ring-0` … `ring-N` and `steelhead:rgb:mute`
    (patch 0005), never a bare `ring`;
  - `/sys/devices/platform/steelhead-avr/frame` — the AVR is an i2c device
    (`1-0020`), not a platform one.

  The shell daemon it replaced in r77 globbed `/sys/bus/i2c/devices/*/frame`,
  which worked.
- **What that broke:**
  - `led_static` (info) fired on every idle stretch, breathing or not, and
    `nq-collect` reported a breathing ring as "screensaver/blanked";
  - the `led_frozen` crit and nexusq-mqtt's `led_stalled` rested on nexusqd's
    own liveness alone. They still work, but the frame half of the check was
    blind;
  - `nq-opp-study.sh`'s "wait for a blanked ring" gate always passed at once.
- `find_frame_attr()` now resolves the frame through the LED class device
  (`ring-0/device/frame`), which follows the AVR wherever the bus numbers it,
  and falls back to scanning the i2c devices, as the shell did. With neither,
  it says so in the journal once, instead of reporting a silent 0.
  - Reading the attribute is a `memcpy` from the driver's committed frame
    (patch 0029), with no i2c transfer, so it costs nothing at idle.
  - The consumers need no change. `led_stalled` still requires nexusqd's
    distress signal, so a ring that is dark on purpose (the schedule, `dark`)
    raises no alarm; it only reads `led_static`, which is now true.
- Test `tests/test_led_frame.c`, against a fixture sysfs shaped like the
  unit's. It covers:
  - the class device path;
  - the i2c scan without it;
  - nothing found under the old name;
  - the hash moving when pixels move at the same sum.

  Seen failing with the old LED name and with the scan removed.
- On the Prague Q, built for armv7 (Alpine edge, GCC 15.2) and swapped in
  live (r119 binary kept as `/root/nq-healthd.r119`). The first samples read
  `led_sum` 1216 ↔ 7136, `led_changed` 1 and `led_stall` 0: the breathing
  theme, seen for the first time since r77.

### Changed — the USB-net gadget moved to 172.16.43.1 (device **r120** · `nexusq-kernel-ota` **r9**)

On 2026-09-28 Petr's Lumia 1020 and the Prague Q were both on omarchy over
USB. Both device ends were `172.16.42.1`, postmarketOS's gadget default, and
the host end was `.2` on both interfaces. The route sent `172.16.42.1` to the
Q (metric 100 against 103), so the Lumia's tooling could not reach the Lumia;
`ssh -o BindInterface` only picks the source address. Its pinned host key
refused the Q, so nothing wrong ran. Petr agreed to move the Q.

- **`/etc/unudhcpd.conf` is the one place the address lives**:
  `UNUDHCPD_SERVER=172.16.43.1`, `UNUDHCPD_CLIENT=172.16.43.2`.
  - postmarketOS's `unudhcpd@usb0` already reads that file as its
    `EnvironmentFile`, which overrides the unit's built-in `172.16.42.x`.
  - `nexusq-usb-gadget.sh` sources it for its own address, so the address the
    Q takes and the one it hands the host cannot disagree.
  - The script flushes the old IPv4 address first, so a re-run after a change
    leaves nothing behind.
- The initramfs gadget (`scripts/initramfs/nq-gadget.sh`) moved too. It comes
  up only when A/B boot fails or in the rescue image, which is exactly when the
  wrong device answering would hurt most. It has no DHCP; the host takes `.2`
  by hand. The nq-kernel-ota rescue text says so (r9).
- **Host side:**
  - `nqctl` defaults to `.43`, derives the NAT subnet from the address, and
    finds the host interface by the gadget's fixed MAC `02:1a:11:00:00:02`
    instead of the first `enx*`. On omarchy the interface is `enp0s20f0u6` and
    the old lookup found nothing; with the Lumia attached it could have found
    the Lumia's.
  - `install-gadget-rndis.ps1` picks the Windows adapter by the same MAC.
  - INSTALL.md §4 gives an NM profile bound to it with `ipv4.never-default`.
- `verify-rootfs.sh` **section 10** fails an image whose `unudhcpd.conf` is
  missing or not `.43`, or whose gadget script hardcodes an address. Each of
  those three was seen failing.
- On the Prague Q since 16:55 CEST: the files were placed by hand from this
  tree and the address switched live over WiFi. Then a reboot: the gadget came
  up on `172.16.43.1` on its own, `unudhcpd` served `.43.2`, and nothing
  answers on `172.16.42.1`. The host key is the same (verified against the
  WiFi path before it was trusted under the new address).

### Fixed — the LED ring showed no visualisation while music played (device **r118**, `nexusq-control` **r56**)

Prague Q, 2026-09-27, during the first listening test of the one-volume
build: Spotify played through the speaker and the ring stayed on its theme.
PulseAudio's default source was **`usb_in`**. The ring's tap is
`arecord -D pulse`, which records the default source, so it was recording an
idle USB input.

- **The cause** is postmarketOS's `/etc/pulse/default.pa.d/postmarketos.pa`,
  which loads `module-switch-on-connect`. That is a phone's convenience: every
  newly appeared sink or source becomes the default, and existing streams move
  onto it. `nexusq-uac2-in` loads `usb_in` after the bridge set the speaker's
  monitor at boot, so `usb_in` took the default and the tap moved with it.
  Roon starting (`roon_in`) or USB audio being re-armed does the same at any
  later time. It is the module that stole the two loopbacks on 2026-09-01. That
  fix pinned the loopbacks (`source_dont_move=true`) but left the module
  loaded, so the tap, which has to follow the default, stayed exposed.
- **device r118** ships `zz-nexusq-no-switch-on-connect.pa`, which unloads the
  module. On the Q nothing appears that should win that way: the bridge
  switches the outputs (and loads the HDMI sink itself), and the sources that
  come and go are our own loopback inputs. The file is unloaded, not given a
  `blacklist=`, because a list of today's two sources would let the next input
  steal the tap the same way. The `zz-` prefix is load-bearing: PulseAudio
  includes the directory in name order, and with an `aa-` name the module was
  loaded again after it.
- **The bridge keeps the invariant** (`Bridge._reconcile_source`): the default
  source is the monitor of PulseAudio's default sink. It checks when
  `pa_watch_thread` subscribes and on every `change` on the server, and puts
  the source back if it drifted. That also covers PulseAudio's own
  `module-default-device-restore`, which at start restores whatever default it
  saved last (`usb_in` on that unit). The check follows the default **sink**
  rather than `state.output`, because `_set_output` sets the default sink
  first and the state last: a server event in between must not steer the tap
  back to the output being left.
- Tests:
  - `tests/test_switch_on_connect_off.sh`: the drop-in through a real
    PulseAudio 17 (Alpine edge) beside a stand-in `postmarketos.pa`. The
    control run without it must still find the module loaded. Seen failing
    with the file renamed `aa-`.
  - nexusq-control `tests/test_tap_source.py` (6): each part of the reconcile
    was reverted on its own and seen failing, including the one that follows
    the output state instead of the default sink.
- On the unit, the default source was put back by hand at 23:49. The tap
  moved to the speaker's monitor, the pinned loopbacks stayed on
  `usb_in`/`roon_in`, and Petr confirmed the visualisation was back.

### Added — health.jsonl says what the idle box spends, per service (device **r119**, `nexusq-control` **r58**)

Petr, 2026-09-28: measure overnight how often the ambient scheduler really
wakes, and whether today's new code costs anything at idle, with the
diagnostic tools we already have, adding whatever metric they lack. They
lacked all of it. health.jsonl had residency (OPP, C-states), temperature and
liveness, but nothing about what the CPU was spent on.

- **nq-healthd** appends these fields; the schema only grows:
  - `busy_ms`, `forks` and `irqs` per 5 s interval, from `/proc/stat`. Forks
    catch processes that live for milliseconds and exist in no snapshot (how
    the WiFi watchdog's cost hid until 2026-09-26). Interrupts are the wakeup
    proxy.
  - `unit_us`, the CPU of 18 services and the two slices from each cgroup's
    `cpu.stat`. That includes the children a unit waited for, so the bridge's
    `pactl` calls land on the bridge. It is written **once a minute** (every
    12th sample, as the delta over that minute): ~500 bytes on every sample
    would rotate the 4 MB log twice a night and lose the start of an
    overnight window.
  - `nq_renders` and `nq_ctl`, nexusqd's own cumulative counters, asked once
    a minute with `debug`. Every question wakes nexusqd, and at idle it
    draws once a second.
  - `ambient_wakes` and `tap_fixes`, which nexusq-control r58 counts in its
    RuntimeDirectory (`/run/nexusq-control/stats`, tmpfs, rewritten
    atomically on each change; `ControlStats`).
- **nq-collect** fetches `health.jsonl.1` before `health.jsonl`, so a window
  across a rotation is whole.
- **nq-health-report**:
  - takes `--since`/`--until`, to cut the ssh sessions at either end out of
    a soak;
  - reports busy % of both cores, forks/min and interrupts/s;
  - lists the top services in % of one core;
  - reports nexusqd renders/s and commands/min, and the ambient wakes per
    hour;
  - warns when audio flowed in the window (librespot, shairport or
    PulseAudio ≥ 2 % of a core), because that window is not an idle
    measurement;
  - counts a cumulative counter across a daemon restart in both of its
    lives.
- Tests:
  - `userspace/nq-healthd/tests/test_accounting.c`, against a fixture
    `/proc/stat`, a cgroup tree and a fake nexusqd. First sample and reset are
    gaps, a stopped unit is absent rather than 0, and only ` ctl=` is parsed.
    Four mutations seen failing.
  - `scripts/diag/tests/test_health_report_accounting.py` (7): three
    mutations seen failing.
  - nexusq-control `test_control_stats.py` (3) and the wake and fix counting
    in `test_ambient.py` / `test_tap_source.py`: three mutations seen failing.
- **The overnight soak** (Prague Q, device r119 · control r58 · nexusqd r24,
  one boot, nothing playing; `nq-captures/20260928-163605/`). The soak started
  at 01:06 CEST, but it was read at 16:36, and by then rotation had dropped
  everything before 03:53 CEST. The two files hold about 18.7 h: one 4 MB log
  lasts ~9.3 h at the new schema. The window is 03:54–16:01, 12.1 h. It ends at
  the first ssh session of the day:
  - **Ambient wakes: 176, and the model predicts 176.** The same `Brightness`
    code, walked from the bridge's start (01:05:18) with the unit's maximum
    (208), gives the same count, hour by hour: 04:2 · 05:7 · 06:105 · 07:46,
    then 2 an hour. The counter's total since start is 184 and the model's is
    183. `tap_fixes` is 0.
  - **Busy 4.10 % of both cores**, 95 forks/min, 862 interrupts/s. C3 is
    72.6 % of idle, C2 1.6 %, and 350 MHz 98 % of the samples. The peak was
    73.2 °C and the average 51.7 °C.
  - **By service, in % of one core:**

    | service | % of one core |
    |---|---|
    | user.slice | 5.30 |
    | nexusq-uac2-in | 3.17 |
    | system.slice | 2.18 |
    | roon | 0.99 |
    | nexusqd | 0.89 |
    | nexusq-roon-idle | 0.87 |
    | nexusq-mqtt | 0.25 |
    | avahi | 0.18 |
    | pulseaudio | 0.17 |
    | nexusq-control | ~0.09 |

    The two slices add up to 3.74 % of both cores, so the kernel and IRQs
    outside any cgroup take ~0.36 %.
  - **Why Prague is double the cottage's 2.1 %**
    (docs/2026-09-26-idle-audit-five-pollers.md) is almost entirely **USB
    audio**. It is off by default and on in Prague: `nexusq-uac2-in` alone is
    3.15 % of a core in every hour of the window. A 60 s per-thread read split
    it into:
    - `nq-uac2-silence`'s python, ~1.07 %;
    - its `arecord` on the aloop, ~0.38 %;
    - the supervisor shell, ~0.15 %;
    - the rest, in children that exit before any snapshot: the loop's
      `sleep 3` and its periodic `amixer`/`pactl` probes.

    Both of those costs are deliberate trade-offs, measured and documented in
    the script (`nexusq-uac2-in`, the `pactl` and `amixer cget` notes). RoonBridge
    (`roon` + `nexusq-roon-idle`, ~1.9 %) and the breathing theme (nexusqd,
    20.05 renders/s = its cadence, 5.25 commands/min) account for most of the
    remainder.
  - **nexusq-control** is at 0.09–0.10 % of a core in most hours. That is
    **not** "well under" the 0.1 % the old minute tick implied, because the
    scheduler was never the bridge's cost. A 60 s thread read shows 0 ticks
    in every thread of the bridge's python, so what remains is its short-lived
    children (`pactl`). The hours that read ~0.3 % are Home Assistant's 6-hourly
    update check (`apk update` as the bridge's child); see Known issues.

### Changed — ambient brightness wakes only when its level changes (`nexusq-control` **r57**)

Petr, 2026-09-28: checking the sun every minute is more than the job needs.
He first asked for every 30 minutes; that would have turned dusk into three
visible steps of ~50 levels, and fading each one over half an hour would keep
nexusqd rendering at 33 fps the whole time. So the scheduler now sleeps until
the level next changes.

- `Brightness._seconds_to_next_change` steps ahead a minute at a time, then
  bisects to one second. That cannot skip a change: the elevation moves under
  a quarter of a degree a minute, and only one way between noon and
  midnight. The sleep is capped at **30 min** (`AMBIENT_MAX_SLEEP_S`) as the
  safety net for a stepped clock.
- In Prague in September: **422 wakes a day instead of 1440**. The day and the
  night wake twice an hour; each twilight wakes once per level.
- The sleep is an `Event`, so a new maximum or the ambient switch wakes it at
  once.
- Measured on the Prague Q (Cortex-A9): a whole 30-minute scan costs 3.0 ms,
  and a step in twilight 0.7 ms.
- Restoring the level after a nexusqd restart, and noticing NTP having set
  the clock, moved to `Brightness.reassert()`. It runs on the LED ring's 30 s
  beat (`Ring(on_beat=)`), which already wakes the bridge.
- The scheduler's one-level steps are sent **without** a fade. nexusqd's
  levels are integers, so between two neighbours there is nothing to fade
  through, and a 2 s fade only rendered the same frame 66 times (~25 000
  renders a day). A larger step, after the cap or a stepped clock, still
  fades.
- Tests (`test_ambient.py` +6, `test_ring.py` +1):
  - the cap in day, night and with ambient off;
  - waking within a second of the next level;
  - a whole dusk walked the way `run()` walks it, never skipping a level and
    sending no one-level fade;
  - the wake on a setting;
  - the re-assert and its NTP wake;
  - the ring's beat.
  Each was seen failing under its own mutation.

### Changed — ambient brightness fades instead of jumping (`nexusqd` **r24**, `nexusq-control` **r56**)

Petr, 2026-09-27: switched on in the evening, ambient brightness jumped
straight to the night level. He wants a transition.

- **nexusqd** takes `brightness N [ms]` and runs the transition itself
  (`src/brightfade.c`). The renderer owns the frame timing, and at idle it
  draws once a second, so steps sent from the bridge would be visible.
  - The fade runs in perceived lightness (duty^(1/2.2)), eased with a
    smoothstep. A duty-linear 200 → 50 fade reads as a slow start and a drop
    at the end.
  - A new target in the middle of a fade starts from where the ring is, so
    switching back never jumps.
  - An unchanged target stays a no-op, so the minute re-assert neither wakes
    the renderer nor restarts a fade.
  - The first level after nexusqd starts is applied at once. The daemon starts
    at 255, and fading down from that on every boot would be a flash, not a
    transition.
  - While fading, the ring renders at 30 ms: at 20 fps the dark end of a fade
    shows as a staircase.
- **The bridge**:
  - switching ambient on or off fades over **3 s**;
  - a larger step of the scheduler fades over **2 s** (one-level steps go at
    once since r57, see above);
  - the brightness slider stays **immediate**, because the app sends it on
    every move of the finger.
  - A nexusqd older than r24 refuses the fade argument, and the level is then
    sent without one.
- Tests:
  - nexusqd `tests/test_brightfade.c` (8): the perceptual midpoint, eased ends,
    reversal, no-op re-assert and the immediate first level were each
    reverted in the code and seen failing;
  - `test_control.c`: the parser's new forms and limits;
  - `test_ambient.py` (+3): toggle fades, slider immediate, old-nexusqd
    fallback, each seen failing under mutation.

### Fixed — Home Assistant showed a made-up volume after every boot (`nexusq-control` **r55**)

Found on the Prague Q on 2026-09-27, in the first diagnostic sweep after the
one-volume install: HA's **Volume** said 50 while the sink, the bridge's
`getState` and the room were all at 30. It stayed wrong until the next real
volume change.

- **The cause, four steps.** The bridge starts before the user session's
  PulseAudio (23.9 s into that boot), could not read the sink, and seeded
  `state.volume` with a made-up `50`. nexusq-mqtt connected at ~35 s and read
  it. At 39.4 s `_boot_output` switched to the speaker and read the real 30
  into the state, but threw away the events `_set_output` returned. Its comment
  said "no clients yet", which stopped being true when nexusq-mqtt became a
  bridge client. `pa_watch_thread` then compared every sink event against a
  state that already said 30, so it never broadcast either. The app had the
  same problem whenever it connected in those first seconds, and it also missed
  the switch of output.
- **The level is `null` until it is read.** An event is a statement of the Q's
  volume, and 50 was a guess. nexusq-mqtt already treats a non-number as "not
  known" and keeps the entity `unavailable`, and the app keeps what it shows.
  `setOutput` does not emit a `volumeChanged` with a null level.
- **`pa_watch_thread` reconciles every time it subscribes**: at the first
  PulseAudio of a boot and after any PulseAudio restart. A change made while
  nobody was subscribed produces no event of its own. The read comes after the
  subscribe, so nothing can fall between the two. The per-event path and this
  one share `Bridge._reconcile_volume`.
- **`_boot_output` broadcasts** the `outputChanged` and `volumeChanged` that
  `_set_output` returns. It is now a method (it was a closure in `__init__`),
  so it can be tested.
- **`adjustVolume` and `toggleMute` never act on a guess.** They are relative:
  with the level unknown they read the sink, and while PulseAudio is down they
  answer `unavailable`.
- Tests: `tests/test_volume_reconcile.py` (12). It runs the real `__init__`
  with PulseAudio down, and runs `pa_watch_thread` through one subscribe with a
  stale client and no sink event. Each of the five parts of the fix was
  reverted on its own and the matching test went red. Suite 260 OK.
- Also seen in that boot, and not changed: two `nexusqd send failed` lines at
  23.9 s, because the bridge starts before nexusqd has created its socket. And
  Roon's first RAATServer connect was refused at 54.4 s; Roon retried after 2 s
  by itself.

### Added — one volume: Spotify, AirPlay, the app, the knob and Home Assistant move the same one (device **r117**, `nexusq-alsa-vol` **r1**, `nexusq-control` **r54**, `nexusq-mqtt` **r10**, app **1.25.0**)

The Q had two volumes in series for Spotify and AirPlay: the player's own
software attenuation, then the PulseAudio sink that the app, the knob and Home
Assistant move. The room heard their product, and the app showed only one
factor. It now has one: the sink.

- **`nexusq-alsa-vol`**, a new ALSA control plugin (`ctl.nexusq_vol`). It
  exposes the PulseAudio default sink as `Master` with an exact dB scale, which
  is what both players need before they drive a mixer. The stock `ctl_pulse`
  has none: librespot refuses to start on it, and shairport keeps its software
  volume. The control's integer is linear in amplitude over 2^30 steps, so its
  TLV is PulseAudio's own dB, and it follows the current default sink.
  Neither player is patched (the direction the 2026-09-23 investigation set).
- **librespot**: `--mixer alsa --alsa-mixer-device nexusq_vol
  --volume-ctrl cubic`. Spotify's N % is the app's N %.
  - Two traps in librespot 0.8.0's source shaped this. Without
    `--initial-volume` it sets the mixer to 50 % at every start, although its
    help says "the current volume". The launcher therefore passes the sink's
    current volume and refuses to start rather than guess one.
  - It also switches a mixer's mute switch on at every start. The control
    therefore has no switch, and mute stays the Q's.
  - librespot re-reads the mixer at every play, so the knob reaches Spotify
    then. The app also mirrors its own slider to Spotify's Web API on release.
- **shairport-sync**: `mixer_device = "nexusq_vol"`. The iPhone's slider
  spans the top 60 dB (10–100 %), and its half-way point is the app's 50 %.
  When the Q's volume moves during an AirPlay session, the bridge pushes the
  settled value back to the sender (MPRIS `SetVolume` → DACP). It uses the
  exact inverse of shairport's `vol2attn`, so the echo lands where the Q
  already is. Nothing is pushed below 10 %.
- **The bridge** takes `volume` only from the sink. The librespot hook no
  longer writes Spotify's software level into it.
- **Home Assistant** gets a **Volume** number and a **Mute** switch that call
  the app's methods. They share one bridge connection with the LED ring
  (`BridgeFeed`). The read-only Volume sensor is retired.
- The launchers share `/usr/lib/nexusq/nq-pulse.sh` (`wait_for_pulse`,
  `pulse_volume_percent`). librespot and shairport-sync now wait for
  PulseAudio as Roon does, since the control needs it when it opens.

Tests:
- `nexusq-alsa-vol/tests/run-integration.sh`: a real PulseAudio in Alpine,
  with librespot's mapping reproduced step for step (every percent both ways,
  no drift on the re-set, mute left alone, events, following the default sink);
- `test_nq_pulse.sh` (22);
- `test_airplay_volume.py` (10);
- `test_volume_ha.py` (8);
- `volume_spotify_mirror_test.dart` (4);
- `verify-rootfs.sh` section 9.

**Roon:** set the zone to *Fixed volume* in Roon (a Core setting), so Roon adds
no stage of its own. USB audio keeps the host's volume, as with any DAC.

### Added — update the Q from Home Assistant (`nexusq-mqtt` **r10**)

The Q's HA device gets a native **System update** entity and a **Check for
updates** button. They call the same bridge methods as the app's "Update
system" (`checkSystemUpdate`, `installSystemUpdate`), so the rules are the same:
the kernel is excluded, the bridge restarts the changed daemons, and it reboots
when libc or init changed.

- `in_progress` is set before apk starts and while the app installs.
- When a reboot follows, the entity says so and stays in progress until the
  rebooted unit publishes its new versions, 30 s after its start.
- `installed_version` is the device package's version. `latest_version` names
  the new one plus how many other packages move, and `release_summary` lists
  them.
- A check runs 30 s after start, every 6 h, and on the button, never on the
  telemetry tick.
- `tests/test_update_ha.py` (16 tests).

### Added — diagnostics mode: verbose device logs that switch themselves off (`nexusq-control` **r51**, device **r115**, app **1.25.0**)

`setDiagnostics {enabled, hours}` (PROTOCOL §16) turns the streaming services'
logging up for a set time, 24 h by default and at most 72. librespot runs with
`RUST_LOG=libmdns=info,librespot=debug` and shairport-sync with `-vv`. The mode
ends by itself; the state is a wall-clock `until` in
`/var/lib/nexusq/diagnostics.json`, read by the launchers through the new
`nq-diag` when a service starts.

A running service is restarted into the new mode **only when it is not
playing or holding a paused track**, so switching the mode on or off, or its
expiry at 3 a.m., never cuts a song off. Until then the service is listed as
`pending`. What mode a running service is in is read from its process (the
launcher exports `NEXUSQ_DIAG=1`), not remembered, so a bridge restart or a
reboot cannot leave the two disagreeing. A launcher still waiting for a WiFi
address is never restarted for it. `tests/test_diagnostics.py` (12 tests).
Home Assistant shows the mode as **Diagnostics mode** (nexusq-mqtt r8). In the
app it is **Developer → Device diagnostics (24 h)**, with the time left and a
note when a service will switch once its playback stops; it is hidden on a Q
whose bridge does not know the method.

The first use is the librespot 0.8.0 re-authentication loop (known issue
below): the next time it happens on a unit with the mode on, the journal has
the dealer websocket's side of it.

### Added — deep idle in Home Assistant and the app (`nexusq-mqtt` **r8**, app **1.25.0**)

The C-states now appear in Home Assistant next to the OPP residency:

- **Time in C1/C2/C3**: the share of wall time each CPU spent in each state
  over the same rolling hour, from the kernel's cumulative cpuidle counters.
  The rest is busy time. On the cottage Q at idle: C3 95 %, C1 2 %.
- **CPU latency limit**: the PM QoS limit, only while a driver holds one.
- **Deep idle blocked** (%) and the problem sensor **Deep idle**: ON when no
  deep state could run (none armed, or the QoS limit below every armed state's
  exit latency) in ≥ 90 % of the hour's samples. That is the rule
  `nq-health-report` applies to a capture. A short block is ordinary (the BT
  UART pins 170 µs while it streams), and no verdict is given until the window
  spans 10 min.

The app's Health panel shows the same as **Idle depth** (C1/C2/C3 and busy
time, the latency limit, the blocked share) and lists "Deep idle is blocked"
among its problems when the device's verdict says so.

`collect()` now carries its rolling histories in one `Windows` object. 69
tests.

### Added — every unit its own WiFi MAC and BT address, from one generic boot image (`nexusq-kernel-ota` **r8**)

Both addresses live in the DTB appended to the boot image, and the DTS carries
one unit's: the Prague Q's factory values. The hardware reports no address of
its own. Stock received them on the bootloader cmdline, which
`CONFIG_CMDLINE_FORCE` discards. So every other unit got its identity as a hand
byte-patch at flash time, and **every unit flashed from a public release came
up as the Prague Q on both radios**.

`nq-kernel-ota personalize` runs on every boot (`nexusq-identity.service`). It
settles the unit's identity, in this order:

1. the persist store's record (`identity/radio`), so a full flash comes back as
   itself;
2. otherwise, what the boot slot carries if that is not the image's generic
   identity (the cottage Q keeps its own; no unit is renamed);
3. otherwise, the generic identity, but only on the unit it belongs to (the
   Prague Q, recognised by its eMMC CID);
4. otherwise, an identity derived from the **eMMC CID**, the one unique
   identifier the OS can read: Google's OUI plus three bytes of
   `sha256("nexusq/<wifi|bt>/emmc-cid/<cid>")`.

The result is recorded in the store. If the boot slot says otherwise, the
slot's own image is split into kernel, DTB and header cmdline, the 12 identity
bytes are written, and it is repacked. `fdt_tool diffcheck` must find it equal
to the proven image except in those bytes and the header id (measured on the
cottage Q: a same-identity repack is byte-identical, a changed one differs in
exactly 26 bytes). It is then staged in the trial slot and booted once.
Autopromote promotes it only when the **running** kernel reports the staged
identity (a new pending-marker field). For such a trial, autopromote skips the
network part of its health gate: the kernel is identical, and a freshly flashed
unit has no network until it is set up. `tests/test_personalize.sh` (27 checks)
covers the rules, all five situations and the gate. The hand patch in
`docs/2026-08-28-per-unit-bt-wifi-identity.md` is no longer part of a flash.

### Fixed — boot waited 17–74 s for entropy (device **r114**)

`systemd-random-seed` loads the saved seed, then blocks until the kernel's CRNG
is initialised, and `sysinit.target` waits for it. This systemd build credits
the seed only when told to ("`$SYSTEMD_RANDOM_SEED_CREDIT` is not set, not
crediting entropy"), and the HS OMAP4460 offers the kernel no hardware RNG. So
the CRNG gathered entropy alone: `crng init done` came 17–74 s into boot across
the cottage Q's last ten boots, with `sysinit.target` 0.03 s after it every
time. A drop-in now sets `SYSTEMD_RANDOM_SEED_CREDIT=1`. That is the careful
mode: it credits only a seed that systemd itself marked creditable, never on a
first boot.

Two related guards:

- `verify-rootfs.sh` fails an image that carries a seed, which would be credited
  on every unit flashed from it.
- `nq-rootfs-ab populate` drops the seed from the slot it copies to, so two
  slots never credit the same one. It also drops the storage check's per-slot
  state.

### Fixed — Roon failed once at boot because PulseAudio was not up yet (device **r114**)

`roon.service` is `After=pulseaudio.service`, but that unit is `Type=simple`
(this PulseAudio build has no `sd_notify`), so "started" meant forked, not
listening. At boot `roon-nexusq`'s `pactl` calls met "Connection refused" and
the unit restarted. It now waits up to 30 s for `pactl info` to answer, as
`nexusq-uac2-in` always has (`tests/test_roon_waits_for_pulse.sh`).

### Fixed — a flash wiped the crash history (device **r114**)

`/var/lib/systemd/pstore`, where systemd-pstore archives every ramoops record,
is now the persist store's fifth bind mount (`var-lib-systemd-pstore.mount`,
ordered before systemd-pstore). A flash, the usual answer to a unit in trouble,
no longer deletes the only record of why it was in trouble.

### Fixed — the diagnostics reported faults that were not there (device **r114**, `nexusq-kernel-ota` **r8**)

- **healthd's `dmesg_err` read 5 on every clean boot.** "ramoops" contains
  "oops", and the kernel command line names ramoops and `panic=30`. "oops" and
  "panic" now match only as words, and the command-line record is skipped. A
  real "Internal error: Oops" or "Kernel panic" still counts, and the baseline
  is 0 (`tests/test_kmsg_count.c`).
- **nq-health-report called a clean reboot a "crash dump".** healthd's `pstore`
  now counts `dmesg-*` records only. The `console-ramoops-N` beside them is the
  previous boot's console tail, and every reboot leaves one.
- **`nq-kernel-ota reconcile` could not reconcile a kernel staged from a local
  apk.** `stage-apk` now keeps the apk until the package database agrees, and
  reconcile installs it when the repo does not carry that kernel yet. This
  happened with 6.18.48-r17 and was fixed by hand then.
  `tests/test_reconcile_verdict.sh` (9 checks) fails 3 against the old code.

### Added — every Q gets its A/B rootfs slots, from a flash or over the air (device **r112–r113**, `nexusq-rootfs-ab` **r3–r4**)

A/B rootfs (p13 "userdata" = slot A, p14 "userdata_b" = slot B, 6.57 GiB each)
lets a new rootfs go into the slot that is not running, be trial-booted, and fall
back. Until now exactly one unit had it: the Prague Q, repartitioned by hand
from a rescue shell on 2026-08-20. Every other unit carried the whole A/B
machinery with no slot B. That included the cottage Q and any Q flashed from a
GitHub release.

- **A fresh flash splits itself on its first boot.** `nexusq-resize-rootfs` now
  runs before it grows anything, while the ext4 in p13 is still only the
  image's size. It shortens p13 and adds p14 while slot A is mounted: sfdisk
  writes the table, and `resizepart`/`partx` update the kernel's view of it
  (BLKPG), since a disk with a mounted partition cannot be re-read. Once the
  kernel shows exactly the new sizes it formats slot B and grows slot A. If
  the kernel does not take the change, it grows nothing, so the ext4 can never
  run into slot B, and the next boot finishes the job. It only formats a
  slot B it created itself. The layout is computed, and on this eMMC it is the
  Prague split sector for sector. It also moves the backup GPT to the real end
  of the disk, which fixes B8 ("Alternate GPT is invalid") on every factory
  unit. Tested on a loop device carrying a factory GPT copied off a unit
  (`tests/test_ab_split.sh`, 25 checks), not yet on hardware.
- **The storage check runs after every OTA** (`nexusq-rootfs-ab` r4,
  `nq-rootfs-ab ensure`). The state every unit should be in is: split into
  slots A and B, with the root ext4 filling its slot. `ensure` gets a unit
  there from wherever it is, the safe way first:
  - it runs the same online check the boot runs (split while mounted if the
    ext4 is still small, then grow);
  - only if slot B is still missing because the ext4 already fills p13 does it
    take the offline split below.

  It runs from `nexusq-storage-check.timer`, which the package starts on
  install: 10 minutes later, then every 30. A run that finds everything in
  order records the apk database's generation (mtime and size), and later runs
  return after one stat until an OTA changes it. The check therefore costs
  nothing between updates and runs in full after every one. The first-boot
  unit, `nexusq-resize-rootfs.service`, also runs at every boot now instead of
  once; it is idempotent and costs two dumpe2fs header reads when there is
  nothing to do. `tests/test_ensure.sh` (16 checks) covers the gating.
- **A unit in the field splits itself over the air.** Its ext4 already fills
  p13, and ext4 cannot shrink while mounted. When nothing is playing, apk is
  idle and no kernel trial is pending, `nq-rootfs-ab split --auto`:
  - clears the Spotify and apk caches;
  - checks the ext4 will fit slot A with 1 GiB to spare (`ab_fits`: resize2fs's
    own minimum must fit, and the blocks actually used plus the reserve must
    fit);
  - builds a maintenance image on the unit from slot A's own kernel section
    (its own WiFi/BT identity) and its own e2fsck/resize2fs/sfdisk;
  - boots it once from the kernel trial slot (`nq-kernel-ota rescue`).

  `init-split` makes itself single-shot, then runs e2fsck, shrinks the ext4,
  checks it again, writes the same A/B table, records the result on p13 and
  reboots. The normal boot then formats slot B. A unit gets at most one
  automatic attempt per OTA (the attempt is recorded with the apk generation),
  so it can never loop through maintenance boots, yet every update still gets
  its chance. The failure paths leave a unit that boots: if the ext4
  does not fit, nothing changes; if the shrink fails, the table is untouched
  and the next boot grows the ext4 back over p13. The one thing no code can
  cover is losing power during the shrink, which is why the split waits for an
  idle unit and clears the caches first (fewer blocks to move).
  `tests/test_init_split.sh` (33 checks) runs the real init against the
  factory GPT copy, including the next boot, and verifies data survives by
  checksum.
- **On the cottage Q, over the air (2026-09-26):** the maintenance boot took
  40 s. The ext4 went from 3 447 168 to 1 723 520 blocks with 773 288 in use.
  The table came out identical to Prague's, `sfdisk -V` is clean and B8 is
  gone. The unit was offline about two minutes and came back as itself:
  identity, WiFi, persist store and MQTT, with no failed units. The first
  attempt had refused to split because r2 added its reserve to resize2fs's
  minimum (6.15 GiB) rather than to the blocks in use (5.4 GiB); r3 fixed the
  rule.
- `nq-rootfs-ab split [--auto] [--dry-run]`; `--dry-run` builds and sizes the
  image (7.55 MB of the 8 MiB slot on the cottage Q) without booting it or
  clearing anything. `nq-rootfs-ab status` shows the attempt and its result.

### Fixed — a fresh flash never grew its root (device **r113**); the release now proves the image first

**v1.19.0's image ships `nexusq-resize-rootfs` without an enable link.** A unit
freshly flashed from it boots with its root ext4 at the image's size (~2.7 GiB),
in a 13 GiB partition, and stays that way; from r112 on it would also never
split into A/B. The unit relied on the `95-nexusq` preset alone, and the
preset's own header says preset-all leaves local (`/etc`) units alone. Every
other local unit in the package ships a static `*.wants` link; this one did not.
Units in the field were never affected: the apk trigger's per-unit preset
enabled it on each upgrade, which is why nothing looked wrong. r113 ships
`sysinit.target.wants/nexusq-resize-rootfs.service`. A unit flashed with v1.19.0
gets the link with its next system update, and on the boot after that it
splits and grows. If the migration timer comes first, it takes the maintenance
route instead, which skips the shrink because there is nothing to shrink.

Found by a new **section 8 in `scripts/verify-rootfs.sh`**, which checks that an
image will split and grow on its first boot:

- the unit is enabled;
- no first-boot state is baked in (`.rootfs-resized`, `.ab-split-pending`, the
  migration's attempt/result);
- `ab-lib.sh` is present and used;
- the image's ext4 plus 256 MiB fits slot A;
- the OTA migration (`init-split`, the collector, the timer) is present.

`verify-rootfs.sh` used to run only when the build agent ran it. **It is now a
mandatory gate in `scripts/package-release.sh`**: on Linux directly, otherwise
in the privileged `nexusq-builder` image. There is no path that packages an
image without it. Run against the v1.19.0 image, section 8 fails on the missing
link and the absent A/B code, as it should.

### Fixed — the MQTT configuration survives a flash (device **r112**, `nexusq-control` **r50**)

`/etc/nexusq/mqtt.json` names the site's broker, credentials and topic prefix.
The cottage Q, for example, publishes to its own broker. It lived only on the
rootfs, so a flash replaced it with whatever the image baked and Home Assistant
lost the unit. It now lives in the persist store as `site/mqtt.json` (0600), and
`/etc/nexusq/mqtt.json` is a symlink to it, the same way `device.json` works.
`nq-persist apply` behaves as follows:

- a unit upgraded from before this has its current file seeded into the store;
- after a flash the store wins, and the image's differing default is kept as
  `mqtt.json.displaced`, not dropped;
- an unprovisioned unit gets no link.

`nexusq-control`'s `setMqtt` writes through the link. Its old
tmp-then-rename would have replaced the link with a file, and the change would
have been lost at the next flash; the new test failed on the old code.
`nq-persist status` shows the broker and prefix, never the password. The
2026-09-19 note that called `mqtt.json` a fleet value was wrong and is
corrected. Seen working on the cottage Q.

### Changed — librespot's audio cache is capped (device **r112**)

The cache had no limit: it had grown to 2.0 GB on the cottage Q, written to the
eMMC as music played. The cap is 5 GiB, lowered at each librespot start so the
rootfs slot keeps 1.5 GiB free. With A/B slots of ~6.6 GB, that works out to
about 2 GB on both units (2 084 MiB on the cottage Q after its split).

### Changed — the idle Q does half the work it did (device **r111**, `nexusq-btagent` **r6**, `nexusq-control` **r49**, `shairport-sync` **5.1-r100**)

An overnight audit of the cottage Q on r17 (7.5 h idle, a passive sched trace)
found the CPU still left idle 721 times a second and spent 4.7 % of a core
while nothing was playing. Five periodic jobs made up most of that. None of
them was needed, and each is fixed at the source.

The same 60 s trace, idle, before and after:

| | r109 | r111 |
|---|---|---|
| idle exits/s | 721 | **353** |
| CPU of all tasks (% of one core) | 4.71 | **2.21** |

- **`systemd-oomd` is off** (0.81 % → 0). It polled every 1.25 s to guard a
  1 GB appliance whose MemAvailable never dropped below 849 MiB overnight; the
  kernel's OOM killer remains the backstop. Disabling it was not enough on its
  own. systemd's `10-oomd-defaults.conf` drop-ins give `user@.service`, `-.slice`
  and `system.slice` `ManagedOOMMemoryPressure=kill`, and PID 1 turns that into
  an implicit `Wants=systemd-oomd.service`, so the first user session started it
  again on every boot (seen with r110). The package now shadows those drop-ins
  with `/dev/null` in `/etc/systemd/system/`, ships `20-nexusq-oomd-off.preset`,
  and removes the enable links on a fresh image (`.post-install`) and on an
  upgrade (`.post-upgrade`: `daemon-reload`, then `disable --now`).
- **shairport-sync no longer polls** (`alsa_buf_mon` 0.47 %, 91 exits/s → 0).
  Its ALSA monitor thread waited for `keep_dac_busy` with a 10 ms `usleep` loop,
  and with `disable_standby_mode = "never"` that flag never becomes true. No
  configuration stops it and upstream 5.5.2 still does it, so `shairport-sync`
  is now a version-pinned override of Alpine's 5.1 (like `speexdsp`) carrying
  one patch: every write of the flag goes through a setter that signals a
  condition variable, and the thread blocks on it. On the ALSA null device the
  thread went from 85 wakeups/s to 0, and "always" mode is unchanged at 30/s.
  The build gates on the poll being gone, and the rootfs SHIP CHECK reports if
  Alpine's build wins instead.
- **nq-healthd stops re-reading the kernel log** (0.63 % → 0.13 %). Every 30 s
  it re-read the whole kmsg ring, ~900 records, for `dmesg_err`: 157 ms at
  350 MHz. It now reads only new records and forgets matches that have left the
  ring, which gives the same number. On the device it tracked a full recount
  through +2 matches, a flood that wrapped the ring (7 → 0) and a match after
  the wrap. `tests/test_kmsg_count.c` covers the bookkeeping.
- **The WiFi watchdog forks 4 times per check, not ~15** (its processes 0.78 %
  → ~0.2 %). One `iw` feeds both the association and signal checks, where there
  used to be two. The shell parses `iw`, `ip` and `ping` output itself, reads the
  uptime with a builtin, and keeps the log length in a counter instead of
  running `wc -l` over the whole log (61 ms per check). The cost was invisible
  in per-process accounting, because every fork has a new PID. The new parsers
  are tested differentially against the pipelines they replace, on captured
  device output, under bash and BusyBox ash; a smoke test runs the whole loop
  against stubs. One deliberate difference: a default route without a gateway
  now reads as "no gateway". The old awk read it as a word and pinged that.
- **nexusq-btagent's 10 s tick costs a sixth of what it did** (0.62 % →
  ~0.1 %). Each property read built a fresh BlueZ proxy with introspection,
  costing an `Introspect` round trip and an XML parse: 3.6 ms of CPU versus
  0.55 ms without. Proxies are now built with `introspect=False`, and every
  method that takes arguments names its D-Bus signature. Without introspection
  dbus-python guesses the signature from the Python types; `Properties.Set`
  then goes out as `ssb` and bluetoothd rejects it (verified on the device).
- **nexusq-control no longer logs loopback clients.** nexusq-mqtt connects on
  every 30 s publish, and that came to ~5 800 journal lines a day. App
  connections from the LAN are still logged.

Record: `docs/2026-09-26-idle-audit-five-pollers.md`, captures in
`nq-captures/sumperak-soak-20260926/`.

### Known issues (2026-09-26)

- ~~librespot's audio cache has no size limit~~ — capped, see "librespot's
  audio cache is capped" above.
- The conservative governor's 20 ms sampling (`dbs_work`, 26–47 wakeups/s) is
  now the largest idle wakeup source we control. Lengthening it slows the ramp
  when playback starts, so it waits for a listening test
  (`docs/2026-08-16-idle-700mhz-deep-analysis.md` item 4).
- `psimon` still wakes ~4×/s with oomd gone. PID 1, both user managers and
  journald hold cpu/io/memory PSI triggers (sd-event's pressure watches,
  checked in `/proc/*/fd`). Whether `CONFIG_PSI` is still worth having is open.
- (2026-09-28 soak) With USB audio switched on, `nexusq-uac2-in` is the
  largest idle consumer, at 3.15 % of a core: the silence watcher's python,
  its `arecord`, and the supervisor's 3 s loop with its children. That
  doubles Prague's idle against the cottage. The loop's probes are
  deliberate trade-offs, but the watcher reading 192 kB/s of silence in
  python has not been costed against an alternative.
- ~~(2026-09-28 soak) `nexusq-control` read ~0.3 % of a core in three idle
  hours against 0.09 % otherwise.~~ **Explained, by design.**
  - The hours are two one-minute spikes, 04:54 (8.1 s of CPU) and 10:54
    (7.6 s). The box booted at 22:53, so they are exactly 6 h and 12 h later.
  - That is nexusq-mqtt r10's Home Assistant update check
    (`UPDATE_CHECK_EVERY_S`, 6 h). It asks the bridge for `checkSystemUpdate`,
    whose `apk update` reads the whole Alpine edge index as the bridge's child.
    nexusq-mqtt rises in the same minutes.
  - About 25 s a day, ~0.03 % of a core on average.
- (2026-09-28) **The visualisation is not persisted.** The bridge holds it in
  memory and reports `waveform` after every start (`state["scene"]`).
  - A reboot loses the user's choice.
  - A restart of the bridge alone, as every OTA of it does, makes the app and
    Home Assistant show Waveform while the ring still runs the scene picked
    before.
  - The theme has been persisted since r37 (`theme.json`, a symlink into the
    persist store since r116). The scene needs the same: a `scene.json`
    through `write_json_through`, its persist-store link in the device
    package, and a restore at boot.
- A 4 MB health.jsonl lasts ~9.3 h at the r119 schema, so the two files hold
  ~18.7 h. Read an overnight soak before noon or lose its start.
- (from Todoist, 2026-07-07) The HDMI desktop session is a second permanent
  idle consumer: labwc, lxqt-panel, onboard (python), pcmanfm-qt, nm-tray and
  goa-daemon. Whether the appliance should gate it while nothing uses the
  desktop is a policy choice, not a bug, and it is not made. Not re-measured
  since the idle audits.

### Added — the LED ring, its schedule and ambient brightness in Home Assistant (nexusq-mqtt r9)

`nexusq-mqtt` now announces **writable** entities on the Q's HA device: a
`light` "LED ring" (on/off + brightness, the app's slider), a "LED ring
schedule" switch with "off at" / "on at" times (`text`, `HH:MM`), an "Ambient
brightness" switch and a "LED ring level" sensor (% of the maximum).

- Every command is one of the bridge's own methods, so HA and the app share one
  device-side mechanism and one set of rules. HA sends `state: ON` with every
  brightness move; that is forwarded as `setRing` only when the state really
  changes, or dimming the ring from HA would silently disable the schedule
  (seen failing with the guard removed).
- State is pushed: a persistent link to the bridge receives its broadcasts, so
  a switch made in the app or by the schedule reaches HA at once. While the
  link is down the entities are `unavailable` rather than silently ignored.
- Entities are announced only for what the running bridge supports, and a
  refused command republishes the real state (seen failing without it).
- `MqttClient._send` now takes a lock. The publish-socket thread already
  published beside the main loop and the ring adds two more threads; this is
  defensive — no interleaved packet was ever observed, and no test could provoke one,
  because the socket is non-blocking and small writes go to
  the kernel whole.
- Tests: `tests/test_ring_ha.py` (17) — the command mapping, the state and
  discovery payloads, and the link against a fake bridge on a real TCP socket
  (state on connect, a change made elsewhere, a command's round trip, a
  refusal, a bridge restart). Not yet run against the real broker.

### Added — ambient brightness: the ring dims with the daylight (nexusq-control r53 · nexusqd r23 · app 1.24.0+62)

A switch under the brightness slider. Off, brightness works exactly as before.
On, the slider is the **maximum**: the ring runs at it while the sun is up and
fades through dusk to a quarter of it, then back up through dawn. It never
goes dark — switching the ring off at night is the ring schedule's job (Petr,
2026-09-23).

- **The sun, not a clock table.** The bridge computes the sun's elevation (the
  NOAA solar-position algorithm) at the Q's location every 60 s: the maximum
  from +6° up, 25 % of it from −12° (end of nautical twilight) down, a
  smoothstep between, so an autumn dusk fades over roughly an hour and a half
  with no visible step. Never below `min(maximum, 8)`.
- **Location from the time zone.** tzdata's `zone.tab` gives every zone a
  coordinate (Europe/Prague → 50.08 N 14.43 E). Petr chose this over the
  phone's GPS: no location permission, no new app dependency, and within the
  zone the error is a few minutes of dusk. `nexusq-control` now depends on
  `tzdata` explicitly (it was only there through the device package).
- **Never dims on a wrong clock**: until timesyncd has set it, ambient holds
  the maximum.
- **The slider is persistent now** (`/etc/nexusq/brightness.json`, a symlink
  into the persist store like the other settings, so it also survives a
  flash). It used to reset to 255 on every bridge restart — and the app's
  default of 200 never matched it.
- nexusqd r23 treats an unchanged `brightness N` as a no-op (no render wake, no
  forced re-push), since the bridge now re-asserts it every minute.
- Tests: `tests/test_ambient.py` — the solar maths against the equinox and
  solstice noon elevations and Prague's published sunrise/sunset for
  2026-09-22 (seen failing with the longitude sign flipped), the curve
  (monotonic, no jump, never dark), zone.tab parsing, the unsynced-clock guard
  (seen failing with the guard removed), re-assert, persistence; app
  controller + widget tests (the revert on refusal seen failing under mutation).
  Not yet run on hardware.

### Added — the LED ring can be switched off, by hand or on a schedule (nexusqd r22 · nexusq-control r52 · nexusq-setupd r6 · app 1.23.0+61)

The app's home screen has a **LED RING** card: a switch, and a schedule
(default off 23:00, on 07:00) that switches it by the Q's own clock.

- **Off is not black.** Petr's definition (2026-09-22): while music plays or the
  volume knob turns, the ring lights as usual; otherwise it is dark — no idle
  breath, no theme, no notifications. nexusqd gets a new `dark 0|1` command
  that renders the compositor with a **priority floor at the music layer**, so
  only the music scene (9) and the volume overlay (10) can draw. The manual
  layer (8: theme breathe, OTA progress bar, BT-pairing spin, setup colours) and
  the screensaver (5) stay black, and the amber update-available blink on the
  mute LED is suppressed; the mute LED still shows the real mute state. The
  dark ring idles at 1 Hz like a blanked screensaver.
- **Setup mode is exempt.** The pairing is confirmed by the ring's colour, so a
  ring switched off would make setup impossible. `nexusq-setupd` holds
  `attend 1` for its session, which lifts the gate without it ever needing to
  know — or restore — the user's setting.
- **Any manual switch disables the schedule** (Petr's choice over "manual holds
  until the next boundary"); the schedule's times are kept.
- **The schedule waits for NTP.** The RTC has no backup cell, so after a mains
  unplug the clock is wrong until timesyncd sets it. Until
  `/run/systemd/timesync/synchronized` exists the schedule does nothing and the
  ring keeps its last state; the app says "Waiting for network time".
- **Persistence and re-assert.** The setting lives in `/etc/nexusq/ring.json`
  (atomic, written once nexusqd accepted it — the theme's discipline). nexusqd
  holds `dark` in memory only, so the bridge re-asserts it every 30 s, which
  also restores it at boot and after a nexusqd restart; nexusqd treats an
  unchanged `dark`/`attend` as a no-op so the re-assert never wakes the render
  cadence.
- Compatibility: the app shows the card only when `getState` carries `ring`
  (control r52+); a bridge whose nexusqd predates `dark` answers `unavailable`,
  nothing is stored, and the app reverts the switch and shows the reason.
- Tests: compositor floor (4, seen failing with the floor removed), `dark` /
  `attend` parsing, setupd's hold ordering, the bridge's schedule window /
  manual-disables-schedule / unsynced-clock guard / re-assert (14, the two rule
  tests seen failing under mutation), app controller + widget (10, the revert
  seen failing under mutation). Not yet run on hardware.

### Fixed — picking a visualisation no longer wipes the colour theme (nexusq-control r52)

`setScene` sent nexusqd `auto` before `scene N`. `auto` deactivates the manual
layer, which is where the theme's breathing override lives, so choosing a
visualisation put the ring back on the stock idle screensaver until the next
`setTheme` or reboot — while `getState.theme` went on reporting the theme. The
`auto` dated from when the manual layer sat above the music layer and had to be
cleared for the visualiser to show; since nexusqd r18 music is above it, so the
`auto` did nothing but harm. `setScene` now sends only `scene N`
(`tests/test_settings_persist.py`, seen failing with the `auto` put back).

### Fixed — the LED theme, ring switch and EQ survive a flash (device r116 · nexusq-control r52 · nexusq-setupd r6)

`theme.json`, `ring.json`, `eq.json` and `eq-presets.json` lived on the rootfs,
so every flash reset the app's settings to defaults — the same class of defect
r103 ended for the name, WiFi, bonds and ssh keys. They now follow
`device.json`'s pattern exactly:

- the device package ships `/etc/nexusq/<name>.json` as **symlinks into
  `/var/lib/nexusq/persist/settings/`**; a dangling link reads as "never set";
- every writer — the bridge's theme / ring / EQ / preset saves and setupd's
  wizard theme — goes through `write_json_through()`, which renames over the
  link's **target** (a plain `os.replace` onto the link would replace it with a
  file: the setting works, and the next flash loses it again);
- the r116 `.pre-upgrade` moves an existing plain file to the link target: into
  the mounted store on an r103+ unit, or under the unmounted mountpoint on an
  older one, where `nq-persist prepare` parks it and `apply` merges it;
- `nq-persist apply` creates `settings/`, and `status` lists what is stored.

**The setup wizard's theme was never persisted at all.** setupd drove the ring
but did not write `theme.json`, so the wizard's choice lasted until the first
reboot. setupd r6 writes it (through the link), and since the wizard picks the
theme *after* `setName` has restarted the bridge, `getState.theme` is now read
from the file on every call instead of from the bridge's start-up copy.

Deliberately **not** included: `mqtt.json` (the broker password — the image and
apk secret gates refuse any member of that name, and rightly; it needs its own
decision) and `roon.json` (hand-provisioned, not written by the app).

Tests: `tests/test_settings_persist.py` (each setting written through a link,
seen failing against a writer that replaces the link), setupd's wizard-theme
tests, and `test_persist.sh` sections 10–11 (pre-upgrade migration seen failing
with the loop disabled; parked settings merged; a flash keeps them) — 75/75 in
the container.

## [1.19.0] — 2026-09-26 — both cores asleep, and the WiFi that stopped dropping

Kernel **6.18.48-r17** (patches 0047–0058), device **r109**, WiFi/BT firmware
**r3**, `nexusqd` **r21**, `nexusq-mqtt` **r7**; `nexusq-control` r48,
`nexusq-setupd` r5, `nexusq-kernel-ota` r7, `nexusq-btagent` r5 and
`nexusq-rootfs-ab` r1 unchanged from v1.18.0. Released 2026-09-26 with
`nexusq-boot-v1.19.0.img` (6.41 MiB) + `nexusq-rootfs-v1.19.0-sparse.img.zst`
(674 MiB), cut on the MacBook.

The Q idles the way stock did: both CPUs power off in C2/C3 (86 % of idle time
in C3 overnight, 54 % while playing Spotify), with nothing lost on the way —
WiFi interrupts, Bluetooth, audio QoS. And it runs stock's own BCM4330 WiFi
firmware, which ends the unicast wedge behind months of "offline" in Home
Assistant. **Coming from v1.18.0 flash BOTH `boot` and `userdata`** (the kernel
changed), or take it over the air: the app's system update for the packages,
then `nq-kernel-ota` for the kernel.

### Fixed — the WiFi firmware fix actually reaches boxes in the field (OTA set)

`firmware-google-steelhead` was never in `pmos/ota-packages.list`.
`device-google-steelhead-nonfree-firmware` only *depends* on it, and a box that
has any version installed satisfies that, so apk would never have offered r3 —
the stock-firmware fix below would have reached only a freshly flashed Q, with
every UI reporting "up to date". Found while cutting this release; the package is
in the OTA set now, and the parity gate checks it like the rest.

### Changed — the deep C-states are on by default, as on stock (kernel **6.18.48-r17**)

Patch 0058 registers C2 and C3 enabled; 0024 had registered them with
`CPUIDLE_FLAG_OFF` while every attempt hung. They were cleared by:

- an 8 h overnight soak with both armed: no hang, 86 % of idle time in C3,
  3.67 M C3 entries per CPU, 0 WiFi repairs;
- an hour of Spotify playback: 0 XRUNs, 0 underruns, 54 % of the time in C3
  while playing. Audio's own 1312 µs QoS request sits above both exit
  latencies.

The first r17 boot is exactly what r5/r6 hung on, the states armed from boot.
It came up in the kernel-OTA trial slot, with 2289 C3 entries in its first
minute, and was promoted by the health gate.

- `nq-deep-idle-ladder.sh` puts back the disable bits it found, instead of
  forcing 1 at the end of a run.
- `nq-health-report`: a veto in ≥ 90 % of samples is the warning
  `cstate_vetoed`; less is the info `cstate_vetoed_transient`. With the states
  armed on every boot, a short veto (BT streaming) is ordinary.
  `scripts/diag/tests/test_health_report_cstate.py` (5 tests) fails 2 against
  the old logic.

### Known issues (2026-09-25)

- **librespot 0.8.0 can wedge in a re-authentication loop after a Spotify
  dealer-websocket reset.** Seen at 15:28: `Connecting to AP` → `Authenticated`
  → `Wasn't able to reply to dealer request: channel closed` every ~7 s, with
  another device active and "context is not available". Music stopped until
  `librespot.service` was restarted. The same reset at 12:36 recovered on its
  own. The failure class is known upstream: #1419, with open fixes #1692 (large,
  unreviewed, does not apply to 0.8.0) and #1716 (one line). Next: reproduce
  with debug logging by dropping the dealer socket, with and without C2/C3,
  then carry the smallest fix that matches as `librespot 0.8.0-r100`, with a
  build gate so a newer upstream release still replaces it.
  **Update 2026-09-27:** the 15:28 loop was on the Prague Q. The dealer socket
  failed at 13:28:47Z ("Sending after closing is not allowed"). After that,
  each new spirc saw another device active, logged "couldn't load context
  info" ~5 s later and ended, and the main loop reconnected. It never logged
  #1716's "failed handling connection id update", which is at ERROR level and
  would have shown. So the loop ends another way, most likely the session
  being invalidated (`while !session.is_invalid()`). #1716 does not match what
  was seen, and it is not carried blind. The diagnostics mode (above) now
  keeps a `librespot=debug` capture running for exactly this.
  - It is on on the cottage Q until 2026-09-29.
  - It should be switched on on the Prague Q once that unit runs r115+.
  - To reproduce on purpose: play Spotify on a Q in the mode, then drop its
    dealer socket with a temporary nft reject. `ss -K` is unavailable, because
    `CONFIG_INET_DIAG_DESTROY` is off.
- **`nq-kernel-ota` cannot reconcile the package database for a kernel staged
  from a local apk that the OTA repo does not carry yet.** `reconcile` only
  runs `apk add --upgrade` against the repo. Seen on 2026-09-17 and again with
  r17, which had to be reconciled by hand (stash the old modules, `apk add` the
  local file, put them back). The staged apk should be kept and used as the
  fallback.

### Fixed — WiFi stops dropping: the Q runs stock's own WiFi firmware (firmware **r3**)

The Q kept going offline on WiFi (Home Assistant "offline", Spotify skips, the
watchdog bouncing the link) while every other device on the AP was fine.

During an episode:

- the Q stayed associated and kept transmitting;
- no unicast frame reached the host, while broadcast and multicast still did;
- DHCP then failed, because its replies are unicast.

Toggling power-save did not help, which ruled out an AP power-save desync. The
cause was the firmware. The linux-firmware blob we shipped
(5.90.195.114, 2013) is not what stock ran. Stock's own
`/vendor/firmware/fw_bcmdhd.bin` (5.90.125.0, 2012) loads under brcmfmac
unchanged, and "brcmfmac cannot use bcmdhd images" was never true.

| Firmware | Result |
|---|---|
| linux-firmware | 73 % of gateway pings lost in 28 min |
| stock | 1200/1200 pings from the PC; 5.8 h with zero bad watchdog checks and no heals |

The `brcmf_escan_timeout` flood stopped as well.

The price is bulk throughput. The Q receives at 13–16 Mbit/s instead of
18–20, and transmits at 13–14 instead of 28–30. That is still several times
what Spotify, AirPlay or Roon at 48 kHz need.

- `firmware-google-steelhead` **r3** ships the stock image as
  `brcmfmac4330-sdio.bin`.
- `docker-build.sh` and `scripts/setup-firmware.sh` md5-verify all three BCM4330
  blobs (WiFi fw, NVRAM, BT patchram) against the one correct steelhead copy.
- The linux-firmware download fallback is gone, because a fetched blob would
  quietly bring the wedge back.
- The stock blob lives in the private overlay (`firmware/fw_bcmdhd.bin`).

Full story, measurements, and how to read firmware iovars through the nl80211
vendor DCMD: `docs/2026-09-23-wifi-unicast-wedge-firmware.md`.

### Known issues (found by the full diag after the slot-B deploy, 2026-09-24)

- **healthd's `dmesg_err` never starts at 0.** `line_is_error()` in
  `nq-healthd.c` matches `oops` and `panic` as plain substrings, so the kernel
  command line (`ramoops.*`, `panic=30`) and the four `ramoops:` /
  `pstore: Registered ramoops` lines count as errors on every clean boot
  (baseline 5). `dmesg_err_new` stays 0, so no alert fires. The raw count,
  though, is also published to MQTT/HA, where it overstates the errors.
- **nq-health-report calls any pstore file a "crash dump",** including the
  100-byte `console-ramoops-0` that a clean reboot leaves
  (`watchdog did not stop!` / `reboot: Restarting system`). A crash is a
  `dmesg-ramoops-*` record; the report, and healthd's `pstore` count behind it,
  should key on that.

### Added — a built rootfs image goes into the inactive slot without fastboot

`scripts/deploy-rootfs-slot.sh [--try] [--reboot] <raw image>` fills the gap
`nq-rootfs-ab populate` (running rootfs only) left. It writes the image to the
slot that is not running, over ssh, then:

- verifies the read-back sha256;
- requires a clean `e2fsck -fp`;
- keeps the slot's own label and UUID and fixes its fstab;
- optionally trial-boots the slot and waits for the unit's health gate to
  commit it.

First run: the r109 fresh build went into slot B and was committed, with the
unit's state (including the Roon identity) intact. Details in
`docs/2026-08-20-rescue-initramfs-and-ramdisk-address.md`.

### Fixed — the first-boot rootfs grow works in slot B (device **r109**)

`nexusq-resize-rootfs` still had `ROOT_DEV=/dev/mmcblk0p13` from before the A/B
split. A rootfs booted from slot B (p14) would have checked slot A's
filesystem, found it already full, set its once-only flag, and stayed at its
~3 GB image size in a 6.6 GB slot for good. It now asks the running system: the
major:minor of `/` (`mountpoint -d /`) through `/sys/dev/block`. Found while
preparing the first built image for slot B, before it was deployed.
`tests/test_resize_rootfs_root_dev.sh` runs against a fake sysfs laid out like
the unit's (extended `259:N` dev_t): p13, p14 with its own size, and an unknown
device as an error rather than a fallback to p13. A hard-coded slot-A mutant
fails it.

### Fixed — a flash no longer makes the Q a new device in Roon (device **r108**)

RoonBridge's state (`/opt/glibc-rt/home/roon/.RoonBridge`) lived on the
rootfs:

- `Database/Registry` is the identity the Roon core knows the unit by;
- `Settings` holds its zone setup.

So every flash turned the Q into a new Roon device, to be enabled and set up
again. It is now the persist store's fourth bind mount
(`opt-glibc\x2drt-home-roon-.RoonBridge.mount`). The first `apply` after the
upgrade seeds it from the rootfs. The Roon sandbox binds `/opt/glibc-rt`
recursively, so RoonBridge sees the store's copy.

This came out of auditing what a fresh image would lose before deploying
one. The rest of the unit state was already covered, and librespot keeps no
credentials (`--disable-credential-cache`).

`tests/test_persist.sh` covers Roon now: seeding, ownership, the mountpoint on
a virgin rootfs, the state back after a flash, and a flash without the store
losing it. 51 pass, and removing the map entry turns 5 of them red.

### Changed — WiFi watchdog repairs show up in Home Assistant (device **r107**, nexusq-mqtt **r7**)

The watchdog's heals were built for the wedge above. A repair it still has to
make is now a failure worth seeing, so it is no longer fixed quietly in a log.
Each heal or reconnect is counted in `/run/nexusq/wifi-watchdog.json` (per
boot; a service restart continues the count). nexusq-mqtt publishes these
fields:

- `wifi_repairs`, `wifi_repaired_recently` and `wifi_last_repair`;
- `wifi_last_repair_kind` and `wifi_last_repair_ok`.

HA discovery adds three entities:

- **WiFi repairs**, a `total_increasing` counter an automation can trigger on;
- **Last WiFi repair**, a timestamp;
- **WiFi link**, a problem sensor that is ON for 24 h after a repair.

Recency comes from uptimes, so an unset clock cannot fake it. An absent field
reads as healthy. The heal itself stays, because it also rescues a
NetworkManager stuck in DHCP, which no firmware fixes.

Tests:

- `tests/test_wifi_watchdog_repair_state.sh`: 17 cases, extracted from the
  script by TESTABLE markers.
- 10 new nexusq-mqtt tests, 58 in total.
- All ten mutants tried against the new code were caught.

Verified end to end on the unit:

- A forced `nmcli device disconnect wlan0` was reconnected by the watchdog
  after 4 checks (~2 min).
- Within one publish, Home Assistant showed `sensor.nexus_q_wifi_repairs` = 1,
  `sensor.nexus_q_last_wifi_repair` at the right minute, and
  `binary_sensor.nexus_q_wifi_link` = on.
- The test repair was then reset, and the entities returned to 0 and off.

### Added — healthd reports whether the deep C-states run, and what vetoes them (device **r106**)

`nq-healthd` appends four fields to every sample; no existing field changes:

- `cstate_ms` and `cstate_n`: per-window residency and entries per state, both
  CPUs, differenced from the kernel counters;
- `cstate_armed`: which deep states are enabled;
- `qos_us`: the CPU-latency QoS limit.

`nq-health-report` summarises them as `cstate_residency`. It warns with
`cstate_vetoed` when C2/C3 are armed but the QoS sits below their exit latency,
the situation that went unseen for weeks with the BT UART.

New host test `userspace/nq-healthd/tests/test_cstate.c` (in `make test`)
checks:

- differencing and summing over both CPUs;
- first-sample and counter-reset gaps;
- an offline CPU;
- armed parsing;
- the s32 QoS read.

The test was seen failing against three mutants.

On the unit (r106 + kernel r16, default state):
`"cstate_ms":{"C1":6044,"C2":0,"C3":0},"cstate_armed":"","qos_us":4444`.

The app OTA path restarts `nq-healthd` after upgrading `device-google-steelhead`
(`_RESTART_ORDER`); a hand `apk add` does not.

### Changed — steelhead runs stock's C-states and power-domain policy (kernel **6.18.48-r16**)

Mainline's OMAP4 C2 retains the MPU (CSWR) and its C3 goes to MPU OSWR.
Stock's C2 retained nothing (MPU and CORE INACTIVE), its C3 was MPU+CORE
CSWR, and between entries MPU and CORE stayed ON. Steelhead now does the same:

- **0054** allows INACTIVE for mpu/core. Without it, mainline silently rounds
  INACTIVE down to RET.
- **0055** makes MPU/CORE rest at ON and sets `PRM_PWRREQCTRL=3`,
  `PRM_CLKREQCTRL=2` and the RTA bits.
- **0056** installs stock's table: C2 1100/1100 µs, C3 1200/1200 µs. CORE is
  programmed per entry, and MPU/CORE go back to ON after each one.
- **0057 (DTS)** takes `prm_mpu`/`prm_core` out of genpd. The genpd driver
  owned the same PWRSTCTRLs and re-armed both for RET after every boot, with
  the MPU set up for OSWR.

The retention audit found no voltage risk. VDD_MPU never dropped in retention,
because `VDD_*_I2C_DISABLE` is set and the SRAM LDO stays active. Defaults are
unchanged: C2/C3 are still registered disabled. On r16 a 60 s C2 run did 6212
entries per CPU with the MPU in INA and no errors, and MPU/CORE were back at ON
afterwards.

### Fixed — deep-idle entry could be vetoed without waking CPU1, and WiFi's level IRQ could be slept through (kernel r14)

See the r14 commit. Patch 0052 has cpuidle wake CPU1 after a vetoed CPU0
entry. Patch 0053 has gpio-omap veto the entry while a wake-enabled level GPIO
IRQ is asserted but not latched, as stock did.

### Changed — an idle Bluetooth link no longer keeps the BT UART (and its 170 µs QoS) up (kernel **6.18.48-r13**)

While Bluetooth was bound, `serdev_device_open()`'s runtime-PM reference kept
the BCM4330's host UART active permanently. 8250_omap then held a CPU-latency
QoS request of 170 µs (64 characters at 3 Mbaud), below the exit latency of
every deep C-state. **Patch 0051** is the mainline form of stock's bluesleep:

- `serdev_device_pm_put()`/`serdev_device_pm_get()` let a serdev client hand
  that reference back while idle.
- `hci_bcm` does so in its runtime suspend when it has a host-wake IRQ, after
  flow control is off.
- It takes the reference back before re-enabling flow control on resume.

On the unit, with BT bound and powered: `/dev/cpu_dma_latency` idles at 4444,
and the UART is suspended. Passive scans still see 22–23 devices, with
`host_wake` doing the waking. A scan during armed C2 pauses C2 only while the
UART is up. No frame or timeout errors.

### Fixed — CPU1 ran without three Cortex-A9 errata workarounds (kernel **6.18.48-r12**)

Since SMP was brought up, CPU1's Diagnostic register has read `0x000` while
CPU0's reads `0x850`: bits 4, 6 and 11, the workarounds for **742230** (DMB),
**743622** (store-buffer hazard) and **751472** (interrupted broadcast cache
maintenance). A non-secure kernel cannot set them, which is why those options
depend on `!ARCH_MULTIPLATFORM`. On this HS part PPA service 0x25 sets them.
Mainline issues that service at secondary init only on 443x, and stock issued it
on CPU1 on every wake. **Patch 0050** issues it for every OMAP44xx HS secondary,
with a bounded retry and a warning if it fails.

The same gap was what hung the board on the first CPU1 power-down from cpuidle.
`cpu_ca9mp_do_resume` found saved `0` differing from the live `0x850` and wrote
the secure-only register from non-secure, with the MMU off. With 0050, **both
CPUs power OFF from cpuidle and resume**: 7864 C2 entries in 60 s,
`cpu0_pwrdm OFF:10544`, `cpu1_pwrdm OFF:15558`, no hang. Defaults are unchanged
(C2/C3 still registered disabled).

### Added — SAR-RAM breadcrumbs for the CPU low-power path (kernel **r9–r11**, patch 0049)

`CONFIG_OMAP4_IDLE_BREADCRUMBS` (on in the steelhead defconfig) writes, per CPU:

- the last step reached, into unused SAR words at `0x4a326d80`, covering
  `omap4_enter_lowpower`, every step of the finisher, and the MMU-off resume
  entry;
- the A9 Diagnostic, Power Control, ACTLR and NSACR registers at suspend, at the
  ROM handoff, and before `cpu_resume`.

SAR survives the warm reset the watchdog turns a hang into, so
`nq-deep-idle-ladder.sh --crumbs` shows where a CPU stopped, even in code that can
print nothing. It found the CPU1 errata gap above in three runs. Details:
`docs/2026-09-20-sleep-states-design.md` §4p–§4r.

### Changed — deep-idle experiment knobs now do what stock's did (kernel **6.18.48-r8**)

This is experiment scaffolding only. An untouched boot is unchanged: C1 only,
with C2 and C3 registered but disabled. On the unit it went through
`nq-kernel-ota` and was autopromoted. A full diag sweep found no regression.

- **`cpuidle44xx.keep_mpu_on` programs `mpu_pwrdm` ON.** Before, it only skipped
  the programming. Mainline's `pwrdms_setup()` arms MPU and CORE for RET with logic
  OFF at boot, so the MPU was never actually held ON. It also stops running
  `cpu_cluster_pm_exit()` without a matching enter.
- **New `cpuidle44xx.keep_core_on`** does the same for `core_pwrdm`, as stock's
  knob did (`0xc0740f00`).
- **The `deep_idle` knob is removed.** It cleared the DRIVER disable bit, but
  `CPUIDLE_FLAG_OFF` sets the USER bit, so the per-CPU sysfs `disable` file is
  the real switch. Patch 0024's comment and message had the same error and are
  corrected.
- New instrument: `scripts/diag/nq-deep-idle-ladder.sh`. It releases the BT UART,
  which otherwise pins a 170 µs CPU-latency QoS that vetoes C2/C3, and arms the
  hardware watchdog for the run. A hang is then an unattended warm reset with
  ramoops, not a mains cycle.

Result: with MPU and CORE held ON, a CPU going OFF from idle **still** hangs the
board. The fault is in the CPU's own OFF/resume path. See
`docs/2026-09-20-sleep-states-design.md` §4m–§4o.

#### Known issues opened by this

- **Boot can stall up to a minute waiting for entropy.** `systemd-random-seed`
  waits for `random: crng init done`, which has taken 17–74 s across recent boots
  (r12: 74 s, so `sysinit.target` came at 70 s). There is no `/dev/hwrng`. This
  predates r12 and the fix is not established: seed crediting or a hardware RNG
  source are the candidates. Found by the r12 diag sweep
  (`nq-captures/20260923-102210/`).
- **Roon can fail once at boot because PulseAudio is not up yet**
  (`pa_context_connect() failed: Connection refused`, restarted fine). This is a
  start-ordering race that has not been dispositioned.
- **WiFi was lost for ~10 h overnight on the r7 boot** (22:52 on 09-22 → morning).
  It showed the TX-wedge signature `loss:100 sig:-44` and 348
  `brcmf_escan_timeout` despite `roamoff=1`, just after a USB gadget
  re-enumeration. It is not caused by r8 but cannot be cleared on r8 yet; check
  `wifi-watchdog.jsonl` after a few hours of uptime.

### Changed — the sink-input gate's safety net is no longer unreachable (nexusqd r21)

⚠️ **This is hardening, not a measured bug fix — the motivating observation was a
misattribution.** An `arecord` seen running on an idle device with 0 uncorked
sink-inputs was read as a wedged LED tap. It was not nexusqd's: it was
`arecord -D hw:Loopback,1,0`, a child of `nq-uac2-silence` under
`nexusq-uac2-in.service`, which owns the aloop directly while ASLEEP **by design**
so it can wake on the first non-zero frame. There was no `arecord -D pulse` at
all — nexusqd's gate was working correctly the whole time. Recorded because the
wrong reading is the useful part: **always check an `arecord`'s `-D` argument and
its ppid before attributing it.**

What the code change is actually worth, on its own merits:

The gate that stops the tap was event-driven with a timed safety net, but the net
was **conditional**: it only ran while the tap was off, or while the tap was on
*and* the capture had read raw-silent for `TAP_QUIET_S`. On the r12 reasoning
that "while music actually flows we never poll", the subscriber was trusted to
announce the end of a stream. Two independent exits turned out to be closed at
once, which is why it survived review:

- `pactl subscribe` is matched for sink-input **`'new'`/`'remove'`**, but a
  `module-loopback` stream ending **corks** its input — a `'change'`. With Roon
  and USB audio both enabled, their two loopbacks cork in place and no
  membership event is ever emitted.
- A tap on a **suspended** sink's monitor delivers no samples at all, so
  `quiet_since` never arms and the "raw-silent" branch cannot fire either.

Whether that combination is reachable in practice is **unproven**: while the tap
runs it holds the sink out of suspend, so its monitor keeps producing zeros and
the raw-silent branch should normally fire. The net still should not be
conditional — a safety net that cannot fire is not one, and this one also covers
an `arecord` that dies quietly or a PA that misbehaves. The timed net is now
unconditional — an event *or* the deadline
re-counts, whatever the tap is doing — which is what `PA_SAFETY_ON_S` (30 s) was
always meant to be; it had been unreachable code. Idle cost is unchanged
(`PA_SAFETY_OFF_S`, 60 s), and playback now costs one `pactl` per half-minute.

The decision moved out of the main loop into two pure functions,
`pa_gate_poll_due()` and `pa_gate_next_deadline()` (`audio.h`), so it is testable
at all: `tests/test_audio_gate.c` covers it, including the wedged state and a
10-minute idle simulation asserting the re-count rate stays ~1/min rather than
reintroducing the 0.67 forks/s that made the gate event-driven in the first
place. The test was confirmed to fail against the old behaviour before the change went
in. Cost: one extra `pactl` per 30 s of playback; idle is unaffected.

This is rung **R0** of the sleep-state ladder
(`docs/2026-09-20-sleep-states-design.md` §5): cutting the idle wakeup rate is
the precondition for deep C-states being worth registering at all.

### Changed — ramoops was never broken: the crash archive is `/var/lib/systemd/pstore` (kernel **6.18.48-r3**)

Two sessions of analysis, one kernel cmdline change and the long-standing repo
line "pstore does not survive a reset on this board" all rest on readings taken
from **the wrong directory**. `systemd-pstore.service` runs at boot, copies every
pstore record into `/var/lib/systemd/pstore/` and then **unlinks it from pstorefs**
(`Unlink=yes`, the default) — so `/sys/fs/pstore` is empty a second after boot *by
design*, and an empty one proves nothing at all.

The records were there the whole time. A deliberate `sysrq` panic on 2026-09-20 was
captured in full:

```
/var/lib/systemd/pstore/dmesg-ramoops-0     76075 B   <0>[  138.811279] Kernel panic - not syncing: sysrq triggered crash
                                                      <4>[  138.831604]  unwind_backtrace from show_stack+0x10/0x14
/var/lib/systemd/pstore/console-ramoops-0   19357 B   all 300 injected probe lines + "Rebooting in 120 seconds.."
```

So the chain of reasoning behind it inverts: the zone counters reading 0 in raw
DRAM after a reset is **ramoops having already recovered the buffer**, handed it to
pstore and zapped the zone for reuse (`persistent_ram_zap()` rewrites the signature
and zeroes the counters *without* clearing the payload) — not a write that never
landed. Nothing was ever lost.

- **Kernel `6.18.48-r3`** adds `ramoops.mem_type=1` (noncached) to `CONFIG_CMDLINE`
  — built and flashed as the candidate fix for a bug that did not exist. It is
  harmless and stays, but it is **unproven, not a fix**: whether `mem_type=0` works
  equally well was never tested, because the test was "is `/sys/fs/pstore`
  non-empty". `CONFIG_CMDLINE_FORCE=y`, so the string had to go in the defconfig,
  and both dev repack scripts carry the same one.
- **How to read a crash on this device:** `ls -la /var/lib/systemd/pstore/` and
  `grep -i "Kernel panic" /var/lib/systemd/pstore/dmesg-ramoops-*`. Never
  `/sys/fs/pstore`, and never read an empty pstorefs as "the reset was clean".
- **What it unblocks:** rung **R2** of the sleep ladder (register C2/C3). It was
  deferred on "no serial console, so a hang cannot be debugged blind"; a hang is now
  readable from the archive on the next boot. Serial remains unavailable and always
  will be, so R2 rests on ramoops alone.

Two probe traps that manufactured the wrong answer, both repeated before being
spotted: `loglevel=4` filters a `<4>` message away from every console, ramoops
included (only `<1>` and friends land); and an `until ssh true` loop connects to the
*still-running* system before a backgrounded reboot lands — confirm a reset by
`boot_id` or uptime, never by reachability.

Full record: `docs/2026-09-20-sleep-states-design.md` §4i (§4f and §4g are marked
superseded in place); B16 in `docs/2026-07-02-boot-error-inventory.md` is resolved.

### Fixed — the diag tooling could never see a crash (device r105)

Every consumer counted `/sys/fs/pstore`, which `systemd-pstore.service` drains and
unlinks at boot, so `nq-healthd`'s `pstore` field was pinned at **0 forever**, its
`pstore_new` **crit** event was unreachable, and the 0 was republished to MQTT and
Home Assistant as though it meant "no crash". Verified on the device: the archive
holds 2 records from tonight's deliberate panic, the old path holds 0.

- `nq-healthd.c` (**both copies**, kept in sync) now counts
  `/var/lib/systemd/pstore`, **recursively** — systemd nests records under a
  per-boot directory in some versions and writes them flat in others — and falls
  back to `/sys/fs/pstore` only when the archive does not exist, which is the one
  case where reading pstorefs is correct (`systemd-pstore` disabled or not yet run).
  Both paths are now overridable at compile time so the logic is testable.
- `tests/test_pstore_count.c` (new) covers the flat and nested layouts, the
  fallback, an empty archive *not* falling through to pstorefs, and dotfiles. It
  `#include`s the source to reach the statics. Confirmed failing on the nested case
  before the recursion went in. Run with `make test` in `userspace/nq-healthd`.
- `nq-diag-snapshot` and `scripts/device-nexus-diag.sh` read the archive, with the
  same fallback.
- `scripts/diag/nq-health-report`: presence is now **info**, not crit. The archive
  persists across reboots, so a non-zero count means "this unit has crashed at some
  point"; as a crit it would have fired on every capture forever after one panic.
  A crash during the capture still arrives as healthd's `pstore_new` event.

#### Known issues opened by this

- ~~**The diag tooling all reads `/sys/fs/pstore`, so it can never see a crash.**~~
  **FIXED below** (device r105) — see "the diag tooling could never see a crash".
- **A flash wipes the crash history.** `/var/lib/systemd/pstore/` is on the rootfs.
  It belongs in the per-unit persist store next to the ssh host keys and BT bonds.

## [1.18.0] — 2026-09-20 — the output that was never offered

Device **r104**, `nexusq-control` **r48**, companion app **1.22.0+60**; kernel
**6.18.48-r2** unchanged from v1.17.0, as is everything else. Released 2026-09-20
with `nexusq-boot-v1.18.0.img` (6.41 MiB) + `nexusq-rootfs-v1.18.0-sparse.img.zst`
(675 MiB). Closes the substance of GitHub issue #5.

### Added — HDMI is an audio output you can actually pick (device r104, nexusq-control r48)

Closes the substance of GitHub issue #5, where a user with a Yamaha RX-V473 and
an LG TV got no sound out of the HDMI port no matter which source he played.
Nothing was broken in the kernel or the driver: **the hardware path had worked
all along.** With an audio-capable sink attached (a Samsung soundbar, EDID
`SAM`/`0x5448`, CTA-861 block with basic-audio + LPCM 2ch/AC-3/DTS + the HDMI
VSDB), a tone played to `hw:HDMI,0` was audible on the first try, and
`HDMI_WP_AUDIO_CTRL` at `0x58006088` went `0x00000020` → `0xc05e0020` —
`AUDIO_EN` and `CORE_REQ` both set. Two userspace facts kept it from ever
reaching a user:

1. **PulseAudio never had a sink.** `91-pulseaudio-hdmi-ignore.rules` tags the
   card `PULSE_IGNORE`, and `_list_outputs()` dropped HDMI whenever no PA sink
   matched. The HDMI row has been in `OUTPUTS` since 2026-07-07 (4a1a871) and
   had **never once been shown in the app** — it was dead code from the day it
   was written.
2. **The output has to be lit.** HDMI carries audio in the data islands inside
   the blanking intervals of a *video* stream. With `fb0` blanked the DSS is
   unclocked — reading the HDMI wrapper then takes an external abort
   (`44000000.l3-noc: L3 Standard Error: MASTER MPU TARGET DSS`) — and the card
   still accepts a stream and plays it into nothing, returning no error at all.
   Out of the box the Q settles with `fb0` blanked, because at boot omapdrm logs
   `Cannot find any crtc or sizes` when nothing is connected yet.

The output list also became something that changes by itself, so it is now
pushed: a new **`outputsChanged`** event carries the whole `listOutputs` payload
and fires when the HDMI connector's state changes (bridge-side watcher on one
sysfs file; the expensive probe runs only when the string actually moved). The
app fetches `listOutputs` once at connect, so without this a receiver switched
on afterwards stayed greyed out until a restart — which Petr hit live. Companion
app **1.22.0+60** applies it.

**New:** `nq-hdmi` (EDID verdict + the hold), `nq-cec` (the CEC side, unused
until now), `nq-hdmi-hold.service` (not auto-enabled; the app's output switch
starts and stops it). Picking HDMI lights the output *before* the ALSA device is
opened, then loads a `module-alsa-sink` on `hw:HDMI,0`; leaving it moves the
streams first, then unloads the sink and releases the display. Availability now
follows the cable, not the sink list: nothing plugged in hides the row, a
DVI-class monitor shows it dimmed, an audio-capable sink makes it selectable.
The card stays `PULSE_IGNORE`'d on purpose — PA's card probe runs at udev time,
which on this appliance is boot, when the display is dark and every profile
fails; the old comment claiming the card was a dummy has been corrected.

**CEC works and had never been used.** The adapter (`omapdss_hdmi`, caps
`TRANSMIT | LOG_ADDRS`) reads its physical address out of the EDID — `2.1.0.0`
here — but had `num_log_addrs=0`, so the Q could not transmit at all. It now
claims a Playback logical address (`4`, OSD name `Nexus Q`) and sends
`<Image View On>`, `<System Audio Mode Request>` and `<Active Source>`. Measured
against the soundbar: SAMR **ok**, Active Source **ok**, Image View On NACKed
(no TV powered at LA 0).

**Leaving HDMI does not put the output down at once.** It lingers for 30 min
(`NEXUSQ_HDMI_HOLD_GRACE_S`) and is cancelled the moment HDMI is picked again,
so "switch to the speaker for a bit and come back" does not cost a walk to the
receiver — while a unit with a TV in the port does not keep its DSS and TMDS PHY
powered forever either. Implemented as a transient systemd timer rather than a
thread in the bridge, so it survives an OTA of the bridge mid-grace; a FAILED
switch still releases immediately, since there is nothing to come back to, and
an unarmable timer falls back to stopping now rather than holding forever.

**What it deliberately does not promise: the Q cannot wake a sleeping sink.**
This is hardware, not a gap. The OMAP4 PHY reaches `TXON` only from the
`LINK_CONNECT` interrupt (`hdmi4.c`), which is driven by HPD — forcing the DRM
connector to `on` does *not* fake it: measured, `HDMI_WP_PWR_CTRL` stayed `0x5a`
(PHY = `LDOON`, silent) with `tv_clk` disabled, instead of `0xaa` (`TXON`). And
CEC cannot help, because the driver owns the physical address and derives it
from the EDID, which a dark HPD line does not deliver. So the contract is the
other way round: the user switches the sink on, and the hold then makes sure the
signal never stops, so it never sleeps again. The forced-connector idea was
dropped from the design once measured.

**The one untried escape was tried, and it fails.** With the soundbar asleep and
HPD dark, `HDMI_WP_PWR_CTRL` was written through `/dev/mem` to force the PHY to
`TXON`, bypassing the driver's HPD gate. The hardware accepted it —
`0x5a` → `0xaa`, `phy_status=TXON`, genuinely transmitting into a line with no
HPD — and the sink still never came back over a full 60 s, with no link event in
`HDMI_WP_IRQSTATUS_RAW`. So driving TMDS blind is possible and useless: a sink in
this standby is not watching the link. Register restored, connector handed back,
nothing wedged. Note the limitation is this sink's standby behaviour, not a
universal one: receivers that keep HPD asserted in standby (many do, precisely so
CEC works) would be woken by the `<Image View On>` / `<System Audio Mode Request>`
`nq-cec` already sends.

**A standing warning turned out to be benign.** `[drm] User-defined mode not
supported: "1280x720"` fires once per connect→disconnect transition: a probe that
finds the connector gone marks every mode `MODE_STALE` and
`drm_mode_prune_invalid()` drops them all, printing for whichever still carried
`USERDEF` — the EDID's 74.25 MHz mode when a sink was present, or a CVT-created
74.44 MHz one when it was not. It is silent on further disconnected probes
because the tagged mode is already gone, which is exactly the "intermittency"
that had looked like a DDC race. Nothing to fix.

**Design note — the hold takes no DRM master.** The in-kernel DRM fbdev client
already modesets, already recovers on hotplug (verified: forcing the connector
off and back on re-enabled the output unaided) and already hands the device to a
compositor and takes it back. A second master would have to re-implement all of
it and fight `tinydm` on every desktop toggle. So the daemon steers the client
the kernel already has: unblank `fb0`, park the console on an empty VT (`tty8`)
with the fbcon cursor off. The screen is black because Petr picked black — not
because it is cheaper. Measured over three 30 s windows: console with a blinking
cursor 15566 interrupts / 4157 idle jiffies, empty VT 14939 / 4245, display off
entirely 15154 / 4182. That is noise; holding the display up does not show up in
CPU wakeups at all. The hold's own steady-state cost is **0.067 % of one core**
(4 ticks in 60 s); the `1.19 s` a short run reports is two Python starts.

**Verified by listening, which found one more thing.** The first real listen was
silent even though every register said the Q was transmitting. Measuring the
sink's monitor settled it: `peak=36` of 32767 with 92 % of samples non-zero —
music flowing about **48 dB below full scale**, from librespot, i.e. the Spotify
volume set for the device. Raising it moved the peak to 9309 (`-48 dBFS` →
`-10.9 dBFS`) and it was audible. This never showed on the speaker because the
TAS5713's gain on this board is steep enough to make a 48 dB-low source loud
anyway; **HDMI has no such gain to hide behind.** The same measurement disproved
a suspicion that the app's volume slider was a no-op on HDMI: PulseAudio reports
`HARDWARE DECIBEL_VOLUME` on a card with no ALSA mixer controls at all, but the
monitor peak tracks the sink volume (70 % → 69, 100 % → 129), so the software
fallback is real and the slider works.

**Shipping one path untested, knowingly.** `_keep_black()` (re-parking the
console after the HDMI desktop is toggled) has never run against a real `tinydm`
— the hold needs an awake sink and there was no way to keep the receiver awake
for it. Its decision logic is pinned instead, and the risk is bounded: a
compositor holding DRM master is left alone, "cannot tell" does nothing, and the
worst case is cosmetic because audio needs only `fb0` unblanked.

**A bug this found in its own tests.** The first live run died with
`'Pulse' object has no attribute 'load_module'` — the three module helpers had
landed in `Mixer`, because both classes have a `set_muted` and the edit anchored
on the wrong one. Every unit test still passed, because the fake PulseAudio
supplied the methods itself: a mock describing a world that did not exist. The
suite now asserts the real `Pulse` carries what the HDMI path calls, that the
helpers are *not* on `Mixer`, and that a failure anywhere in the switch puts the
display back down (the live failure left the hold running). All new tests were
seen failing against deliberately mutated code before being kept.

### Fixed — the Roon now-playing gate crashed on every Roon event since r45 (nexusq-control r47, rolled into r48)

_(Heading said "not yet published" when written on 2026-09-19; the fix shipped inside `nexusq-control` **r48** with v1.18.0 on 2026-09-20.)_

`Pulse.source_state()` called `.splitlines()` on the `CompletedProcess` that
`_pactl()` returns, so every call raised `AttributeError` — inside the MQTT
hook thread, where only `OSError` was caught. Measured on the Prague Q by the
2026-09-19 diag sweep after the r103 reboot: **96 thread tracebacks in 3.2 s**
as `nexusq-mqtt` replayed the retained `roon/` topics on connect (108 on the
previous 47.5 h boot), each 14 journal lines at info level, invisible to
`-p warning`. Its only caller is `_roon_our_zone()`, so the Roon card — the
feature r45 added — could never sync on a Roon-ON unit. The test that covered
it mocked `_pactl` as returning a plain string and `None`, a mock calmer than
reality; it now returns real `CompletedProcess` objects, plus one case with no
mock at all (a stub `pactl` on `PATH`), and all four were seen failing against
the r46 code. `hook_thread()` now logs one attributable line for a handler
exception instead of letting it escape as a traceback per event.

**Known issue, measured in the same sweep** (✅ fixed in device r120, see
[Unreleased]): PulseAudio auto-claims
the UAC2 gadget card (`alsa_card.platform-musb-hdrc.0.auto`, source
`alsa_input.platform-musb-hdrc.0.auto.stereo-fallback`) — the 09-16 open item,
now seen doing harm once: on this boot `alsaloop`'s first open of
`hw:UAC2Gadget` failed `EBUSY` and USB Audio came up 5.6 s late, self-healed
when PA's suspend-on-idle released the device. Steady state has no conflict,
but any client un-suspending that PA source would steal the gadget from
`alsaloop`. Fix when taken: a `PULSE_IGNORE` udev rule matching the gadget's
backing device (`gadget.0` under `musb-hdrc.0.auto`), by device not `cardN`,
in `91-pulseaudio-hdmi-ignore.rules`.

### Added — a per-unit persist store: what a flash must not take with it (device r103, nexusq-control r46, nexusq-setupd r5)

Petr arrived in Prague on 2026-09-19 to find **"USB Audio" off**. The journal,
persistent across every boot since the 09-16 v1.16.0 flash, had the answer:
`/home/user/.config/systemd/` was created at 21:18:16 that evening — by the app,
when he switched it back on — and `nexusq-uac2-in` had never started before.
The flash had reset the source toggles to the image defaults (`usbaudio` and
`roon` ship default-OFF) and nothing said so. The same flash resets the unit's
name, its WiFi profile, its Bluetooth bonds and its ssh host keys (hence the
standing "`ssh-keygen -R` after every reflash"), and since r102 a site's own
NTP server had nowhere to live at all. The third instance of one defect — a
per-unit value living where the fleet image lives — after the first unit's MAC
in the shared DTS and Prague's gateway in the fleet NTP list.

A flash writes `boot` and `userdata` and nothing else. The **`cache` partition
(p12, 512 MB)**, stock Android's OTA scratch space that nothing in this OS
reads, survives a flash and `fastboot oem unlock` alike. It now carries an ext4
labelled `nq-persist`, mounted at `/var/lib/nexusq/persist`, and the per-unit
directories are **bind-mounted from it over their rootfs paths** at boot — one
copy, nothing to synchronise, nothing to redo:

| in the store | rootfs path | mechanism |
|---|---|---|
| the source toggles (user-manager enablement) | `/home/user/.config/systemd` | bind mount |
| this unit's WiFi profile(s) | `/etc/NetworkManager/system-connections` | bind mount — the package's `eth-lan` / `eth-direct` moved to NM's read-only `/usr/lib/…/system-connections` so the `/etc` dir is per-unit only |
| Bluetooth adapter state and bonds | `/var/lib/bluetooth` | bind mount |
| name + room (`device.json`) | `/etc/nexusq/device.json` | **symlink** into the store; both writers now write *through* it (`write_identity()`), pinned by tests seen failing against the old `os.replace(tmp, link)` |
| hostname | `/etc/hostname` | applied at boot, recorded by a `.path` unit on every change (hostnamed rewrites the file atomically, so nothing else survives it) |
| ssh host keys | `/etc/ssh/ssh_host_*` | kept in the store; `HostKey` list rendered per boot into `/run` and `Include`d by `sshd_config.d/10-nexusq-persist.conf` — only keys that exist, so a missing store means sshd's defaults, never no sshd. **`ssh-keygen -R` after a reflash is over.** |
| the site's NTP server(s) | (new) | `nq-persist ntp set 192.168.20.1`; rendered per boot into `/run/systemd/timesyncd.conf.d/` as `NTP=` (reset) + site first + the current fleet list — timesyncd *merges* `NTP=` across drop-ins (measured), so a plain append would have landed last |

`nq-persist` (`prepare` → mount → `apply` → bind mounts, all wanted by
`local-fs.target`) formats the partition exactly once — only when its label is
not ours, never when it is mounted — seeds the store from the running rootfs the
first time (so the upgrade path makes the unit's *current* state the store),
merges anything written under the unmounted mountpoint without clobbering, and
renders the sshd and NTP files. Every failure is loud and non-fatal: no store →
the bind mounts skip on `ConditionPathIsMountPoint` and the unit boots on its
rootfs state exactly as before r103. Rootfs A/B copies with
`--one-file-system`, so both slots share one store; `nq-kernel-ota` is
untouched. Tests: `pmos/device-google-steelhead/tests/test_persist.sh` — 48
checks in one `--privileged` Alpine container on a loop image, including the
control that the same "flash" *without* the store loses the toggle.
`docs/2026-09-19-the-flash-that-forgot-the-unit.md` has the evidence and the
design. Phase 2, not here: the initramfs taking the unit's MAC from the store,
which would retire the hand DTB patch at flash time.

### Fixed — the fleet-key reconciliation only ever looked at the device's architecture

`install-fleet-signing-key.sh` parks apks signed by a retired key and drops the
stale index, because "an apk the chroots no longer trust breaks abuild's index
update for EVERY later build" — its own comment. It walked
`/w/packages/*/armv7`, so it never looked at the **native** repo, which is
precisely the one abuild writes an index into while building a native helper
like `crossdirect`.

The desktop could not show this, having invented the fleet key: its native repo
was fleet-signed from the start. The MacBook's `aarch64` repo still held two
apks and an `APKINDEX.tar.gz` signed by its own pre-fleet key
`pmos@local-6a93112c`, retired on 2026-08-31 and untrusted ever since — dormant
until something had to build natively. It surfaced on 2026-09-18 as

    ERROR: APKINDEX.tar.gz: UNTRUSTED signature
    >>> ERROR: crossdirect: Failed to create index

a signing-drift fault reported against an architecture the Q does not have, on
a package the repo only patches. `--check` had reported the machine fully on the
fleet key minutes earlier, because it was asking about armv7 only.

The loop now walks every arch. `--check` on this MacBook immediately named both
stale apks; the apply pass parked them (nothing is deleted) and the build went
through. The same reasoning covers the whole volume, not one arch of it.

### Fixed — `OTA_PACKAGES_ONLY=1` exited before the phase that makes its own toolchain buildable

`docker-build.sh` patches `crossdirect` (the argv[0] fix from `d650ecb`) into the
staged pmaports, and **Phase 7bc** re-checksums and builds it — because patching
`crossdirect.c` invalidates the `sha512sums=` upstream's APKBUILD carries for its
own sources. That phase sat *below* the `OTA_PACKAGES_ONLY=1` early exit, so an
OTA-only build never reached it.

It was invisible on the desktop, whose work volume already held a good
`crossdirect-5.3.1-r2.apk` from a full build, and which therefore never had to
build one on demand. On a volume older than the argv[0] patch — the MacBook's,
last used for a full build on 2026-09-05 — pmbootstrap builds crossdirect as a
dependency of cross-compiling armv7, hits the invalidated checksum and dies:

    /home/pmos/build/crossdirect.c: FAILED
    >>> ERROR: crossdirect: Use 'abuild checksum' to generate/update the checksum(s)
    ERROR: Couldn't build aarch64/crossdirect-5.3.1-r2.apk!

which names a file nothing in this repo appears to touch, on an architecture the
Q does not have. Phase 7bc is hoisted above the early exit: an OTA build
cross-compiles armv7 aports and needs the patched crossdirect exactly as much as
a full build does.

Worth noting for the next reader of a failed OTA build: the `=== OTA BUILD
FAILED ===` summary greps the **whole accumulated** `log.txt` in the work volume,
so most of the "key log lines" it prints are from earlier builds — here, hours
and one case weeks old, including a stale `UNTRUSTED signature` run and a
`nexusq-kernel-ota-0.1.0-r5` failure from 17:11. Only the lines carrying the
current run's timestamps are the failure.

### Fixed — the fleet's NTP list led with one site's gateway (`device-google-steelhead` **r102**)

`10-nexusq-ntp-by-ip.conf` exists to break the no-time/no-DNS deadlock with IP
literals, and it led with `192.168.20.1` — **Prague's** gateway — in a package
that ships to every unit. At the cottage that address is on another site's
subnet, so `systemd-timesyncd` spent its retry budget on a server that cannot
answer before rotating to a reachable one. The same class of defect as the
first unit's MAC in the shared DTS: a per-site value living in the fleet
package.

Measured on the Šumperák Q on 2026-09-18, minutes into the boot that followed
the kernel OTA: `System clock synchronized: no`, `Packet count: 0`, clock at
2000-01-01 — and `nq-kernel-ota reconcile`'s HTTPS fetch failed against it, so
the package database was left describing the previous kernel. It reported that
honestly (the r6 verdict fix doing its job) and blamed the likelier cause, an
OTA repo without the kernel; the real cause was the clock. Restarting timesyncd
by hand and re-running `reconcile` settled it.

**6.18.48-r2 made this sharper, not milder.** Before it the RTC never ticked and
a wrong time was obviously absent; now the RTC runs, so a freshly powered unit
holds a confident, precise, 26-year-old clock until NTP lands, and everything
that validates a certificate fails in that window.

The list is now anycast-only (Cloudflare, Google), which is reachable from both
sites without DNS. A site with its own NTP server prepends it from a drop-in
that sorts later, in that site's overlay. Applied to the cottage Q the same
evening: it now syncs against `162.159.200.1` within seconds of a restart, and
the working RTC carries the time across a reboot.

### Fixed — asking `nq-kernel-ota` what it does rebooted the Q (`nexusq-kernel-ota` **r7**)

Found on the cottage Q on 2026-09-18, by running `nq-kernel-ota` with no
arguments to read its usage. The box went down.

`usage()` wrote its text with an **unquoted** heredoc, and the help text names
the rescue shell's way out as `` `reboot` `` — in backticks. An unquoted heredoc
performs command substitution, so the backticks were not punctuation, they were
a command: the shell ran `reboot` before `cat` printed a line. `sh -x` says it
in three lines, with the reboot shimmed onto PATH so it could be watched rather
than suffered:

    + usage
    + reboot
    + cat

So **every** invalid invocation rebooted the device — a typo, a wrong
subcommand, or just the bare command to see what it takes. The one thing a help
text is supposed to guarantee is that reading it is free.

The device confirmed it independently: `systemd-logind` logged `reboot requested
from client PID 13620 ('reboot')` inside the ssh session scope that had run only
`nq-kernel-ota | head -40`, and the process was the real `/usr/sbin/reboot`, not
anything this script calls by name — which is why grepping the source for a
`reboot` call found nothing and the cause stayed invisible until the run was
traced.

All three heredocs are quoted now. The other two — `rescue` and `try` — held no
backticks and were inert by luck rather than by construction, which is a poor
property for the two texts that print to someone about to reboot a device
deliberately.

New test `pmos/nexusq-kernel-ota/tests/test_usage_is_inert.sh` puts `reboot`,
`shutdown`, `halt`, `poweroff`, `systemctl` and `dd` on PATH as recorders and
asserts that no path to the usage text sets any of them off, that the backticked
word still survives into the output as text, and — structurally, for the two
heredocs no test can reach without a device — that no unquoted delimiter is left
in the file. Watched failing against the previous code, where it reproduces the
reboot on all four invocation paths and names all three heredocs.

**Applied to the cottage Q by hand** the same evening (the same `sed`, backup at
`/var/lib/nexusq-kernel-ota/nq-kernel-ota.pre-heredoc-fix.bak`), because the
kernel OTA that followed was going to use this script and a spontaneous reboot
during a trial boot is a car journey. It still needs to ship as r7.

## [1.17.0] — 2026-09-18 — the first install nobody here could still perform, and the clock that never started

Kernel **6.18.48-r2**, `nexusq-kernel-ota` **r6**; everything else unchanged from
v1.16.0 (device r101, `nexusqd` r20, `nexusq-control` r45).

A stranger's bug report turned into the oldest defect in the port. `mattv-nmg`
flashed a **stock, never-unlocked** Nexus Q — the one starting condition no one
here has had since before this guide existed — and hit two undocumented steps
plus a journal full of dates from three weeks earlier. The first two were doc
bugs. The third was not a bug in the image at all: it was the **TWL6030 RTC,
which had never run on a single boot of this port**, because MSECURE was never
driven high. Three lines of DTS, ported verbatim from stock's board init, and
the Q keeps time. `dmesg -l err,warn` is now **empty** — the stopped RTC was the
last line standing on a boot log otherwise clean since v1.6.10.

**Coming from v1.16.0, flash BOTH `boot` and `userdata`** — the kernel changed.
Flashing both is always safe. Already-fielded units can take the kernel over the
air instead (`nq-kernel-ota`, attended).

### Fixed — a kernel OTA said the package database agreed when it did not (`nexusq-kernel-ota` **r6**)

Found by verifying the r2 publish rather than trusting it. The Prague Q runs
`6.18.48-r2`, `apk info` says `6.18.48-r1`, and `/boot` holds **r1's** vmlinuz
and dtbs — while the promote log from 2026-09-17 23:23:41 reads
`nq-kernel-ota: apk now agrees: linux-google-steelhead-6.18.48-r1`.

`apk add --upgrade` exits 0 when there is nothing newer to fetch, so its exit
code says "apk ran", not "apk agrees". The reconcile step trusted it and printed
whatever version the database happened to hold. The kernel had been staged from a
**local** apk (scp'd to the device, then `stage-apk`), and the OTA repo did not
carry r2 until the next day — so the upgrade was a successful no-op and the only
signal there was said the opposite of the truth. This is the exact failure the
step's own WARNING branch is written about: anything that rebuilds an image from
`/boot` (`verify-self`, the rescue builder) would quietly use the wrong kernel.
The same comment block records that this step was documented from the start and
not implemented; it is now documented, implemented and wrong in a third way.

The verdict is now read back out of the database and compared to `uname -r`, never
inferred from an exit code, and the warning names both versions and says what to
do — publish the running kernel, then run the step again.

Which was not possible either: the reconcile lived inside `promote`, and `promote`
refuses without a pending trial, so a device that promoted before its kernel
reached the repo had no way to catch up. It is extracted into `reconcile_pkgdb()`
and exposed as **`nq-kernel-ota reconcile`**, which keeps the stash-and-restore of
the outgoing kernel's modules — a bare `apk add --upgrade` by hand does not, and
would disarm `restore` by deleting the backup kernel's `/lib/modules`.

New test `pmos/nexusq-kernel-ota/tests/test_reconcile_verdict.sh` stubs `apk` and
`uname` and needs no device. Watched failing against the previous code, where it
reproduces the device's log line verbatim.

**Run on the Prague Q** once the repo carried r2 (2026-09-18 00:07): the package
database went r1 → **r2**, `/boot` with it, `/lib/modules/6.18.48-r1` was stashed
and **put back** so `restore` stays armed, and the slot-A backup is untouched.
The device is now internally consistent — `apk fix -s` clean, `dmesg -l err,warn`
**empty**, no failed units, RTC tracking UTC. Getting there also exercised the
field path end to end: the OTA repo is not baked into `/etc/apk/repositories` (a
flash wipes it and `nexusq-control` re-adds it lazily on the first check), and it
was a real `checkSystemUpdate` over the control bridge that put it back — which
also confirmed the bridge reports the running kernel correctly as `6.18.48-r2`.

### Fixed — Phase 8 was the one build step that never named its architecture

The v1.17.0 build died on the first attempt with `g++-x86_64 (no such package)`
— a cross toolchain that cannot exist, because x86_64 *is* the native arch.

pmbootstrap 3.11.0's two halves disagree about what architecture a **noarch**
dependency is for. `pmb/build/_package.py` queues it with
`cross = autodetect.crosscompile(apkbuild, <parent's arch>)`, and with an armv7
parent needing emulation that comes out `CROSS_NATIVE2`; but `pkg_arch =
autodetect.arch(apkbuild)`, which for noarch returns the **native** arch unless
`build_default_device_arch` is set. Strict mode then asks `init_compiler` for the
cross toolchain of the native arch, and apk has nothing to give it.

Phase 8 was the only `pmbootstrap build` in this script that did not pass
`--arch armv7`; every Phase 7c* noarch aport already did, which is exactly why
none of them ever hit this. It stayed latent for months because
`nexusq-kernel-ota` and `nexusq-rootfs-ab` have no build phase of their own and
were always cached at the requested pkgrel — **r6 is the first time a noarch
dependency actually had to be built there**. The work volume still holds the
evidence: stray `nexusq-kernel-ota-0.1.0-r3.apk` and `nexusq-rootfs-ab` apks
sitting in `packages/edge/x86_64/`, noarch packages filed under the wrong arch by
earlier runs.

One flag. It is a no-op for the two armv7 packages Phase 8 names, and it puts
noarch dependencies in `packages/edge/armv7/` with everything else.

### Fixed — the OTA publisher returned before GitHub Pages served what it pushed

Cutting this release failed its own parity gate: `verify-ota-parity.sh` reported
`nexusq-kernel-ota — image 0.1.0-r6 vs repo 0.1.0-r5` seconds after
`publish-ota-repo.sh` had printed `published: … nexusq-kernel-ota 0.1.0-r6`. Both
were telling the truth. A push is not a publish — GitHub Pages rebuilds *after*
the push returns, and for a few tens of seconds the site still serves the old
index. Measured again a moment later: r6, and the gate passed 13/13.

A gate that cries wolf is a gate people learn to skip, and this repo has already
paid for one of those. So the fix goes in the publisher, where the knowledge is:
it now polls the live index until it serves exactly the package set it just
pushed (6 s apart, up to 4 minutes) and says how long that took. If it never
matches, it says so loudly and names both sides rather than letting the caller
believe the field can see the release. The parity gate downstream is then
checking something that is actually true.

### Known issue — `twl6030_irq: Unmapped PIH ISR 20` on every USB cable event

*(Fixed in kernel 6.18.48-r20, patch 0061: see `[Unreleased]`, 2026-10-03.)*

Characterised by the post-r2 diag sweep, not fixed. PIH bit 20 is the TWL6030's
**CHRG_CTRL**, and `drivers/mfd/twl6030-irq.c` deliberately copies it onto the
VBUS bit on every VBUS change — *"Since VBUS status bit is not reliable for VBUS
disconnect use CHARGER VBUS detection status bit instead."* Bit 19 is consumed by
`twl6030_usb`; bit 20 has **no consumer on this battery-less board** (the DTS has
no charger node), so `irq_find_mapping` returns 0 and the driver prints an error.

On the r1 boot the two lines (145.690 s, 160.030 s) each sat 13 ms before a
gadget ACM hangup, with `musb-hdrc Babble` 450 ms after the second: a USB cable
being unplugged and replugged, logged as an error. The r2 boot shows none —
**not** because r2 fixed it, but because no VBUS edge happened (a host has been
attached throughout). Re-plugging USB reproduces it. Ours to silence
(`all boot errors are ours`); the shape of the fix is a DTS/driver decision about
bit 20 on a board that can never charge anything.

### Known issue — `systemd-tmpfiles` cannot resolve user `systemd-network`

Four lines at boot and four more on every `systemd-tmpfiles-clean` run (900 s,
then daily). Alpine's `systemd-262_rc3-r0` ships
`/usr/lib/tmpfiles.d/systemd-network.conf` without a matching `sysusers.d`
snippet, and `systemd-networkd` is not installed here at all. Present on r1 too,
so not a kernel delta, and not in the four-residual list of
`docs/2026-07-02-boot-error-inventory.md`. The fix belongs in the Alpine aport;
an empty local override would be masking, so it is recorded rather than papered
over. *(Resolved upstream by `systemd-262`: see `[Unreleased]`, 2026-10-03.)*

### Observed — PulseAudio auto-grabs the UAC2 gadget capture card

`module-udev-detect` discovers `alsa_card.platform-musb-hdrc.0.auto` and exposes
it as a source. `91-pulseaudio-hdmi-ignore.rules` covers only the HDMI and aloop
cards, while `nexusq-uac2-in`'s own rule is that PA must read `usb_in` on the
aloop and **never** the async gadget directly — that pairing caused the r65
latency runaway. Whether PA ever opens `hw:UAC2Gadget` while `alsaloop` holds it
was **not** measured (it would need the USB-audio toggle on). Kernel-independent;
recorded as an open question, not a bug.

### Fixed — a factory unit is locked, and no document in this repo said so

`INSTALL.md` §2 went straight to `fastboot flash boot`, which on a factory unit
fails with `fbt_handle_flash: failed, device is locked`. The unlock is a
**two-command dance with a 5-second window** (`fastboot oem unlock`, then
`fastboot oem unlock_accept`) and appeared nowhere in the repo. New **§1d**
documents it, §2 opens with a pointer to it, and the README quick start carries
it as its own step. Details verified against the stock bootloader binary, not
taken on trust: the 5 s is a literal `mov r1, #5`, and `oem unlock` answers
`OKAY`/`FAILalready unlocked`, which is what makes the chained one-liner safe.

### Fixed — §1b told you to palm the dome *before* applying power, which cannot work

The reporter never once got a red ring the documented way. Correct gesture:
power on **untouched**, palm the centre when the mute LED lights (~1 s window),
hold to solid red, **let go**. The stock bootloader says why: U-Boot probes the
ring AVR and reads a *queued* key event, and a palm already resting on the dome
is calibrated into the capacitive baseline at AVR start-up, so no event is ever
queued. And `board_fbt_key_command()` polls that key every 100 ms while in
fastboot — held **>10 s it enters recovery instead**, the undocumented
"different mode" the reporter hit. Both now in §1b and the README; on
2026-09-17 `nq-kernel-ota`'s header comment and its `try` prompt stopped saying
"cover the mute sensor at power-on" too.

### Not a defect — the "baked machine-id" (issue #4 comment)

Checked rather than argued: the published `v1.15.1` rootfs was downloaded,
expanded and mounted — **no** `/etc/machine-id`, no `/var/lib/dbus/machine-id`,
no `random-seed`, empty `/var/log/journal/`, no ssh host keys. v1.16.0 is
identical, and the reference unit's id differs from the reporter's. Nothing is
baked.

The "Aug 22 boots that predate my ownership" are the reporter's **own** first two
boots. systemd 261.2-r1's build timestamp is `1787443412` = 2026-08-23 00:03:32
UTC, which is its compiled-in `TIME_EPOCH`; with no clock source PID 1 jumps
there, and in UTC−4 that instant is Aug 22 20:03:32 — one second before their
first log line. The journal directory always matches the current machine-id
because journald creates it from that id, so it can never testify to the id's
origin.

### Added — the release gate now asserts first-boot identity

Because the only way to answer the report was to go and look at the artifact by
hand. `scripts/release-preflight-no-secrets.sh` now also refuses an image with a
non-empty `/etc/machine-id` (absent **or zero-length** passes — both mean "first
boot" to systemd), a D-Bus machine-id, a `random-seed`, a non-empty
`/var/log/journal/`, or **ssh host keys** — that last had never been gated, and a
leaked host private key lets anyone impersonate every Q flashed from the release.
Each check was watched failing against a deliberately contaminated ext4 image;
one of them was wrong when written (`Size: 0$` also matches debugfs's
`Fragment: … Size: 0` line, present on every inode) and the dirty image caught it.

### Fixed — the install guide was a release behind its own marker, and named a file the release does not have

Found while acting on issue #4, by reading the guide the way someone who owns
nothing would. `INSTALL.md` carried `<!-- RELEASE: v1.16.0 -->` on line 1 while
the sentence under the title still read **"This guide describes release
`v1.15.2`"**, naming device r93 and kernel `6.18.48-r0` — v1.16.0 is device r101
on `6.18.48-r1`. The marker gate added in v1.14.2 passed, because it only ever
read the marker. Also corrected: the flash block still described the **v1.11.0**
kernel (r45, 6.12.12, ~5.3 MiB), four kernel revisions stale; the rootfs was
quoted as both "~2.6 GiB raw" and "~2.08 GiB raw" 220 lines apart, and is 2.65
GiB; the download is 675 MiB, not ~630.

And the guide told you to verify against `sha256sums-v1.16.0.txt`, which **is not
in the v1.16.0 release** — `package-release.sh` writes a bare `sha256sums.txt`,
so the six releases up to v1.15.2 that do carry a versioned name were named by
hand. The script now writes `sha256sums-$VER.txt`. Two releases downloaded into
one directory no longer overwrite each other's checksums.

`scripts/package-release.sh` now gates on the guide's **body**, not just its
marker: the "This guide describes release `$VER`" sentence and all three artifact
filenames must be present. Watched failing against exactly the v1.16.0 shape
(marker and filenames bumped, prose left behind) before being trusted.

The **published v1.16.0 release** was corrected as well — `sha256sums-v1.16.0.txt`
uploaded, then downloaded back and diffed to prove the published bytes are right.
The unversioned `sha256sums.txt` was left alongside it rather than deleted.

### Fixed — the TWL6030 RTC never ran: MSECURE was never driven high (kernel **6.18.48-r2**)

Falling back to a build epoch at all was the real bug. After 7 h 47 min of
uptime the reference unit still reported `RTC time: Sat 2000-01-01 00:00:00`,
`/sys/class/rtc/rtc0/since_epoch` frozen at `946684800`, `hwclock -r` →
`select() to /dev/rtc to wait for clock tick timed out`; off the PMIC,
`RTC_CTRL_REG` (0x48:0x10) = `0x00` (`STOP_RTC` clear — the counter stopped)
and `RTC_STATUS_REG` = `0x80` (`POWER_UP` never cleared). Reads worked, writes
did not land. _(This entry said on 2026-09-16 that the driver "did not print
`Enabling TWL-RTC`, so its write appears dropped". That inference was invalid —
the 6.18 driver has no such branch (`strings rtc-twl.ko` on the device) and
writes `CTRL = STOP_RTC` unconditionally; the symptom was right, the reasoning
was not.)_

**Root cause (stock-parity audit 2026-09-17, 9 MATCH / 1 MISMATCH):** the
TWL6030 write-protects its RTC block (and the secured/backup registers) while its
**MSECURE** input is low — writes are ACKed and discarded. Stock
`board-steelhead.c:999-1004` (`0xc0016aec–0xc0016b04` in `vmlinux.bin`) muxes
`fref_clk0_out` to **gpio_wk6** (MUX_MODE3) and drives gpio 6 high — *"Drive
MSECURE high for TWL6030 write access"*; stock mux dump pad `0x054 = 0x0003`.
Our DTS had an `msecure_pins` group with the right comment and the **wrong pad**
(`0x050` = `fref_slicer_in`), referenced by nothing, with no gpio hog — while the
included `twl6030_omap4.dtsi` muxed `0x054` to `sys_drm_msecure` (MUX_MODE2),
which the secure ROM holds low on this HS OMAP4460. Same defect class as the NFC
pinmux (2026-07-03) and the ethernet NENABLE pad (2026-07-06): right signal
named, wrong pad muxed.

**Fix — DTS only** (`kernel/dts/omap4-steelhead.dts`, regenerated into patch
0003; `pkgrel` 1 → 2): `msecure_pins` → `OMAP4_IOPAD(0x054, PIN_OUTPUT |
MUX_MODE3)`; an `msecure_hog` in `&gpio1` (line 6, output-high, line-name
`msecure`, beside the tps62361 hog); `&twl { pinctrl-0 = <&twl6030_pins
&msecure_pins>; }` after the dtsi includes — overriding the consumer rather than
adding the group to `&omap4_pmx_wkup`, so two groups never claim one pad
(pinctrl-single `-EBUSY`).

**Delivered by kernel OTA, no cable:** `scripts/build-kernel-boot.sh` →
`linux-google-steelhead-6.18.48-r2.apk` (kernel+dtb 5 758 924 B; on-device
boot.img with the carried ramdisk 6 719 488 B), `nq-kernel-ota stage-apk`
(identity carry: 0 properties patched, the first unit to need none), `try`
attended at 21:21:55Z, and the **health-gated autopromote copied slot B → A at
23:23:41 CEST** (slot-A backup at `/var/lib/nexusq-kernel-ota/slot-a-backup.img`).

**Verified on the Prague Q, ~1 min into the r2 boot:** `gpio-6 (msecure) out
hi`; pad `0x4a31e054 = 0x0003`; pinctrl `pin 10 (4a31e054): 0-0048 … function
msecure-pins`; `0x48:0x10 = 0x01` (running), `0x11 = 0x02` (`POWER_UP`
cleared); `since_epoch` 1789680197 → 1789680200 over 3 s; `hwclock -r` →
`2026-09-17 23:23:20.089871+02:00`; `timedatectl` RTC == Universal time;
`dmesg -l err,warn` is **one line**, `twl_rtc … Power up reset detected.` —
expected after a mains power-cycle. **What changes for a unit on r2:** warm
reboots keep time, so the pre-NTP "systemd build epoch" clock is gone after one
NTP sync (`RTC_SYSTOHC` writes the RTC back). **What does not:** there is no
backup cell — a mains unplug resets the RTC to 2000-01-01 until the next NTP
sync, and the power-up line will print then; images ≤ v1.16.0 (kernel r1)
behave as before until they take the kernel OTA. `/usr/lib/clock-epoch` is
still not shipped (optional). The r2 apk is **not yet published** to the OTA
repo and no release is cut. Record:
`docs/2026-09-16-out-of-box-unlock-palm-gesture-and-the-rtc-that-never-ticks.md` §4 + addendum.

**Proven across a reboot** (warm reboot 2026-09-17 21:43:21Z, back in 92 s). The
first r2 boot still logged `Power up reset detected` and `setting system clock to
2000-01-01` — correct, since r1 could never write the RTC and r2 inherited a
frozen counter, which timesyncd then corrected. The boot after it reads
`twl_rtc … setting system clock to 2026-09-17T21:44:09 UTC (1789681449)`: real
wall-clock time out of the RTC before any network. `Power up reset detected`
count 0, the journal's first kernel line stamped `2026-09-17T23:43:45+02:00`, and
**`dmesg -l err,warn` empty** — the stopped RTC had been the last line standing
on an otherwise clean boot log since v1.6.10. A mains unplug still resets the RTC
to 2000-01-01 until the next NTP sync; there is no backup cell, stock had the
same, and Android re-set the clock on every time sync.

### Fixed — `regen-dts-patch.sh` dumped the whole DTS into 0003

Patch `0003` is the **base** steelhead DTS and `0040`/`0042`/`0043` modify it on
top, but `scripts/regen-dts-patch.sh` wrote the entire source into 0003 — run
after 0043 it would have left the later patches finding their hunks already
present and stopped the series. It had simply not been run since 0043 landed
(2026-07-16), so 0003 in git was 44 lines behind `kernel/dts/`, and the source
copy of the 0040/0043 hunks had drifted from the patches (comment wording only).
The script now reverse-applies the later patches' DTS sections to produce 0003
and **refuses to write it unless 0003 + the series reproduces the source byte
for byte**; the source was realigned to the series first. The r2 DTS above went
through it.

## [1.16.0] — 2026-09-16 — the health monitor that logged in 830 times, and the ring that never idled

Kernel **6.18.48-r1**, device **r99 → r101**, `nexusqd` **r18 → r20**. Cut after
a routine health sweep of a Q that had been up 2 d 21 h turned into six fixes,
three of which were daemons quietly lying about themselves. Idle CPU on the box
went from **1.60 % of a core to roughly 0.05 %**.

### Fixed — the health monitor that opened a login session every five minutes (device **r99**)

`nq-healthd` asked after librespot with `systemctl -M user@ --user show`. That
`-M` transport does not talk to the user manager directly: it routes through
`systemd-run` + `systemd-stdio-bridge`, which opens a full PAM **login session**
for uid 10000 on every call. Rationing it to once per 300 s made it 5-minutely
rather than constant, which is how it survived the r68 PAM fix — it never
stopped, it just got quieter.

Measured after 2 d 21 h of uptime: logind session counter at **c827** (~830
sessions), ~1660 `Failed to read pids.max` warnings, **every one of the 13**
`Failed to acquire peer PID` errors on an otherwise error-free boot, and a
**645 MB journal**. The daemon that exists to measure the box was the loudest
thing on it.

Replaced with a small client for systemd's **varlink** Manager socket — root may
open the uid-10000 socket directly — so the same question is answered with no
session, no dbus-broker and **no fork at all**, which is what the file's header
has claimed as the goal since r77. Measured on the device, 20 probes each: old
path **120** churn journal lines, new path **0**.

Two things testing caught that guessing would not: systemd **259 does not
populate `NRestarts` over varlink** (on the desktop D-Bus climbed 0→4 while
varlink stayed silent; the device's 262 tracks it exactly), recorded as a version
floor; and varlink omits an optional int that is zero while the callers seed
`*nrestarts` with the previous count, which would have frozen the value after a
`reset-failed`.

### Fixed — the frame deadline that asked poll for zero (`nexusqd` **r19**)

`nexusqd` idled at **1.60 % of a core** with a ring that had been bit-identical
for 9.5 hours — ten times the r13 idle-diet figure. Nothing external explained
it: the audio tap was closed, PulseAudio emitted 0.2 events/s, the AVR raised
**0.00 interrupts/s** across 6830 samples, the music fade clamps to an exact
zero, the screensaver had been locked for days.

So this adds the missing instrument first: **`nexusled debug`** returns the whole
render-cadence state machine as one key=value line — free-running
loop/render/ctl/key counters plus **every term of the `animating` gate reported
separately**, because that gate is an OR and knowing it is true says nothing
about which input made it true.

It answered in one read. The daemon ran **400 loop iterations per second to
render 20 frames**: 94.9 % of iterations polled with a **zero-millisecond
timeout**. `poll(2)` takes whole milliseconds and the deadline conversion
truncated, so the last sub-millisecond of every frame asked for 0 ms, returned
instantly onto a deadline that had not arrived, and asked again — a busy-spin
that ended only when the clock caught up. It never looked like a bug from
outside: the ring rendered its exact 20.0 fps the whole time. `ppoll` takes a
timespec, so the remainder is simply waited out.

Measured across the 300 s screensaver lock: loops/render **20 → 1.02**, idle
renders **20.0/s → 1.0/s** (the r13 stretch finally reached), idle CPU
**1.60 % → ~0.05 %** of a core.

### Fixed — a volume that never moved held the ring for three days (`nexusqd` **r20**)

With the instrument in place, the stuck term on the 2 d 21 h process was the
**volume reaction overlay**. Reproduced in eight seconds instead of three days:
sixteen **identical** `vol 50` commands at 2 Hz pinned `frame_int` to the
overlay's 16 ms, held `animating` true and blocked the 1 Hz idle stretch for as
long as they kept arriving. `RX_TIMEOUT_S` is 1 s, so a client re-sending the
current volume once a second owns the ring forever — and because the volume
never moves, the frame never changes, `led_stall` climbs and `nexusled status`
says ok. It looked exactly like a healthy static ring while rendering 62 frames
a second at it.

A `CTL_VOL` that does not **move** the volume is a state sync, not an
interaction, and now re-arms nothing. The **key path is deliberately untouched**:
holding the detent at 0 or 100 re-sends an unchanged volume too, but that is a
person still turning the ring. Also adds `SO_PEERCRED` attribution
(`vol_cmds`, `vol_from=<pid>:<comm>`), because the guard makes a chatty client
harmless and a harmless bug is one nobody ever finds again.

**Still not identified:** which process did this on that boot. No shipped service
and no script on the device sends a `vol` command — all 19 `nexusqd_send` call
sites were read on the device with the grep sanity-checked, and a
filesystem-wide scan found nothing. The key path is excluded because it would
have moved the volume, which sat at 48.

### Fixed — the two diagnostic tools that reported things that were not true (device **r100**)

Both found by the tools contradicting reality during the same sweep.

`nq-health-report`'s failed-unit check scanned the **whole** snapshot for a line
containing `.service` and `failed`. The kernel log satisfies that without a
single unit having failed (`modprobe@efi_pstore.service: Failed to read
pids.max`), so on a kernel without `CONFIG_CGROUP_PIDS` **every healthy boot
reported a failed unit** while `systemctl --failed` was empty on all three
managers. Now anchored to the `SYSTEMD` section and its actual
`systemctl --failed` block. That single false positive was the only warn in the
capture: the sweep now reads `worst_severity=ok`.

`nq-diag-snapshot` asked the **system** manager about librespot — a **user** unit
under uid 10000 — and printed `active=inactive sub=dead pid=0` while librespot
ran as pid 630. Now routed per-unit to the manager the unit lives in, with the
scope in a table so the rest of the audio chain cannot inherit the same trap.
Deliberately not via `systemctl -M user@`, which is the r99 churn; verified a
full snapshot run adds **zero** PAM session lines.

### Fixed — normal boot progress logged as a warning, and a gigabyte of journal (device **r101**)

`/dev/kmsg` files a line without a syslog prefix at the kernel's default level,
which is **WARNING**. So three lines of entirely normal boot progress — `slot
marker selects`, `mounted`, `switch_root ->` — landed in `dmesg -l err,warn` on
every healthy boot. They are `KERN_INFO` now. The failure paths were **not**
quieted with them: 8 of the 12 call sites are failures (a slot that will not
mount, no `/sbin/init`, neither slot bootable, `switch_root` failing) and they
are now `warn`/`err` at `<4>`/`<3>`, i.e. **louder** than before.

The journal was **not** running uncapped on systemd's 10 % default, as first
assumed: postmarketOS ships its own drop-in with `SystemMaxUse=1G`, so the
645.5 MB measured was 65 % of a gigabyte and still climbing. Capped to **128 M**
with a `20-` prefix that has to sort after `10-postmarketos.conf` to win.

**Not done, on purpose:** `After=network-online.target` on `nexusq-mqtt`, to close
the one failed DNS attempt at boot. The unit already carries a comment forbidding
exactly that, because an `After=` on an enabled peer once formed the boot
ordering cycle that made systemd **delete the start job**. The reconnect loop
absorbs the race and the capture agrees: one `Errno -3` at 01:00:13, connected at
01:00:19, then 2.9 days without a reconnect.

### Added — the two kernel options the userspace kept asking for (kernel **6.18.48-r1**)

`CONFIG_CGROUP_PIDS=y` — without it the pids controller is not exposed, so
systemd logged `Failed to read pids.max` **twice on every unit start**, and
`TasksMax`/`TasksAccounting` had been silently doing nothing.

`CONFIG_PSI=y` — without `/proc/pressure/memory`, `systemd-oomd` is enabled and
skipped on every boot, so the Q has had **no userspace OOM protection at all**.
Overhead taken from the kernel's own Kconfig rather than guessed: code in the
task wakeup/sleep paths, "too low to affect common scheduling-intense workloads
in practice". `PSI_DEFAULT_DISABLED` deliberately unset — with
`CONFIG_CMDLINE_FORCE=y` a `psi=1` would have to be baked in anyway.

Stock parity does not apply and that was checked rather than skipped: stock is
Linux **3.0.8**, `CGROUP_PIDS` arrived in 4.3 and `PSI` in 4.20.

### Fixed — crossdirect lost argv[0], and a failed cross-compile shipped anyway (build)

crossdirect hands any linker-involved invocation back to the foreign-arch
compiler under qemu and execs it with **`argv[0]` left as the bare name**, while
its own wrapper directory is still first in `PATH`. GCC derives its install
prefix from `argv[0]`, so a bare `cc` resolves to
`/native/usr/lib/crossdirect/armv7/cc` and it hunts for `cc1` only there:

    cc: fatal error: cannot execute 'cc1': posix_spawnp: No such file or directory

Proven by isolating the single variable — the **same absolute binary**, exec'd
twice, differing only in `argv[0]`: `"cc"` dies, `"/usr/bin/cc"` builds a real
ELF. Fixed at the source in `pmaports-patches/0001-crossdirect-absolute-argv0.patch`,
applied to the pinned tree at checkout with a new phase that builds it before any
armv7 package. **Not** `!pmb:crossdirect` — that maps to `QEMU_ONLY`, pure
emulation, and an earlier attempt down that road was reverted.

The second bug matters more: `docker-build.sh` ran the six daemon builds under
`set +e` and **carried on** after a failure, so the rootfs would install the last
successfully built pkgrel from the warm volume — a green build, 29/29 gates,
shipping old code. Six sites now `exit 1`. That net caught something on its first
outing: the 2026-08-31 "68 min → 6:39" run **never compiled `nexusqd` or
`speexdsp` at all**; the work volume's apk timestamps show that day produced only
`device-google-steelhead r91` and its firmware subpackage.

Full pipeline is now **8 min 4 s** with crossdirect on for every aport.

### Known issues

- The `init-ab` log-level change ships **only by flash**. `nq-kernel-ota`'s
  `stage-apk` takes the ramdisk from the image already in the boot slot,
  deliberately — a ramdisk-less kernel OTA would promote a slot where everything
  boots, everything looks healthy, and slot switching is silently gone. A device
  updated over the air gets the kernel but keeps the old initramfs.
- PulseAudio's default **source** is `roon_in` rather than the active sink's
  monitor, so the LED visualiser would follow the Roon input instead of what the
  speaker plays. The two loopbacks are correctly protected; the default-source
  pointer is not. Not confirmed live — it needs music playing.

### Earlier in this cycle — 2026-09-05 — the upgrade that could not restart what it had just installed

`nexusq-control` **r36**, OTA-only. Follow-up to the v1.15.2 "Known issues" item.

### Fixed — the lip-sync delay that grew inside a session, and the two audio threads that never ran real-time (device **r98**, OTA, 2026-09-12)

Published to the OTA repo (gh-pages `1997b3a`) the same evening after an hour
of the verification watch on the Prague Q: 0 latency steps, 1 overrun, 10 late
wake-ups. Cottage Q picks it up with `apk update && apk upgrade --available
--ignore linux-google-steelhead` (the app's *System* button).

- **"USB audio už zase nefunguje"** — Prague Q, box on the USB cable is the Xiaomi
  TV box. The chain itself was intact: gadget `configured`, `alsaloop` pumping,
  `usb_in` pinned, PA clean. What arrived from the host was **exact digital
  zeros at full 48 kHz rate** (two 16 384-frame samples of the aloop feed, peak 0),
  and the journal shows the same shape every session today: a few seconds of
  audio, then zeros with the stream still open (12:01 → 14 s, 12:25 → 17 s,
  17:12 → 15 s of sound, then 37 min of silence until Petr started something at
  17:49 and it played). Every host stream start since 09-06 sits 5–12 s after a
  USB re-enumeration (`serial-getty@ttyGS0` restart), i.e. the box opens the
  stream only after it (re)boots/wakes or the cable is re-seated, never on its
  own. **Nothing on the Q produced the silence** — `u_audio` is a plain memcpy of
  each USB packet and `hw_ptr` advanced by full packets. Which of the two
  windows Petr's "it did not play" refers to is still his to say.
- **Latency was climbing again, and the 09-06 ceiling could not touch it.**
  Watched live: `usb_in` "Source minimum latency increased" 16 → 26 → 36 → 46 →
  56 → 66 → 76 ms in the 17:49–18:37 session, loopback target 120 → ~190 ms,
  ≈ 270 ms lip-sync with the alsaloop hop. Read against PA 17.0 source:
  - `max_latency_msec` (r95) bounds **only** `module-loopback`'s own underrun
    counter ("Too many underruns" — zero such lines in the journal, ever).
  - The staircase is `alsa-source.c: increase_watermark()`: a timer-scheduled
    source whose thread wakes later than its buffer allowed raises its **minimum
    latency** by 10 ms; `module-loopback` gets
    `LOOPBACK_MESSAGE_SOURCE_LATENCY_RANGE_CHANGED`, recomputes
    `(min_sink + min_source) × 1.1 + 1.5 ms` and uses that instead of
    `latency_msec`. PA's own comment: the reverse "never happens with the
    current source implementations". The 09-02/03 climb (120 → 145) is the same
    path — the r95 note attributed it to the wrong one.
  - Not alsaloop: the aloop playback `trigger_time` was sampled at 0.5 s through
    the session and did not change at any step. Not the 5-min transient units
    either (17:46:04 / 17:51:05 / … vs steps at 17:50:38 / 17:53:29 / …).
- **Why the wake-ups are late: nothing on this image runs real-time.**
  `alsaloop`'s "Scheduler getparam failed." in every start is musl's
  `sched_getparam()`/`sched_setscheduler()`, which are deliberate **ENOSYS
  stubs** — the bridge has been an ordinary task since 08-02. PulseAudio's IO
  threads are SCHED_OTHER too (a probe module logged `Failed to acquire real-time
  scheduling: Not supported`; rtkit answers `No such file or directory`), and PA
  could not even renice (`Max nice priority 0`). The kernel itself allows it:
  util-linux `chrt -f` (sched_setattr(2)) inside `user@10000` gives SCHED_FIFO,
  the cpu cgroup controller is off everywhere, `RT_GROUP_SCHED` is not in play.
- **Why PulseAudio cannot do it for itself — it is the build, not the box.** Not
  one `SCHED_RR … worked` / `Successfully enabled SCHED_RR` string exists in
  Alpine's `libpulsecommon-17.0.so`: the `HAVE_SCHED_H` block of
  `pa_thread_make_realtime()` was compiled out, so PA never calls
  `pthread_setschedparam()` at all (the identical call from Python as uid 10000
  with the same rlimit succeeds), and the RealtimeKit client it falls to
  answers `ENOTSUP` — the "Not supported" in the probe. rtkit-daemon is running
  and reachable; it is simply never asked correctly.
- **Fix, three lines that are one fix, guarded by the test (19 checks, the new
  ones seen red on r96/r97 first):**
  - `fixed_latency_range=yes` on `module-alsa-source` for **usb_in and roon_in**
    — PA's own switch for exactly this ("disable latency range changes on
    overrun"). PA keeps adapting its wake-up watermark internally; the reported
    minimum stays put, so `module-loopback` keeps `latency_msec`.
  - **On its own that was a regression, caught on the Prague Q between r97 and
    r98:** with the range fixed and the reader still an ordinary task, every
    late wake-up became a dropout — `alsa-source.c: Overrun!` **23, 18, 7 per
    minute** after the restart, settling at ~3/min, against 0 before (when each
    miss had bought itself 10 ms instead). The source gets only
    `(latency_msec − min_sink) / 2 = (120 − 100) / 2 = 10 ms` of buffer because
    the amp sink is `tsched=0` with 4 × 25 ms fragments, and 10 ms is less than
    the 5–18 ms the thread wakes late.
  - So **`nq-pa-rt`** (new, `/usr/bin`): after each source load, both scripts
    hand PA's `alsa-source-Loo*` threads to `chrt -r -p 5` — what rtkit would
    have done, idempotent, both loopback hops, PA's own default priority, under
    the `RLIMIT_RTTIME=200000` PA already sets on itself. Live A/B on the same
    stream: SCHED_OTHER **35 overruns / 84 late wake-ups in 3 min** → SCHED_RR
    **0 / 1 in the first minute**.
  - `alsaloop` launched as `prlimit --rttime=200000:200000 chrt -f 10 alsaloop …`
    (`NQ_UAC2_RTPRIO`, `NQ_UAC2_RTTIME_US`). The RTTIME limit is the safety
    catch — a SCHED_FIFO alsaloop that wedges into a spin would own a core; the
    kernel now SIGXCPU/SIGKILLs it after 200 ms of unbroken RT CPU (rtkit's
    figure for PA) and the supervisor sees an ordinary exit. Probed once at
    start; if RT is not permitted it logs and runs plain rather than failing
    every launch.
  - `tests/test_loopback_latency_bounded.sh` +4 checks: both sources carry the
    flag on the command, alsaloop goes through `$RT`, and `$RT` is
    `prlimit --rttime … chrt -f`. Seen red on r96 (4 failures) before the change.
- **Build:** `OTA_PACKAGES_ONLY=1 OTA_PACKAGES=device-google-steelhead` dies
  under crossdirect at `nq-healthd.c` (`cc: fatal error: cannot execute 'cc1':
  posix_spawnp`) with **nothing else on the volume**, and the pmbootstrap log
  shows r95 hitting the same wall twice on 09-06 before a later run passed. The
  08-31 "it was a concurrent zap" verdict holds for the kernel, not for this
  package's direct `${CC:-cc}` call. Built with `NEXUSQ_NO_CROSS=1`.
- **Still open, recorded here so they are not lost:** PA's amp sink thread is
  still SCHED_OTHER (out of scope tonight; its 100 ms of fragments hide it);
  the rtkit `ENOTSUP` (which PA code path returns it is not pinned down);
  `nexusq-control` r45 still spawns a `systemd-run … systemd-stdio-bridge --user`
  transient every 5 min (the `--machine` transport r38/r39 was meant to retire),
  each one dragging `systemd-coredumpd` "Dependency failed" noise into the
  journal; the aloop playback re-triggers at exactly 480 s intervals while the
  box streams (17:33:38, 17:41:38 — the clock drift `--sync=simple` does not
  correct, ≈ 167 ppm, a glitch per 8 min); and the `NQ_UAC2_SYNC` A/B remains
  unrun.

### Measured — the Roon deploy did not cost the koule anything, and the metric that said it did is broken (2026-09-08)
- **The Roon MQTT subscription is free.** A/B on the top consumer, the kernel
  worker: **780 ticks/30 s with the subscription on, 825 with the daemon
  stopped** — slightly higher without it, i.e. noise. Per-task over 60 s,
  `nexusq-mqtt` **5 ticks** and `nexusq-control` **1 tick**: 0.08 % and 0.02 %
  of a core. (The `NQMQTT_ROON=off` override used for arm B was cleared
  afterwards with `systemctl unset-environment`; left behind it would have
  quietly shipped Roon disabled.)
- **The CPU is going to the USB gadget, as it was before any of this.**
  `/proc/interrupts` puts `musb-hdrc` at **30 668 IRQ / 30 s ≈ 1022/s**, one per
  USB frame, feeding `kworker/0:1-events` at **~27 % of a core**. `card4/pcm0c`
  is `RUNNING`: the Xiaomi box never closes the UAC2 stream. `nq-uac2-silence`
  is working correctly — `usb_in` is `SUSPENDED`, so PulseAudio's share is gone
  — but a suspended PA source cannot stop the kernel's interrupt work while the
  host keeps transmitting. Same finding as 2026-08-24's 1006 IRQ/s.
- **Governor healthy:** 75.97 % @ 350 MHz, 15.60 % @ 920, 7.92 % @ 700,
  **0.52 % @ 1200**, 87 transitions/min, die 57 °C.
- 🚨 **`/proc/stat` percentages are not trustworthy on this box.** In one 60 s
  wall-clock window (both cores online, `CLK_TCK`=100, so 12000 real ticks)
  **cpu0 advanced 2704 ticks and cpu1 5606** — cpu0's counters run at about half
  wall-clock while the core is demonstrably working, since `kworker/0:1` is
  bound to cpu0 and booked **1659 ticks in that same window**, more than the
  1194 busy ticks `/proc/stat` reported for *both* cores together. So the
  reported per cent swings with accounting coverage rather than with load: the
  "~10 % this morning vs 19–20 % tonight" that started this investigation was
  never a real change, and the two numbers were never comparable. Divide by wall
  clock (`seconds × 100 × nproc`), prefer per-task/per-cgroup accounting, and
  read `/proc/interrupts`. Full write-up in
  `docs/2026-09-08-the-idle-jump-that-was-a-broken-denominator.md`.
- **Not a bug:** the two `nq-uac2-silence` processes are the USB watcher
  (`nexusq-uac2-in.service`, silence mode) and the Roon watcher
  (`nexusq-roon-idle.service`, `NQ_WATCH_MODE=producer`, `roon_in`). Mode comes
  from the environment, not argv, so both show identical command lines; the one
  parented by `systemd --user` is a user unit, not an orphan.

### Fixed — the bridge spent a second, and a transient unit, on every question about a user unit (nexusq-control r38/r39, OTA, 2026-09-06)
- **`_systemctl_user()` used `--machine=user@.host`, which spends about a second
  and starts a transient unit per call.** Measured on the device, three isolated
  calls each: `--machine` **868–1220 ms** and 22 journal lines, `setpriv`
  **41–59 ms** and 0. The ~20× latency is the substantial half — this helper is
  on the path of every `setService`, which the app waits on. The journal lines
  are systemd 262's, emitted on *any* unit start on this image.
- **The comment beside that call said `--machine` was the only transport allowed
  — true, and incomplete.** Root cannot connect to another user's bus
  (`systemctl --user` as root is refused outright: *Operation not permitted*),
  but root need not stay root. `setpriv --reuid=10000 --regid=10000
  --init-groups` drops to the appliance user with no PAM, no session and no
  transient unit, and the plain `--user` transport is then available.
  `--init-groups`, not `--clear-groups`: the units started through here
  (librespot, roon, shairport-sync) need the `audio` group.
- Answers are identical either way — `is-active`, `show -p ActiveState`,
  `list-units`, `CanStart` — and the whole path was exercised through the bridge:
  `setService airplay off` stopped shairport-sync, `on` brought it back, and the
  app-facing `listServices` was correct throughout. Five new tests assert the
  transport, the absence of `--machine`, the manager environment, that the
  systemctl command itself is unchanged and that the timeout is still honoured;
  all were seen failing first. Suite 100/100.
- **Correction to r38's own commit message (r39):** it claimed this was
  "~288 sessions a day". It is not — the helper runs on user actions, not on a
  timer. Measured afterwards over **seven minutes with nobody logged in: 0 new
  sessions, 1 such journal line**. The "noise on every 5-minute poll" in the
  morning's handover was the diagnostic's *own ssh logins*: every login starts a
  unit and therefore prints the noise, so a loop that polls the box to watch for
  it manufactures exactly what it is watching. r39 is that correction in the
  source comment; the code is byte-for-byte the same behaviour as r38.
- **What this does not fix:** the noise itself is upstream and stays for anything
  else that starts a unit (a login, for instance). `systemd-coredump
  --check-requirements` fails because 6.18.48 reports `PIDFD_INFO_COREDUMP`
  without `PIDFD_INFO_COREDUMP_SIGNAL` — probed directly on the device — and
  Alpine ships systemd **262~rc1**, which requires both. The `pids.max` half is
  `CONFIG_CGROUP_PIDS` missing from `steelhead_defconfig`, worth folding into the
  next kernel bump rather than spending a kernel OTA on.

### Fixed — Home Assistant showed the cottage Q under Prague's entities (nexusq-mqtt r5, OTA, 2026-09-06)
- **`sensor.nexus_q_*` carried the wrong box for about seven hours.** Prague's
  entities read the cottage unit's numbers from 08:13 UTC until 16:08 UTC, and
  Prague's own readings went nowhere. Confirmed from Home Assistant's history:
  `sensor.nexus_q_uptime` ran 59 074 s and climbing (a box up ~16 h) while
  Prague had been up 5.8 days, and the cottage's own
  `sensor.nexus_q_sumperak_uptime` stopped updating at exactly the moment the
  numbers appeared on Prague's, its counter continuing without a gap across the
  two entity sets.
- **Not a collision on the wire.** Each box was publishing to its own prefix
  the whole time (`nexusq/…` and `nexusq-sumperak/…`, both verified live on the
  broker), so the "give every device its own prefix" advice in the daemon's
  README had actually been followed. The flaw is that the topics it recommends
  name no device: `<prefix>/health/state` is a promise about a namespace, not
  about a Q, and Home Assistant has nothing to disambiguate with when discovery
  is republished. Advice that one tap in the app can undo — the app provisions
  `prefix` from a single stored setting, whichever Q you open — is not a defence.
- **Fix:** the daemon publishes, and HA discovery now points at,
  `<prefix>/<node_id>/health/state` and `<prefix>/<node_id>/status`, where
  `node_id` is `nexusq_<factory WiFi MAC>` — the same string that already keyed
  the HA device entry and every `unique_id`. The single MQTT Will moves to the
  per-device status topic, because with two boxes the flat one could not
  honestly describe either. Two new tests assert the topics are per-device and
  that two node_ids share no topic; both were seen failing first.
- **The flat topics are still published**, unchanged, and marked legacy in the
  README: the companion app subscribes to them and the bridge gives it no way
  to learn a node_id (`getStatus` reports no WiFi MAC). Closing that out needs
  a protocol field and an app change; until then the app's health screen with
  two Qs live still shows whichever box published last.
- **Verified after shipping:** Prague's entities returned to Prague within one
  publish (`sensor.nexus_q_uptime` 500 024 s at 16:08 UTC), and the broker now
  carries `nexusq/nexusq_f88fca2048e1/health/state` beside the legacy topic.
  The cottage keeps its stale entities until it takes r5 — its discovery
  configs are republished only on connect.

### Fixed — the Roon idle guard believed itself asleep while the amplifier ran for 4.75 days (device r94, OTA, 2026-09-06)
- **The Prague Q was warm with nothing playing.** Die 67 °C, board 49 °C, no
  throttling — the documented idle floor — but load ~1.0 all night, the TAS5713
  powered (`pdn` high, Speaker on) since **Sep 1 21:37**, PulseAudio at ~21 % of
  a core resampling a silent 48003 Hz loopback and nexusqd's `arecord` tap at
  ~7 % because its gate counts uncorked sink-inputs. Read-only diagnosis from the
  MacBook (`nexusq-diag`, 2026-09-06 16:06); the repair on the PC.
- **Cause:** `nq-uac2-silence` in producer mode (`nexusq-roon-idle.service`)
  only ever compared the producer's PCM with its own `asleep` flag. Sep 1 21:37
  is the live reload of the Roon loopback module for the r92 `source_dont_move`
  fix (`docs/2026-09-01-loopback-source-stolen.md`); the reload resumed
  `roon_in` from outside the guard, the guard's last log line stayed `producer
  idle -> source suspended` from Aug 31, and nothing in the loop ever looked
  at what PulseAudio actually held. Reproduced on purpose before the fix:
  `pactl suspend-source roon_in 0` with Roon idle — 15 s later the source was
  still RUNNING and the guard silent.
- **Fix:** the guard now reads the **other end of the aloop cable** —
  `/proc/asound/RoonLoop/pcm1c/sub0/status`, which PulseAudio holds open exactly
  while the source is not suspended (measured: `suspend 1` → `closed` within a
  second, `suspend 0` → `state: RUNNING`) — and reconciles it with the producer on
  every poll. Asleep with the capture side open → `source resumed behind our
  back (producer still closed) -> re-suspended`; awake with the producer playing
  and the capture side closed → `producer playing but the source is suspended ->
  resumed again`. Both only after `NQ_CONSUMER_CONFIRM` (5 × 0.2 s = 1 s) of
  sustained disagreement, so PulseAudio's own asynchronous transitions never
  start a fight. New `NQ_CONSUMER_PCM` (set explicitly in the unit; derived from
  `NQ_PRODUCER_PCM` by `other_end()` for a hand-run — aloop pairs `pcm0p` with
  `pcm1c`). Unknown state (no path, card gone) is *not* a state: reconciliation
  stays off rather than guessing. The PA CLI socket is also drained before each
  command now; its replies were never read.
- **Proven both ways:** `tests/test_uac2_silence_producer.py` (11 tests, fake
  clock + a fake PulseAudio that honours `suspend`) — seen failing on r93 (3
  failures + 4 errors), green after. Live on the Prague Q with the r94 script:
  the same `pactl suspend-source roon_in 0` was undone within 1 s and logged.
  The USB path (`silence` mode) never had the hole: asleep, `arecord` owns the
  aloop capture side, so PulseAudio cannot reopen it behind the guard.
- **Immediate relief was a restart of the user unit**; the amp sink, the
  tas5713 PCM and `roon_in` all went SUSPENDED/`closed` within 20 s.
- **Shipped:** OTA repo gh-pages `c861ac9` (2026-09-06 17:21); Prague Q
  upgraded r93 → r94 at 17:23 through the app's path and re-verified. The
  cottage Q is still on r93 until someone is on its network.
- **`scripts/seed-ota-volume.sh` was not a no-op on the desktop** as HANDOVER
  expected (`seeded=10 kept=1 retired=6`): six apks in the volume were signed by
  the fleet key but were *not the published bytes* (the MacBook cut v1.15.2, the
  desktop had built its own). Retired to `.retired-pmos@local-6a42e957/`, not
  deleted; the published ones seeded in their place. Run it before every
  OTA-only publish on any machine that did not build the last release.
- **Known issues, seen in the same diagnosis and not fixed here:** (1) every
  login and every 5-minute `nexusq-control` poll emits systemd-262
  `systemd-coredumpd.service: Skipped due to 'exec-condition'` /
  `Dependency failed for Kernel Core Pattern Register` / `Failed to read
  pids.max` — `coredumpctl` is empty, packaging-side; (2) Home Assistant's
  `sensor.nexus_q_*` has shown the **cottage** unit since Sep 5 17:44 (prefix /
  node_id collision or Prague's discovery lost on Sep 3) — until sorted,
  `ha-opp-window.py` reads the wrong box; (3) the USB host still streams
  silence into the gadget (`musb_irq_work` ~30 % of a core, documented cost,
  `docs/2026-08-24-usb-audio-idle-cost.md`).

### Added — the app shows what is playing, and AirPlay is controlled like Spotify (app 1.21.0, released 2026-09-07; nexusq-control r44, nexusqd r18, device r96)

Petr drove all of this by using it and saying what was wrong, one thing at a
time; every item below started as a sentence from him.

- **Now Playing became a card**: cover, title, artist, album, a position bar,
  and **UP NEXT**. One call to Spotify's `/me/player/queue` answers what is
  playing, its artwork and what follows, so it needs no extra scope and nobody
  re-consents. The position comes from a second call and is **sampled, not
  polled** — the bar ticks locally against the wall clock, only while playing
  and only while on screen.
- **AirPlay got the same card and the same buttons.** shairport-sync was
  already built with metadata + dbus + mpris and had never been asked to use
  them; the launcher now points its interfaces at the **session** bus
  (`--dbus-default-message-bus=session` — the `mpris_service_bus` config key is
  ignored, measured both ways), MPRIS drives the buttons, and the state comes
  from **PulseAudio**, where shairport's sink-input corks and uncorks with the
  sender.
- **The LED ring reacts to music again** (nexusqd r18). The music scene now
  sits at priority 9, above the colour theme's override at 8 and below the
  volume overlay at 10 — see the separate entry below; this is the half that
  made both settings usable at once.

Fixed along the way, all of them found by using it:

- **One login is one login.** The OAuth redirect arrives by two routes and both
  were acted on; they raced, one consumed the other's verifier, and a login
  that had just succeeded reported a failure.
- **Nothing playing shows nothing.** `stopped` was treated like `paused`, so a
  finished track kept its title — and, once there were covers, its artwork.
- **No play button with nothing to play.** At the end of a Spotify queue every
  button was a no-op reporting an opaque "error 43" (librespot: "context is not
  available"). A `device` transport stays controllable even with no title,
  because AirPlay from macOS system audio sends none at all.
- **The queue and timeline arrive with the first screen**, not one track later:
  the first refresh ran before the transport was known and always returned
  early.
- **The position bar stops on pause** — it ticked on the sampled flag, which is
  as old as the last fetch — **and moves again**, after the first attempt at
  that made it require two flags to agree and it stood still instead.

### Fixed — the LED ring could never show the visualiser once a theme was set (nexusqd r18, OTA, 2026-09-07)

- The manual override that carries the colour theme sat at priority 8 and the
  music scene at 7, and the compositor takes the highest — so **the visualiser
  was unreachable whenever a theme was active**, although the app offers both
  as separate settings. Latent since the layers were written, and hidden by an
  accident: the theme was forgotten on every boot, so the override was usually
  inactive. Making the theme persistent that same morning (r37) removed the
  accident and left the ring permanently blue.
- Music is now priority 9. Safe because that layer already **yields** — with no
  audio its render returns -1 and the compositor falls through — so the theme
  owns the ring the moment playback stops. Six compositor tests pin the order
  *and* the fall-through; order alone would be a ring stuck on a dead scene.

### Fixed — the AirPlay watcher fed itself into 68 % CPU and 85 °C (nexusq-control r42 → r44, 2026-09-07)

- The first AirPlay design watched shairport's MPRIS signals with `busctl
  monitor` and refreshed on **any** line. Measured on the box: idle, the
  monitor is silent — but every property read *we* make puts eight messages on
  the bus (the call, its return, and NameOwnerChanged twice as the short-lived
  client comes and goes). One refresh caused two reads, those sixteen lines,
  those thirty-two refreshes. **11.09 % busy → 68.40 %, 0 → 764 ticks a minute,
  the governor pinned at 1.2 GHz, the die 59 °C → 85 °C, inside one minute.**
- Caught only because the idle cost was measured *before* deploying as well as
  after — Petr's condition for the whole feature was that the Q must not get
  slower. Stopped on the device the moment it was seen.
- r43 filtered the monitor to real PropertiesChanged signals; that killed the
  loop but delivered nothing at all (twelve seconds of playback, zero signals),
  so the app never learned playback had started and its play/pause icon sat
  inverted. r44 abandons the bus for state entirely: **PulseAudio** already
  reports it, through a `pactl subscribe` this daemon has run for months, and
  cannot feed itself. Idle cost after: **11.88 %**, one tick a minute, 350 MHz.

### Fixed — Now Playing was never going to work: the hook could not reach the bridge (nexusq-control r40, OTA, 2026-09-07)

- **Petr played Spotify to the Q and the app's Now Playing row stayed empty**
  while the audio was perfect. Everything looked right — `librespot` running
  with `--onevent /usr/bin/nexusq-onevent`, the hook installed, the bridge up,
  the socket present — and the hook had never fired once. Not that day: **ever**.
- The bridge is a root system service and bound its hook socket **root:root
  0660**; librespot, and therefore the hook, runs as **uid 10000**. Every
  connect died with `EACCES`. Nothing logged it, because the hook is
  best-effort by design so it can never break playback — which is exactly what
  hid it. `git log -L` puts that `chmod` in the file's **first commit**, so
  now-playing from Spotify had been dead since the day it was written and
  simply never had a witness. It is the item the handover had been carrying as
  "Spotify control — not yet verified by a human".
- Proven at both ends rather than reasoned about: connecting as uid 10000 gave
  `PermissionError`, as root succeeded; firing the hook by hand as root filled
  `nowPlaying` correctly, so the rest of the chain was always fine.
- The fix hands the socket's **group** to the appliance user and keeps 0660 —
  not 0666: this socket accepts commands, and opening it to every process on
  the box to let one hook in would trade a dead feature for an open door. A
  failed `chown` is logged with what it costs instead of passing silently.
- **Verified live on Petr's own playback**: after the upgrade the socket reads
  `root:user`, uid 10000 connects, and at the next track change the bridge
  reported `Jungle Flower — Les Baxter, source spotify, transport spotify-web`.
- **Known, and inherent:** librespot reports only on *events*, so after any
  bridge restart Now Playing stays blank until the track changes or playback is
  paused/resumed. There is no way to ask librespot what is playing — that
  absence is the whole reason the app drives Spotify through the Web API.
- `tests/test_hook_socket_perms.py` guards it, seen failing with the `chown`
  removed and again with the tempting 0666 "fix" in its place.

### Fixed — a ceiling on the loopback cushion (device r95, OTA, 2026-09-06) — and a diagnosis that was WRONG

- **"je tam ted delay na usb audio."** Measured: the USB hop was carrying
  **243 ms** against the 120 ms it is configured with, and the Roon hop 347
  against 250. Sampled for two minutes while idle, both numbers did not move —
  so it is not drift, it is an **accumulation**. PulseAudio's `module-loopback`
  raises its own buffer whenever it underruns and never lowers it again, and
  `nexusq-uac2-in` had been up since 2026-09-01 with **zero restarts**. Five
  days of small, individually reasonable increases is a fifth of a second of
  lip-sync error, and the journal only ever admitted to the first 25 ms of it
  (120 → 145 in six logged steps).
- **`max_latency_msec` now gives each hop a ceiling** (USB 200 ms, Roon 400), so
  the one-way adjustment can no longer run for as long as the service does. And
  **`reset_loopback` rebuilds the USB hop at its configured cushion on both
  unpark paths**: a cushion earned by a finished listening session is of no use
  to the next one, and unparking is the free moment to drop it, because the host
  is not streaming yet. The Roon hop cannot have that half — RoonBridge writes
  its loop directly, with no alsaloop to restart — so there the ceiling is the
  whole fix, and it takes effect at its next start.
- On the Prague Q after the upgrade + restart: **243 ms → 57 ms**, with
  `max_latency_msec=200` verified on the loaded module.
- **The root is deliberately not changed yet, and that is not an oversight.**
  `alsaloop` runs `--sync=simple`, which corrects no clock difference; both
  candidates for correcting it exist on this hardware (the gadget's `Capture
  Pitch`, i.e. the USB async feedback channel, and snd-aloop's `PCM Rate Shift`,
  the side we own). Neither is defaulted to because neither has been *seen*
  working: alsaloop prints the same "Opened PCM element Capture Pitch" banner
  under every mode including `simple`, and an aloop→aloop test rig left the rate
  shift at 100000 throughout — correctly, since both its ends share one timer
  and there was nothing to correct. Choosing between them needs the real
  async-gadget-to-timer-clocked-loop pair with audio flowing. `NQ_UAC2_SYNC` is
  the tunable, the A/B procedure is written into the script, and until it is run
  the shipped default stays the value proven in the field.
- 🚨 **CORRECTION, 2026-09-07 — the numbers above were an artifact and the story
  around them is wrong.** Every 243/250 ms reading was taken while `usb_in` was
  **SUSPENDED**: the TV holds the USB stream open and sends digital silence, so
  `nq-uac2-silence` parks the source, and a starved `module-loopback` reports a
  large static Buffer Latency that nobody is hearing. Measured properly the next
  morning — service stopped, the chain rebuilt by hand without the silence
  watcher, source **RUNNING** and the amp **RUNNING** — the shipped
  configuration sits at **56 ms**, not 250.
  | configuration | measured |
  |---|---|
  | as shipped (alsaloop 80 ms + loopback 120 ms) | **56 ms** |
  | loopback cushion 30 ms | 44 ms |
  | small PA fragments + cushion 30 ms | 60 ms |
  | everything tight (20 ms + 20 ms) | 128 ms — *worse*: buffers too small to
    absorb jitter underrun, and the loopback grows to compensate |
  So the shipped cushions are already near the optimum, and the **magnitude**
  claimed for the delay (243 ms) is not a number anyone should reuse: it came
  from a suspended source.
- **What survives the correction** (Petr, 2026-09-07: *"latence [je] v pořádku
  a byla v pořádku už předtím, dokud se to nerozhodilo"*): the degradation was
  real, it persisted until a restart cleared it, and the one-way climb is in the
  journal (120 -> 145 on 09-02/03). That is exactly the shape r95 defends
  against — a cushion that only grows, on a service that ran five days without
  restarting. So the ceiling and the reset-on-unpark are the right guard for the
  mechanism; what was never established is how large the degraded state actually
  got, because by the time it was measured with a running source the restart had
  already cleared it. Both things are true: the fix targets a real failure mode,
  and the headline number that motivated it was an artifact.
- `tests/test_loopback_latency_bounded.sh` guards both halves: the ceiling is one
  argument on a `load-module` line, exactly what a refactor drops, and its loss
  is invisible for days. Seen failing four ways — ceiling deleted, ceiling below
  the cushion, reset on only one of the two unpark paths, and the ceiling
  demoted to a comment.

### Added — iOS releases no longer need the MacBook in the room (2026-09-06)

- **The iOS half of a release can now be cut on the Proxmox macOS VM (108).**
  Until tonight `release-ios.sh` ran only on the MacBook, because that is where
  the distribution identity lives — so "an app release is both tracks" quietly
  meant "an app release needs one specific laptop". It does not any more: the
  VM already held the same `Apple Distribution: Petr Parkan Janda` certificate
  (SHA1 `63D3A548…`, shared with Kulturní Přehled), so the bootstrap was only
  the missing `NexusQ Companion Distribution` profile — fetched over the App
  Store Connect API — plus a repo clone, Flutter switched to CocoaPods, and
  pods. **1.18.1 (52) was built and uploaded from it on the first attempt** and
  is `VALID` in App Store Connect.
- **`release-ios.sh` takes the ASC API key from the environment** when there is
  no `op` (`NQ_ASC_KEY_ID` / `NQ_ASC_ISSUER_ID` / `NQ_ASC_PRIVATE_KEY`), so the
  VM never gets a vault: the orchestrating machine reads 1Password and injects
  the values into a `0600` script that deletes itself. The `.p8` still lives in
  `~/.private_keys` only for the upload and goes away with the EXIT trap.
- **New agent + skill `nexusq-ios-release`** carries the whole path and the three
  traps that make it non-obvious: `codesign` over plain ssh on that VM dies with
  `errSecInternalComponent` (the build must be launched into the GUI session with
  `osascript`), the Windows VM has NVIDIA passthrough so it must never be
  `qm reset` (the vfio bug took the host down on 2026-06-05), and the macOS VM has
  no guest agent so `qm shutdown` always times out. It verifies against the ASC
  builds endpoint rather than trusting an exit code, and puts Windows back.

### Fixed — the colour theme forgot itself on every reboot (nexusq-control r37, OTA, 2026-09-06)
- **The LED colour theme was never persistent.** The bridge started with
  `theme = "blue"` in memory and `setTheme` wrote nothing anywhere; nexusqd's
  `breathe` override is in-memory too. So every reboot came back breathing the
  stock blue, and — worse — every restart of the bridge (each OTA of it) reset
  the *reported* theme to `blue` while the ring kept the old hue, so the app and
  the box disagreed until the next tap. Found while building the picker below
  (Petr, 2026-09-06: "nevím, jestli je ta ambientní barva persistentní, to by
  měla, tak to kdyžtak ověř"): it was not.
- Now `setTheme` writes `/etc/nexusq/theme.json` atomically (tempfile +
  rename, the EQ's discipline) **after** nexusqd accepted the command — the
  ring is the truth, the file only has to agree with it — and answers
  `unavailable` if the write fails, so the app hears that the choice would not
  survive a reboot. The bridge reports the stored theme from the very first
  `getState`, and `theme_restore_thread` re-sends it to nexusqd at boot,
  retrying for a minute while nexusqd's socket comes up. A box that was never
  themed has no file and keeps nexusqd's stock idle screensaver — nothing is
  forced on it. Eight host tests (`tests/test_theme.py`: round trip, torn and
  unknown files, the restore sending exactly the stored theme and nothing when
  there is none, the retry). PROTOCOL.md and the bridge README say so.

### Added — more than one Nexus Q: the first screen lists them and you pick (app 1.18.1, released 2026-09-06 as `app-v1.18.1` — both tracks)
- **The connect gate browses for EVERY `_nexusq._tcp` bridge for the whole
  timeout** (`discoverNexusQAll`: multicast_dns on Android, a new `discoverAll`
  in the iOS Bonjour bridge that keeps browsing and probes each endpoint) and
  shows the devices under each other as they resolve — name and host:port. When
  the browse ends: one device connects by itself as before, several wait for a
  tap, none falls back to manual entry as before (Petr, 2026-09-06: "když máš
  víc nexusů, tak chci na úvodní obrazovku je pod sebou, kde si vybíráš jeden").
- **"Switch Nexus Q"** in the home app bar returns to the picker with
  `pickerOnly`, which lists even a single device instead of bouncing straight
  back. Injection seams for the browse and the client keep the five new widget
  tests off the network (`test/connect_gate_picker_test.dart`).
- **Each box is drawn as the home screen draws it** (Petr, on seeing the first
  cut on his phone: "místo ikonky obrázky těch koulí, jako je na homescreen, a
  pokud má některá jinou ambientní barvu, ať je vidět"): the sphere lit in that
  box's own colour theme, its name in the theme's colour (the Off theme's black
  falls back to white, as on the home screen), the address underneath. The
  theme is not in mDNS — and a TXT record could only be as fresh as the last
  re-announce — so the gate asks each box itself the moment it resolves: one
  `getState` over a throw-away connection (`lib/protocol/glance.dart`,
  `DeviceGlance`, 3 s). A row appears dark at once and colours in when the box
  answers; a box that never answers stays dark, says "not answering" and can
  still be tapped — the glance is a picture, not a gate. An answer from a
  previous "Search again" round cannot light the new list (a round counter;
  the test for it was watched failing without the guard). The generic icon
  above the list is gone once there is a list — the spheres are the picture;
  the search ring stays while searching. Four more widget tests (theme colours,
  off/muted dark, not answering, the stale round): 126/126.

### Fixed — an update no longer dies with the Settings screen (app 1.18.1, released 2026-09-06 as `app-v1.18.1` — both tracks)
- **Leaving Settings mid-update abandoned the phone's half of it.** The three
  tracks (app, device daemons, full system) lived in the screen's State behind
  `if (!mounted) return;` — the device kept installing, but the verify loop
  stopped, progress vanished, and a reopened Settings started from scratch and
  offered the same update again over an install still running (Petr,
  2026-09-06). Now `UpdateCoordinator` (one per client, alive as long as the
  client) owns the flows; Settings renders it and calls into it, and the home
  screen's app bar shows a spinner leading back to Settings while anything is
  in flight. Same behaviour and wording otherwise. Six coordinator tests drive
  the flows with a bridge-like client (install drops the link, re-check answers
  late, busy reply) and no widget at all.

### Added — the app's player controls finally control something (app 1.18.0, released 2026-09-06 as `app-v1.18.0`)
- **Play/pause/next/previous now follow `nowPlaying.transport`** (PROTOCOL §5).
  They had been enabled and dead since the row existed: the bridge has no
  AirPlay/Roon backend (so `none`) and says `spotify-web` for Spotify, which the
  app ignored — the model did not even carry the field.
- **Spotify is driven from the phone through Spotify's Web API**, because
  librespot has no local control interface by design. Settings → *Spotify
  account* links one with OAuth 2.0 + PKCE (no secret anywhere), scopes limited
  to playback state/control, tokens in the Keychain/Keystore; the redirect
  `nexusq://spotify-callback` is registered on both platforms and accepted only
  for the pending attempt's `state`. Commands find the Q among the account's
  Connect devices **by the name librespot advertises** (exact match, else the
  single matching Speaker, never a guess) and handle `NO_ACTIVE_DEVICE` by
  transferring playback to the Q first. Premium-required, rate limits and "not
  among your devices" are said in a SnackBar rather than swallowed.
- The buttons are disabled for `none` and for `spotify-web` without a linked
  account (with a one-tap "Connect Spotify" offer), and a bridge that omits
  `transport` (pre-r33) reads as `none`. Pure rule table + 3 new test files
  (PKCE vectors incl. RFC 7636 appendix B, device matching, the control table).
- The Spotify client ID is injected at build time from 1Password by
  `build-apk.sh` / `release-ios.sh`; a build without it says so in the UI.
  Deployment target and Info.plist gained the URL scheme; dependencies:
  `url_launcher`, `app_links`, `http`, `crypto`.
- Not in any released build yet: needs the Spotify developer app (Petr) and an
  app release (1.18.0+51) on both tracks.

### Fixed — after a systemd upgrade, PID 1 has to re-exec before anything restarts
- **A system update that pulled systemd itself (261 → 262 on the Prague unit)
  left the running PID 1 unable to start any service** until `systemctl
  daemon-reexec`: every `restart` exited 127 with no message, `systemd-run`
  reproduced it, the same script ran fine from a shell. `_finish_system_update`
  restarts our daemons in exactly that window, so they all failed silently; the
  reboot that follows a systemd change hid it from the app path, and the
  hand-run `apk upgrade` (no reboot) showed it in the open.
- **`_systemctl_plan`** now orders the tail: `daemon-reexec` first when the
  transaction touched `systemd`/`systemd-*` (detected by `_systemd_changed`;
  `postmarketos-base-systemd` and friends are not systemd), a plain
  `daemon-reload` otherwise (packages replace unit files, and systemd was already
  warning about it), then the restarts in the fixed order. `install_system_update`
  reports `systemdChanged` alongside `rebootRecommended`. Pure function, six new
  cases in `tests/test_system_update_restart.py`.
- The cause behind the 127 is recorded as measured, not explained: one
  occurrence, reproduced twice on the same box, gone after re-exec.

## [1.15.2] — 2026-09-05 — six days dark on a healthy box, and the OTA that renamed it

Device **r93**, `nexusq-kernel-ota` **r5**, kernel unchanged (6.18.48-r0). Both
fixes were found by fixing the cottage unit, which had been offline since
2026-08-30 with nothing wrong except its network. Built and cut on the MacBook
(`PUBLIC_RELEASE=1`, cross-native kernel, 29/29 rootfs checks). Full record:
`docs/2026-09-05-six-days-dark-and-the-ota-that-renamed-the-cottage.md`.

### Fixed — the WiFi watchdog could strand the device it was healing (r93)
- **`heal()` bounced wlan0 with `nmcli device disconnect` + `device connect`, and
  a failed `connect` left the box dark for good.** `device disconnect` blocks
  NetworkManager's autoconnect until the next explicit connect or a reboot; on
  2026-08-30 23:30 the connect half failed (empty scan cache right after a
  `brcmf_escan_timeout`: *"A 'wireless' setting is required if no AP path was
  given"*) and the loop's `down` branch — "NM owns re-association" — did nothing,
  16 536 times, for six days. The box was healthy throughout (uptime, MQTT LWT,
  the lot); it simply had no link and no one to give it one.
- **Now there is a RECONNECT path:** a wlan0 that NM reports as plainly
  `disconnected` (state 30, or the momentary 120/failed) for `NQ_WIFI_DOWNS`
  consecutive checks (default 4 ≈ 2 min) gets a `wifi rescan` + `nmcli device
  connect`, which also clears the autoconnect block. States that are not ours —
  unmanaged/unavailable (radio off, driver gone) and anything NM is mid-activation
  on — reset the count and are left alone. Same cooldown as the heal, so it cannot
  storm. The decision is a pure function (`down_action`) pinned by
  `tests/test_wifi_watchdog_down_action.sh` (16 cases).
- `heal()` itself now rescans before connecting and retries once, and both
  `heal_result` and the new `reconnect`/`reconnect_result` events record whether
  wlan0 actually came back (`assoc`), so the log can never again show a "heal"
  followed by silence.
- Observed alongside, **not** fixed here: 122 heals in the 24 h after the unit's
  WiFi MAC was changed at runtime (2026-08-29 profile fix) — gateway ping at 100 %
  loss on −42 dBm signal, healed each time, recurring every ~10 min. After a
  reboot with the MAC set from boot: zero. Recorded in the docs note as an open
  question about changing the BCM4330's MAC on a live interface.

### Fixed — a kernel OTA renamed the unit (kernel-ota r5)
- **`stage-latest` turned the cottage Q into the Prague Q on both radios.** The
  per-unit WiFi MAC and BT address exist only as a flash-time byte patch of the
  DTB appended to the boot image (docs/2026-08-28); the kernel apk carries the
  DTS's first-unit values, and nothing carried the unit's own over. After its
  first kernel OTA (6.12 → 6.18.48) the cottage unit came up as
  `f8:8f:ca:20:48:e1` / BT `F8:8F:CA:20:49:E5`.
- **`stage-apk` now carries the booting slot's identity onto the new DTB** before
  packing — the same "reality against reality" rule as the initramfs carry-over,
  with the same refusal when it cannot: either side lacking exactly one 6-byte
  `local-mac-address` / `local-bd-address` aborts the stage instead of guessing
  (`NQ_KOTA_NO_IDENTITY=1` overrides, for a DTB that deliberately has none). A
  byte patch of 6 + 6 payload bytes; the blob's length and layout are unchanged.
- New `nq-kernel-ota identity [image|partition|dtb]` prints what a slot claims to
  be, `status` shows it for both slots, and `carry-identity <src> <dst.dtb>` is
  the manual form (it is what fixed the cottage unit on the day, applied to slot
  A's image and staged/tried/promoted like any kernel).
  `pmos/nexusq-kernel-ota/tests/test_identity_carry.sh` (17 cases) builds
  synthetic DTBs and boot images and proves the tool skips the decoy `d00dfeed`
  inside the zImage, moves exactly the identity bytes, and refuses ambiguity.

### Added — publishing from a second machine without regressing the fleet
- **`scripts/seed-ota-volume.sh`**: downloads every apk the published index
  lists, proves each is signed by the fleet key, and places them in this
  machine's build volume (foreign-signed same-name files are moved aside, never
  deleted). Before this, an `OTA_PACKAGES_ONLY` build on the MacBook would have
  been published over a volume holding every OTA package signed by the retired
  `pmos@local-6a93112c` key and no kernel newer than 6.12 — the publisher takes
  "the newest build of each package in the volume", and that was all of them.
- **`publish-ota-repo.sh` gains a per-apk signature gate:** every apk it is about
  to publish must carry `.SIGN.RSA.<fleet key>`, or the publish stops. The index
  signature alone never protected against this — devices verify each apk, and
  `apk upgrade --available` (what the app runs) re-installs a package whose repo
  copy differs, so one foreign-signed apk fails the whole transaction on every
  box.

### Fixed — the fleet key was installed for signing, not for trust
- **`scripts/install-fleet-signing-key.sh` put the key only into `config_abuild/`
  (what abuild signs with).** pmbootstrap 3 keeps a second copy of the world in
  `config_apk_keys/` — bind-mounted as `/etc/apk/keys` into the native, buildroot
  AND rootfs chroots, and filled exactly once at first init with whatever abuild
  key existed then. On the MacBook that was the retired `pmos@local-6a93112c`, so
  after 2026-08-31 the volume signed with the fleet key and trusted only the old
  one: the first build today died in abuild's post-build index update with
  `UNTRUSTED signature` on every fleet-signed apk (`Failed to create index`), and
  an image built there would have baked the retired key into `/etc/apk/keys` —
  the v1.13.0 drift again, from the machine that had supposedly been fixed.
- The script now has a **reconcile step that runs on every invocation, `--check`
  included**: the fleet public key must be in `config_apk_keys/`, any other
  `pmos@local-*` key there is moved to `retired/`, and every apk in
  `packages/*/armv7` not signed by the fleet key is moved to `.retired-<key>/`
  (an untrusted apk in the repo dir breaks the index update for *every* later
  build). Nothing is deleted. Ran on the MacBook: trust installed, 1 key retired,
  13 stale apks parked (among them the 6.12 kernel and `nexusq-glibc-rt`, which
  the next full build rebuilds under the fleet key).

### Fixed — the release scripts assumed bash 4 (`544ef09`)
- `publish-ota-repo.sh` and `verify-ota-parity.sh` used `mapfile`, which macOS's
  bash 3.2 does not have — so the first release ever cut on the MacBook stopped
  between writing the assets and publishing the OTA repo. Both now use plain
  `read` loops. Landed after the tag; the v1.15.2 OTA publish ran with the fix.

### Release — the first one cut end to end on the MacBook
- Full `PUBLIC_RELEASE=1` build on the MacBook (arm64 host, Docker 29.7.2):
  **13.5 min** wall-clock, kernel cross-native with no fallback,
  `scripts/verify-rootfs.sh` **29/29** (inside the builder image, see HANDOFF
  "macOS specifics" for the working invocation), rootfs bakes only the
  `eth-direct`/`eth-lan` profiles and no `authorized_keys`, `/etc/apk/keys` holds
  `pmos@local-6a42e957` and **not** `6a93112c`, apk db has
  `device-google-steelhead-1.0-r93` + `nexusq-kernel-ota-0.1.0-r5` +
  `linux-google-steelhead-6.18.48-r0`.
- Tag **`v1.15.2` → `9f96960`**. Assets: `nexusq-boot-v1.15.2.img` 6 713 344 B
  (sha256 `719889fb2d34069535e8aa9003aff69d4665f46a3cc3e3caa5c37e2954896861`),
  `nexusq-rootfs-v1.15.2-sparse.img.zst` ~627 MiB (sha256
  `b618f758e66c37e66136a2ea8b14fc5237a9ba3a71b1feeca0bfb04ae52ae5db`),
  `sha256sums-v1.15.2.txt`. OTA repo published as gh-pages `62e418a`: 11
  packages, r93 / r93 / kernel-ota r5 replacing r92 / r92 / r4;
  `verify-ota-parity.sh` **13/13 PASS**.
- Honest footnote: `package-release.sh`'s INSTALL.md gate refused the tag because
  the guide's `<!-- RELEASE: -->` marker still said v1.15.1, so the guide update
  (`8192f6a`) landed **one commit after** the tag. The gate did its job; the fix
  is in the release's docs, not in its tree.

### Fleet
- Šumperák Q: fleet key installed in `/etc/apk/keys` (it trusted only the v1.13.0
  image's `pmos@local-6a913e9e`), userspace r87 → r92 over OTA (access-file
  migration verified: same sha256 before and after), kernel 6.12.12-r52 →
  6.18.48-r0 via `stage-latest`/`try`/auto-promote, identity restored with a
  hand-carried DTB and a second trial boot. It is on **DHCP** since 2026-08-30
  (the old static address is gone), reachable as `nexus-q-sumperak.local`.
- **Both units on v1.15.2 the same evening**, via the app's path
  (`apk upgrade --available --ignore linux-google-steelhead`): cottage 19:16 CEST
  → r93 + kernel-ota r5, watchdog restarted with a new `start` marker carrying
  `downs_to_reconnect:4`, `nq-kernel-ota status` identity slot A/B =
  `wifi f8:8f:ca:05:1f:11 bt f8:8f:ca:73:ac:9c`; Prague 20:18 CEST → r93 + r5
  (74 packages, including Alpine edge's systemd 261.2 → 262_rc1 in place),
  identity `wifi f8:8f:ca:20:48:e1 bt f8:8f:ca:20:49:e5` — the first unit's,
  correct.

### Known issues
- **Open — a service exec path broke after systemd was upgraded in place, until
  `daemon-reexec`.** On the Prague Q, right after the OTA that took systemd
  261.2 → 262_rc1, `systemctl restart nexusq-wifi-watchdog` crash-looped with
  `status=127` and **no output from the process** (15 restarts); `systemd-run …
  /usr/bin/nexusq-wifi-watchdog` reproduced it while the same script from an ssh
  shell ran fine. After `systemctl daemon-reexec` it started first try
  (`NRestarts=0`) and nothing else was failed. The cottage unit, whose PID1 was
  already the new binary (it took 262_rc1 at 18:09 and rebooted twice), never
  showed it. Hypothesis, not proven: the old running PID1 spawning services
  against the freshly installed 262 userland. `nexusq-control`'s system update
  lists systemd in `_REBOOT_HINTS` but restarts services after an upgrade — it
  should `systemctl daemon-reexec` (or ask for a reboot) when systemd was among
  the upgraded packages. Not fixed in this release — **fixed in `nexusq-control`
  r36, OTA-only, the same evening (see `[Unreleased]` above).**
- Two build observations, not blockers: **250 files in the kernel apk carry
  gid 12345 with uid 0** (`/boot/*`, `/usr/lib/modules/6.18.48-r0/**`, the
  `lib/firmware/brcm` dir) — cross-native `package()` runs with pmos's group;
  modes are 644/755 so it is harmless, but look at it in the next kernel pkgrel.
  And the full pipeline **reused `nexusq-kernel-ota-0.1.0-r5.apk` from the
  failed 17:11 attempt** (no `--force` for that aport); its `nq-kernel-ota` md5
  matched the working tree so the image is correct, but the pipeline should
  `--force` every OTA aport whose pkgrel changed.

## [1.15.1] — 2026-09-01 — the input that was playing to nobody

Device **r92**. One bug, found from the only symptom it ever produced: "audio
doesn't work". Full record: `docs/2026-09-01-loopback-source-stolen.md`.

### Fixed — PulseAudio moved an input's source, and nothing said so
- **USB audio (and Roon) could go silent while every check passed.** The unit read
  `active`, `alsaloop` was running, the gadget's `Capture Rate` said 48000, and the
  service logged "USB audio live again" — with nothing coming out of the amp.
- Cause: PA's stock **`module-switch-on-connect`** makes each newly appeared source
  the default **and moves existing source-outputs onto it**. So `roon-nexusq`
  loading its `roon_in` source dragged the USB `module-loopback` off `usb_in`. From
  then on the amp played Roon's (silent) loop while the USB host streamed into a
  source nobody read. It is **mirror-symmetric**: USB audio starting stole Roon the
  same way — whichever input came up last won.
- Fixed with **`source_dont_move=true`** on both loopbacks (`nexusq-uac2-in`,
  `roon-nexusq`). Only the capture side is pinned; the sink-input stays movable, so
  an input still follows the output the app selects.
- **Why it hid for a whole listening session:** `ensure_modules` supervises module
  *existence*, and the module stayed loaded — only its binding changed, and PA logs
  no move. The 2026-08-27 supervisor was built for the neighbouring failure (a
  loopback *vanishing* when another alsa-source is unloaded) and cannot see this one.
- Seen failing and seen holding, on the device: a forced
  `pactl move-source-output <id> roon_in` now returns `Failure: Invalid argument`,
  and unload/reloading `roon_in` — exactly what turning Roon off and on does, the
  original trigger — leaves the USB loopback on `usb_in`. Pinned by
  `tests/test_loopback_source_pinned.sh`, which asserts the flag is on the
  `load-module` command itself, not merely in a comment.

### Known issues
- **The Šumperák Q still cannot OTA at all** — it trusts `pmos@local-6a913e9e`
  while the index is signed `6a42e957`. Unchanged from v1.15.0, and it means that
  box does not get this fix over the air either. *(Resolved 2026-09-05 — fleet key
  installed, r92 + 6.18.48 applied, then r93 the same evening; see `[1.15.2]` → Fleet.)*

## [1.15.0] — 2026-08-31 — mainline 6.18 LTS, and builds that take six minutes

Device **r91**, kernel **6.18.48-r0**. Full record:
`docs/2026-08-31-kernel-6.18-lts-and-the-rollback-that-disarmed-itself.md`.

### Changed — mainline moves to 6.18 LTS (2026-08-31)
- **The kernel is now mainline 6.18.48**, up from 6.12.12 — 95 stable releases and
  six minor versions. Target is the newest LTS, chosen over 7.1 (what
  `linux-postmarketos-omap` runs) because rebasing 46 patches is not something to
  repeat every nine weeks.
- The patch stack was replayed as **git commits** (`~/nexusq-build/kstack`, two
  pristine tarballs as base commits, so `rebase --onto` needs no 5 GB clone).
  46 patches in, **44 out**, 3 trivial conflicts.
- **Patches 0004 and 0032 are gone — upstream fixed both independently.** Verified
  by reading the 6.18 source, then confirmed on the device (`clk32kaudio` and
  `twl6030-clk` are present, so the BCM4330 sleep clock survives).
- Booted in 48 s, health-gated promote, **zero dmesg errors**. `vdd_mismatch = 0`:
  350 MHz → 1 025 000 µV and 1200 MHz → 1 380 000 µV, stock voltages exactly.
  Staged image 6 709 248 B, under the ~6656 KB U-Boot caution — but it GREW:
  like for like against 6.12's 6 506 496 B (same 958 080-byte initramfs) the boot
  image is ~200 KB bigger, so headroom fell from 302 KB to 104 KB.

### Fixed — promote was disarming the rollback it exists to protect (2026-08-31)
- `nq-kernel-ota promote` reconciles the package database with
  `apk add --upgrade`, and apk **deletes the outgoing package's files** — taking
  all 155 modules of the previous kernel with them. A comment claimed this was
  safe post-promotion. It is not: `restore` puts the *old* kernel back, and a
  kernel with no `/lib/modules` has no cfg80211, so no WiFi, on a device with no
  serial console.
- The outgoing module tree is now stashed across the upgrade and put back,
  unowned by apk, while its backup image still exists (`nexusq-kernel-ota` r4).
- ⚠️ The bug was **seen failing**; the fix has not yet been seen working. Proof
  needs the next kernel OTA cycle.

### Fixed — the kernel never needed qemu (2026-08-31)
- Every pmbootstrap call passed `--no-cross`, overriding the aport's own
  `pmb:cross-native`. `docker-build.sh` gains a Phase 7e that builds the kernel
  cross-native: **108 s instead of 1983 s, 18.4x**. `NEXUSQ_KERNEL_NO_CROSS=1`
  restores the old path for an A/B.
- **And neither did anything else** (`ea0fcbb`, later the same day). The other
  nine pmbootstrap calls still passed `--no-cross`, so every userspace armv7
  package — systemd included — was compiled under emulation. Cross-compiling all
  of them took a **full build from 4080 s (1 h 8 min) to 399 s (6 min 39 s),
  10.2x** — both measured on a warm volume with Phase 9 install + Phase 10 export,
  and all ship gates passing on the resulting image (libpython integrity clean,
  speexdsp our NEON build, `PUBLIC_RELEASE=1` leaving no access files behind).
  pmbootstrap reports `cross compiling: cross-native2` and pulls `gcc-armv7` into
  the native chroot, so it is genuinely cross-compiling, not falling back.
  `NEXUSQ_NO_CROSS=1` puts userspace back on qemu — deliberately a *second* flag,
  because one switch over two different mechanisms cannot be bisected.
- The two paths produce **equivalent, not identical** kernels — both payloads
  decompress to exactly 19 999 328 bytes, and 99 % of the differences are
  constant-delta `movw` address shifts from a 93-byte compiler-name string, plus
  address-indexed kallsyms. The `posix_spawn` error the old comments blamed the
  toolchain for is also what a concurrently-zapped buildroot looks like.

### Known issues
- **Ethernet unverified on 6.18** — no cable attached; patches 0006/0008/0012
  only prove themselves after a cold power-cycle. HDMI, fastboot-over-ssh (0044),
  USB-host re-probe and USB Audio latency are also not yet exercised.
- **An accidental 106-package Alpine edge upgrade ran on the Prague Q** on
  2026-08-31 (`apk upgrade` where `apk add --upgrade <pkg>` was meant). Harmless,
  but the kernel is no longer the only changed variable — do not assume 6.18 is
  the cause of a later misbehaviour without checking.
- **Three patches applied with zero fuzz and did not compile** (0005, 0029, 0007).
  A clean `patch` apply is not a build. Pre-flight with a local full kernel build
  (arm-gnu-13.3, 102 s, no docker) before booking the shared build volume — but
  it is an API-drift gate only, not proof the shipped kernel is good.
- **`172.16.42.1` now answers as the Nokia Lumia**, not the Q. `nqctl` auto-mode
  tries USB before WiFi and reports the Q unreachable when OPNsense is down.
  Verify `hostname` before writing to any host.

Device **r90**. Full record:
`docs/2026-08-30-release-reaches-nobody-and-the-flag-the-gadget-had.md`.

### Fixed — a release is two publishes, and only one of them ran (2026-08-30)
- **v1.14.2 shipped device r89 as an image while the OTA repo still served r87.**
  The `gh-pages` branch was last published on 08-28; the GitHub release was cut on
  08-30. Both come out of the same build volume, but `package-release.sh` and
  `publish-ota-repo.sh` were independent commands and nothing tied them together —
  `package-release.sh` did not contain the string "OTA". So nothing already in the
  field could be *offered* the release, and every UI said "up to date", because a
  device cannot be behind a version its repo does not carry. Confirmed on the
  Prague Q: `device-google-steelhead-1.0-r87` installed, with `apk audit` reporting
  `U usr/bin/nexusq-uac2-in` — the r88 fix hand-copied over an r87 package, which
  any `apk fix` or reflash would have silently undone.
- **`package-release.sh` now publishes the OTA repo and then gates on parity.**
  `--no-ota` skips the publish; nothing skips the gate.
- **`scripts/verify-ota-parity.sh`** — new. Every package in the OTA set must be at
  the same version in the *released rootfs* and the *published index*, and the key
  baked into the image must be the key that signed the index. Judged against the
  rootfs, never against the build volume the apks came from: that comparison is
  circular and agrees with itself however far behind the repo has fallen. Fails
  closed on every "cannot look" path — an unfetchable index is a failure, not an
  assumption.
- **`pmos/ota-signing-key.rsa.pub`** — the fleet's public key, recorded at last.
  The drift guard added on 08-29 was wrapped in `if [ -f … ]` with no `else` and
  this file was never committed, so the one check written to stop key drift did
  nothing, always. Verified byte-identical against the live device before being
  committed. Its private half is now also backed up in 1Password ("nexusQ OTA
  signing key (fleet)"); until today its only copy was inside a docker volume.
  **The Prague Q trusts `pmos@local-6a42e957` — the same key this desktop signs
  with**, which answers the question the MacBook's handover could not (neither box
  was reachable from there) and makes "build releases on the desktop" free.
- **`pmos/ota-packages.list`** — the OTA package set in one place, read by both the
  publisher and the gate. It previously existed only inside `publish-ota-repo.sh`,
  where an omission fails silently (how r80 shipped against a missing
  `nexusq-rootfs-ab`); a second copy inside the gate would have let the gate check
  the same subset as the bug.
- Tests: `scripts/tests/test-verify-ota-parity.sh`, 7 cases. The gate was then
  **mutated** to prove they are not decorative — disabling the version comparison
  turns test 2 red, downgrading the unfetchable-index failure turns test 6 red.

### Fixed — the USB-audio park probe was 99 % of all time above 350 MHz (2026-08-30, device **r90**)
- r88 parks `alsaloop` when the USB host stops sending, then duty-cycles a probe to
  notice it coming back — its comment budgeted "roughly 2 s of work every 30 s".
  Measured at 1 Hz for 300 s, detached: the probe ran **9,0 % of wall time and sat
  at 1200 MHz for 77,3 % of it**, against 0,11 % while parked. Relative dynamic
  power **1,13× → 1,54×** — a permanent +36 % on idle MPU power for as long as the
  TV box is powered on and not playing. The unit's own accounting: `Consumed
  1h 13min 26s CPU over 17h 45min wall` = 6,9 % of a core.
- The comment said the gadget exposes no "host is streaming" flag. It does:
  `u_audio` registers `numid=4,iface=PCM,name='Capture Rate'` on the gadget card,
  and it read **0 throughout two probe cycles including while the probe held the
  PCM open** — so it tracks the host's alt-setting, not our own open. It was missed
  because it is `iface=PCM`, not `MIXER`, so `cget name=…` returns nothing.
- **`nexusq-uac2-in` now polls that flag instead of starting a bridge to see whether
  one would have anything to carry.** Not as "non-zero means wake": the flag says
  whether the stream is OPEN, not whether audio is ARRIVING, and parked from a
  wedge that distinction is the whole bug — a naive version unparks, finds input
  still frozen, re-parks, and flaps forever. The action depends on why we parked,
  in `park_action()`, kept pure and marked `TESTABLE:` so
  `pmos/device-google-steelhead/tests/test_uac2_park_action.sh` extracts the real
  function; the naive version turns 4 of its 8 cases red.
- **The replacement's own cost was measured before shipping**, because this file
  already carries a scar about `pactl` forks costing 4,6 % of a core: `amixer cget`
  is **19,5 ms at 1200 MHz (~67 ms at 350)** — *more* expensive than that `pactl`
  call. Polled every tick it would have burned ~2,2 % of a core, so it is thinned
  to every 4th tick (12 s).
- Result, same sampler and an idle box: **350 MHz 85,40 % → 90,40 %**, 1200 MHz
  **7,05 % → 0,17 %**, gadget substream open 9,0 % → **0,0 %**, relative dynamic
  power **1,54× → 1,21×**. Waking is also *faster* than before: ≤12 s against the
  old 30 s retry. A/B'd rather than guessed — a 30 s poll gives 91,37 %, so the
  fork costs ~1 pp and 12 s buys back up to 18 s of music after pressing play.
  `NQ_UAC2_PARK_POLL_TICKS` moves it.

### Security — the OTA repo published the WiFi PSK for four weeks (2026-08-30)
- **Every `device-google-steelhead-*.apk` published to the PUBLIC `gh-pages` branch
  from r62 (2026-08-02) through r90 contained
  `etc/NetworkManager/system-connections/wifi.nmconnection` with the WPA PSK in
  plain text**, plus `root/.ssh/authorized_keys` and `etc/skel/.ssh/authorized_keys`.
  The APKBUILD installs those files whenever they are staged non-empty, which is
  what a build from the private overlay does; `PUBLIC_RELEASE=1` truncates them to
  empty placeholders and the package then ships none of them.
- **Why nothing caught it.** `scripts/release-preflight-no-secrets.sh` has guarded
  the rootfs IMAGE since 2026-07-02 and does its job. The identical bytes travel
  one directory away inside the *package*, which goes to a public URL — and no gate
  was ever pointed at the packages. Found only because a release-time run of the
  image gate reported "PERSONAL build" and prompted a look inside the apk.
- **`scripts/verify-apk-no-secrets.sh`** — new, and wired into
  `publish-ota-repo.sh` ahead of the push: it opens every apk and fails on a
  `*.nmconnection` carrying `psk=`, a non-empty `authorized_keys`, a private key,
  or a shadow file. Fails closed when it cannot read an apk.
- **`device-google-steelhead` was held back from OTA entirely**, because a clean
  rebuild of the *same* package is not a safe substitute: apk deletes files that
  leave a package's file list, so a device upgrading from a personal build to a
  clean one loses its WiFi profile and its root `authorized_keys` — offline and
  locked out. The daemons kept updating over the air throughout. The holdback was
  lifted the same day by r91, which moves the access out of the package properly
  and migrates existing boxes across (see the next section).
- **`gh-pages` history rewritten** to a single parentless commit; a fresh clone
  carries none of the 43 affected commits. ⚠️ A force-push does not garbage-collect
  — the old commits stay fetchable from the GitHub API **by SHA** until GitHub GCs
  them, so **the PSK must be treated as compromised and rotated.** That rotation,
  not the rewrite, is the actual remediation.

### Changed — baked access left the package, so the config package can be published again (2026-08-30, device **r91**)
- Holding `device-google-steelhead` back from OTA fixed the leak but cost the
  ability to ship device config over the air at all. The real fix is that the
  access files stop being **package content**:
  - the APKBUILD no longer installs `/root/.ssh/authorized_keys`,
    `/etc/skel/.ssh/authorized_keys` or the NetworkManager WiFi profile;
  - `docker-build.sh` writes them straight into the rootfs at the end of Phase 10
    — where it already loop-mounts the image for the ship gate — so a fresh flash
    still comes up reachable, which is the entire reason they were baked;
  - `PUBLIC_RELEASE=1` skips that step, as before.
- **Existing boxes are migrated, not broken.** apk DELETES files that leave a
  package's file list, so an unguarded r90 → r91 upgrade would take a device's
  WiFi profile and root `authorized_keys` with it — offline *and* locked out.
  `device-google-steelhead.pre-upgrade` stashes them (preserving mode: NM
  silently ignores a profile that is not 0600, and a silently ignored profile is
  a box that boots with no WiFi and no clue why) and `.post-upgrade` restores
  whatever the new package did not bring back, then clears the stash.
- Tested off-device in `pmos/device-google-steelhead/tests/test_access_migration.sh`
  — 9 cases in a throwaway container playing the part of the device, including
  mode preservation, not clobbering a file the new package legitimately ships,
  and a second run not resurrecting a since-deleted file. **Watched failing:**
  with the migration stubbed out, the three "files survive" cases go red, which
  is precisely the outage being prevented.
- `device-google-steelhead` is back in `pmos/ota-packages.list`.

### Fixed — the install guide can no longer go stale in silence (2026-08-30)
- `INSTALL.md` was still titled *v1.11.0* and told people to flash
  `nexusq-boot-v1.11.0.img`, four releases on. Not neglect: it had twelve commits
  and kept gaining correct new sections, all bolted onto a v1.11.0-era spine,
  because **nothing in the release process owned it** — `package-release.sh`
  produces `nexusq-boot-<ver>.img` and never looks at the guide.
- It now carries a `<!-- RELEASE: vX.Y.Z -->` marker, and `package-release.sh`
  **refuses to cut a release the guide does not name**. Artifact list corrected to
  the v1.14.2 files.

### Verified on the live unit — the fast path works, and playback is free (2026-08-30, 21:59)
- **`Capture Rate` goes non-zero during real playback**, confirmed with Petr
  playing from the TV box. Until then it had only ever been *observed* reading 0,
  so only half the mechanism was proven: parking when the host goes quiet. The
  unpark half was inferred from how `u_audio` works, not seen. The whole cycle is
  now on record:
  ```
  Capture Rate = 48000                                   (was 0 all day)
  hw_ptr 8580720 -> 8677296 over 2 s                     audio genuinely flowing
  alsaloop running (pid 6727)                            the bridge came back
  21:59:04 nexusq-uac2-in: host started streaming at 48000 Hz — USB audio live again
  ```
- **And playing music costs the same as sitting idle.** 240 s, detached, box
  actually playing:

  | | idle (parked) | **playing** | this morning: idle with the probe |
  |---|---|---|---|
  | 350 MHz | 90.40 % | **90.11 %** | 85.40 % |
  | 1200 MHz | 0.17 % | **0.29 %** | 7.05 % |
  | CPU busy (of 2 cores) | 9.6 % | **33.7 %** | 8.2 % |
  | die | 58.7 °C | **60.2 °C** | 59.0 °C |
  | relative dynamic power | 1.21× | **1.19×** | 1.54× |

  The CPU does 3.5× the work and the energy does not move, because all of it
  happens at 350 MHz where a second is cheap. **A Q playing music now costs less
  than a silent one did this morning** (1.19× vs 1.54×) — one more argument for
  judging this device by its OPP mix and never by CPU per cent.
- ⚠️ A spot read taken *inside* an ssh session said 1200 MHz / 65.4 °C and looked
  like a regression. It was the ssh session: an open shell drags the OPP up within
  seconds. Only the detached sampler above is evidence.

### Known issues
- **The Šumperák Q still cannot OTA at all** — it trusts `pmos@local-6a913e9e`
  while the index is signed `6a42e957`, so it is still exposed to the 28-hour spin
  and cannot receive this fix over the air. Needs the key copied into
  `/etc/apk/keys` by hand, or a reflash from an image built on the desktop.

## [1.14.2] — 2026-08-30 — Spotify Connect survives a DHCP move, and two gates stop lying

Device **r89**. A small release with a common thread: three of the four things
fixed here were **invisible while broken** — a service that stayed alive and
listening while the device vanished from the network, a build gate that passed
because it could not read the files it judges, and another that quietly did not
run at all.

### Fixed — two release gates that reported success when they had not looked (2026-08-30)
- **Section 4 passed when it could not READ the profiles.** The MAC gate added a
  day earlier parses `cloned-mac-address` out of each `*.nmconnection` — files
  that are mode 600 and root-owned. Run as a non-root user, every `sed` failed
  with "Permission denied", each value came back **empty**, and empty is the
  "absent is fine" case: **PASS**. A gate whose entire purpose is catching a
  pinned MAC returned green precisely when it had been unable to open a single
  file. An unreadable profile is now a **failure** that names the files and says
  to re-run as root.
- **The python3 integrity gate silently did not run.** `GATE` was the bare
  relative path `scripts/verify-libpython-clean.py`, so it resolved only when the
  cwd happened to be the repo root; anywhere else it printed a `say` line —
  neither pass nor fail — and the run quietly had one gate fewer. It now resolves
  from the script's own location, and a missing gate script is a failure rather
  than a shrug.
- Both surfaced on the r89 build, from a run that reported **28 passed** instead
  of 29 with no failures shown. The r89 verification itself was re-run as root
  from the repo root and is sound (29/0) — what was broken was the gates' ability
  to *report* being unable to check, which is the failure mode a release gate
  exists to prevent.

### Fixed — a service pinned to an IP address it never re-reads (2026-08-30, device **r89**)
- Moving the cottage Q from a static address to DHCP made it **vanish from
  Spotify Connect**, and nothing said so. `librespot-nexusq` passes
  `--zeroconf-interface <wlan0 IPv4>` because librespot 0.8.0 ships only the
  libmdns backend, which otherwise also advertises the unreachable usb0 gadget
  IP — and 0.8.0 accepts **only an address** there, never an interface name. So
  the address is captured once, at start, and never re-read. Afterwards:

  ```
  libmdns::fsm error sending packet Os { code: 99, kind: AddrNotAvailable }
  ```

  librespot stayed alive and listening on 37879, so systemd saw a perfectly
  healthy service while the Q was invisible to every client. A DHCP lease landing
  on a different address does the same thing.
- **`85-nexusq-zeroconf-rebind`**, a NetworkManager dispatcher, now compares the
  live wlan0 IPv4 against the address librespot is *actually* running with, read
  from its own `/proc` cmdline — reality against reality, no state file to drift
  — and restarts it only when they genuinely differ. Verified both ways on the
  device: an address change re-pinned it, and a second `con up` on the **same**
  address left the pid untouched, so a lease renewal is a no-op.
- avahi was never affected: it is constrained by interface **name**
  (`allow-interfaces=`), which no address change can invalidate. The lesson is
  the narrow one — *pinning to a name survives what pinning to an address does
  not*, and where an API allows only the address, something has to watch it.

## [1.14.1] — 2026-08-30 — a stuck USB-audio bridge that cooked the box, and two gates that should have caught it

A bug-fix release, found by picking up a routine idle-OPP measurement and
discovering the Prague unit had spent **28 hours at 1200 MHz and ~78 °C** because
a USB-audio bridge was spinning on a host that had stopped sending. The device
fix is `device-google-steelhead` **r88**.

The other two entries are gates for failures that were **silent by
construction** — an upstream firmware URL that started 404ing into an image with
no WiFi and no BT, and a stale WiFi profile pinning another unit's MAC. Both
would have passed every check this project had.

### Fixed — the WiFi/BT firmware fetch 404'd, and the build called that success (2026-08-30)
- linux-firmware's canonical home moved to GitLab, so the kernel.org cgit
  `plain/brcm/brcmfmac4330-sdio.bin` path hardcoded in `docker-build.sh` now
  answers **404** — and the failure branch merely warned before falling through
  to the **empty `firmware-google-steelhead` package**. A green build, a
  flashable image, **no wlan0 and no BT**. This is the exact trap that bit the
  first v1.8.1 flash, re-armed by an upstream URL change rather than a mistake.
- `BRCMFMAC_URL` is now an ordered mirror list (GitLab canonical, kernel.org
  second). More importantly the fallthrough is gone **for maintainer builds**:
  when the proprietary overlay is present — i.e. a build meant to be flashed —
  an unfetchable blob is now `exit 1` naming the cache path, instead of a
  silently crippled image. A public clone with no overlay still gets the empty
  package and a green build, unchanged: that asymmetry is the point.
- The blob is cached at `./firmware/brcmfmac4330-sdio.bin` (gitignored).
  v1.14.0 is **not** affected — its `firmware-google-steelhead-1-r2.apk` is
  181316 B of real blobs; the empty fallback is 1203 B.

### Fixed — a UAC2 host that stops sending without closing the stream cooked the Q for 28 h (2026-08-30, device **r88**)
- **Found by picking up a routine idle-OPP measurement.** From 2026-08-28 19:14
  the Prague unit sat at **1200 MHz / 1380 mV, die 77.8 °C mean and 90.6 °C peak,
  with 350 MHz residency at 0.1 %** (median; the idle goal is >90 %). It stayed
  there for 28 hours and nothing noticed.
- **Root cause, and it is not what XRUN suggests.** The USB host stopped sending
  but left the stream open. The gadget capture substream then reads
  `state: RUNNING` with **`hw_ptr` frozen at 0** — live-looking, delivering
  nothing. alsaloop has no input, so the aloop playback side **underruns** into
  XRUN, and `--sync=simple` never recovers. alsaloop then neither exits nor
  blocks: it **spins**, 19–25 % of a core, 13 h 33 min of CPU over 1 d 15 h wall.
- Two separate blind spots let it run unattended for a day and a half:
  - `nexusq-uac2-in` supervised alsaloop with **`kill -0`** — process liveness,
    which a spinning process passes forever. Its own comment assumed an xrun
    would make alsaloop *exit*.
  - `nq-uac2-silence` sat in a **blocking `Popen.stdout.read(n)`**. With the
    producer wedged it never returned, so the watcher stopped logging entirely
    at 19:14:03 and was simply absent for 28 h.
- **Fixed by measuring the right thing: is INPUT arriving.**
  - `nexusq-uac2-in` tracks the gadget's `hw_ptr`. Input frozen ⇒ the host is
    gone ⇒ **park alsaloop** rather than restart it, and duty-cycle a short probe
    (~4 s per 30 s) to notice the host coming back — parked, `hw_ptr` cannot be
    watched, and the gadget exposes no "streaming" flag (its configfs attributes
    are all static). Input flowing but XRUN persisting ⇒ a genuinely wedged
    alsaloop ⇒ restart it. Restarting into an absent host only re-wedges, which
    an intermediate version did every 9 s until the gate on `INPUT_MOVING` was
    added — an empty previous reading must not count as movement.
  - `nq-uac2-silence` reads through `select()` with a timeout
    (`NQ_UAC2_READ_TIMEOUT_S`, default 5 s) and reports a producer that has gone
    quiet instead of disappearing. Readers now spawn with `bufsize=0`, because
    `select()` polls the descriptor and would miss bytes parked in a Python-side
    buffer.
- Verified on the device: parked cleanly (`no input from the USB host for 12 s`),
  **1200 MHz / 85 °C → 350 MHz / 63 °C, 94 % idle**, alsaloop absent 28 s out of
  every 32. Both new paths unit-tested off-device (wedged reader, EOF, short and
  full reads; XRUN transient vs confirmed, counter reset, missing status file).
- ⚠️ The probe still costs ~1–2 s of alsaloop spin per 30 s while parked.
  `NQ_UAC2_PARK_RETRY_S` / `NQ_UAC2_PROBE_S` tune it; a cheaper probe that does
  not involve alsaloop at all is the obvious follow-up. *(Follow-up taken the
  same day — and the cost was ~4× that estimate: see `[Unreleased]`, device
  **r90**, which reads the gadget's `Capture Rate` control instead of probing.)*

### Fixed — a build-time gate for the cloned MAC, because fixing the generator was not enough (2026-08-29)
- The 2026-08-28 per-unit identity fix is correct in the repo and **still left a
  device wearing the wrong MAC**. `wifi-sumperak-internety.nmconnection` was
  generated between `1fb7f33` (multi-site profiles, MAC still hardcoded) and
  `50e57c0` (`cloned-mac-address=permanent`) — a few hours the same day — then
  injected and never regenerated. A fix to a generator does not reach the
  artifacts it has already written, and NetworkManager logs nothing when a
  profile's explicit `cloned-mac-address` overrides the `wifi-stable-mac.conf`
  default. The cottage Q therefore ran the Prague Q's `f8:8f:ca:20:48:e1` while
  its own `f8:8f:ca:05:1f:11` sat unused in `ethtool -P`.
- **`scripts/verify-rootfs.sh` section 4** now fails any image whose baked
  `*.nmconnection` pins a literal MAC (absent / `permanent` / `preserve` pass).
  Tested both ways. This catches at build time what nothing catches at runtime.
- Bluetooth was never affected — the BD_ADDR comes from the DTB with no NM layer
  above it. `docs/2026-08-28-per-unit-bt-wifi-identity.md` carries an addendum
  saying its own "verified on the device" block stopped being true the next day.

### Fixed — the second Q's MQTT telemetry, and the shared identity it exposed (2026-08-29)
- The cottage Q had simply never been provisioned: `nexusq-mqtt.service` skipped
  every boot on `ConditionPathExists=/etc/nexusq/mqtt.json`, which a reflash had
  removed. **A reflash silently un-provisions telemetry** and the only symptom
  is silence — that journal line is the whole diagnosis.
- Its broker was reachable in principle and not in practice: mosquitto at the
  cottage was bound `127.0.0.1` (a zigbee2mqtt-only config), and the Prague
  broker is unroutable from the Q, which is not on Tailscale. Fixed on the Pi:
  LAN listener plus a `topic nexusq-sumperak/# out 1` bridge rule, because
  discovery rides the existing `homeassistant/#` rule but the **state does
  not** — without it HA creates entities that never update.
- 🔴 **`<prefix>/health/state` is flat** — no per-device component, only the
  discovery configs are namespaced by `node_id`. Two Qs on the default prefix
  interleave their payloads into one topic. Documented as a hard requirement in
  `userspace/nexusq-mqtt/README.md`; one prefix per device.
- And underneath it, both units reported `node_id nexusq_f88fca2048e1` — the
  cloned-MAC fault above — so they shared one Home Assistant device, every
  `unique_id`, and overwrote each other's retained discovery configs on each
  reconnect. Both now publish independently:
  `nexusq_f88fca2048e1 → nexusq/#` (Praha),
  `nexusq_f88fca051f11 → nexusq-sumperak/#` (chalupa).
- Repair note for a live unit: flipping the profile to `permanent` keeps the IP
  when it is `method=manual`, and belongs in a detached `systemd-run` unit that
  restores the backup if the link does not return — the profile being edited is
  usually the only way in. Afterwards restart `nexusq-mqtt` on the *other* Q so
  it republishes the discovery configs that were overwritten.
  `docs/2026-08-29-mqtt-at-the-cottage-and-a-cloned-mac.md`

## [1.14.0] — 2026-08-29 — rename the Q from the app · per-unit Bluetooth/WiFi identity · the name once, in your colour

The first release with **two Nexus Qs in mind**: one box can now be renamed from
the phone without a cable, and a second unit no longer inherits the first one's
Bluetooth address and WiFi MAC. The image itself keeps the DTS defaults — a
second unit gets its own addresses by the documented in-place DTB patch
(`docs/2026-08-28-per-unit-bt-wifi-identity.md`), which needs no kernel rebuild.

Device side: `nexusq-control` **r34** (setName over the LAN) and **r35**
(`getState` stops serving the boot-time name). Companion app **1.17.2+49**,
released separately as `app-v1.17.2`.


### Fixed — release engineering: the secrets gate, the packaging, and a signing key that had drifted (2026-08-29)
- The **no-secrets gate could not run on macOS** (it needs `debugfs`), so the one
  step that stops a WPA PSK reaching GitHub was quietly a Linux-only step. It
  now re-execs itself in a container when `debugfs` is missing. Proven both
  ways: it passes a clean image and aborts on a purpose-built image carrying
  `wifi-sumperak.nmconnection`.
- It also checked **one filename**. `gen-wifi-profile.sh` grew multi-site support
  the day before and writes `wifi-<site>.nmconnection` too, so a single
  hardcoded name waves the rest through. Widening it to the whole
  `/etc/NetworkManager/system-connections` directory then failed the release on
  `eth-direct` / `eth-lan` — wired profiles the device package ships **by
  design**, with no secret in them. A gate that cries wolf gets skipped, so it
  now checks the property that matters: it reads each profile and refuses one
  that stores a secret (`psk=`, `password=`, `wep-key=`, …) or is a WiFi profile
  at all (the SSID is personal even with the key elsewhere). Verified against
  both — a planted `wifi-sumperak.nmconnection` aborts, the shipped ethernet
  pair passes.
- **`scripts/package-release.sh`** — packaging was prose in HANDOFF.md, retyped
  by hand each release. It is a script now, with the gate wired in front of it.
- **The OTA repo is signed with a key no current image trusts.** The published
  index carries `pmos@local-6a42e957`; the v1.13.0 image bakes
  `pmos@local-6a913e9e`, so a freshly flashed Q answers every `apk update` with
  `UNTRUSTED signature` and both update buttons in the app are silently dead.
  `publish-ota-repo.sh` now discovers its key and refuses to publish under one
  that differs from `pmos/ota-signing-key.rsa.pub`.
  ⚠️ The guard prevents the next outage; it does not repair the current one —
  the fleet still has to converge on one key. `docs/2026-08-29-ota-key-drift.md`.
- ⚠️ **A clean clone builds an image with no WiFi and no Bluetooth.** The BCM4330
  blobs are gitignored, and the build falls back to an EMPTY
  `firmware-google-steelhead` with a single warning — and then succeeds. The
  first v1.14.0 build was exactly that. Copy `private/firmware/*` into
  `firmware/` first, and verify in the finished rootfs (`BCM4330B1.hcd` must be
  51 813 B), not in the log.

### Fixed — a rename did not reach the home screen (2026-08-29, app **1.17.2+49**)
- Renaming the Q from Settings changed it everywhere except the one place it is
  actually read: the name under the sphere kept showing the old one.
- Two independent causes, both fixed:
  - the bridge broadcasts `deviceInfoChanged` on every rename (to every client,
    so a second phone follows along too) and the app's controller simply had no
    case for that event;
  - `getState` carries a `name` that nexusq-control snapshots at start-up and
    never refreshed, so even once the event landed, the next 25 s heartbeat
    probe would have restored the pre-rename name — permanently.
- The app now takes identity from `getDeviceInfo` + `deviceInfoChanged` only and
  ignores `getState`'s copy of it, which makes the fix work against a device
  that has not been updated yet. `nexusq-control` **r35** additionally keeps its
  own state dict in sync, so `getState` stops lying to any other client.

### Changed — the device name is shown once, in the theme's colour (2026-08-28, app **1.17.1+48**)
- The name was printed twice on the home screen: in the app bar and again under
  the sphere. The app-bar copy is gone; the one under the sphere stays, where it
  reads as a label for the ring above it.
- It now takes the colour of the selected **light theme** and follows it when the
  theme changes.
- ⚠️ Not simply `theme.primary`: the **Off** theme is `0xFF000000`, and black on
  this black canvas would erase the only text saying which box you are looking
  at. Anything too dark to read falls back to white, decided by relative
  luminance rather than by theme name, so a future dark preset is covered too.
  The threshold is pinned by tests from both sides — `off` must fall back,
  `smoke` (the darkest shipped colour) must not.

### Fixed — a second Nexus Q shared the first one's Bluetooth and WiFi identity (2026-08-28)
- The DTS hardcodes two **per-device** values that every build shares:
  `local-bd-address` (BT) and `local-mac-address` (WiFi). A second unit
  therefore came up as `f8:8f:ca:20:49:e5` / `f8:8f:ca:20:48:e1` — the first
  box's addresses. One phone cannot hold two bonds on one BD_ADDR, so pairing
  the second Q would have overwritten the first one's pairing record.
- Given per-unit addresses derived from its own serial, **by patching the DTB
  appended to `boot.img` in place** — no kernel rebuild. 26 bytes changed in the
  whole image: 3 + 3 payload, plus the 20-byte SHA1 the packer recomputes. Full
  recipe in `docs/2026-08-28-per-unit-bt-wifi-identity.md`, including the decoy
  `d00dfeed` inside the compressed zImage that must not be mistaken for the real
  DTB (its `totalsize` reads 204 MB; the real one ends exactly at the kernel end).
- ⚠️ **Ethernet was never affected** — its DTS node has no `mac-address`, so
  smsc95xx uses the LAN9500A's own EEPROM. Two identities collided, not three.
- 🔴 **And the flash alone was not enough: the baked WiFi profile overrode the
  fix.** `cloned-mac-address=F8:8F:CA:20:48:E1` had been kept as "harmless
  belt-and-braces" once the DTS pin made it redundant. It silently forced the
  first unit's MAC back onto the correctly-flashed second one, with nothing
  logged — two boxes, one MAC, no error anywhere. Now `permanent`, matching what
  `eth-lan`/`eth-direct` always did. **A redundant override stops being harmless
  the moment the value it duplicates becomes per-device.**
- Verified on the device: `Controller F8:8F:CA:73:AC:9C`, `wlan0
  f8:8f:ca:05:1f:11`, WiFi associated.
- Recorded but not done: the real fix is `CONFIG_CMDLINE_EXTEND` plus programming
  both addresses from the bootloader cmdline, so every unit identifies itself.
  Today's are synthesized from the serial, not the factory values — those are
  unreachable because `CONFIG_CMDLINE_FORCE=y` discards the only cmdline that
  carries them.

### Added — rename the Q from the app, over the LAN (2026-08-28, `nexusq-control` **r34**, app **1.17.0+47**)
- **Settings → This device** shows the name and room and lets you change them.
  Until now `setName` existed only in `nexusq-setupd`, i.e. only over a bonded
  **Bluetooth** RFCOMM link, so renaming an appliance depended on its pairing
  state — and with two Nexus Qs bonded to one phone it could be out of reach
  entirely. PROTOCOL **§15**.
- **The rename does not drop the app's connection.** setupd ends its version by
  restarting nexusq-control; this one *is* nexusq-control, and the reply still
  has to travel over that socket, so it re-advertises mDNS **in-process**
  instead. Verified on the device: the same connection answered `getDeviceInfo`
  with the new name straight after, exactly one `avahi-publish-service` was
  left running, and the browse showed one record (`Šumperák`) with no stale
  `Nexus Q` beside it.
- `sanitize_hostname` is duplicated from setupd **on purpose** — the two daemons
  are separate packages and this one is stdlib-only by standing rule — and both
  copies are pinned by the same test cases. Change one, change the other.
- `room` defaults to the **current** room, not to empty: a rename that omits it
  must not silently clear it.
- **Two real defects, both caught by tests that were written first and watched
  fail.** (1) The controllers were disposed as soon as `showDialog` returned,
  while the dialog was still animating out and still rebuilding its fields —
  "A TextEditingController was used after being disposed". Fixed by giving the
  dialog its own widget, so controller lifetime is the route's. (2) The content
  `Column` overflowed by 99 692 px with no scroll view. Both would have shipped;
  the EQ card cost three releases to learn this exact lesson.
- ⚠️ `pumpAndSettle` can never settle on this screen (a 3 s poll timer keeps a
  timer pending forever). Its tests pump a bounded number of frames instead.

## [1.13.0] — 2026-08-28 — hardware EQ · idle power down 20× · Roon fixed

### Fixed — Roon idle cost, and the USB audio it took down with it (2026-08-27, device **r85** + **r86**)
- **Roon on and idle: PulseAudio 12.60 % → 0.82 % of a core**, sink suspended,
  wake 0 ms. `nexusq-roon-idle.service` suspends the PA source while nothing
  plays.
- **The expected design was wrong, and checking it first is why it got better.**
  The plan assumed Roon idled like USB audio — a producer streaming silence
  forever — so it called for a silence watcher. It does not: RoonBridge writes
  nothing while idle and does not even open the aloop playback side
  (`/proc/asound/RoonLoop/pcm0p` = `closed`, 0 frames/s). The cost was PulseAudio
  reading an aloop **capture** side with no producer behind it, which snd-aloop
  answers with generated silence. So there is nothing to scan: the watcher gained
  a `producer` mode that reads one small `/proc` file 5×/s instead of decoding
  48 kHz.
- **The module leak is fixed** with `ExecStopPost=roon-nexusq --teardown`, not a
  trap: the launcher ends in `exec bwrap`, so no trap of its own survives.
- 🔴 **And the leak fix exposed a worse fault: unloading ANY
  `module-alsa-source` takes our USB `module-loopback` with it.** Isolated —
  unloading Roon's loopback leaves ours alone, unloading Roon's alsa-source kills
  it, reproducibly; the teardown was checked and matches only Roon's own modules,
  so this is PulseAudio's behaviour. The effect was that **turning Roon off
  silenced USB audio** while the unit read `active`, `alsaloop` ran, the source
  module was present and nothing was logged. `nexusq-uac2-in` now supervises the
  modules it owns in the loop that already watches alsaloop, reloading the source
  first and then the loopback with its volume fix-up — which became a function so
  a reload gets it too, or `module-stream-restore` could bring the stream back
  muted.
- The guard needs no preset and no enable symlink: `roon.service` `Wants=` it and
  it `BindsTo` roon.service, because Roon itself is deliberately never
  auto-enabled. Verified both directions — Roon on brings it up, Roon off takes it
  down leaving zero modules, zero processes and the USB chain intact.

### Found — Roon costs 36 % of a core doing nothing, and does not stop when switched off (2026-08-26)
- A four-hour "every service on, nothing playing" benchmark, with zero playback
  events in the journal: **pulseaudio 34.10 % of a core** (0.02 % without Roon),
  nexusqd 7.43 %, die **72–78 °C** against 55–59 °C. RoonBridge holds its aloop
  stream open while idle, so its `module-loopback` never corks, PulseAudio
  resamples forever and the sink never suspends — **structurally the same fault
  Step 6 removed from USB audio**, arriving through a different source.
- ⛔ **`setService roon off` does not stop it.** The unit goes inactive and every
  Roon process exits, but `roon-nexusq` never unloads the two PA modules it
  loaded, so PulseAudio kept burning **34.58 %** from a source with nothing
  behind it. Turning Roon off in the app leaves the device hot until PulseAudio
  restarts. `nexusq-uac2-in` already unloads its modules in a SIGTERM trap and is
  the model to copy. Not yet fixed — PLAN.md Step 8a.
- Nothing here is a regression from our work: the watcher suspended `usb_in`
  correctly throughout. It simply cannot win while another source holds the sink.

### Added — per-source transport routing (2026-08-26, `nexusq-control` r33+)
- `nowPlaying.transport` (`device` / `spotify-web` / `none`) tells a client
  whether its buttons work without knowing which source is playing. It reports
  what is **actually wired**, never what is possible in principle — a source
  whose backend is missing, or present but not yet able to control, says `none`.
  Advertising a capability we do not have would just move the dead buttons.
- **librespot stays.** Checked against upstream rather than our own comment: its
  changelog has never carried an API, D-Bus, MPRIS or socket, and the request is
  open as issues #457/#1473. Upstream's answer is "another Spotify client, or the
  Web API" — so the app will do that and the device is left alone, instead of
  swapping in go-librespot (twice the binary, native deps, our own Go build).

### Fixed — USB audio stops computing silence (2026-08-25, device **r82**)
- The UAC2 host never closes the stream: the gadget capture advances for the whole
  uptime whether anything plays or not. So PulseAudio resampled 48000 → ~48003
  forever, the amp sink never suspended, and **28.83 % of a core** went on silence
  — of which PulseAudio alone was 27.17 %.
- `nq-uac2-silence` watches for digital silence and suspends the PA **source**.
  Idle → **3.13 %** of a core, relative dynamic power 1.26× → 1.09×, and the wake
  turnaround is **1 ms**.
- **Idle really is exact digital silence** — 960 000 samples captured with the box
  idle, every one 0 — so the test is for zero with **no threshold**, and can never
  mistake a quiet passage of real music for silence. (An earlier capture that
  suggested otherwise was taken while Petr was playing something: it measured his
  music. A measurement taken in the wrong state answers the wrong question.)
- ⛔ **The sink is never suspended, only the source.** `suspend-sink` is a sticky
  *user* suspend: with it set, a second player's stream created a sink-input and
  the sink still read SUSPENDED — the audio went nowhere. Suspending the source
  alone lets `module-suspend-on-idle` take the sink down, and any other player
  brings it straight back. Both directions measured, not assumed.
- **The wake latency was 135 ms; it is now 1 ms, and the obvious suspect was
  innocent.** Shortening the ALSA period changed nothing at 512, 1024 or 2048
  frames. The real cost was 65 ms waiting for a polite SIGTERM to `arecord` — it
  must release the aloop before PulseAudio can reopen it — plus 70 ms forking
  `pactl`, the same `pactl` that round-trips in 0 ms from a shell. Forking a
  Python interpreter on an OMAP4 at 350 MHz is the expensive part, not
  PulseAudio. Fixed with SIGKILL and a persistent PA CLI socket.
- Watching is asymmetric and so is the watcher: awake, PulseAudio owns
  `hw:Loopback,1,0` (arecord there gets EBUSY) so it watches through `parec`;
  asleep, PA has closed it, so it owns the aloop directly. A `parec` watcher
  cannot do the asleep half at all — connecting to a suspended source resumes it.
- **Correction (2026-08-25): the "sink settles at IDLE" known issue was a
  measurement artifact and is withdrawn.** It came from a reading 45 s after a
  service restart, when nexusqd animates its screensaver at ~1.4 % of a core
  until the memcmp gate settles it to ~0.07 % at ~300 s. In steady state the sink
  reads SUSPENDED and nexusqd costs 0.10 %. A nexusqd gate change built on the
  artifact (r15) was then judged a regression by comparing a settled daemon
  against a freshly restarted one — the same trap in reverse — and reverted as
  r16. **Never A/B a restarted daemon against a long-running one.**
- **Steady state as shipped** (device r82 + nexusqd r16), source idle:
  **2.05 % of a core, sink SUSPENDED**, against 28.83 % before.
- ⚠️ The wake path was proven by feeding the aloop a 14 s-silence-then-tone file
  and logging the transitions; the Xiaomi box refuses adb, so "alsaloop delivers
  non-zero when the box plays" is the one link confirmed only by inspection.

### Added — save your own EQ presets (2026-08-24, `nexusq-control` **r33**, app **1.16.2+46**)
- Petr, after the parametric EQ landed: *"jeste misto toho flat ikonka resetu a pak
  tam moznost ulozit si co jsem si zrovna nakonfiguroval a pojmenovat a taky smazat.
  Takze udelat si custom preset."*
- **Flat is now a reset icon**, not a chip. Flat is where the EQ *starts*, so undoing
  your edits is an action, not one preset among several — and the icon gives the row
  back to the presets that are. It zeroes every band and the preamp; **widths are left
  alone**, because a reset that also discarded tuned Q values is a bigger hammer than
  the button reads as.
- **Saved presets live on the Q**, in `/etc/nexusq/eq-presets.json` — a file of its
  own, so a mangled preset list can only ever cost you presets, never the live EQ.
  They belong to the speaker: they survive reinstalling the app and every phone sees
  the same ones. Protocol §14.6 `saveEqPreset` / §14.7 `deleteEqPreset`, both
  answering with the whole list and emitting `eqPresetsChanged`.
- The **id is derived from the name**, so saving "Vinyl" twice replaces rather than
  piling up near-duplicates — and the dialog says *Replaces…* before you commit,
  because the app mirrors the daemon's slug rule exactly. Unicode-aware on both
  sides: the daemon uses Python's `str.isalnum()`, so `Kuchyň` → `u:kuchyň`, not
  `u:kuchy-`. Getting that wrong would make app and device disagree about what
  replaces what.
- Built-ins carry `"builtin": true` and offer no delete; only your own chips have a
  ×, so the affordance itself says which presets are yours. A daemon that predates
  saving omits the flag, and the card then shows **no save button** instead of one
  that can only fail.
- Stored bands are re-validated on the way **out** as well as in, so a hand-edited
  file can never hand the amplifier a coefficient `setEq` would have refused. At most
  24 presets, names ≤24 characters.
- **Save is pinned outside the chip scroller** — a regression a test caught first:
  inside it, every preset you saved pushed the save button further off-screen,
  exactly when you had most use for it.
- **Card polish, from looking at it on the phone (1.16.1):** the frequency labels
  moved out of the plot into a strip of their own below it — inside, they collided
  with the −12 dB label in the bottom-left corner and sat under the curve. The plot
  keeps its full height; the strip is extra. The permanent "runs in the amplifier
  hardware" line is gone: true, but you read it once and it sat there forever, so the
  hint line now speaks only when something is wrong. And the card is **black instead
  of grey** — the plot is most of it, and on the page's own black it stopped reading
  as a panel bolted on top.
- **A detent at 0 dB (1.16.2).** Petr: *"kdyz draguju ty body equalizeru a chci je
  vratit na 0, muze tam bejt nejakej snap na ten flat? ted to nejde vubec chytit
  perfektne."* Come within ~7 px of flat and the band snaps exactly onto it, with a
  haptic click on the way in only. The half-width is in **pixels of finger travel,
  not dB** — what makes flat hard to hit is the hand, not the scale, so the target
  must be the same size whatever the plot's height or range. Gain is continuous, so
  without it a band lands on ±0.1 dB and the curve never quite lies down.
  A too-wide detent is caught by the existing drag tests, not just the new ones.
- Verified on the device: save → daemon restart → still there; replace kept one
  entry; blank / punctuation-only names and deleting a built-in all refused with the
  right reason; the live EQ untouched throughout. 43 daemon tests, 64 app tests, and
  **every new assertion was watched failing** — seven separate mutations, each
  reddening exactly its own test.

### Added — parametric 7-band EQ (2026-08-24, `nexusq-control` **r32**, app **1.15.3+39**)
- Petr, after using the bass/treble card: he wanted the modern-standard equalizer —
  a visible curve, more handles, presets, on the home screen. The hardware already
  allowed it: the TAS5713's EQ bank is **7 biquads per channel** and only two were
  used, so five sat idle. All seven now drive a curve with **draggable handles**.
- **Preamp** with a headroom readout, a clipping warning and one-tap auto. It folds
  into band 0's feed-forward coefficients — the amp's `Master`/`Speaker` volumes are
  the **user's** volume and are never hijacked for headroom.
- Protocol §14 v2 **extends rather than breaks**: `getEq` still returns
  `bass_db`/`treble_db` derived from the shelf bands, so the shipped 1.14.0 app kept
  working, and an app updated ahead of its device falls back to two handles instead
  of an empty panel.
- **Verified on the hardware, not on the drawing**: coefficients read back off the
  amp and evaluated as a transfer function measured **within 0.25 dB** of the
  requested curve everywhere; auto-preamp cancelled the peak to −0.00 dB; both
  channels identical; Flat returned 14/14 unity.

### Fixed — three EQ UI faults that shipped past green tests (1.15.1 → 1.15.3)
- **The curve could not be dragged — the page scrolled instead.** `pan` accepts
  after `kPanSlop` (36 px), a scrollable's vertical drag after `kTouchSlop` (18 px),
  so the scroll wins fairly. Overriding `rejectGesture` to accept does **not** take
  the gesture back; the arena already awarded it, so both ran and everything moved
  twice. Fixed with vertical + horizontal recognizers, which accept at the same
  distance and are inner, so they win properly.
- **"EQ unavailable: not connected"** on a cold start — the card loads in
  `initState`, before the link is up. It now waits for the connection.
- **Dead after the first drag.** A real `setEq` is ~300 ms (14 I2C writes); the card
  disabled itself for that window *and* dropped anything arriving during it. It now
  stays live and queues the newest write.
- ⚠️ **All three had passing tests.** The drag test's host was a scroll view with
  nothing tall enough to scroll, so it never entered the gesture arena; the fake
  client replied instantly, so the "sending" state never existed. Both are fixed,
  and every repair was kept only after reverting the code and watching the test go
  red. **A test you have not seen fail is not a safety net.**
- ⛔ **Rejected:** writing only changed bands (~40 ms instead of ~300 ms). Petr:
  *"to nemusí být okamžité, ať to zbytečně nezatěžujeme."* The queue already makes
  it feel fine, and skipping registers means tracking what the amp last received —
  state that breaks the moment anything else writes a coefficient.


### Shipped — hardware EQ, GitHub issue #2, end to end (2026-08-24, app **1.14.0+35**)
- Companion app **1.14.0+35** built (23/23 tests, EQ strings verified present in the
  binary rather than assumed), released as `app-v1.14.0`, OTA manifest bumped to
  versionCode 35 and the download path checked live (HTTP 200, 55 809 137 B).
- **Petr updated over OTA and confirmed it works.** Request → biquads in the
  TAS5713's own DSP → kernel r49 → the 32-bit write bug → kernel r50 → app → heard
  and approved, all in one day.
- Release notes carry the one thing feature-detection cannot catch: on kernel r49
  the controls exist so the card looks available, but the write path is broken.
  r49 was published for a few hours and is superseded by r50.


### Fixed — the hardware EQ works: an upstream 32-bit bug (2026-08-24, kernel **r50**, patch **0046**)
- `tas571x_coefficient_info()` advertises `uinfo->value.integer.max = 0xffffffff`,
  but `snd_ctl_elem_info` carries bounds in a `long` — **32-bit on armv7**, so the
  control came out with `max = -1` and alsa-lib clamped **every** write to
  `0xFFFFFFFF`. Patch 0046 advertises `0x3ffffff` instead (3.23 fixed point, 26
  significant bits, unity `0x00800000`). Its own patch, not folded into 0045: it is
  an upstream bug, and 64-bit builds never see it.
- Deployed via `nq-kernel-ota` → trial slot → **auto-promoted unattended**.
  `amixer cget` now reports `min=0,max=67108863`.
- **Verified twice, neither by read-back alone.** On the wire: unity gives
  `[29-00-80-00-00-…]` and `1000,2000,3000,4000,5000` gives
  `[29-00-00-03-e8-00-00-07-d0-…]`, byte-exact. And by transfer function, from
  coefficients read **off the amp**:

  | | bass +3 | bass −6 / treble +6 | flat |
  |---|---|---|---|
  | 20 Hz | **+3.00 dB** | −5.99 dB | 0.00 |
  | 100 Hz | +1.50 dB | −3.00 dB | 0.00 |
  | 1 kHz | 0.00 | 0.00 | 0.00 |
  | 8 kHz | 0.00 | +3.00 dB | 0.00 |
  | 16 kHz | 0.00 | +5.92 dB | 0.00 |

  Half the gain exactly at the design frequency is the textbook shelf midpoint.
- ⚠️ Decode raw coefficients through **two's complement**: a naive `raw / 8388608`
  shows `b1` as `+6.0170` and `a2` as `+7.0168` and reads as garbage — they are
  −1.983 and −0.983.
- Left at unity with `/etc/nexusq/eq.json` flat. **Remaining:** a ≤1–2 % listening
  test and the **app 1.14.0+35 release, pending Petr's approval**.


### Confirmed — Petr's listening test passed for `down_threshold=60` + the NEON resampler (2026-08-24)
- "za mě dobrý". The governor tuning is **closed**: it descends mid-track without
  audible cost. Objective backing from the same window — **94.28 % @ 350 MHz**,
  die **67 °C**, **777 transitions (0.37/s)** so the clock really was moving during
  playback rather than parked, and **zero xrun/underrun/dropout** in dmesg and
  journal.
- ⛔ Does **not** cover the hardware EQ, which stays broken and excluded
  (`docs/2026-08-24-eq-biquad-write-broken.md`).


### Deployed — kernel **r49** + `device-google-steelhead` **r81** (2026-08-24)
- `nq-kernel-ota stage-latest` → trial slot → `try` → **auto-promoted unattended**
  (`trial boot marker found` → `healthy after 0s — promoting` → `promoted and
  disarmed` → package DB reconciled). The A/B kernel path proven again end to end.
- `device` r81 live: `nexusq-cpufreq-tune` logs **`down_threshold 20 -> 60` at
  boot**, so the idle-power fix is no longer a live-only knob. `perf` now ships in
  the image.

### ⛔ Broken — the hardware EQ writes `0xFFFFFFFF` into the amp (kernel patch 0045)
- Kernel r49 exposes all 14 `CH1/CH2 - Biquad 0..6` controls and `getEq` reports
  `supported: true` — but **every write through them puts `0xFFFFFFFF` into the
  TAS5713's coefficient RAM, whatever value was asked for.** Confirmed with ftrace
  on `i2c:i2c_write`, not inferred: asking for unity (`8388608,0,0,0,0`) and for
  `1000,2000,3000,4000,5000` both produced `[29-ff-ff-ff…]`, 20 bytes of `0xFF`.
- **Cause:** mainline's `tas571x_coefficient_info()` sets the control max to
  `0xffffffff`; ALSA holds bounds in a `long`, which is **32-bit on armv7**, so the
  max becomes **−1** and every write clamps to `0xFFFFFFFF`. An upstream bug that
  cannot manifest on 64-bit. The tell is `amixer cget` printing `min=0,max=-1`.
- `amixer cget` returning `67108863` is **not** a second bug — that is `0x3FFFFFF`,
  the 26-bit mask of what was really written. Reads are honest.
- ⚠️ **The amp keeps its coefficients across `systemctl reboot`** — the reboot does
  not power-cycle the TAS5713, so garbage survived two reboots. All 14 biquads were
  restored to unity with `i2cset -y -f 3 0x1b <reg> …` (regs `0x29`–`0x36`, mode
  `i`) and **verified 14/14 by read-back**; `/etc/nexusq/eq.json` reset to flat,
  which is what stops `eq_restore_thread` re-applying it at the next boot.
- **Blocked until fixed:** patch 0045 must also set a real control bound (26-bit
  3.23 ⇒ `0x3FFFFFF`) → kernel **r50**, then re-verify **on the wire**. ⛔ No EQ
  listening test, and **app 1.14.0+35 stays unreleased**.
  Full record: `docs/2026-08-24-eq-biquad-write-broken.md`.


### Added — speexdsp rebuilt with NEON: 1.34–2.86× faster resampling (2026-08-24, `speexdsp` **1.2.1-r100**, published + live)
- `perf` put **58.86 %** of PulseAudio's sink thread inside `libspeexdsp`. Alpine's
  armv7 build is **scalar** — `Tag_FP_arch: VFPv3-D16`, no `Tag_Advanced_SIMD_arch`,
  0 vector q-register f32 instructions — which is correct of Alpine (armv7 must run
  on parts without NEON) but leaves the OMAP4460's NEON unused. New
  `pmos/speexdsp/` overlay rebuilds it with `--enable-neon`: **NEONv1, 26 vector
  instructions**.

  | ratio | Alpine r2 | ours r100 | speed-up |
  |---|---|---|---|
  | 48000 → 48003 (USB drift) | 2657 ns | 1898 ns | **1.40×** |
  | 48000 → 48000 (1:1) | 1368 ns | 478 ns | **2.86×** |
  | 44100 → 48000 (Spotify) | 2820 ns | 2105 ns | **1.34×** |

- ⚠️ **This does NOT fix the ~25 % of a core spent on silence.** A 1.4× cheaper
  resampler still resamples silence forever; that needs the resampling to stop
  (PLAN.md Step 6). Shipped because 1.34× on every Spotify track stands on its own.
- Two build gates make a silently-scalar rebuild impossible: `#define USE_NEON` in
  `config.h`, and `Tag_Advanced_SIMD_arch` on the linked `.so`. A **Phase 10 SHIP
  CHECK** reports whether the rootfs got our `-r100` or fell back to Alpine's `-r2`.
- ⚠️ `pkgrel=100` is a version pin so apk prefers ours. It holds only while `pkgver`
  matches — an upstream bump silently returns the scalar build.

### Added — `scripts/diag/bench-speex-resampler.py`, and two measurement traps it exists to close
- **The governor invents benchmark results.** Three *unpinned* runs of the identical
  library comparison reported **0.75×, 0.95× and 1.26×** — the first briefly
  "proved" the NEON build was a regression and nearly got it reverted. The
  benchmark drags the clock up, the die throttles, and ns/op then depends on which
  OPP the sample landed on. Pinned at 350 MHz, repeats agree to **~1.5 %**.
- **A resampler cannot be measured in situ.** `module-loopback`'s rate controller
  wanders between exactly 48000 and ~48003 Hz, and speex picks a different inner
  loop from the ratio's *denominator* (1/1 and 147/160 → the NEON-accelerated
  direct path; 16000/16001 → the interpolate path, which has no NEON version). Two
  PA samples minutes apart therefore compare different workloads.
- The tool pins the governor and restores it **together with the `conservative`
  tunables** — switching governor resets them, which silently reverted a measured
  `down_threshold` 60 → 20 mid-session.
- Rejected on the same rig: **r101** (NEON via `CFLAGS` without `--enable-neon`) —
  0.99× / 2.15× / 0.98×, no better than stock except at 1:1. `--enable-neon`'s
  `-O3 -march=armv7-a` is what carries the non-NEON interpolate path. Deleted from
  the build volumes so a later publish cannot pick it up as "newest".

### Deployed (2026-08-24) — `speexdsp` r100, `nexusqd` r14, `nexusq-control` r31
- Installed with `apk add --upgrade <names>`, kernel untouched at r48, `world`
  entries left as plain names.
- ⚠️ **`device-google-steelhead` r81 is published but NOT installed**: adding it
  drags `linux-google-steelhead` r48 → r49 (apk v3 upgrades an explicitly-added
  package's dependencies), and apk must never apply a kernel — it deletes the
  running kernel's `/lib/modules`. It goes on in the same session as the kernel OTA.
  Until then `down_threshold=60` is live-only and any governor switch resets it.


### Added — `perf` in the image, and an audit that proves nothing else is live-only (2026-08-24, `device-google-steelhead` **r81**)
- Profiling settled the PulseAudio question in one shot, so `perf` belongs in the
  image rather than in whoever's ssh session. Added to `depends` next to the
  existing `gdb`/`i2c-tools` diagnostics. Folded into **r81** (unpublished), no
  extra revision. The kernel always had `CONFIG_PERF_EVENTS`; only userspace was
  missing.
- **Two commands now prove nothing is live-only** — do not rely on memory:
  `cat /etc/apk/world` (anything our `depends=` does not pull is a live install a
  reflash loses) and `apk audit --system` (files differing from their package).
- Result of running them: the device is **clean**. `apk audit` reports exactly two
  files — `gschemas.compiled` (glib regenerates it) and
  `usr/share/pulseaudio/alsa-mixer/paths/analog-output-speaker.conf` (rewritten by
  our own `device-google-steelhead.trigger`). Both expected, both in the build.
- ⚠️ **Fixed a latent OTA trap:** `linux-google-steelhead` and `nexusq-mqtt` were
  pinned in `world` as `name><Q1<checksum>=`. apk-tools 3 writes that when a
  package is installed **from a local file** (`apk add /path/foo.apk`) rather than
  a repo, which can make a later OTA silently refuse to upgrade it — the same
  class of failure as a dependency missing from `publish-ota-repo.sh`. Cleared
  with a plain `apk add linux-google-steelhead nexusq-mqtt`: rewrites the entries,
  changes no packages. `nq-kernel-ota` was **not** the cause — it correctly
  `apk fetch`es the payload and only ever `apk add --upgrade <name>`s by name.


### Fixed — USB Audio idle burned 5× the power; one governor knob recovers it (2026-08-24, `device-google-steelhead` **r81**)
- With "USB Audio" enabled and **nothing playing**, the Q sat at 1200 MHz /
  1380 mV **90 % of the time**, die **84 °C**, **6.0×** a locked-350 floor —
  the whole idle-power programme (90.8 % @ 350 MHz) erased by one toggle.
- Root cause is **not** load: the USB gadget fires **1000 IRQ/s** whenever the
  host is attached, and `conservative` *holds* the clock anywhere between
  `down_threshold` and `up_threshold`. That put every 20 ms window inside the
  40–80 band, so the governor had **no rule that could ever descend** and
  parked wherever the first spike left it. Tell: high OPP + a *low* transition
  rate (0.06/s) + `scaling_min_freq` already at 350000.
- Fix: `nexusq-cpufreq-tune` raises `down_threshold` **40 → 60** — the same
  failure the 20 → 40 change fixed in 2026-08-16, one band higher. Measured
  with USB Audio live: **97.3 % @ 350 MHz, 1.07× the floor, 68 °C** — better
  than this device's USB-*off* idle baseline (1.16×). `up_threshold`,
  `sampling_rate` and `freq_step` untouched ⇒ **ramp-up is unchanged** (3 ×
  20 ms ≈ 60 ms).
- Five-arm study (`nq-opp-study2.sh`, 20 min each): `base` 6.03× → `sr100up95`
  3.12× → **`down60` 1.07×** → `powersave` (locked 350) 1.00× → `base2` 6.04×
  (control: reproduces `base` to 0.2 %). `musb` held 1000.0 IRQ/s in every arm
  and per-cgroup work normalised by frequency was constant, so the arms are
  directly comparable. Full numbers: `docs/2026-08-24-usb-audio-idle-cost.md`.
- Ruled out along the way: the `sampling_rate=100 ms`+`up_threshold=95`
  variant (98.7 % on plain idle, but only **35 % / 3.12×** here *and* a ~300 ms
  ramp) **stays unshipped**; and PulseAudio's silence-resampling is **not**
  what pinned the clock — `down60` reached 97.3 % with PA still resampling at
  48003 Hz, so the attended "unload the PA loopback" experiment is off the
  critical path as a power fix.
- ⚠️ Applied **live** on the device (holding 94 % @ 350 MHz, 84 → 74 °C) but
  **not yet in a built image**: r81 needs a rootfs build + Petr's listening
  test before the knob is permanent (it governs only the descent, so the
  exposure is the ramp production already ships with USB Audio off).
- Still open, now on **efficiency** grounds only, not power: at 350 MHz the
  same silence costs `user.slice` 20.7 % and `nexusqd` 3.9 % of one core.
  `nexusqd` **r14** (silent-tap render gate) is built and undeployed.


### Added — hardware EQ on the TAS5713 (GitHub issue #2) — CODE + BUILDS ONLY, not yet deployed (2026-08-23, kernel **r49** + `nexusq-control` **r31** + app **1.14.0+35**)
- Issue #2 (terierbread360) asked for a bass control. Implemented **in the
  amp's own DSP**, not in software: kernel patch **0045** exposes the
  TAS5713's per-channel biquad bank (7+7 filters, regs 0x29–0x36 — the
  driver's TAS5707 plumbing reused; coefficient I/O bypasses regmap, so no
  regmap changes) as `CH1/CH2 - Biquad 0..6` ALSA controls. Post-mix ⇒ one EQ
  for Spotify/AirPlay/Roon/USB alike, zero CPU, zero latency.
- `nexusq-control` r31: PROTOCOL **§14** `getEq`/`setEq` + `eqChanged` —
  `bass_db`/`treble_db` ±12 dB → RBJ low-shelf @100 Hz (BQ0) / high-shelf
  @8 kHz (BQ1) on both channels, computed for the chain's pinned 48 kHz,
  packed 3.23 (TI negated-a convention, pinned word-for-word against the
  known-good kungpfui/tas5713-biquad packing); an **unstable filter is
  refused before any register write** (speaker safety). Persisted in
  `/etc/nexusq/eq.json`, re-applied at daemon start (DAP powers up flat).
  12 new tests (shelf response measured from the transfer function; 31/31
  suite green).
- App 1.14.0+35: **Settings → Sound → Equalizer** card (bass/treble sliders
  + Flat), sends on gesture end, reconciles via `eqChanged`, greys out with
  an update hint on a pre-r49 kernel (`supported` feature-detect). 3 new
  widget tests (23/23 green). **Not released** — needs Petr's approval.
- ⚠️ NOT on the device yet: the overnight USB-idle measurement blocks any
  device contact tonight. Deploy plan (kernel via nq-kernel-ota incl.
  /lib/modules, control via apk OTA, low-volume verification) in PLAN.md
  "Hardware EQ".

### Changed — GitHub Pages landing page redesigned + self-updating package table (2026-08-23, `gh-pages` + `scripts/publish-ota-repo.sh`)
- The OTA repo's landing page (https://petronijus.github.io/nexusQ-reloaded/)
  was a single unstyled paragraph; replaced with a self-contained dark page —
  animated LED-ring hero (CSS conic-gradient, the Q's signature ring), on-device
  install steps (incl. the `--ignore linux-google-steelhead` kernel note), a
  published-packages table, and a footer with the signing key + APKINDEX link.
- The table lives between `OTA:TABLE:START/END` markers and is **regenerated by
  `publish-ota-repo.sh` on every publish** from the freshly signed APKINDEX
  (name/version/size/description + publish date), so the public page can never
  show stale versions. The publish fails loudly if the markers go missing.
  `index.html` itself survives publishes — the script only replaces `nexusq/`
  and the marker block.

### Fixed — nq-healthd log rotation orphaned its own stream → "Health sampler" outage in HA (2026-08-23, `device-google-steelhead` r79→**r80**; package-only rebuild, OTA-published, live-verified)
- Introduced by the C rewrite (r77): `rotate_if_big()` renamed `health.jsonl` →
  `health.jsonl.1` past the 4 MiB cap but never closed the daemon's open
  `FILE *` — the stream followed the renamed **inode**, so every later sample
  went into `.1` (**25 MB and growing, unbounded** — rotation stats a path that
  no longer existed) and `health.jsonl` was never recreated. `nexusq-mqtt`
  stats `HEALTH_PATH` → **`healthd_fresh:false`**, HA lost temp/freq/governor
  and raised the "Health sampler" problem sensor, with `nq-healthd.service`
  running and sampling the whole time. Bug window r77–r79 (the shell daemon
  reopened per append, so its rotation was accidentally safe).
- Fix: `rotate_if_big(FILE **outp)` `fclose()`s + NULLs the stream after a
  successful rename, so the next sample's reopen creates a fresh `logpath` —
  readers stat the path, so the path must be what the daemon writes. Fixed in
  both synced copies (`userspace/nq-healthd/` + `pmos/device-google-steelhead/`).
  **Verified live: `healthd_fresh:true` on the broker.**
  `docs/2026-08-23-healthd-rotation-and-ota-holdback.md`.

### Fixed — OTA repo: a missing `OTA_PACKAGES` entry silently froze the fleet at r77 (2026-08-23, `scripts/publish-ota-repo.sh`)
- `device-google-steelhead` depends on **`nexusq-rootfs-ab`** since the A/B
  rootfs work (2026-08-20), but `publish-ota-repo.sh` never learned the new
  aport — the repo offered r78+ with an unsatisfiable dependency, and
  `apk add --upgrade` treats that as "nothing to do", **exit 0, no error**:
  the device silently kept **r77** (exactly the range carrying the rotation
  bug above). Diagnosed via `apk policy` (r80 offered?) + forcing
  `apk add device-google-steelhead=1.0-r80` (apk finally prints the
  unsatisfiable dep).
- Fix: `nexusq-rootfs-ab` added to `OTA_PACKAGES`, repo republished, device
  upgraded r77→r80 and verified. **Rule: any new runtime `depends=` of an
  OTA-shipped package goes into `OTA_PACKAGES` in the same change.** Also
  published `nexusq-kernel-ota` **0.1.0-r3** (built 2026-08-20, had sat in the
  workdir).

### Fixed in the field — 5 GHz back: router pinned to channel 36 (2026-08-23, no code change)
- The 2026-08-20 DFS finding resolved as recommended: the AP had auto-selected
  **ch100/5500 MHz**, which the BCM4330 (`ccode=US`, world regdomain) never
  reports; Petr pinned the router to **ch36** → the Q re-associated on its own
  at **−52 dBm, 5180 MHz**. The device clock had sat in **year 2000** the whole
  offline stretch (no RTC, no NTP off the USB link); timesyncd fixed it after
  reconnect, and MQTT telemetry came back online.

### Added — A/B rootfs + rescue initramfs, proven both directions (2026-08-20/21, `nexusq-rootfs-ab` r1 · `nexusq-kernel-ota` r3 · device r77–r79) *(backfilled 2026-08-23)*
- p13/p14 A/B rootfs split with the slot marker in p7 misc and health-gated
  auto-promote; the "u-boot ignores the ramdisk" belief was WRONG (bad load
  address — `0x84000000` works). The built boot.img now carries the A/B
  initramfs (repack is byte-reproducible); the kernel-OTA packer takes a
  ramdisk (`current_ramdisk`) so a kernel update no longer deletes it; the
  promote units gained the `After=` ordering fix (a `Type=oneshot` `WantedBy=`
  blocks its own target). r79 trial-booted through the kernel-OTA slot and
  promoted in the same boot. Full record:
  `docs/2026-08-20-rescue-initramfs-and-ramdisk-address.md`.

### Changed — nq-healthd rewritten in C · nexusq-mqtt volume from the control bridge (2026-08-20, device **r77** · `nexusq-mqtt` **r4**) *(backfilled 2026-08-23)*
- The shell healthd still cost **3.08 % of a core** after every diet — roughly
  three quarters of all idle CPU. The C daemon measures **0.550 %**, system
  forks 2.45 → **0.75/s**; every probe that forked is now a syscall, the JSONL
  schema verified field-by-field against the shell (`--once` side by side, 30
  fields identical — which caught an `avr_irq` parser bug and preserved
  `dmesg_err`'s historical semantics). `systemctl show` stays the one rationed
  fork.
- `nexusq-mqtt` r4 closed the last idle `pactl` forker: volume/mute now comes
  from `nexusq-control`'s persistent subscribe bridge over loopback (mixer
  probes kept as fallback; 6 new bridge-failure tests, 34 pass). Forks
  0.75 → 0.71/s.

### Measured — idle OPP residency after the 08-13 fixes: **70.7 % @ 350 MHz** (2026-08-16, 79 h passive window)
- The A/B the 08-13 session asked for, settled from 79 h of undisturbed idle:
  **350 MHz 70.69 %** (was 60.5 %, **+10.2 pp**) · 700 MHz 22.56 % · 920 MHz
  6.04 % · **1200 MHz 0.71 % (was 5.1 %, −86 %)** · die **58.4 °C** mean
  (min 54.6) — the coolest sustained idle recorded. Flat across the whole window
  (p05 69.6 %), no reboot (uptime 2.34 → 5.84 d), all services off.
- Every contaminated sample in a 3.5 d pull sat inside the previous session's own
  ssh hours (die up to **82.6 °C**, opp1200 up to 16 %) — the "never judge idle
  with a session open" rule, re-confirmed by accident.
- ⚠️ **New method trap: Home Assistant's history endpoint SILENTLY TRUNCATES a
  long multi-entity response.** One 3.5 d / 12-entity call returned only the
  first 24 h — well-formed JSON, no error, stopping right after the interesting
  transition. New tool `scripts/diag/ha-opp-window.py` chunks the query (6 h) and
  merges. Full record: `docs/2026-08-16-idle-opp-remeasure.md`.

### Root-caused — an idle Q ramps on BURST SHAPE, not on load (2026-08-16, 60 s ftrace + 10 × 12 min A/B arms)
- The idle machine is **3.8 % busy** (both cores), but that CPU arrives as ~one
  long burst per second, and `conservative` (20 ms window, `up_threshold` 80)
  ramps on **any run ≥16 ms**: 62 such runs and 48 up-transitions in the same
  60 s — very nearly one ramp per long run.
- **Culprits are short-lived processes and pid 1, not the daemons.**
  **systemd (pid 1) 1.94 % of a core, 190 slices, longest 59.1 ms, 27 runs
  ≥16 ms/min** · **nq-healthd 1.41 %, longest 40.1 ms, 18 runs/min**. The
  long-lived daemons never cross the threshold at all: python3 daemon 0.52 % / 0
  long runs, avahi 0.23 % / 0, **nexusqd 0.069 % / 0**.
- pid 1 is fed by **`/usr/bin/systemctl` at 0.33 execs/s**, traced to
  **`nexusq-btagent`** (12/min, `systemctl is-active nexusq-setupd` on its 10 s
  reconcile tick) — plus, embarrassingly, this study's own first-round playback
  guard.
- ⚠️ **Disproved hypothesis, recorded on purpose:** the cumulative `trans_table`
  showed arrivals at 700 MHz at 1.008/s, matching nexusqd's 1 Hz AVR keepalive so
  exactly that it looked certain. **The trace refutes it** — nexusqd's longest
  run is 0.9 ms and it appears in no ramp window. The 1 Hz figure was an average
  over 5.85 d that still contained the pre-r13/r71 workload.
- `schedutil` could not be evaluated: it is **not compiled in**. Added to
  `steelhead_defconfig` (with `CPU_IDLE_GOV_TEO`) for the next kernel build.
  Full record: `docs/2026-08-16-idle-700mhz-deep-analysis.md`.

### Fixed — idle OPP: `ignore_nice_load` + housekeeping `Nice=19` + `down_threshold=40` (device **r73**, nexusq-btagent **r5**, nexusq-mqtt **r3**)
- **Measured A/B (12 min arms, identical conditions): 72.4 % → 86.2 % at
  350 MHz**, 920 MHz 5.70 → 0.61 %, 1200 MHz 0.89 → 0.05 %, ≈22 % less relative
  dynamic power. The two levers are independent and additive (+5.1 pp and
  +5.8 pp alone): nice+ignore hides the housekeeping BURSTS, `down_threshold=40`
  shortens the TAIL (mean stay at 700 MHz 318 → 206 ms).
- **Ramp responsiveness for real load is deliberately UNCHANGED** —
  `sampling_rate` stays 20 ms and `up_threshold` stays 80. Only *nice* time is
  hidden, and the audio path (librespot/PulseAudio, PA at RT) is never nice'd.
- New `nexusq-cpufreq-tune` oneshot (script + unit + preset entry) applies
  `ignore_nice_load=1` and `down_threshold=40`; it waits for the governor's
  tunable directory instead of racing it, is idempotent, and never fails a boot.
- `Nice=19` on `nq-healthd`, `nexusq-mqtt`, `nexusq-btagent`,
  `nexusq-wifi-watchdog`, `nexusq-nfc`. **NOT** on `nexusq-control` — it serves
  the app's volume RPC, and the trace shows it never produces a ≥16 ms run
  anyway, so nothing is lost.
- **`nexusq-btagent` r5: `systemctl is-active` → cgroup directory test.** systemd
  creates a unit's cgroup when its start job begins and removes it when the unit
  is gone, so the directory covers active/activating/deactivating — the same
  tri-state the systemctl form reached for, in one `stat()` with no fork and no
  pid-1 wakeup. The 2026-07-15 "activating counts as active" regression stays
  covered (26 pytest tests pass, the class was rewritten around the new
  contract).
- Indicative worth of dropping `systemctl` polling on its own: round 1's baseline
  measured 64.7 % with a systemctl-based guard, round 2's 72.4 % with the cgroup
  test and nothing else changed — the latter landing within 1.7 pp of the passive
  79 h number. Not a controlled A/B (an hour apart), but it agrees with the trace.

### Verified on the device — the shipped set measures **90.99 % @ 350 MHz** (2026-08-16, 12 min, post-install)
- Beats the 86.2 % the governor A/B predicted, because that arm still carried
  btagent's `systemctl` polling. With r5 installed, **`init.scope` (pid 1) fell
  from 1.49–2.15 % of a core to 0.186 %** — a ~10× drop, exactly the mechanism
  the trace pointed at — and nexusq-btagent itself 1.00 → 0.55 %.
- **350 MHz 90.99 % · 700 MHz 8.83 % · 920 MHz 0.17 % · 1200 MHz 0.02 %**
  (from 72.4 / 21.0 / 5.70 / 0.89) — **+18.6 pp**, ≈**27.5 % less relative
  dynamic power**, and only 16 % above the floor of a CPU locked at 350 MHz.
- Mean stay at 700 MHz **318 → 170 ms**; idle busy 4.72 → 4.08 % of one core,
  forks 2.59 → 2.39/s. Die 60.3 °C (12 min is too short for a thermal claim).

### Known potential test — the aggressive governor variant (NOT shipped)
- Adding `sampling_rate=100 ms` + `up_threshold=95` on top of the above measured
  **98.74 % @ 350 MHz** with 920/1200 at exactly **zero** and only 28 transitions
  in 12 minutes (0.04/s vs 1.43/s), ≈36 % less relative dynamic power — 2 % above
  the theoretical floor of a CPU locked at 350 MHz.
- **Deliberately not shipped**: it stretches a genuine ramp from ~60 ms to
  ~300 ms, which is exactly where a first-second audio glitch would live. Needs a
  real listening test (Spotify / AirPlay / USB audio start + a volume sweep, with
  `dmesg` watched for XRUNs) driven by Petr. Apply for a test with:
  `echo 100000 > /sys/devices/system/cpu/cpufreq/conservative/sampling_rate` and
  `echo 95 > .../up_threshold` (runtime-only, reverts on reboot).
- A `powersave` arm proved **nothing at idle needs more than 350 MHz** (busy
  7.06 %, everything kept working), so the remaining headroom is real.

### Measured — `schedutil` rejected: better residency, identical power (2026-08-19)
- The standing "maybe schedutil is the real fix" hypothesis, open since the
  2026-08-16 burst analysis and untestable until kernel **r48** compiled it in.
  Four 12-minute arms, idle, detached.
- **On the STANDING GOAL's own metric schedutil wins**: **94.75 % @ 350 MHz** vs
  conservative's **91.22 %**. Shipping on that number alone would have changed
  nothing for the better.
- It spends **30× longer at 1200 MHz** (0.05 → 1.63 %), which at 1380 mV costs
  6.2× a 350 MHz tick — the two cancel to **1.158 vs 1.157 relative power**.
  Mean stay at 1200 MHz **2.6 ms** vs conservative's 97 ms: schedutil jumps
  straight to the frequency utilisation implies, conservative climbs one OPP per
  sampling tick and serves the burst at 700 MHz.
- `rate_limit_us` does not rescue it: 5 ms/20 ms cut transitions from 15.4/s to
  2.5/s but make power **2–3 % worse**.
- **Keeping `conservative`** with the shipped tuning, which additionally does
  ~20× fewer transitions — not free where each OPP change is a voltage ramp with
  a 300 µs transition latency. `docs/2026-08-19-schedutil-ab.md`.

### Added — kernel OTA (Phase 2): a kernel can now be applied without a cable (2026-08-18)
- **Phase 2 was never started** — it was scoped out in 2026-08 in favour of
  `fastboot-over-ssh`, which looked like it made kernel flashing software-only.
  It did not: the Q lives on WiFi with nothing in its micro-USB, so sending it to
  the bootloader works perfectly and leaves it **unreachable**. That happened
  today and cost a mute-sensor rescue with a cable.
- **New `nexusq-kernel-ota` aport** (`nq-kernel-ota` + a promotion unit) applies a
  kernel from the running system using the one lever a 2012 Android u-boot gives
  us — a second bootable slot selected by the SAR-RAM reboot reason that kernel
  patch 0044 writes:
  - `stage`/`stage-apk` → write to the **trial slot (p8)**, read back, compare
  - `try` → arm the reason and reboot into it (interactive `YES` required)
  - `autopromote` → on the next boot: disarm first, confirm the staged release is
    what is running, then promote **only** after the device proves it is usable
    (services up **and** a real ping through the default route) — because a
    kernel that boots without cfg80211 boots fine and locks us out
  - `restore` → put slot A back from the pre-stage backup
  **Slot A is never written with an image that has not booted.**
- **Proven end to end on hardware, `6.12.12` → `6.12.12-r48`:** trial boot came
  back on SSH in **36 s** running from the trial slot, promotion passed its health
  gate, and a plain reboot then came up on the promoted kernel from slot A in
  **30 s**. `schedutil` is now in `scaling_available_governors`, which unblocks
  the governor A/B that was previously gated on a flash.
- **The packer is verified against ground truth, not trusted:** `verify-self`
  rebuilds the image for the *running* kernel and compares it with slot A —
  5 545 984 B / md5 `03c7be62…` on both sides. A one-byte packing difference
  would otherwise have surfaced only as a failed boot.
- **Two module traps, both closed before they could bite.** (a) Both kernels
  called themselves `6.12.12` and shared `/lib/modules/6.12.12`; kernel **r48**
  now injects `CONFIG_LOCALVERSION="-r$pkgrel"` so every build gets its own tree
  (and `LOCALVERSION_AUTO` is off so the string is deterministic). (b) Even then,
  letting `apk upgrade` install the kernel would delete the *old* package's files
  — including the running kernel's modules — so `stage-apk` extracts the payload
  by hand and the real `apk` upgrade happens only on promote.
- ⚠️ **What the bootloader will NOT do, measured:** with a deliberately invalid
  image in the trial slot, stock u-boot does **not** fall back to p9 — it stops,
  and a power-cycle at that moment did not recover it either. Rescue was the
  documented mute-sensor fastboot path plus `fastboot -s AW1S12241020 flash
  recovery` from a backup. So a kernel update must never be silent or automatic,
  and `try` says so before it does anything.
- Also from this work: the eMMC map is now documented (p8 recovery / p9 boot /
  p1 u-boot env / p5 device_info / p10 `/factory`), and p8+p9 are backed up to
  `reverse-eng/factory/partitions/`. Full record:
  `docs/2026-08-18-kernel-ota-phase2.md`.

### Verified — the COLD BUILD passed: 27/27 rootfs gates, built from nothing (2026-08-17)
- The verification agreed with Petr on 2026-08-13 is **done**. Full pipeline, empty
  `-cold` volumes, nothing reused from the warm one. `scripts/verify-rootfs.sh`:
  **27 passed, 0 failed** — headline `PASS /sbin/init is systemd`, no OpenRC
  packages, no `/etc/runlevels`; nexusqd + sshd present and enabled; the whole
  r73 idle set (`nexusq-cpufreq-tune`, `Nice=19` on five units, `nexusq-control`
  deliberately NOT nice'd, btagent on the cgroup test); Roon default-OFF and
  RoonBridge not baked; **boot.img 5.3 MiB, ramdisk-less**.
- Hand-checked on the mounted rootfs beyond the script: fstab carries no `/boot`
  line, zero files owned by uid 12345 (the abuild-as-root fix holds), the BCM4330
  blob matches by md5, `/boot` is populated, and **the DTB inside boot.img is
  byte-identical to the rootfs DTB** and carries the factory WiFi MAC.
- Artifacts: `output/nexusq-rootfs-cold-2026-08-17.img` (2.7 GiB) +
  `output/boot-cold-2026-08-17.img`. Logs `nq-captures/2026-08-17-coldbuild-run*.log`.
  Not flashed, not published. Kernel is **r47** (schedutil + TEO) vs r46 live, so
  the new governor option only becomes testable after a flash.
- Package versions match the device exactly (nexusqd r13, control r29, btagent r5,
  setupd r4, mqtt r3, glibc-rt r0) — the tree really does rebuild what is running.

### Fixed — build: `/dev/loop*` nodes must be pre-created (2026-08-17)
- Phase 9 died at **"(3/4) PREPARE INSTALL BLOCKDEVICE"**: `losetup` reported
  `device node /dev/loop47 (7:47) is lost`. A container's `/dev` is a **static
  tmpfs snapshot** taken at container start — no devtmpfs, no udev — so any node
  the kernel materialises later never appears inside it. `losetup -f` asks the
  kernel for the next free index, and this host's snapd keeps ~47 squashfs loops
  alive, so it handed back an index whose node only ever existed on the host.
  pmbootstrap calls losetup with `check=False`, so the only symptom is the abort.
- New **Phase 6c** materialises `/dev/loop0..255` up front (inert until
  configured). Same class as the existing `partitions_mount()` mknod patch.
  **Only the full pipeline touches losetup** — every `OTA_PACKAGES_ONLY=1` run
  skips it, which is why this was invisible until a cold build.

### Removed — the python3 override, which had quietly stopped being installed (2026-08-17)
- The override existed because Alpine's stock python3 SIGSEGVed on armv7. That
  root cause was **settled 2026-06-28 and was never the build**: `raw2simg.py`
  marked all-zero blocks as fastboot `DONT_CARE`, the device does not pre-erase
  userdata, and stale garbage showed through libpython's should-be-zero regions
  **after flashing**. The built apk was always clean; `raw2simg.py` now writes
  every block RAW.
- The cold build then exposed that the override had gone **inert**: Alpine edge
  moved to **python3 3.14.7** and apk compares `pkgver` before `pkgrel`, so our
  `3.14.5-r5` stopped winning. Phase 7d still built it, still gate-passed it
  ("CLEAN, attempt 1"), still exported it and still printed *"supersedes Alpine's
  -r2"* — while **the rootfs installed 3.14.7-r0 regardless** (proved by libpython
  md5: rootfs `d7952ba7…` vs our apk `3ad0ce88…`). A warm build could never have
  shown this: it reuses a cached APKINDEX that still listed the old version.
- **A safety net that silently stops being installed is worse than none.** Gone:
  the Phase 6 staging, Phase 7d's build+gate+retry loop, the `PYTHON3_VALIDATE_RUNS`
  harness, and `pmos/python3` itself (a `git revert` restores all of it).
- The **Phase 10 ship gate stays and is now stronger**: it prints *which* python3
  the rootfs actually contains (read from apk's own db — the question nobody was
  asking), and **a missing python3 is now a hard FAILURE**, because
  `nexusq-control`, `nexusq-mqtt`, `nexusq-btagent` and `nexusq-nfc` are all
  stdlib-python daemons. ⚠️ Paragraph-mode `awk` needs `FS="\n"`: matching
  `/^P:python3$/` with `RS=""` anchors to the record, not the line, and silently
  never matches — the first version of the check did exactly that, and both the
  bug and the fix were verified against the cold rootfs.

### Shipped — device r74 published, and the live box realigned (2026-08-17)
- `device-google-steelhead` **r74** (the `deviceinfo_boot_filesystem="ext2"` fix)
  built on the warm volume and published to gh-pages (`91cd44a`), then installed
  on the Q via `apk upgrade`. This also closes the skew where the **firmware
  subpackage was two revisions behind** (r72) the main package.
- Live device after the upgrade: device **r74** + firmware **r74**, nexusqd r13,
  control r29, btagent r5, setupd r4, mqtt r3 — all seven services active, and
  the idle tuning intact (`down_threshold=40`, `ignore_nice_load=1`, `Nice=19`
  on the housekeeping units, `nexusq-control` at 0).

### Fixed — the cold build caught an OpenRC rootfs in the making: `systemd` → `service_manager` (2026-08-17)
- The verification build did exactly what it was commissioned for. pmbootstrap
  **3.11.0 renamed the config option `systemd` (≤3.10.x) to `service_manager`**
  (`default|openrc|systemd`), and **the old key is not rejected — it is silently
  ignored**. Our config therefore selected nothing, pmbootstrap fell back to the
  UI default (`postmarketos-ui-lxqt defaults to openrc`), and the run was on
  course to produce **an OpenRC rootfs with no `nexusqd` and no `sshd`**.
- **This is the v1.5.0 failure verbatim** — an image that builds green,
  checksums green and boots into nothing reachable. It stayed hidden because the
  **warm `nexusq-workdir` volume had been carrying a correct config since before
  the rename**, so every OTA build kept working while the option had quietly
  stopped meaning anything. Exactly the class of hidden warm-volume dependency
  the cold build exists to expose.
- Fix: the config writes `service_manager = systemd`, **and a gate right after
  the config write asserts pmbootstrap actually accepts that key** — read from
  argparse's choice list via `pmbootstrap config --help`, which needs no work
  dir — plus a best-effort read-back that fails on a wrong value and tolerates an
  empty one. Both directions verified in a container. *A config option we merely
  write is a hope; one we read back is a fact.*
- Self-inflicted, caught and fixed in the same run: the comment added with that
  fix used **backticks inside a heredoc whose delimiter is unquoted** (the config
  interpolates `$PMAPORTS`/`$WORK`), so they ran as command substitution
  (`service_manager: command not found`). Harmless — the config line itself has
  no backticks and read back correctly — but the heredoc will execute anything a
  future comment quotes that way, so the warning now sits next to it.

### Fixed — build: the toolchain was unpinned, and upstream broke it (`Dockerfile`)
- `Dockerfile` installed pmbootstrap from **git master** and `docker-build.sh`
  clones pmaports **`--depth=1` from HEAD**, so what a build used depended on the
  day it ran. On 2026-08-16 an image carrying **3.10.1** met a pmaports tree that
  had bumped `required_pmbootstrap_version` to **3.11.0**, and every build — OTA
  and full — died in Phase 7b with "Please update your pmbootstrap version".
- pmbootstrap is now **pinned to 3.11.0** (`ARG PMBOOTSTRAP_REF`, verified at
  image build time). All four monkey patches still apply under it — and
  **`partition.py partitions_mount` now applies again**, which had reported
  "PATTERN NOT FOUND" on 2026-08-13 and was recorded in HANDOFF as the blocker to
  expect during the cold build. That blocker is gone.
- **pmaports is pinned too** (`PMAPORTS_REF`, default `11e89df`): fetched by SHA
  (shallow) with a blobless-clone fallback for servers that refuse by-SHA
  fetches. Plus an **early toolchain check** — it reads pmaports'
  `pmbootstrap_min_version` and fails in Phase 5 with the exact one-line fix,
  instead of letting the run die in Phase 7b after all the staging work. ⚠️ The
  first version of that check read the WRONG key
  (`required_pmbootstrap_version`), matched nothing and skipped **silently** — a
  guard worse than no guard; it now accepts either key and says so out loud when
  it finds neither. All four branches exercised, both pins verified by real
  container builds.

### Measured — post-r71/r13 idle attribution: `nq-healthd` is the new #1 consumer (2026-08-13, 240 s window, ring blanked)
- Total idle busy **8.73 % of one core** (was **18.2 %** in the overnight window
  before the day's fixes), forks **2.59/s** (was 13.96/s).
- Per-cgroup: **nq-healthd 2.43 % (new #1)** · init.scope 1.69 % ·
  nexusq-btagent 0.90 % · sshd 0.86 % · nexusq-mqtt 0.47 % · wifi-watchdog
  0.36 % · avahi 0.30 % · dbus-broker 0.18 % · **nexusqd 0.14 % (confirms r13)**.
- Wakeups/s: **brcmf kworker 33.9** · kworker/0:1-events 13.1 · rcu_sched 11.5 ·
  irq/116-i2c 10.0 · dbus-broker 7.4 · brcmf_wdog 6.5 · avahi 5.8 · systemd 4.7 ·
  btagent 3.3 · nexusqd 3.0 · healthd 2.6.
- ⚠️ **MEASUREMENT CAVEAT — record it with the numbers:** an ssh poll loop (8
  logins inside the window) inflated `sshd` **and** `init.scope` (every login makes
  pid 1 build and tear down a PAM session), so the **pid1 / sshd / user.slice
  figures are NOT trustworthy**; the other daemons' figures are. Real idle busy
  ≈ **7.7 %**. Two earlier attempts were **discarded outright**: one wrote its
  snapshots to the void (empty diffs), and its ~400 `awk` forks heated the die
  **60 → 67 °C**. Rules for next time: wait for `led_sum == 0`, run **detached**
  and fetch **once** (no polling), **one** `awk` fork per snapshot.
- **Next targets, in order:** (1) re-measure the overnight opp350 window from HA
  history, **no ssh overnight**; (2) **nq-healthd C rewrite** — the residual
  2.43 % is its ~6 forks/tick (`date`, `timeout`+`nexusled`, `od`+`awk`,
  amortized `dmesg`); the correct fix is a C daemon in the nexusqd mould
  (in-process socket connect for the liveness probe instead of forking
  `nexusled`, `/dev/kmsg` instead of `dmesg`, in-process hashing instead of
  `od|awk`) — **deliberately NOT started 2026-08-13**: three rewrites of the
  observability layer in one day is unacceptable churn; (3) **WiFi wakeups** —
  `brcmf` ~40/s dominates every other wakeup source combined; investigate
  mDNS/avahi chatter + MQTT keepalive; (4) `nexusq-mqtt`'s 30 s `pactl` volume
  poll (2 forks/30 s ≈ 0.09 %) → take volume from `nexusq-control`'s persistent
  subscribe bridge; (5) governor tunables **last**; (6) commit r71 + r13 + r72 +
  mqtt r2 + the app change + `docker-build.sh`.
- Device-side leftovers still present after the study:
  `/var/log/nq-idle-study/attrib.log` (**36 MB**) and
  `/usr/local/bin/nq-idle-attrib.sh` (service **stopped** 2026-08-13; a local copy
  of the log was pulled for the analysis).

### Fixed — build: OTA package ORDER is no longer load-bearing (2026-08-13, `docker-build.sh`)
- The `OTA_PACKAGES_ONLY=1` loop interleaved `pmbootstrap checksum <pkg>; build
  <pkg>` **per package, in the caller's order**. When a listed package `depends=`
  another listed package, pmbootstrap resolves the dep and builds it **from inside
  the first build** — while that dep's aport still carries the
  `sha512sums="SKIP"` placeholder → `>>> ERROR: <dep>: <dep> is missing in
  checksums`, and the whole run exits **3**.
- Bit `nexusq-btagent`→`nexusq-setupd` before (documented only as a "list
  dependencies first" workaround in `.claude/agents/nexusq-build.md`), and again
  on 2026-08-13 with `device-google-steelhead`→`nexusq-mqtt` (r72 `depends=` the
  mqtt aport).
- **Fix:** a checksum pass over the **entire** `$_ota_list` first, then a separate
  build pass. Order-independent — the workaround is no longer required, and the
  failure mode catalogue in `.claude/agents/nexusq-build.md` is updated to say so.

### Fixed — the LED "stalled" alarm now reports a VERDICT, not a raw counter (2026-08-13, `nexusq-mqtt` r1→r2 built + OTA-published + installed, live-verified; companion app change is **code-only**)
- Closes the last open action item of
  `docs/2026-08-11-overnight-telemetry-analysis.md` (§6 / §10 item 2, previously
  ⛔ open): **every idle Q permanently reported "LED ring frame is stalled"** in
  the app's Health panel ~10 min after the music stopped. The app thresholded
  `led_stall >= 6`, but that counter measures the ring's frame **CONTENT** staying
  identical — which the screensaver does **by design** (locks at `SS_LOCK_S`=300 s,
  blanks at `SS_BLANK_S`=600 s) while the 1 Hz AVR keepalive re-commits the very
  same bytes.
- **`nexusq-mqtt` r2** publishes a new boolean **`led_stalled`** =
  `led_stall >= LED_STALL_MIN(6)` **AND** (`nq_resp` falsy **OR** `nq_progress`
  falsy) — i.e. the judgement is made **on-device**, from the same distress
  co-signal `nq-healthd` itself uses to choose crit `led_frozen` over info
  `led_static`, so daemon and telemetry agree **by construction**. `led_stall`
  stays in the payload as a diagnostic number.
- New HA discovery entity: `binary_sensor` key `led`, name **"LED ring"**,
  `device_class: problem`, `entity_category: diagnostic`, template
  `{{ 'OFF' if (not (value_json.led_stalled | default(false))) else 'ON' }}` — an
  **absent** field reads as healthy rather than inventing an alarm out of a
  missing signal. Live: `binary_sensor.nexus_q_led_ring = off` in HA with the
  payload showing `led_stall=17, led_stalled=False`. Daemon test suite **28/28**.
- **Companion app (code only — NOT built, NOT released):**
  `companion/app/lib/screens/health_screen.dart` `healthProblems()` swaps
  `led_stall >= 6` for `s['led_stalled'] == true`, message **"LED ring is
  stalled"**. A device too old to send the field raises **nothing** (silence beats
  a known-false alarm; a genuinely dead daemon still surfaces via
  `nexusqd_alive`). `companion/app/test/health_problems_test.dart`: the old
  assertion replaced + **two new regression tests** — a payload with
  `led_stall: 9751` **and** `led_stalled: false` must be EMPTY, and `led_stalled`
  fires only on a real boolean `true` (not `1`, not `"yes"`, not `null`). 6/6 pass
  under `flutter test`. ⚠️ **No pubspec bump, no APK build, no GitHub release, no
  `app-release.json` bump — the app release needs Petr's approval** (it
  self-installs on his phone).

### Fixed — `nq_progress` measured over a WINDOW, not per sample — a false CRIT created by r13's own success (2026-08-13, `device-google-steelhead` r71→r72; built + OTA-published to gh-pages + installed on the Q, live-verified)
- **A second-order defect created by `nexusqd` r13.** `nq_progress` was "did
  nexusqd's `/proc/pid/stat` tick count change since the last 5 s sample". Valid
  while nexusqd burned 4.4 % of a core (≈22 USER_HZ ticks per sample) — but r13
  dropped it to **0.165 % ≈ 0.8 ticks per sample**, so a **zero delta became the
  ORDINARY reading for a perfectly healthy daemon**. Combined with `LED_STALL`
  reaching 6 being *guaranteed* on a locked/blanked ring (the keepalive re-commits
  identical bytes), healthd's co-signal
  `[ "$nq_resp" = 0 ] || [ "$nq_progress" = 0 ]` fired **CRIT `led_frozen` on a
  healthy idle device**.
- **Not theoretical — it fired twice on the live device** in the window between
  r13 and r72 landing. Evidence from `/var/log/nq-health/events.jsonl`:
  ```json
  {"t_mono":214110,"sev":"crit","kind":"led_frozen","msg":"LED frame unchanged for 6 samples with distressed nexusqd (resp=1 progress=0) - ring/AVR/nexusqd hang"}
  ```
  (and again at `t_mono` 214497). After r72 the same situation correctly logs
  **info `led_static` … (resp=1)**.
- **Fix:** new `NQ_LAST_TICK_MOVE` state + `PROGRESS_STALE_S` (env
  `NQ_PROGRESS_STALE_S`, default **60 s**). `nq_progress` is 0 only when nexusqd's
  CPU time has **not advanced for that long**; at r13's idle rate nexusqd accrues a
  tick roughly every 6 s, so 60 s of silence is ~10× beyond normal and genuinely
  means wedged. The window resets when the unit is not running. File:
  `pmos/device-google-steelhead/nq-healthd`.
- Doc note: this closes the "UNVERIFIED RISK / flagged, not yet seen in a capture"
  warnings the earlier 2026-08-13 sweep left in `scripts/diag/README.md`,
  `.claude/agents/nexusq-diag.md` and `.claude/skills/nexusq-diag/SKILL.md` — it
  **was** seen, and it is fixed.

### Changed — nexusqd: event-driven PA gate + adaptive idle render cadence (2026-08-13, `nexusqd` r12→r13; built + OTA-published to gh-pages + installed on the Q, live-verified)
- **Why:** the same 2026-08-13 idle attribution
  (`docs/2026-08-13-idle-opp-residency-measurement.md`) put **nexusqd at ~4.4 % of
  a core and 22 wakeups/s** on a fully idle box — the #2 consumer, and the top one
  once r71 shipped. Two causes: (a) the PA sink-input gate polled `pactl list short
  sink-inputs` every `PA_POLL_S`=1.5 s whenever the tap was off, forking ~0.67
  procs/s around the clock (and each short-lived client also woke every OTHER PA
  subscriber on the box, e.g. `nexusq-control`'s bridge, with connect events);
  (b) the render loop ran a full 20 fps tick forever, even with the ring
  locked/blanked and the frame bit-identical.
- **Event-driven gate:** new `pa_subscribe_open()` (`audio.c`/`audio.h`) spawns a
  persistent `pactl subscribe` child; its non-blocking stdout is watched in the
  main `poll()`. Lines matching `on sink-input` + `'new'`/`'remove'` set
  `pa_check` → re-count. The timed re-count becomes a slow safety net
  (`PA_SAFETY_ON_S`=30 s tapping, `PA_SAFETY_OFF_S`=60 s idle) and falls back to
  `PA_POLL_S`=1.5 s while the subscriber is down/unproven. Dead subscriber
  (EOF/HUP) → close + respawn every `PA_SUB_RESPAWN_S`=10 s. `'change'` events are
  deliberately ignored (they don't alter the count). r12's "while music flows we
  never poll" still holds for the TIMED path; an EVENT may re-count mid-playback —
  an accepted deviation, bounded by real PA activity rather than by a clock.
- **Adaptive idle cadence:** after `IDLE_AFTER_TICKS`=40 bit-identical renders
  **and** an *intent-idle* test, the render deadline stretches to
  `IDLE_FRAME_S`=1.0 s — matching the 1 Hz AVR keepalive. Caps:
  `IDLE_TAP_FRAME_S`=0.25 s while the tap is open (a possibly-PAUSED stream still
  holds a sink-input), `MUTE_BLINK_S`=0.5 s while the update-available blink is
  live. Keys, any mutating control command (`CTL_STATUS` excluded — healthd probes
  it every 5 s), and a tap off→on transition reset `static_ticks` and force an
  immediate render.
- **Fixed during adversarial review (all found + fixed BEFORE shipping):**
  - **CRITICAL — 1 s black ring on a volume press from idle.** `frame_int` was
    computed *before* `poll()` but consumed *after* event handling
    (`next_frame += frame_int`), so from idle cadence a single volume detent
    rendered the overlay's fade-in first frame at `eased=0` — with
    `RX_COLOR_R=0x00` that is **pure black** — and scheduled the next render 1.0 s
    later, by which time `RX_TIMEOUT_S` had expired. Net: the ring went black for
    ~1 s instead of showing the volume flash. Fix: the whole cadence choice moved
    to the **END** of the render tick (it picks the NEXT deadline, so it must see
    post-render state); `tick_base` preserves the non-drifting accumulate + resync.
  - **MAJOR — stretching mid-animation.** Keying the stretch on bytes alone
    engaged during the breathing screensaver: near its cosine trough the breath
    quantizes to an identical frame for >40 ticks at low global brightness (breath
    would visibly freeze, then step). Fix: an **INTENT** test — stretch only when
    there is no overlay, `child_alpha == 0`, no breathe/spin override, and the
    screensaver is locked (`elapsed_no_audio > SS_LOCK_S`) or blanked. Bytes AND
    intent must both agree.
  - **MAJOR — gate blind for the whole respawn gap.** `pa_poll` kept its 30/60 s
    safety deadline after the subscriber died, so the documented 1.5 s degraded
    polling never ran; a stream started right after a PA restart left the
    visualizer dark ~10 s. Fix: clamp `pa_poll` to `now + PA_POLL_S` in the
    EOF/HUP path.
  - **MAJOR — a doomed subscriber armed the long horizon.** `fork`+`exec` succeed
    even when PulseAudio is down (the child only EOFs afterwards). Fix:
    `PA_SUB_PROVEN_S`=2.0 — a subscriber earns the long safety horizon only after
    surviving that long.
  - **MINOR — leaked pipe fd defeated the arecord SIGPIPE backstop.** The pipe
    read ends lacked `FD_CLOEXEC`, so the long-lived subscribe child inherited
    `arecord`'s read end; `audio_close()`'s documented SIGPIPE backstop then had a
    second holder and `arecord` could survive a raced SIGTERM, capturing forever
    and pinning the sink out of suspend. Fix: `FD_CLOEXEC` in both spawn helpers.
  - **MINOR — a leaked locale would silently kill every match.** pactl's event
    wrapper `Event '%s' on %s #%u` is gettext-translated. Fix: `setenv LC_ALL=C`
    in the forked children.
  - The volume **overlay is excluded from the stretch** — it was hitting 40 static
    ticks during its 1 s hold, delaying expiry + the mute-LED hand-back.
- **Verified on device (r13 live), acceptance suite of 5 tests** driven
  programmatically off the AVR `frame` attr (the same bytes healthd fingerprints):
  volume overlay from deep idle visible in **~8 ms** (the pre-fix bug would have
  left it black); screensaver still breathes (`led_sum` 8192→1248 over 6 s — i.e.
  cadence NOT stretched while animating); a **silent** sink-input
  (`paplay /dev/zero`, nothing audible) brings the tap up in **~200 ms** via the
  subscribe path and it closes again when the stream ends; exactly **1** persistent
  child (`pactl subscribe`), 7 open fds, `NRestarts` unchanged.
- **Blanked-idle measurement** (waited 548 s for the ring to blank, then a 120 s
  window with NO ssh session): nexusqd **198 ms/120 s = 0.165 % of a core (was
  4.4 %, −96 %)**, **2.9 wakeups/s (was 22/s, −87 %)**, system-wide fork rate
  2.6/s, die 59.2 °C.
- ⚠️ **Method note — never A/B across screensaver states.** The first attempt
  measured 1.6 % / 54 wakeups per s and was **DISCARDED as invalid**: a fresh
  `systemctl restart nexusqd` restarts the screensaver, so the ring was
  legitimately breathing at 20 fps (`led_sum` ≠ 0). The r12 comparison numbers come
  from the locked+blanked state — any A/B must wait out `SS_LOCK_S`/`SS_BLANK_S`
  first.
- **Cumulative idle picture for 2026-08-13:** healthd 6.3 → 2.3 % (r71),
  `nq-idle-study` stopped (~3.8 %), nexusqd 4.4 → 0.165 % (r13) — roughly **12 pp
  of one core** of constant idle background removed since the morning's 60.5 % @
  350 MHz baseline.
- **Known issues / next:** the only remaining idle `pactl` forker is quantified —
  **`nexusq-mqtt`'s 30 s volume/mute poll** (2 forks per 30 s ≈ 0.09 % of a core,
  ≈ the 47 s of `pactl` CPU seen overnight). Proposed follow-up (NOT done): have
  `nexusq-mqtt` take volume from `nexusq-control` (which already runs a persistent
  `pactl subscribe` bridge) instead of forking `pactl`.

### Changed — nq-healthd fork diet (2026-08-13, `device-google-steelhead` r70→r71; built + OTA-published to gh-pages + installed on the Q, live-verified)
- **Why:** the first clean idle-OPP measurement (14 h overnight MQTT window,
  2026-08-13) landed at **60.5 % @ 350 MHz** and the same-day attribution from the
  device's own logs (the 2026-08-11 `nq-idle-attrib.sh` sampler log, 36 MB, + live
  60 s per-cgroup `cpu.stat` deltas) put **nq-healthd at ~6.3 % of a core** —
  ~0.6 % the shell itself, **~5.7 % its forked children** — the single biggest
  idle consumer. System-wide fork rate at idle: **13.96/s** (702 759 forks
  overnight); 63 % of all busy CPU was short-lived forked children. Record:
  `docs/2026-08-13-idle-opp-residency-measurement.md`.
- **r71:** every sysfs/procfs read is now an ash-builtin `read` (`rdv` helper,
  no `$(cat)`); `/proc/pid/stat` parsed fork-free (`read_stat`, replaces 2×
  awk); LED frame fingerprint = **one** `od|awk` pass (byte sum + rolling hash;
  no more `md5sum` — `led_fp` only ever feeds an equality test); dmesg ring
  scan amortized to every `NQ_DMESG_EVERY` ticks (default 6 = 30 s); rotation
  `stat()` every 12 ticks; pstore counted by glob (no `ls|wc`);
  loadavg/meminfo/uptime via builtins; `systemctl show` output parsed by the
  fork-free `sv()` (no sed/subshell); librespot liveness = cgroup membership
  scan (`cg_scan`) with restart detection via "cached pid no longer a member
  while the cgroup is non-empty" (no more `grep` on cmdline); inter-sample
  sleep replaced by a fork-free `read -t` on a private fifo fd 9 (probed at
  startup, falls back to `sleep`; the start event carries `tickfd=0/1`).
  **JSONL schema UNCHANGED** (keys verified identical). Fixed during review:
  `set --` in the AVR-scan/pstore-glob clobbered `sample()`'s `$1`, so `--once`
  is captured up front (`_oncearg`).
- **Verified on-device A/B** (60 s each, systemd-run transient units, throwaway
  `NQ_LOGDIR`): r70 = **4212 ms** CPU, r71 = **1682 ms** (**−60 %**), system
  forks **−517/min** (−43/tick). Production unit after the OTA: **1403 ms/60 s
  = 2.3 %** (was 6.3–7.0 %), system-wide fork rate **3.2/s** (was ~14/s incl.
  the now-stopped idle-study sampler).
- Also **stopped the leftover `nq-idle-study` transient unit** (~3.8 % of a
  core; the 2026-08-11 sampler — script + logs remain on the device). Together
  ~8 pp of one core of constant idle background removed; tonight's overnight
  window is the free A/B — expect opp350 well above 60.5 %.
- **Known issues / next (idle attribution, in impact order):** re-measure the
  overnight opp350 window tomorrow morning from HA/MQTT (no ssh overnight) ·
  ~~**nexusqd wakes 22×/s** for a 1 Hz keepalive (event-loop poll timeout
  audit)~~ ✅ **done the same day — nexusqd r13, see the entry above** (22 → 2.9
  wakeups/s) · ~~something forks `pactl` repeatedly at idle (volume polling —
  switch to a subscription)~~ **mostly done same day** — nexusqd's 1.5 s poll is
  gone (r13); the residue is `nexusq-mqtt`'s 30 s volume/mute poll (~0.09 % of a
  core), follow-up proposed · `conservative` governor tunables only after those,
  to see if the residual 5.1 % @ 1200 MHz collapses on its own.
  *(Superseded later the same day — see "Measured — post-r71/r13 idle
  attribution" at the top of [Unreleased]: healthd is **again** #1 at 2.43 %, and
  `brcmf` WiFi wakeups moved ahead of the `pactl` residue.)*

## [1.12.0] — 2026-08-12 — OTA everywhere (device · app · full-system) · MQTT health telemetry → Home Assistant + app · USB Audio as a mixing PulseAudio source · iOS app · idle-power made measurable

### Changed — USB Audio back into PulseAudio via a stable-clock snd-aloop hop (2026-08-12, `device-google-steelhead` r68→r70; committed + OTA-published gh-pages `4d1d8e1`; live-verified)
- Supersedes the r65/r68 exclusive direct-ALSA bridge (`alsaloop → hw:NexusQSpeaker`
  + `suspend-sink`), which was efficient but took the amp exclusively — no mixing
  with Spotify/AirPlay/Roon, no unified PA volume, and the LED visualizer went dark
  (a suspended sink has no `.monitor`).
- New path mirrors the proven Roon pattern with an `alsaloop` inserted up front to
  convert the async gadget clock to a stable one:
  `UAC2Gadget (async) → alsaloop --sync=simple → hw:Loopback,0,0 (snd-aloop,
  timer-clocked) → PA module-alsa-source usb_in → module-loopback → default sink`.
  PA's `module-alsa-source` now reads the STABLE aloop capture (sane latency) instead
  of the async endpoint (which misreported latency as ~uptime → the r65 runaway to
  minutes). Reuses the existing PULSE_IGNORE'd `Loopback` aloop card (spare
  substreams) — no new card, no index reshuffle, `CONFIG_SND_ALOOP=y` drift
  sidestepped. `asound.conf` tee retired to a stub; `nq-vol` reverted to the pure PA
  `@DEFAULT_SINK@` path (one unified volume, Petr's call — the r66 per-source memory
  is gone).
- **r70 fix (found in the live test):** the `module-loopback` sink-input came up
  `Mute:yes`/0% because `module-stream-restore` restored a stale muted entry —
  hidden per-stream attenuation that silenced USB audio while amp/source/routing all
  looked fine. The service now forces that sink-input unmuted + 100% (unity
  passthrough) after loading. **Live-verified: plays, lip-sync holds (~130 ms total),
  mixing works, LED visualizer pulses.**

### Fixed — System update now restarts nq-healthd + nexusq-mqtt (2026-08-12, `nexusq-control` r29; OTA-published gh-pages `56aa4d0`)
- `install_system_update` restarted only daemons whose service name equals their
  package name, so `nq-healthd` (ships inside `device-google-steelhead`) and
  `nexusq-mqtt` fell through — an app-driven update that changed either left the OLD
  daemon running until an unrelated reboot while the app said "up to date". Now a
  `_PKG_RESTART` package→service map drives the restart set. 6 new unit tests (suite
  19/19).

### Fixed — nq-healthd stopped distorting what it measures (2026-08-11, `device-google-steelhead` r68)
- From a 12 h overnight telemetry run (`docs/2026-08-11-overnight-telemetry-analysis.md`):
  (1) with librespot masked, healthd ran `systemctl -M user@` **every 5 s** → a full
  PAM login session per tick (~600/h, pid 1 back to 4 % CPU) — now resolved
  **cgroup-first** (fork-free), systemd queried only on a real (re)start or once per
  `NQ_UNIT_REFRESH_S` (60× fewer). (2) New `opp_ms` / `opp_trans` (kernel
  `time_in_state` deltas) — OPP residency is now MEASURED, not read from the
  observer-biased `freq` spot sample. Standing idle goal recorded in PLAN.md
  (56.7 % @ 350 MHz to beat).

### Changed — MQTT credentials: the companion app is the device's ONLY provisioner (2026-08-10 follow-up; `nexusq-control` r28 + app 1.13.0+33 — source uncommitted; the r28 apk is already OTA-published as gh-pages `e428bef`, the app OTA release of 1.13.0 is imminent)
- **Petr rejected the dedicated `nexusq` broker user** ("that's not another user
  at all, delete it — it just connects with our petronijus"): the user was
  removed from the Mosquitto `password_file` (broker back to its original three
  users petronijus/ustredna/sumperak) and the 1Password item "MQTT nexusq (Nexus
  Q telemetry)" was **deleted**. The Q connects as **`petronijus`** (household
  login; password now in the 1P item **"MQTT broker"**); broker host referred to
  as **`mqtt.home.arpa`** (→ 192.168.20.102).
- **`nexusq-control` r28 — PROTOCOL §13** ("appka to musí nexusu
  provisionovat"): **`setMqttConfig`** (validate → **atomic 0600** write of
  `/etc/nexusq/mqtt.json`, 0600 tempfile + rename → restart `nexusq-mqtt`;
  password **verbatim + never logged/returned**) and **`getMqttStatus`**
  (password-less state + unit active state); event **`mqttStatusChanged`**.
  Security note in §13: creds transit the unauthenticated LAN control link —
  accepted trade-off, Petr's call. New host tests
  `tests/test_mqtt_config.py` (7; control suite now **13 green**). The r28 apk
  is published to the OTA repo (gh-pages `e428bef`).
- **App 1.13.0+33:** Save in the "Connect to MQTT" dialog **ALSO provisions the
  device** via `setMqttConfig` (`HealthScreen` takes the `NexusQClient`;
  graceful message on a pre-r28 device build) — nothing hand-edited on the Q.
- **Live end-to-end PROVEN:** Petr filled the dialog → app provisioned the Q
  (`getMqttStatus`: host `mqtt.home.arpa`, user `petronijus`, `active`) → phone
  panel Live with data → HA still fed.
- **`nexusq-mqtt` r0→r1 (uncommitted, not yet OTA-published):** per-OPP
  residency now over a **rolling 1 h window** (`NQMQTT_OPP_WINDOW_S`, default
  3600) instead of the wildly-swinging 30 s publish window (Petr: "lítá to
  úplně jak se to zlíbí"); counter reset discards the history; daemon tests
  25→**28** green.
- Record: `docs/2026-08-10-mqtt-health-telemetry.md` §7.

### Fixed — app 1.12.1+32: Health-panel grey-screen crash (2026-08-10)
- 1.12.0's Health panel crashed to a grey screen on the first build after
  saving broker settings: a **null cast on absent `led_stall`/`pstore`** in an
  *empty* state map — `(x ?? 0) is num && (x as num) …` tested the FALLBACK but
  cast the ORIGINAL (the daemon deliberately omits unavailable fields, and the
  map is empty until the first retained message). `healthProblems()` extracted
  top-level + regression test `test/health_problems_test.dart`. Diagnosed over
  adb (uiautomator repro + logcat stack trace); a `notAuthorized` seen en route
  was mistyped creds on the phone, not a bug. Installed on Petr's phone via adb
  (1.12.1 and 1.13.0 both; OTA release ships as 1.13.0).

### Added — v1.12.0 full image built, all gates PASS (2026-08-10; NOT flashed)
- Full pipeline run: bakes `nexusq-mqtt` 0.1.0-r0 + device **r67** + control
  **r27** (r28 arrives via System OTA once published). Artifacts
  `output/nexusq-boot-v1.12.0.img` + `output/nexusq-rootfs-v1.12.0-sparse.img`
  (+ `.sha256`). The live device already runs the same bits via OTA; the image
  is the flash-anytime safety copy.

### Added — MQTT health telemetry → Home Assistant + app Health panel (2026-08-10; SHIPPED — commit `b49b536` pushed on `main`, device-OTA published as gh-pages `cff585f`, app released as `app-v1.12.0` + manifest live)
- **NEW aport `pmos/nexusq-mqtt` (0.1.0-r0, noarch)** + `userspace/nexusq-mqtt/`
  (daemon, `.service`, `96-nexusq-mqtt.preset`, README, **25 host tests** passing
  incl. a fake TCP MQTT broker): a **pure-Python3 stdlib MQTT 3.1.1 publisher**
  (CONNECT+auth+LWT, PUBLISH QoS0+retain, PINGREQ with PINGRESP-timeout dead-link
  detection, reconnect+backoff). Every 30 s: retained JSON at
  `nexusq/health/state`, availability `nexusq/status` (retained LWT
  online/offline; SIGTERM publishes offline explicitly), retained **HA MQTT
  discovery** (`homeassistant/(binary_)sensor/nexusq_<factoryMAC>/*/config` — **12
  sensors + 6 binary_sensors**, shared state topic + value_templates; unavailable
  fields are **omitted**, never null).
- **Data:** nq-healthd's `health.jsonl` tail (fresh ≤60 s:
  temp/freq/gov/load/mem/nq_alive/led_stall/dmesg_err/pstore) + the daemon's own
  sampling: **per-OPP residency deltas** from `time_in_state` ("podíl
  frekvencí"), WiFi RSSI/SSID via `iw`, volume/mute from the mixer that owns the
  output (`amixer` while `alsaloop` runs — same pgrep detection as `nq-vol` —
  else uid-10000 PA), 4 streaming-service states via instant `cgroup.procs`
  reads, uptime.
- **Config `/etc/nexusq/mqtt.json` (0600) is a per-home SECRET — never baked into
  the public image**; unit has `ConditionPathExists` + deliberately **NO
  `After=`/`Wants=`** (boot-ordering-cycle rule). Enablement is self-contained:
  baked `multi-user.target.wants` symlink (live OTA installs) + own priority-96
  preset (image `preset-all`).
- **Integration:** `device-google-steelhead` r66→**r67** (`depends +=
  nexusq-mqtt`); `docker-build.sh` Phase 2/5/dos2unix + NEW **Phase 7c5**
  build/export; `publish-ota-repo.sh` `OTA_PACKAGES += nexusq-mqtt`. Built via
  `OTA_PACKAGES_ONLY=1` → `nexusq-mqtt-0.1.0-r0.apk` +
  `device-google-steelhead-1.0-r67.apk` (signed, verified; **published to the
  OTA repo as gh-pages `cff585f`**).
- **Broker:** NEW MQTT user `nexusq` on the TrueNAS Mosquitto
  (eclipse-mosquitto 2.0.22, `192.168.20.102:1883`). **SUPERSEDED later the
  same day** — Petr rejected the extra user; it and its 1P item were deleted,
  the Q connects as the household `petronijus` (see the Changed entry above).
  ⚠️ broker has **no `acl_file`** — every
  authenticated user can read/write everything (incl. zigbee2mqtt).
- **DEPLOYED LIVE 2026-08-10** (device at the new lease `192.168.20.246`): apk
  add clean (**mkinitfs trigger OK — the 2026-08-08 Option-A `/boot` fix
  holds**), **18 entities live in Home Assistant** with real values (die
  79.9 °C, 1200 MHz conservative, OPP shares, −28 dBm RSSI, volume 45 %); binary
  sensors cross-checked against device truth.
- **Companion app 1.11.2+30 → 1.12.0+31** (apk published as gh release
  **`app-v1.12.0`**; the `app-release.json` bump shipped with `b49b536` — the
  OTA offer is live): Settings → **"Device health"** → `HealthScreen` (status/problem
  flags/vitals/OPP bars/service chips/WiFi card; retained topics populate it
  instantly); manual **"Connect to MQTT"** dialog (hand-entered creds; at this
  point no provisioning verb — **superseded same day by 1.13.0/§13**, see the
  Changed entry above), creds in
  `flutter_secure_storage`; subscriber `lib/mqtt/` on `mqtt_client ^10.6`.
- **Known issues found:** `test/connect_gate_setup_entry_test.dart` is **not
  hermetic** (real mDNS discovery — fails whenever a live Q is on the LAN; needs
  a discovery seam/mock) · an **internet-only outage still drops the Q off the
  LAN** (wifi-watchdog pings the GATEWAY; ~2 h today, self-recovered on lease
  `.246` — working as designed, noted for refinement) · `opnsense-api` helper
  currently broken from this PC (no `opnsense.home.arpa` DNS + 404 on gw :8443 —
  re-verify after the outage).
- Full record: `docs/2026-08-10-mqtt-health-telemetry.md`.

### Added — OTA published 2026-08-08 (`nexusqd` 0.1.0-r12 · `device-google-steelhead` 1.0-r63)
- **`scripts/publish-ota-repo.sh` pushed to `gh-pages`** — live at
  `https://petronijus.github.io/nexusQ-reloaded/nexusq`:
  - **`nexusqd` r12** — the **front-panel volume ring is applied headless** via
    `nq-vol` (turning the physical dome ring changes volume with no desktop/app in
    the loop). **Confirmed on-device by Petr — the ring changes volume.**
  - **`device-google-steelhead` r63** (+ `firmware-google-steelhead` r63) —
    **desktop OFF by default**: `default.target` → `multi-user.target` symlink (was
    `graphical.target`, which auto-started the HDMI desktop) + the **duplicated
    labwc audio keybinds dropped**.
  - Unchanged in the OTA index: `nexusq-control` **r25**, `nexusq-btagent` **r4**,
    `nexusq-setupd` **r4**.
- **Build fix (main `024d928`, committed + pushed):** the committed
  r63 APKBUILD (`9a9bb16`) ran `ln -sf … default.target` before anything created
  `$pkgdir/etc/systemd/system` (later blocks `install -dm755` it, but run after) →
  a clean pipeline build **failed** (`ln: … default.target: No such file or
  directory`); the committed r63 never built through docker-build. Fix =
  `install -dm755` the dir first.
- **`docker-build.sh` gains `OTA_PACKAGES_ONLY=1`** — a targeted **two-package**
  build (`nexusqd` + `device-google-steelhead`, both `--force`) that reuses all the
  load-bearing setup verbatim then exports **just the two signed apks** for
  `publish-ota-repo.sh`, skipping the full rootfs/boot.img. Pure addition; the
  full-pipeline path is unchanged.
- See `docs/2026-08-08-usb-audio-playback-delay-and-ota-publish.md`.

### Fixed — USB Audio input multi-minute delay + idle CPU/heat, via a direct alsaloop bridge (2026-08-09, `device-google-steelhead` r65; committed `2dccd3a` + pushed, OTA published — gh-pages `d983b3f` 2026-08-09)
- **What was broken (both were the SAME PulseAudio bridge):** audio fed into the Q
  over USB (Xiaomi Mi TV Box → UAC2 gadget capture, `nexusq-uac2-in`) (a) came out
  **~3 min late** after a **long session**, and (b) burned **~15–20 % CPU + ~5 °C** even
  in silence. `module-alsa-source` on the **async** `hw:UAC2Gadget` reported a bogus,
  uptime-growing latency (5134 s seen) that poisoned `module-loopback`'s latency-driven
  resampler (pegged the ±1 % rail, `memblockq` backlog grew to minutes); and the
  loopback sink-input never corked, so `module-suspend-on-idle` could never sleep the
  TAS5713 sink → DAC/clock/DMA/resampler ran 24/7. Full pre-fix analysis:
  `docs/2026-08-08-usb-audio-playback-delay-and-ota-publish.md`.
- **Fix:** rewrite the bridge to a **direct ALSA loopback — no PulseAudio in the audio
  path**: `alsaloop -C hw:UAC2Gadget -P hw:NexusQSpeaker -r 48000 -c 2 -f S16_LE
  --sync=simple`, rate-matched from the **real hardware pointers** (no PA smoother to
  diverge) with structurally **bounded** ALSA buffers, so the delay **cannot** run away.
  Runs only while the toggle is on. **Measured live end-to-end:** audio plays, lip-sync
  correct (Petr-confirmed "sedí to na mluvení"), alsaloop **~0.5 % → ~0 %** of one core
  (was 15–20 %), die temp **93 °C → 76–79 °C**.
- **`--sync=simple`, not `--sync=samplerate`:** the device's `alsa-utils` is built
  **without libsamplerate**, so `--sync=samplerate` fails with `Loopback start failure`;
  `--sync=simple` uses the gadget's **Capture Pitch** control (closed-loop pitch
  rate-match) and works.
- **Volume re-plumbed (PA is bypassed):** `nexusq-uac2-in` suspends PA's tas5713 sink
  (USB audio is now **EXCLUSIVE** — Spotify/AirPlay/Roon are paused while it's on),
  enables the TAS5713 **Speaker** switch, sets a low safe starting **Master**
  (`NQ_UAC2_VOL`, default `10%`, so turning it on can't blast the 25 W amp); on stop it
  kills alsaloop and hands the amp back to PA. `nq-vol` now detects `alsaloop` running
  and drives the TAS5713 **hardware** mixer (`amixer` Master / Speaker) instead of the
  suspended PA sink, so the front-panel ring controls USB-audio volume.
- **APKBUILD:** `pkgrel` 63 → **65**, `depends += alsa-utils` (for `alsaloop`).
- **Trade-off (accepted):** USB audio is **exclusive** — no simultaneous mixing with
  Spotify/Roon/AirPlay. **Known minor:** the nexusqd LED music visualizer taps the PA
  source, so the ring won't pulse to USB-audio playback.
- **Source device:** the Xiaomi TV Box (adb `192.168.20.169:5555`) confirmed routing
  media to `AUDIO_DEVICE_OUT_USB_DEVICE` (the Q); host-mode is via
  `gpioset -t 0 -c 0 16=0` and reverts on box reboot unless the `magisk-usb-host-audio`
  module is deployed (in `~/Documents/Dev/xiaomi-tvbox-twilight`).

### Fixed — System OTA "system update failed" (mkinitfs/boot-deploy trigger) (2026-08-08, Option A)
- **Symptom:** the app's **System** update (`installSystemUpdate`, PROTOCOL §12b) shows
  **"system update failed"**, and `apk fix -s` reports `(1/1) Reinstalling
  postmarketos-mkinitfs … 1 error` — a **persistent pending trigger** that re-fails on
  **every** future apk transaction.
- **Root cause** (`/var/log/apk.log`): `ERROR: No kernel found in /boot (checked:
  vmlinuz*, linux.efi)` → `boot-deploy failed → exit status 1` → the
  `postmarketos-mkinitfs-2.11.1-r0.trigger` exits 1. The trigger runs
  `/usr/bin/boot-deploy`, which requires a kernel in `/boot`; on this device **`/boot`
  is an EMPTY plain dir** (not a mount — `findmnt /boot` empty). `linux-google-steelhead`
  **does** ship `boot/vmlinuz`, but it is stripped from the rootfs because the Q boots
  **ramdisk-less directly from the flashed boot partition** (see `scripts/make-bootimg.py`).
- **Nuance — packages DO install despite the "failure":** the trigger runs at the end
  and does not roll back; `device-google-steelhead` r63 + firmware r63 + `nexusqd` r12
  all committed (verified in `apk info`), and the device boots fine (kernel is in the
  flashed boot partition). The failure is **cosmetic-but-alarming** + **blocks a clean
  apk state**. The live reference device currently carries the pending failing trigger.
- **Fix — Option A (put a kernel in `/boot`).** First confirmed boot-deploy never
  writes a partition: `flash_updated_boot_parts` is gated on
  `deviceinfo_flash_kernel_on_update` (unset here), so it only generates a boot.img and
  copies files into `output_dir=/boot` — the generated `/boot/boot.img` is inert (the Q
  boots ramdisk-less from the flashed p9). **Live device:** restored `/boot`
  (vmlinuz + dtbs + System.map + config from the installed `linux-google-steelhead-6.12.12-r46`
  apk), ran `mkinitfs` → boot-deploy exit 0 (no flash), `apk fix` → `OK: … 982 packages`,
  `apk fix -s` clean. **Build:** `docker-build.sh` Phase-10 post-processing now copies
  `$ROOTFS/boot/{vmlinuz,dtbs,System.map,config}` into the exported rootfs `/boot`
  (pending next-build verification). Kernel OTA itself is still Phase 2. See
  `docs/2026-08-08-system-ota-mkinitfs-trigger-failure.md`.

### Added — the companion app runs on iOS (2026-08-03; app-side only, no device/image change)
- **The Flutter companion now runs on iOS** — verified on the **iPhone 17 simulator,
  iOS 26.5** (Flutter 3.44 / Xcode 26.6); `flutter build ios --release --no-codesign`
  passes (18.8 MB Runner.app). Deploying to the physical iPhone is still pending
  (needs the phone on cable with Developer Mode).
- **mDNS discovery via native Bonjour** — `package:multicast_dns` cannot run on
  iOS 14+ (raw port-5353 sockets need the restricted
  `com.apple.developer.networking.multicast` entitlement, Apple-granted on request
  only). New `ios/Runner/BonjourDiscovery.swift` (NWBrowser browse + resolve of
  `_nexusq._tcp`, exposed as the `nexusq/bonjour` MethodChannel:
  `discover {timeoutMs} -> {name, host, port} | nil`; resolution = a throwaway
  NWConnection whose remote IPv4+port is read once `.ready`, doubling as a
  reachability check). `discovery.dart` branches: iOS → channel, everywhere else →
  multicast_dns unchanged.
- **Platform gating:** `BtSetupClient.supported` (Android-only — first-time setup
  rides BT Classic RFCOMM, which iOS has no public API for; SPP is MFi-gated) —
  ConnectGate shows an explanatory note on iOS instead of "Set up new device"
  (**setup stays on Android; once the Q is on WiFi, iOS works fully**);
  `AppUpdate.selfUpdateSupported` (Android-only apk hand-off — on iOS the merged
  "App update" card degrades to the device-daemon track alone). NFC/HCE was
  already Android-gated.
- **Build plumbing:** `ios/Podfile` + `Podfile.lock` + `macos/Podfile` now exist
  and are tracked (`open_filex` has no Swift-Package-Manager support → CocoaPods).
  Known: release mode is not supported on iOS **simulators** (debug there);
  `test/connect_gate_setup_entry_test.dart` fails on some LANs with a real-mDNS
  `SocketException: No route to host` — **pre-existing, environment-dependent**
  (fails on clean HEAD too). Phase-2 idea recorded: **BLE GATT-based setup**
  (device-side BlueZ) would lift the iOS setup limitation. See
  `docs/2026-08-03-ios-companion-port.md`.

### Added — Full-system OTA (Phase 1): the "apt upgrade" of the whole appliance (`nexusq-control` r21→r25, app 1.10.0→1.11.0)
- **The Q upgrades its whole system over the air, not just its daemons.** New
  `checkSystemUpdate` / `installSystemUpdate` (**PROTOCOL §12b**), distinct from the
  daemon track (§12a). `checkSystemUpdate` reports the **running kernel version** (read-
  only, `uname -r`) + **every upgradable package MINUS the kernel** (parsed from
  `apk version -l '<'`); it does **not** blink the mute LED (that stays the daemon
  "update available" indicator). `installSystemUpdate` runs **`apk upgrade --available`
  across the system EXCEPT the kernel** — base musl/systemd/python from the Alpine·pmOS
  mirrors + our config/daemons from the OTA repo. Guarded by the same
  `_nexus_install_lock`. **Proven live:** upgraded systemd **261.1 → 261.2** + base
  packages.
- **The kernel is never OTA'd** — no repo the device reads offers a newer one, and
  applying a kernel is a **boot-partition flash = Phase 2** (not done; the kernel stays
  a fastboot flash / fastboot-over-ssh).
- **Reboots when base libc/init churned.** `rebootRecommended` fires when any changed
  package starts with `musl` / `systemd` / `kmod` / `eudev` / `busybox` / `openrc`;
  the ring holds **green** and the Q `systemctl reboot`s (the app reconnects when it's
  back).
- **LED: the INDETERMINATE spinner, not the determinate bar.** A full-system upgrade is
  slow and of unknown length (downloads + triggers like mkinitfs), so the determinate
  bar eased to its ~92 % cap and looked frozen; the system install now narrates with
  `spin 0 153 204 2` → **green** on success. (r23 fix.)
- **Reboot-detection bug fixed (r23):** apk-tools writes its `(N/M) Upgrading <name>`
  lines to **STDERR**, so the old stdout-only parser never saw an upgrade and
  `rebootRecommended` never fired on a systemd/base bump. New `_apk_changed()` reads
  **both streams** (the daemon parser uses it too).
- **App Update-UX (companion 1.10.0 → 1.11.0):** 1.10.0 added a **System** section
  (kernel version + `apk upgrade --available`, reboot-aware verify); 1.10.1 grouped the
  update options into one **Update** cluster; 1.10.2 fixed a false "Something went wrong"
  (the OTA RPCs were `silent=false` so the generic error banner fired on the **expected**
  control-bridge restart — now silent + verify-by-recheck). **1.11.0 MERGED App + Device
  into ONE "App update" item** (the phone app and the on-device daemons version together
  as the companion system): one "App update available" indicator + one Update button
  covering whichever side is newer (app / device / both) with **merged release notes**;
  install order = **device daemons first, then the phone app** (installing the app
  restarts the phone, so it goes last, onto an already-updated device). So the Settings
  **Update cluster is now two items: App update + System.** Manifest `1.11.0` /
  `versionCode 28` (own track). `publish-ota-repo.sh` now serves `nexusq-control` **r25**,
  `nexusqd` **r11**, `device-google-steelhead` **r62**. See
  `docs/2026-08-02-full-system-ota-and-glibc-rt-split.md`.

### Changed — glibc-rt split out of the device config → device-config OTA-shippable (new aport `nexusq-glibc-rt`, `device-google-steelhead` r62)
- **The ~180 MB glibc-rt Roon base moved into its own package.** It was baked into
  `device-google-steelhead`, making that apk **~191 MB** — over GitHub Pages' 100 MB
  limit, so the device config could not be OTA'd. The unpacked Debian-bookworm armhf
  sandbox base (`/opt/glibc-rt`) now lives in a **new standalone aport
  `pmos/nexusq-glibc-rt`** (`pkgver 1.0-r0`, versioned independently — a pinned static
  base). `device-google-steelhead` (**r62**) `depends=` on it; the base arrives via the
  dependency and is baked into the flashed image exactly as before.
- **device-config apk dropped ~191 MB → 58 KB** — now under 100 MB and **OTA-shippable**
  (it ships in the full-system OTA above). `nexusq-glibc-rt` (~182 MB) stays
  **FLASH-ONLY** (kept out of the OTA repo, not bumped, so `apk upgrade` never touches
  it); the kernel stays flash-only too.
- `docker-build.sh` builds the new aport as a device dependency (Phase 2 validate,
  Phase 6 copy loop, Phase 7b checksum), kept out of `--force` so 180 MB isn't
  re-unpacked each build. `publish-ota-repo.sh` now also ships
  `device-google-steelhead` + its firmware subpackage, with a **size guard refusing any
  apk ≥ 99 MB**.
- **Verified on-device (reflash to v1.11.9):** `/opt/glibc-rt` intact and owned by
  `nexusq-glibc-rt`, Roon not regressed, full diag clean.
- ⚠️ **Adopting the split needs ONE reflash.** A pre-split device can't OTA
  `device-google-steelhead` r62 — it would need the flash-only `nexusq-glibc-rt` and
  `apk` refuses the unsatisfiable dependency. The layout is established once by a
  reflash (v1.11.9, via fastboot-over-ssh this session); afterward, system OTA of the
  config is incremental. Images built this session: v1.11.5 / v1.11.6 / v1.11.7 /
  v1.11.8 / v1.11.9.

### Added — OTA device (daemon) updates: the Q updates its own software (`nexusq-control` r20, `nexusqd` r11, app 1.9.5)
- **The Nexus Q updates its own daemons over the air** — no reflash. A signed apk
  repo on GitHub Pages (`gh-pages` → `petronijus.github.io/nexusQ-reloaded/nexusq`)
  hosts the device software (`nexusq-control`, `nexusqd`, `nexusq-btagent`,
  `nexusq-setupd`); the device already trusts the `pmos@local-6a42e957` build key
  (baked in `/etc/apk/keys`), so `apk` installs our signed packages straight from
  it — no new key, no reflash. `nexusq-control` `checkNexusUpdate`
  (adds the repo, `apk update`, reports upgradable daemons) and `installNexusUpdate`
  (`apk upgrade` them, then restarts — nexusq-control restarts itself via
  `--no-block`, the app reconnects). The companion app gets a **"Nexus Q"**
  Settings section to check + install. Republish after a build with
  `scripts/publish-ota-repo.sh`. **PROTOCOL §12.**
- ✅ **PROVEN END-TO-END on hardware (2026-08-02):** the reference Q was taken
  **`nexusqd` r10 / `nexusq-control` r16 → r11 / r19** entirely via the app's update
  button — no reflash, no adb, no ssh. The gh-pages repo now serves
  **nexusqd r11 + nexusq-control r20**; the reference Q was then taken **r19 → r20
  live via the app** too, which verified the in-app install feedback (Installing…
  title + package list + activity bar). Images **v1.11.5**/**v1.11.6**/**v1.11.7**
  baked (v1.11.6 = control r19 + WiFi-watchdog fix; v1.11.7 = control r20).
- **LED narration + install lock (`nexusq-control` r20, `nexusqd` r11).** The LEDs
  narrate the flow, and an update that merely *waits* is signalled **only on the mute
  LED** — the ring stays on the user's theme. `checkNexusUpdate` blinks the **mute LED
  amber** (`mblink 255 140 0`) when an update is available, else `mblink stop`.
  `installNexusUpdate` clears the blink, shows a **determinate ring progress bar**
  (`progress`) while `apk upgrade` runs, flashes the ring **green** on success, then
  restores the theme; the changed daemons (incl. the bridge itself) restart
  **off-thread so the ack ships first**. A **`_nexus_install_lock`** rejects a
  concurrent install (`Err "busy"`) instead of racing a second `apk upgrade` — a flaky
  link had the app resend the call, and the second upgrade got killed = `Terminated`.
  Two new nexusqd LED primitives back this (r11): **`progress <pct> [R G B]`** (a
  determinate 32-LED ring bar, default `#0099CC`, cleared by any other manual mode)
  and **`mblink R G B | mblink stop`** (an autonomous blink of the dedicated mute LED,
  daemon-owned 0.5 s cadence; a *persistent* "update available" indicator that
  survives ring activity and is suppressed only while the mute LED does its real job —
  actual mute or a volume overlay — resuming the moment that ends). Parser + range
  tests added (`test_control.c`).
- **Companion app 1.9.1 → 1.9.5** (own track; manifest `version 1.9.5` /
  `versionCode 24`): download progress bar fixed in stages (handle a missing
  `Content-Length` on GitHub's redirected asset → indeterminate + MB; **throttle** to
  ~100 updates, was ~10 000 `setState`/download pegging the UI thread; and **explicit
  colours** — dim track vs bright accent — since the Material-3 default track blended
  with the blue fill so a partial bar read as one static strip). Update check now
  **bypasses GitHub's CDN cache** (`no-cache` + `?t=`, was stale up to Fastly's 5 min);
  a failed check **shows an error** instead of reading as "up to date"; Settings
  **auto-checks the device track on open** (was only the app track). Device OTA **no
  longer shows a false "failed"** — the install restarts the daemons (incl. the
  bridge), so the call's disconnect is expected; success is confirmed by reconnecting
  and re-checking the version — and the install now shows in-app feedback (Installing…
  title, the upgrading package list, an activity bar, a reconnect note).
- **Scope:** only the small daemons. `device-google-steelhead` is ~191 MB (it
  bundles the unpacked glibc-rt Roon base) — over GitHub's 100 MB file limit — so
  device-config OTA waits on splitting glibc-rt into its own package; the **kernel**
  stays a fastboot flash (fastboot-over-ssh). This is the "Nexus apps" track; full
  "System" (kernel + base OS) OTA is the next phase. See
  `docs/2026-08-02-device-ota-and-wifi-nogw-heal.md`.

### Fixed — WiFi watchdog now heals the associated-but-dead `nogw` wedge (`device` r61)
- **Live-caught + healed 2026-08-02.** A new wedge shape: `wlan0` **associated** at
  strong signal but NetworkManager stuck in *"getting IP configuration"* — DHCP got no
  lease, so the interface has an IP but **no default route** and the LAN is unreachable
  (the app just says "reconnecting"). `nexusq-wifi-watchdog` detects wedges by pinging
  the **default gateway**, but with no route there **is** no gateway — so it hit the
  `nogw` branch, which held **`fails=0`** and therefore **never healed this exact case,
  the one it was built for.** Now an associated `nogw` **counts like a bad check**
  (heal condition fires on `st = bad` *or* `st = nogw` once `fails ≥ FAILS_TO_HEAL`),
  triggering the same `nmcli disconnect/connect wlan0` heal that re-runs DHCP and
  restores the route; the health line carries `"fails"` for `nogw` too. Complements the
  `brcmfmac roamoff=1` escan/roam fix — a different failure mode the watchdog now also
  covers. See `docs/2026-08-02-device-ota-and-wifi-nogw-heal.md`.

### Added — OTA app updates (companion app 1.8.0+17)
- **The companion app updates itself over the air** — no more `adb install`. On
  the Settings screen it checks GitHub for a newer build (a small manifest
  `companion/app-release.json` fetched from raw.githubusercontent, compared by
  Android versionCode), shows "Update available — vX.Y.Z", and on tap downloads
  the apk and hands it to the OS package installer (needs the new
  `REQUEST_INSTALL_PACKAGES` permission; the user still confirms). Kept
  dependency-light: the fetch + download use dart:io's HttpClient; only the final
  install uses a plugin (`open_filex` + `path_provider`). The apk is published as
  a GitHub release asset `app-vX.Y.Z`. This is the **app** update track — the
  Nexus Q **system** update (apk-repo OTA) is a separate, follow-up track.

### Added — USB Audio input: the Q as a USB DAC (`linux` r46 · `device` r60 · `nexusq-control` r16 · app 1.7.0+16)
- **The Nexus Q can now take audio IN over USB** — no soldering, no Bluetooth.
  Plug a computer or phone into the micro-USB and the Q enumerates as a **USB
  speaker** ("Nexus Q"); whatever the host plays comes out the TAS5713 amp. The Q
  has **no optical/HDMI/line input** (all its ports are OUTPUTS — verified in the
  DTS and confirmed by TI docs); USB was the only no-solder / no-BT digital input.
- **How:** kernel gains `CONFIG_USB_CONFIGFS_F_UAC2` (module `usb_f_uac2`); the USB
  composite gadget (`nexusq-usb-gadget.sh`) adds a `uac2.0` function with
  `c_chmask` set (host→device capture = a speaker, not a mic). The host's audio
  arrives on the device as the `UAC2Gadget` capture card, and `nexusq-uac2-in`
  loopbacks it into the default PulseAudio sink — it **mixes with Spotify /
  AirPlay / Roon** like any other input.
- **App toggle:** it is a **4th per-service switch** ("USB Audio") next to
  Spotify / AirPlay / Roon (`nexusq-control` SERVICES `usbaudio` →
  `nexusq-uac2-in.service`, a default-OFF user unit). OFF frees the always-on
  alsa-source + loopback CPU — same resource policy as Roon.
- **`setService` OFF now `disable`s default-OFF units** (roon, usbaudio) instead
  of masking them, and only `mask`s the vendor-default-ON ones (spotify/airplay).
  `mask --now` replaces the unit with `/dev/null` *before* stopping it, which
  drops the unit's `KillMode`/`ExecStop`, so a service that owns external state —
  `nexusq-uac2-in` loads PulseAudio modules that outlive its process — would leak
  its loopback on OFF. The unit is a long-running process (`KillMode=mixed`) that
  unloads its modules in a SIGTERM trap; `disable` keeps the unit intact so that
  trap actually runs.

### Added — WiFi watchdog (`device` r57)
- **`nexusq-wifi-watchdog`** — an on-device systemd service that keeps the
  marginal BCM4330 5 GHz link alive and records its health. Every 30 s it pings
  the wlan0 gateway; after 3 consecutive failures (the "associated but TX-dead"
  wedge NetworkManager can't see) it bounces the connection
  (`nmcli disconnect/connect wlan0`, rate-limited) to auto-heal — no PC needed.
  It logs per-check health (loss %, signal) plus heal events to
  `/var/log/nq-health/wifi-watchdog.jsonl` (steady "ok" thinned to one line per
  5 min, every degradation logged in full; capped at 20 000 lines ≈ weeks), so we
  can see whether the `roamoff=1` fix is holding and characterise any remaining
  intermittent 5 GHz TX degradation (the open Asus+Mercusys same-channel-mesh
  known-issue). Enabled by default via `nexusq.preset`.

### Fixed — WiFi 5 GHz TX degradation RESOLVED (`brcmfmac roamoff=1` holds; watchdog-proven)
- The intermittent **5 GHz TX degradation** flagged open at v1.11.0 (associated at
  −48 dBm with good RX but 70-100 % packet loss on transmit, worsening over a
  session) is **resolved by `roamoff=1`**. The `nexusq-wifi-watchdog` telemetry
  logged a **29 h continuous clean run (2026-08-01)** — no TX-dead wedge, no heal
  bounces triggered — confirming the disabled-firmware-roaming fix holds over the
  long uptimes that used to surface the fault. The earlier "environmental / AP-side
  on ch36" hypothesis is retired: it was the same in-firmware background-roam-scan
  failure as the escan wedge, and pinning the Q to its single AP cures both.
  WiFi is now a reliable management/streaming path again (eth-direct `10.42.0.2`
  remains the fastest for bulk).

## [1.11.0] — 2026-07-31 — step 3: streaming services (AirPlay · rootfs resize · Roon · per-service app toggles) · fastboot over ssh

### Fixed — app "connection lost" flapping: bridge head-of-line blocking + WiFi escan wedge (`nexusq-control` r14, app 1.6.1+15, device r56)
- **Bridge no longer head-of-line-blocks (`nexusq-control` r14).** Each request on
  a connection was handled synchronously in the read loop, so one slow call froze
  every request behind it. On this armv7 `systemctl --user unmask` alone is **~9 s**
  (user-manager reload), making `setService` ON run 10-18 s — during which the
  app's 3 s `getState` liveness probe timed out → supervisor tore the link down →
  "connection lost", and the toggle itself blew the app's 5 s call timeout →
  "something went wrong". Now each request runs on its **own thread** with a
  per-connection send lock (replies are id-correlated and may return out of order);
  proven on-device: 6 `getState` answered in 0.5-3 s *while* a `setService` was
  still running. getState over the bridge measures ~1 ms.
- **App slow-method timeout 5 s → 60 s** (app 1.6.1+15) for the calls that
  legitimately shell out on the device (`setService`, `serviceLog`, `setDesktop`,
  BT pair/connect, WiFi scan/join). Polls and the liveness probe keep the tight
  5 s so a genuinely dead link is still caught fast.
- **WiFi escan-timeout wedge (`brcmfmac roamoff=1`, device r56).** After hours of
  uptime wlan0 would stay associated at good signal but pass zero traffic (100%
  loss to the gateway) with `brcmf_escan_timeout` flooding every ~58 s — the
  BCM4330 failing in-firmware background *roam* scans. Disabled firmware roaming
  (`brcmfmac-roamoff.conf`); verified **0 escan timeouts in 120 s** after. The Q is
  bolted to one AP and never roams. Live recovery when wedged:
  `nmcli device disconnect/connect wlan0`.

> **Known issue (WiFi) — ✅ RESOLVED 2026-08-01 (see [Unreleased] above):** at
> v1.11.0 the device's **5 GHz TX** was seen to degrade intermittently (2026-07-31)
> — associated at −48 dBm with perfect RX but 70-100% packet loss on transmit,
> worsening over the session and not cleared by a reboot; the phone on the same AP
> was unaffected. Ruled out at the time: the bridge, the escan flood, regulatory
> domain, power-save, BT coexistence. **`roamoff=1` fixed it** — the WiFi watchdog
> then logged a 29 h clean run (2026-08-01) with no wedge; eth-direct
> (`10.42.0.2`) stays the fastest management path for bulk.

### Added — enter fastboot over ssh, no power-cycle (kernel patch 0044, `linux` r44 → r45)
- **`systemctl reboot --reboot-argument=bootloader` now lands the device in
  fastboot** (verified 2026-07-30: ~15 s to fastboot; `fastboot reboot` returns to
  Linux with **no loop** — u-boot clears the flag). Removes the only reason to
  mains-power-cycle the box, which stresses its integrated ~35 W SMPS + single
  slow-blow fuse. Root cause: mainline `omap44xx_restart()` carried the TODO
  `/* XXX Should save 'cmd' into scratchpad */` and **dropped the reboot command**,
  so `reboot bootloader` never reached the stock u-boot's fastboot path.
  Reverse-engineered from `reverse-eng/vmlinux.bin`
  (`steelhead_reboot_notifier_handler`, via `reverse-eng/tools/nqdis.py`): the
  stock u-boot reads a NUL-terminated reason string from **SAR RAM at
  `0x4A326A0C`** (`0x4A326000 + 0xA0C`) — `"normal"` (default), `"bootloader"`,
  `"recovery"`, `"recovery:wipe_data"` — and SAR RAM survives the PRM global warm
  SW reset. Patch **0044** reimplements the stock write in `omap44xx_restart()`,
  guarded to `of_machine_is_compatible("google,steelhead")`, using mainline's
  `omap4_get_sar_ram_base()`; offset/clear-size/strings match stock byte-for-byte.
  ⚠️ **must be `systemctl`** — busybox/util-linux `reboot` does NOT forward the
  argument. See `docs/2026-07-30-fastboot-over-ssh-and-mains-fuse-repair.md`.

> **2026-07-30 — v1.11.0 FLASHED + LIVE (first v1.11.0 on the device), after a
> hardware death + fuse repair.** The reference unit died completely (LED dark, no
> enumerate, dead-cold) — root cause a **blown mains fuse**, nothing downstream
> shorted (multimeter: fuse OL; primary 400 V cap rail + amp 470 µF caps all OL /
> no-short). The Q has an **integrated ~35 W mains SMPS (85–265 VAC)** on power
> board PCB `2400-00053-4`; **micro-USB is service/debug ONLY and cannot power it**;
> amp board = TAS5713 → banana jacks. Correct replacement fuse: **Schurter
> `0034.6614` — T800 mA/250 VAC, TIME-LAG (slow-blow), TR5 radial, 5.08 mm pitch**
> (GME 1511926) — a **fast** fuse nuisance-blows on the SMPS inrush. Repair
> succeeded; a full post-repair diag found **ZERO collateral damage**.
> Then **v1.11.0 was flashed** — rootfs **`v1.11.0-rc3`** + boot **`v1.11.0-rc4`**
> (kernel `#46`, pkgrel 45, 44 patches through 0044). rc1–rc3 were never flashed
> because the device died first. It carries the step-3 streaming services + the
> Settings restructure + brand icons + **patch 0044**; companion app at **1.5.2**
> (own track). Artifacts: `output/nexusq-boot-v1.11.0-rc4.img` (sha256
> `8d40e429502a6fda28b6a07454a6542edecb8e6b4426f8a0768997336ade32ed`) + its pair
> `output/nexusq-rootfs-v1.11.0-rc3-sparse.img`.

### Fixed — service-state read was stalling the whole connection (`nexusq-control` r13)
- `listServices` read each unit's state with `systemctl --machine=user@.host
  --user is-active` — **~2 s per call** (the `--machine` transport is the only one
  allowed; the local user bus refuses a root connection). The Settings screen
  polls `listServices` every 3 s, so that latency made the app↔bridge connection
  look unhealthy and the app dropped it → **"No Nexus Q found"** (2026-07-17).
  Now `on` is read directly from the unit's **cgroup** (`…/user@10000.service/
  app.slice/<unit>/cgroup.procs` non-empty) — an **instant** filesystem read
  (measured: 2–3 s → 0.00 s). Same active/inactive answer, no systemctl in the
  poll path. Enable/mask still use systemctl (one-off, latency is fine).

### Changed — app 1.6.0+14
- Roon icon rendered **white** (its brand blue is too dark on the dark theme).
- **Debug mode defaults ON** during bring-up (the connection log's value is being
  there before a symptom shows).

### Added — Settings screen + per-service logs (`nexusq-control` r12, app 1.5.0+11)
- **New Settings screen** (app bar → gear): the streaming-service toggles, the
  HDMI desktop toggle, and Debug mode moved here out of Devices. **Devices is now
  Bluetooth-only** (pair a phone / mouse / keyboard) — a task screen, not settings.
- **Per-service logs**: each service in Settings has a *Log* button →
  `serviceLog {id, lines?}` returns that unit's recent journal (read from the
  system journal by `_SYSTEMD_USER_UNIT`, newest last, ANSI-stripped). A
  monospace viewer with copy + refresh. Answers "what is this service doing / why
  is it down" right next to its switch. **Verified live 2026-07-17.**
- Measured the toggles' actual relief on-device: **Roon off frees ~80 MB RAM +
  ~1.8 % idle CPU** (3 Mono processes → 0); AirPlay ~2.5 MB, Spotify ~1.2 MB.
  Confirms the resource policy — an off service truly costs nothing.

### Added — companion-app per-service toggles (`nexusq-control` r11, app 1.4.0+10)
- **Turn each streaming input on/off from the app** (Devices → *Streaming
  services*): Spotify / AirPlay / Roon, each an independent switch. The resource
  policy Petr asked for — one box runs only Spotify, another only Roon+AirPlay;
  an off service uses **no** memory or CPU. The choice is **persistent** across
  reboots (a reflash resets to defaults: Spotify + AirPlay on, Roon off).
- Protocol §11 (`companion/PROTOCOL.md`): `listServices` → `{services:[{id,name,on}]}`,
  `setService {id,on}` → emits `servicesChanged`. `on` = `systemctl --user
  is-active` (NOT `is-enabled` — it reports `disabled` for both a vendor-enabled
  *running* unit and a genuinely-off one, measured 2026-07-17). ON = `unmask` +
  `enable --now`; OFF = `mask --now` (mask, not disable — it overrides the
  `/usr/lib` vendor `default.target.wants` symlink that keeps librespot/shairport
  default-on). Root bridge reaches the uid-10000 manager via
  `systemctl --machine=user@.host --user`. **Tested live 2026-07-17.**
- HDMI desktop stays on its own §10 `setDesktop` (system unit, non-persistent).
- NOT in v1.11.0-rc1 (which built from before this change, control r10); folds
  into the eventual v1.11.0 release build (control r11).



> **2026-07-17 late session: Roon VALIDATED END-TO-END against Petr's ROCK Core
> (Proxmox VM, 192.168.20.105) — all three inputs (Spotify, AirPlay, Roon) play.**
> The v1.10.2-dev-r53 image was flashed (first-boot resize worked: 2.0→12.7 GB);
> Roon was then brought up live and every fix baked as device r54 (+ r55: the
> loopback cushion bumped 100→250 ms to match the value proven smooth live):
> - glibc base gaps: `/tmp` missing from the base tarball broke unprivileged bwrap
>   (mountpoint must pre-exist) → recreated at package time (+ apt dirs).
> - `--tmpfs /run` (bind target for `/run/user/10000` in a root-owned baked /run).
> - `--ro-bind /sys` — Mono reads iface state from /sys/class/net; without it all
>   ifaces enumerate "not up" and the bridge never SOOD-announces (invisible).
> - `--unshare-uts --hostname` from the onboarding name (device.json) — Roon
>   lists "Nexus-Q", not "steelhead" (Petr's request).
> - PA grabbed the RoonLoop card (udev-detect) and held its playback substream →
>   RAAT `DeviceOpenFailed`; fixed by extending the PULSE_IGNORE udev rule to
>   `snd_aloop.1`.
> - Audio architecture: Roon can't speak PulseAudio → dedicated 2nd aloop card
>   `RoonLoop` (index 7 pinned; `snd-aloop-options.conf`), sandbox sees ONLY its
>   nodes (can never grab TAS5713 hw), wrapper loads `module-alsa-source`
>   (hw:RoonLoop,1,0 @48k, holds the pair at 48 kHz so RAAT converts) +
>   `module-loopback` (250 ms) to the default sink — Roon follows the app's
>   output switch like every input.
> - Firewall `62_roon.nft` — measured packet-by-packet: udp 9003 (SOOD),
>   tcp 9100-9200 (jsonserver), tcp+udp 32768-60999 (dynamic zone device/audio +
>   clock-sync ports; blocked clock = zone enables but tracks "skip").
> - Choppy playback fixed by: RTPRIO for RAAT (`user@10000.service.d/rtprio.conf`,
>   LimitRTPRIO=50 — its sched_setscheduler was failing in the sandbox), the
>   250 ms loopback cushion, and Core-side Device Setup → **Buffer Size** (Petr
>   set it up; RAAT's default 40 ms buffer is too tight for this chain).
> Known cosmetics: RAAT enumerates the RoonLoop card as TWO "Loopback PCM"
> devices (control-level, can't hide DEV=1 — it fails fast if enabled; enable the
> one that succeeds); a PA restart restores stale device volume (live-session
> artifact only). RoonBridge itself: lazy first-run fetch + Roon self-updates.

### Added
- **AirPlay input (shairport-sync)** — device r50. A systemd USER unit in the
  uid-10000 session (like librespot); `alsa`→`pulse` routing so AirPlay is one
  more PulseAudio input; name from `/etc/nexusq/device.json`; pinned ports
  (RTSP 5000/tcp, UDP 6001-6010) opened by `61_airplay.nft`.
  **User-tested 2026-07-17 on the live device (hand-copied files): works great.**
  Not yet built into a flashed image.
- **First-boot rootfs grow** — device r51. `nexusq-resize-rootfs` (+ `.service`,
  enabled via `95-nexusq.preset`): online-grows the flashed ~2 GB ext4 to fill the
  14 GB partition, once, self-guarded. Live-verified: 2.0 GB → 12.7 GB.
- **Roon Bridge packaged** — device r52. Roon's Mono cannot run on musl (gcompat
  segfaults it), so the Bridge runs in a bwrap sandbox over a baked, sha512-pinned
  Debian bookworm armhf glibc base at `/opt/glibc-rt` (proven live end-to-end:
  `check.sh` SUCCESS, RAATServer running — `docs/2026-07-17-roon-tidal-feasibility.md`).
  Only the base is baked; `roon-nexusq` lazily fetches RoonBridge on first start
  into a uid-10000-owned dir and Roon self-updates from there. `roon.service` is a
  **default-OFF** user unit (`systemctl --user enable --now roon`) — the resource
  policy is that only user-enabled services run; the companion app gets per-service
  toggles as a follow-up feature. Tidal deferred (grey-area extracted binary).
  Open: upload the base tarball as the `glibc-rt-bookworm-armhf-1` GitHub release
  asset (automation was permission-blocked); RAAT firewall drop-in measured during
  live validation against a Roon Core.

## [1.10.1] — 2026-07-16 — bug-fix release (factory WiFi MAC · btagent fd leak · onboard · librespot boot race · app debug mode) (device r49, btagent r4, kernel r44, control r10, setupd r4, nexusqd r10, firmware r2)

> Five faults, each root-caused with evidence; built, flashed, and hardware-verified
> on a fresh v1.10.1 flash. App on its own track at **1.3.1+9** (NOT part of the
> image). Full record: `docs/2026-07-16-v1.10.1-bugfixes.md`. Base: v1.10.0.

### Fixed

- **Factory WiFi MAC — now pinned in the DTS** (kernel patch
  `0043-ARM-dts-omap4-steelhead-wifi-local-mac-address.patch`, r43 → **r44**).
  `local-mac-address = [f8 8f ca 20 48 e1]` on the `wifi@1` node, mirroring the BT
  `local-bd-address`. **Hardware-verified:** `ethtool -P wlan0` now reports PERMANENT
  `f8:8f:ca:20:48:e1` (was the chip OTP MAC `14:7d:c5:3a:35:b5`, Murata OUI). Stock
  sourced it from the bootloader cmdline (`androidboot.wifi_macaddr=`, from the
  efs/factory partition) — a path we can't reproduce (U-Boot doesn't pass it,
  `CONFIG_CMDLINE_FORCE=y` discards it); the nvram macaddr is a generic Broadcom
  placeholder and **brcmfmac ignores it** because the chip has a MAC in OTP (verified
  live 2026-07-16: overriding nvram + reloading the module left the permanent MAC at
  OTP). The only route is DT — `brcmf_of_probe()` reads `local-mac-address` into
  `settings->mac` and programs it over OTP. **This closes the onboarding-profile gap
  too:** the setupd-created profile no longer needs a `cloned-mac-address` pin since NM
  `permanent` == the factory MAC now. *(Was "ROOT-CAUSED but NOT fixed" in v1.9.0 /
  v1.10.0 known issues.)*
- **btagent fd leak → the app "kept disconnecting"** (btagent r3 → **r4**). The phone's
  Devices screen showed BT calls failing every 3 s with **"bluetooth agent unreachable:
  No such file or directory"** while the connection itself was healthy. On device
  btagent was `active` but **its control-socket file was GONE** and the journal repeated
  `[Errno 24] No file descriptors available`. Cause: `start_control()` (listening socket
  + GLib watch) was called from the **10 s `_tick`** as well as `run()`, leaking one fd
  per tick until it exhausted them (~1024) and crashed mid-tick with the socket removed.
  Fix: `_tick` no longer calls it; `start_control()` is guarded idempotent. **Verified:
  fd count flat at 8 across ticks.** *(Found on the first try by the app's new in-app
  debug log — below.)*
- **`onboard` SIGSEGV every boot** (device r48 → **r49**). The on-screen keyboard
  crashed in its native `osk` module every boot — useless on an appliance with no
  touchscreen/input. Its autostart lives in `/etc/xdg/lxqt-tablet/autostart/` (not the
  plain `autostart/` our XDG shadow covers), so the apk **trigger** now also fires there
  and neuters onboard's own file (`Hidden=true`). **Verified: 0 onboard coredumps on the
  fresh v1.10.1 boot.** *(Was a v1.9.0/v1.10.0 known-open item.)*
- **librespot boot-race storm** (device r48 → **r49**, same package). The wrapper waited
  **30 s** for wlan0's DHCP IPv4 before starting librespot; BCM4330 cold-boot
  association routinely takes longer, so the first start gave up → systemd `Restart` → a
  **5× storm**. `After=network-online.target` doesn't help (the USER-manager-level target
  isn't wired to real connectivity). Extended the wait **30 → 180 s** (exit 1 stays for a
  genuinely dead radio). **Verified: 0 restarts.** *(Was a v1.9.0/v1.10.0 known-open
  item.)*
- **Companion app — Devices red-bar flicker** (app 1.2.0 → **1.3.1**). The Devices
  screen's 3 s background poll now **logs** failures instead of flashing the red error
  bar; only user-initiated actions show a visible error.

### Added

- **Companion app — "Debug mode"** (Devices → Developer, app **1.3.1+9**, own version
  track — NOT part of the image). Reveals an **always-on** in-app connection log:
  collection is always on (a 600-entry ring of short strings), the toggle only reveals
  the viewer, so the history leading up to a flicker is already captured. Records the
  banner switch (connection UP/DOWN), DROP causes (peer-closed vs socket-error vs
  supervisor-disconnect on a failed probe), probe latency, call timeouts with
  pending-queue depth, slow/late responses, and lifecycle transitions. **Method names
  only, never params** (`setWifi` carries the PSK). **This log is what found the btagent
  fd leak (above) on the first try.**

## [1.10.0] — 2026-07-15 — Bluetooth pairing from the app, BOTH directions · HDMI desktop on demand (device r48, btagent r3, control r10, setupd r4, nexusqd r10, kernel r43, firmware r2)

> **Step 2 of the software phase**, built on v1.9.0's BlueZ infrastructure.
> Hardware-verified and user-accepted 2026-07-15. App on its own track at
> **1.2.0+7**. Full record: `docs/2026-07-15-step2-bt-pairing-implemented.md`.
>
> **The framing that matters:** the Q has **no screen and no input device**, so the
> **app is the ONLY way to pair anything to it — it IS the Q's Bluetooth settings
> panel**. The original phase spec only imagined "let a phone pair for music"; it
> missed the half that **only the app can do**:
>
> | Direction | Who initiates | Example |
> |---|---|---|
> | Inbound | the phone | pairs for music (A2DP) |
> | **Outbound** | **the Q** | scans for and pairs a **mouse / keyboard** |
>
> Outbound is a **different flow, not a variant**: a mouse never connects TO us; we
> must discover it and call `Pair()` on it.
>
> ⚠️ **Read "Known issues / open" at the end of this release before relying on it** —
> the v1.9.0 onboarding flake is still un-root-caused, the factory WiFi MAC is
> root-caused but NOT fixed, a diag sweep measured **102.8 °C** under sustained load,
> and the new Devices screen has had **no design review**.

### Fixed

- **⛔ ROOT CAUSE — the `Pairable == Discoverable` invariant shipped in v1.9.0 was
  based on the WRONG property and silently broke OUTBOUND bonding.** A/B on a real
  Logitech MX Master 4, same agent, **one variable**:

  ```
  Pairable: no   ->  pair "succeeds", Bonded: no,  NO keys stored, gone on restart
  Pairable: yes  ->  pair succeeds,   Bonded: yes, [PeripheralLongTermKey] +
                     [IdentityResolvingKey] on disk, SURVIVES restart
  ```

  Chain, **measured from `bluetoothd -d`** (not read from source): the key **ARRIVES**
  (`new_long_term_key_callback() … new LTK … enc_size 16`), but bluez only
  **persists** a key the kernel marked **`store_hint`**; the kernel only marks it so
  when **both** sides set the SMP **bonding bit**; and our side only sets that bit
  under **`HCI_BONDABLE`** — which is exactly **`Adapter1.Pairable`**. So a mouse
  paired at rest reports success, connects, genuinely types, and **evaporates on
  reboot**. **Inbound never hit it** because setup opens a window first.
  **Fix (btagent r3):** the ring now keys off **`Pairable`** (the only property that
  gates pairing), `Pairable` is **off at rest**, and an outbound pair **OPENS A
  WINDOW like everything else** — one mechanism for both directions. *Turning
  `Pairable` on is not a concession to minimise; it is what makes a bond durable.*
- **A pairing window now self-closes via bluez's own timer** (btagent r3). Verified:
  `openWindow(30)` → open at t+10/t+20, **CLOSED at t+30/t+40**. This was FALSE
  before: our own 10 s reconcile tick rewrote `DiscoverableTimeout` and **restarted
  the countdown** every pass, so a window could stay open indefinitely. bluez owning
  the timer also means the window still closes if btagent is killed mid-window.
- **`pair` now owns its own discovery** (btagent r3). BlueZ forgets an unpaired
  device object shortly after discovery stops, so the object from the user's scan is
  usually **gone** by the time they tap Pair (measured: `Pair` → `UnknownObject`).

### Added

- **`nexusq-btagent` r3 — a control socket** (`/run/nexusq-btagent.sock`, **0600**,
  newline-JSON): the LAN bridge's **only** way into BlueZ. The bridge is stdlib-only
  by standing rule, and that rule is right — **BlueZ knowledge belongs in the
  component that owns BlueZ**, not in a second Bluetooth stack. Methods:
  `openWindow`/`closeWindow`/`windowState`, `startScan`/`stopScan`/`scanResults`,
  `pair`/`remove`/`connect`/`disconnect`, `listPaired`. **`pair` is async** — `Pair()`
  takes seconds and our own `Agent1` **must answer DURING it**, so a synchronous call
  would deadlock the very agent that completes the pairing.
- **`nexusq-control` r10 — Bluetooth + desktop methods** (PROTOCOL §9/§10):
  `startPairing`/`stopPairing`/`getPairingState`, `startBtScan`/`stopBtScan`/
  `listBtScanResults`, `pairBtDevice`/`removePairedDevice`/`connectBtDevice`/
  `disconnectBtDevice`, `listPairedDevices`; events **`pairingChanged`**,
  **`pairedDevicesChanged`**. Plus **`setDesktop`/`getDesktop`** + event
  **`desktopChanged`**. All BT calls forward to btagent's socket; its error codes
  (`not_found`/`pair_failed`/`unavailable`/`unknown_method`) already speak this
  protocol's vocabulary and pass through.
- **HDMI desktop on demand** — `setDesktop {on|off}` starts/stops `tinydm.service`.
  **`device-google-steelhead` r48 bakes `/var/lib/systemd/linger/user`**, which is
  **load-bearing**: PA + librespot are user units under `user@10000.service`, the
  desktop is `tinydm` → labwc in `session-c1.scope`; **without linger the user
  manager exists only because of the graphical session, so stopping the desktop would
  kill the music**. Verified: with linger, `systemctl stop tinydm` leaves pulseaudio +
  librespot **active, both sinks present**.
- **Companion app 1.2.0+7** (own **independent** version track — **NEVER** aligned to
  image releases): a new **Devices** screen — *Pair a phone* / *Add a mouse or
  keyboard* / paired list with *Forget* / **HDMI desktop toggle** — reachable from the
  home app bar.
- **PROTOCOL.md §9 "Bluetooth"** (both directions, the methods, `pairingChanged`/
  `pairedDevicesChanged`, error codes incl. `pair_failed`, the 120 s window, and the
  **`bonded` vs `paired`** distinction) and **§10 "Desktop"** (`setDesktop`/
  `getDesktop`/`desktopChanged` + the linger prerequisite). These methods existed
  **only in code** until this release.

### Changed

- **`bonded`, not `paired`, is the honest answer to "will this survive a reboot?"**
  `pairBtDevice` returns both; `paired: true` + `bonded: false` is a device that
  pairs, connects, genuinely types — and is **gone on reboot**. **`paired` alone
  LIES.** Documented in PROTOCOL §9.2.
- **`device_kind()` reads `Icon` → `Appearance` → `Class`, in that order** — because
  **BLE peripherals have NO Class of Device**. The MX Keys / MX Master report
  `class=none` and identify via BlueZ's `Icon` (`input-keyboard`/`input-mouse`) +
  `Appearance` (0x03c1/0x03c2). **A CoD-based device-type rule — this spec's first
  draft — would have hidden Petr's keyboard and mouse from the app entirely.**
- **Scan results are filtered on a real `Name`, never `Alias`.** BlueZ
  **synthesises `Alias` from the ADDRESS** (`"6B-64-CB-F3-81-98"`) when a device has
  no name, so `Alias` is never empty and **can never answer "does this have an
  identity"**. Without this, a scan returns a wall of the neighbours' anonymous BLE
  beacons (**~38 in 25 s**, measured).
- **`set_desktop` uses a 60 s deadline** — stopping the desktop **churns logind** hard
  enough that ssh auth (`pam_systemd`) hung for ~a minute during testing. It recovered
  on its own; a snappy timeout would report a false failure.
- **A scan self-stops** (25 s default, clamped 5–60): a permanently scanning radio
  hurts BT/WiFi coexistence on the shared BCM4330 antenna — and **WiFi is the app's
  own transport**.

### Verified (hardware)

- **Mouse paired from the app**: `pairBtDevice` → `{"paired":true,"bonded":true,
  "connected":true}`, **3 key sections on disk**, and the kernel created
  **`MX Master 4 Mouse`** on `/dev/input/…` via **uhid**.
- **A real BLE keyboard (MX Keys) completes Just Works** against our
  `NoInputNoOutput` agent — **no typed passkey**. HID works end to end
  (`/dev/uhid` → `/dev/input/event*`). **Good thing we never copied stock's
  `DisablePlugins = audio,network,input`** — that `input` is exactly **BlueZ's HID
  plugin**.
- **Discovery only lives while a client holds it**: a fire-and-forget
  `bluetoothctl scan on` dies instantly (`Discovering: no`, 0 devices). This is why
  discovery lives in btagent (D-Bus, long-lived), not in the bridge.
- **BLE devices change address between pairings/channels** — the MX Master exposed
  `…74:F4`, `:F5`, `:F6`, `:F7` on different channels. **A scan MAC is not a stable
  identity.**
- **Petr confirmed from the app**: mouse listed with the right icon, desktop toggle
  works both ways, phone paired to the Q, mouse forgotten and re-paired.

### Known issues / open

- **The v1.9.0 onboarding pairing flake is still un-root-caused** — 1 run × 2 failed
  attempts; 3+ runs first-try since. Carried forward unchanged.
- **The contactless-payment link is UNPROVEN.** App 1.1.1 scoped its NFC claim, but
  the telemetry **never showed our uid toggling observe mode**. The fix may be
  correct; it is not demonstrated.
- **Factory WiFi MAC: ROOT-CAUSED but NOT fixed.** `gen-wifi-profile.sh` pins
  `cloned-mac-address` into the **BAKED dev profile only**; the profile setupd creates
  via `nmcli connection add` does **not**, so NM falls back to `permanent` = the chip
  **OTP MAC `14:7d:c5:3a:35:b5`**. **The device has no source for the factory MAC at
  all** (nvram carries a generic Broadcom default). Proper fix mirrors BT: a
  **`local-mac-address` in the DTS wifi node**, after a stock audit. **Use the OTP MAC
  for lease lookups.** *(FIXED in v1.10.1 — DTS patch 0043; wlan0 permanent MAC is
  the factory `f8:8f:ca:20:48:e1` again.)*
- **Thermal: 102.8 °C** under sustained load — **above the documented 94–99 °C
  envelope**. True idle 72–75 °C / 52 % at 350 MHz.
- **librespot boot race** — 5 restarts, self-heals. *(FIXED in v1.10.1 — wait 30→180 s.)*
- **`onboard` SIGSEGVs every boot** — its native `osk` module. **NOT** the old flash
  corruption. *(FIXED in v1.10.1 — trigger neuters its lxqt-tablet autostart.)*
- **`NEXUSQ_NO_WIFI=1` build flag: still promised-but-unwritten.**
- **The Devices screen has had NO design review.** Petr tested it **functionally**
  2026-07-15; the copy is unreviewed.

## [1.9.0] — 2026-07-15 — app-driven onboarding: NFC tap → bonded BT → WiFi (device r47, setupd r4, btagent r1, nexusqd r10, kernel r43, firmware r2)

> **App-driven WiFi onboarding for the display-less Q, implemented end-to-end
> 2026-07-13** (plan `docs/superpowers/plans/2026-07-13-onboarding-step1.md`,
> 13/13 coding tasks, commits `ae8f499..cb03cf7`, subagent-driven with per-task
> + final whole-branch reviews). Flow: NFC tap → BT RFCOMM provisioning →
> WiFi join → name/room/theme → outro, with the original stock imagery.
> Full write-up: `docs/2026-07-13-onboarding-step1-implementation.md`.
>
> **✅ BT onboarding WORKS autonomously from a fresh flash — root-caused, fixed,
> user-accepted.** It was **TWO independent bugs, BOTH ours, NEITHER hardware**:
> (1) `blueman-applet`'s **DisplayYesNo** agent forced SSP into **Numeric
> Comparison**, raising a Confirm/Deny dialog on the HDMI desktop that **nothing
> attached to the Q can click** (every bond timed out, mgmt `0x0e`) — and
> `RequestDefaultAgent` being last-writer-wins let it steal the default agent too;
> (2) the app let the RFCOMM socket **bond on demand**, and Android's implicit bond
> against an unbonded Just-Works peer collapses (`bonding_attempt_complete status
> 0x5` → `0x0e`), surfacing as the misleading **"incorrect PIN"** toast. Shipped
> from **v1.9.0-rc5**, flashed and hardware-accepted. Full record:
> `docs/2026-07-15-bt-onboarding-root-caused-blueman-agent-and-bond-first.md`
> (supersedes `docs/2026-07-14-bt-onboarding-state-as-is.md`).
>
> ⚠️ **Read the "Known issues / open" section at the end of this release before
> relying on it** — pairing has an un-root-caused flake, the factory WiFi MAC is
> injected nowhere, and a diag sweep measured **102.8 °C** under load.
>
> **⚠️ RETRACTED: "the BCM4330 cannot complete SSP bonding."** That claim was
> WRONG. Pairing + A2DP worked 2026-07-09 (after the v1.8.0 BT-UART `max-speed`
> fix) and were **re-verified 2026-07-15**. **Lesson: never re-derive a hardware
> limit from a userspace symptom.**

### Added

- **NEW package `nexusq-setupd` 0.1.0-r0** — BT RFCOMM WiFi-provisioning
  daemon (`userspace/nexusq-setupd/` + `pmos/nexusq-setupd` aport +
  docker-build.sh staging + `nexusq.preset` enable): SetupCore state machine
  (getDeviceInfo/confirmColor/scanNetworks/setWifi/getNetworkState/setName/
  setTheme/finishSetup; error codes `wrong_password`/`not_found`/`timeout`;
  the psk is never logged), BlueZ Profile1 RFCOMM transport (service UUID
  `8e1f0cf7-508f-4875-b62c-fcd67e2f3d3a`; **shipped as channel 22, bonded
  (`RequireAuthentication=True`), agent-less** — see the 07-14/07-15 entries
  below for how it got there; 600 s idle timeout),
  `ExecCondition=/usr/bin/nexusq-setup-needed` (runs only unprovisioned or
  when `/run/nexusq-setup.force` is armed). Deps `py3-dbus` + `py3-gobject3`
  (setupd only). 23 host tests.
- **`nexusqd` `spin R G B`** (r9) — rotating-dot setup animation on the manual
  override layer (`spinner.c`, host-tested; 30 ms cadence while active).
- **`nexusq-control` device identity + `startSetupMode`** (r9) —
  `/etc/nexusq/device.json` (`name` + `room`; room ships as mDNS TXT `room=`);
  `startSetupMode` arms the force flag + starts nexusq-setupd for
  re-provisioning (all failures map to `unavailable`); the librespot wrapper
  reads the Spotify device name from device.json.
- **Companion app setup wizard** — 8 screens (welcome/cables/find/
  confirm-color/wifi/name-room/theme/outro with `q_outro.mp4`), Kotlin BT
  RFCOMM platform channel, Dart BtSetupClient with pairing-color parity to the
  device (shared vectors `companion/pairing-color-vectors.json`), NFC-tap +
  "Set up new device" entry points, stock-asset extraction pipeline
  (`scripts/extract-stock-assets.sh`; Google-copyright assets gitignored,
  fresh clones build via `.keep` placeholders + icon fallbacks). 14 Flutter
  tests, analyze clean; debug build installed on the reference phone.
- **PROTOCOL.md §8 "Setup transport"** — UUID, Just-Works accepted-risk note,
  envelope reuse, the 8 methods + error codes, lifecycle, pairing-color
  contract.

### Changed

- **NFC tap payload = live connection info** (device pkg **r44**, closes the
  standing v1.7.0 backlog item): `nexusq-nfc-send` now rebuilds
  `{"v":1,"bt","host","ip","prov"}` per tap instead of a static greeting —
  provisioned tap auto-connects the app over LAN, unprovisioned tap jumps
  into the setup wizard.

### Fixed

- **`nexusq-nfc.service` no longer sets `NQ_NFC_MESSAGE`** (final-review
  catch, `af2dec4`): the env override takes precedence over the dynamic
  payload builder and would have dead-ended tap-to-onboard; it is now a
  documented manual-test override only, kept unset.
- **Repo-wide LF enforcement** (`.gitattributes` + renormalize, `cb03cf7`):
  a CRLF Windows worktree (system `autocrlf=true`) broke the dockerized
  build via the mount ("failed to source APKBUILD"). Committed blobs were
  never poisoned (verified byte-exact from a Linux container — earlier
  "poisoned blob" claims were msys pipe-translation measurement artifacts);
  the LF policy now lives in the repo, not machine config.

### Added (2026-07-14, v1.9.0-rc3)

- **`nexusqd` `spin R G B [rev_per_s]`** (r10) — optional 5th token sets the
  rotation speed (revolutions/s, float, 0<s≤20; omitted/≤0 = default 0.75). Plumbed
  through `spinner_render`; setupd uses it for LED state feedback (CONNECTING slow
  blue, WiFi-joined SUCCESS fast green, join ERROR slow red). **User-confirmed on
  device.** `pmos/nexusqd` r9→**r10**.
- **device r44→r46** — `+iw +ethtool +iproute2-minimal +tzdata`; **Europe/Prague**
  timezone (post-install symlinks `/etc/localtime`+`/etc/timezone`).

### Changed (2026-07-14, v1.9.0-rc3)

- **Correct BT firmware** — `firmware/bcm4330.hcd` (+ `private/firmware/`) replaced
  the WRONG board blob (*"Proxima BCM4330B1 NoExtLNA"*, md5 `16db686…`) with the
  stock steelhead *"Google Phantasm BCM4330B1"* (md5
  `7e5bb859e33142e94052c76fba23b9e6`, 51813 B, build 0749).
  `firmware-google-steelhead` r1→**r2**.
- **`nexusq-setupd` RFCOMM channel 3→22** (r0→**r2**) — channel 3 collided with the
  Headset profile (`rfcomm_bind` "Address in use" → server never started). Lesson: a
  BlueZ server-role ext profile only starts its RFCOMM listener when a `Channel` is
  given; 22 is clear of the Q's audio/PBAP stack (3,9,10,13–17).
- **`nexusq-setupd` transport set INSECURE/unbonded** (`RequireAuthentication=False`)
  + app `createInsecureRfcommSocketToServiceRecord` — ⚠️ **REVERTED 2026-07-15**
  (see below): it was a workaround for a misdiagnosed "hardware limit", and the
  cleartext-PSK + no-BT-audio costs are gone with it.
- **`docker-build.sh`** — `--force` on the `nexusqd`/`nexusq-control`/`nexusq-setupd`
  builds (fixed a warm-volume STALE-apk trap that shipped an old setupd); `timezone =
  Europe/Prague` (pmbootstrap was overriding the post-install symlink with GMT).
- **Companion app polish** — NFC-tap dedup guard (the Q re-emits the payload ~8 s →
  wizard was restarting), BT permission requested inside `connect()`, confirm-color
  retry, centered/rotating find-device glow, outro de-flicker, welcome sphere
  (gaplessPlayback+precache+original-size+centered), build stamp
  (`lib/build_info.dart` via `--dart-define BUILD_TAG`).

### Fixed (2026-07-14, v1.9.0-rc3)

- **BT adapter MAC via D-Bus/bluetoothctl fallback** — mainline 6.x has no
  `/sys/class/bluetooth/hci0/address`; the empty MAC broke the NFC tap payload
  (`"bt":""`) and `confirmColor`. setupd falls back to BlueZ `Adapter1.Address`;
  `nexusq-nfc-send` falls back to `bluetoothctl show`. `confirmColor` now raises
  `unavailable` on an unknown MAC instead of crashing.
- **Setup mode stays armed while unprovisioned** — the 600 s inactivity timeout no
  longer leaves setup mode when there is still no WiFi profile (would strand the
  device with nothing to re-arm it until a reboot).

### Added (2026-07-15, v1.9.0-rc4)

- **NEW package `nexusq-btagent` 0.1.0-r0** (`userspace/nexusq-btagent/` +
  `pmos/nexusq-btagent/APKBUILD` + docker-build.sh staging/build + preset enable) —
  the appliance's **single, PERMANENT** BlueZ `Agent1`: `NoInputNoOutput`
  auto-accept, marks new bonds **`Trusted`**. Permanent (not setup-scoped) because
  **BT audio/A2DP needs a bond long after setupd exits**. Full rationale +
  interfaces: `userspace/nexusq-btagent/README.md`.
- **`Pairable == Discoverable` invariant** (btagent) — KEY INSIGHT: **`Pairable`,
  not `Discoverable`, gates bonding** (discovery only affects *inquiry*, and bluez
  leaves `Pairable=true` forever), so a ring tied to `Discoverable` alone would be a
  **LIE** — dark while still bondable. Now **ring spins blue ⇔ anyone can pair**
  (a user requirement: security visibility). `led_plan()` is a pure, unit-tested
  function; btagent never releases a ring it did not take (so it can't wipe
  setupd's applied theme).

### Changed (2026-07-15, v1.9.0-rc4)

- **`nexusq-setupd` r2→r3 — bonded, agent-less setup link.** Registers **NO agent**
  (two agents is exactly how this broke) and hard-`depends=` nexusq-btagent; profile
  **`RequireAuthentication=True`** (was `False`) → bonded + encrypted setup link →
  **the WiFi PSK no longer crosses the air in cleartext** (0 PSK lines in the
  journal, verified). This **retires** the 07-14 "insecure RFCOMM workaround to
  revisit" — which was itself **stock parity** (stock never bonded during onboarding
  and accepted a cleartext PSK); we moved **beyond** stock deliberately.
- **`device-google-steelhead` r46→r47** — `depends=` +nexusq-btagent; preset enables
  it; **`/etc/xdg/nexusq/autostart/blueman.desktop`** (`Hidden=true`) suppresses
  `blueman-applet` via the existing XDG_CONFIG_DIRS shadow trick (the blueman
  **package stays** — `blueman-manager` on demand); post-install sets bluez
  **`Class = 0x200428`** (Audio/Video / HiFi Audio — live reads `0x006c0428`, bluez 5
  ORs in its own service bits; **cosmetic identity only** — stock's own scanner
  ignored CoD and matched SDP UUIDs, and so does our app).
- **Companion app 1.0.0+1 → 1.1.0+2** — secure `createRfcommSocketToServiceRecord` +
  **explicit bond-first**; find-device list overflow fixed (a `Column` can't scroll →
  yellow overflow stripes with many BT devices); connect-gate ring re-centred (a
  non-positioned `Stack` child gets loose constraints and parks at `topStart` →
  `Positioned.fill`); new `companion/app/build-apk.sh`; version shown in UI
  (`kBuildLabel`). ⚠️ **The app is versioned on its OWN INDEPENDENT TRACK —
  deliberately NOT aligned to the device image releases** (device compatibility is a
  PROTOCOL concern, not a version-number one).
- **`docker-build.sh`** — nexusq-btagent wired into validation, staging, dos2unix and
  the build phases. ⚠️ **Phase ORDER IS LOAD-BEARING**: btagent (**7c3**) must be
  checksummed + built **BEFORE** setupd (**7c4**), which now depends on it — the
  reverse order fails **every clean build** with `nexusq-btagent is missing in
  checksums`.

### Fixed (2026-07-15, v1.9.0-rc4)

- **BT onboarding now works autonomously from a fresh flash** — TWO independent
  bugs, BOTH ours, NEITHER hardware (see the status note at the top of this
  release):
  - **`blueman-applet` hijacked the SSP pairing model.** SSP picks its model from
    BOTH ends' IO capabilities: phone DisplayYesNo + Q `NoInputNoOutput` = **Just
    Works** (no prompt); phone DisplayYesNo + Q **DisplayYesNo** = **Numeric
    Comparison** (both ends must confirm). blueman registers a DisplayYesNo agent →
    bluetoothd raised a Confirm/Deny dialog on the HDMI desktop that **nothing
    attached to the Q can click** (no keyboard/mouse/touch) → every bond timed out
    (mgmt `0x0e`). Live proof with blueman gone: `user_confirm_request_callback …
    confirm_hint 1` (= Just Works) and a Pixel 9 Pro Fold bonded **instantly, zero
    agent callbacks**.
  - **The app let the RFCOMM socket bond on demand.** Android's implicit bond from
    `createRfcommSocketToServiceRecord` against an unbonded Just-Works peer forms
    and immediately collapses (`bonding_attempt_complete status 0x5` = auth failed,
    then `0x0e` = disconnected); no link key is written and RFCOMM never reaches
    setupd. Android surfaces this as the **misleading "incorrect PIN"** toast —
    **no PIN exists in a Just-Works flow.** Fix: explicit `createBond()` + wait for
    `BOND_BONDED` **before** opening the socket.
- **`finishSetup` no longer strands the device** (setupd r3) — it is now REFUSED
  (`bad_request`) unless wifi is provisioned. Accepting it unprovisioned made setupd
  exit 0, so `Restart=on-failure` did **not** restart it and nothing re-armed setup
  mode until a reboot. The app reached this state live 2026-07-15.

### Fixed (2026-07-15, v1.9.0-rc5) — fail CLOSED on the pairing window

- **`nexusq-setup-needed` failed OPEN: a provisioned device could drop into setup
  mode and advertise itself pairable** (`nexusq-setupd` r3→**r4**, `b2a08af`; found
  by a diag sweep, in a window where NetworkManager was demonstrably disturbed). It
  piped nmcli straight into grep and threw the exit code away —

      if nmcli -t -f TYPE connection show 2>/dev/null | grep -q '^802-11-wireless$'

  — so **"nmcli failed / NM is not up yet" was indistinguishable from "there is no
  WiFi profile"** → exit 0 → a fully **provisioned** device arms setup mode and goes
  **discoverable + pairable**. The agent **auto-accepts by design** (nothing
  attached to this appliance can answer a prompt), so that transient hands a
  passer-by a bond. Now **only a SUCCESSFUL nmcli listing no wifi profile** means
  unprovisioned; anything else assumes provisioned and stays out. Being wrong that
  way costs a `startSetupMode` to re-enter setup — being wrong the other way leaves
  an open pairing window on a live device. Verified on the device including a faked
  nmcli failure; +65 lines of host tests.
- **`nexusq-btagent` `setupd_active()` failed OPEN in the opposite direction**
  (btagent r0→**r1**, same commit): `systemctl is-active` **has timed out live under
  load**, and the fallback assumed *"setupd owns the ring"* — which **SKIPS the
  pairing-exposure indicator while the adapter is still pairable**, i.e. exactly the
  lie the ring exists to prevent (**dark must mean nobody can pair**). It now fails
  to **FALSE** and claims the ring. Cost is near-zero (`DISCOVERABLE_CMD` is
  byte-identical to setupd's idle spin → worst case it re-sends the blue already
  showing, plus a wiped theme in a rare error path); a silently dark ring on a
  bondable appliance is the worse failure.

### Added (2026-07-15, v1.9.0-rc5)

- **`startSetupMode` re-provisioning — TESTED and PASSING** (the last untested
  acceptance item). Verified live over the LAN bridge:
  `{"ok":true,"result":{"started":true}}` → setupd active, force flag armed,
  adapter discoverable + pairable, and **btagent correctly YIELDED the ring to
  setupd** (no "ring ON" line).

### Changed (2026-07-15, v1.9.0-rc5)

- **Companion app 1.1.0+2 → 1.1.1+5 — the NFC claim is scoped to when a tap is
  actually expected** (`f0b5b20`, `33d3122`, `4717b44`). ⚠️ The app is versioned on
  its **OWN INDEPENDENT TRACK — deliberately NOT aligned to the image releases.**
  **Measured, not reasoned**: routing alone is not enough, because the phone sits in
  Android 15 **observe mode** and deliberately never answers a reader's field —
  `MSG_RF_FIELD_ACTIVATED`/`_DEACTIVATED` cycling ~150 ms, **no APDU ever reaching
  `NqHceService`**. The platform drops observe mode for the **PREFERRED** service
  when it declares `shouldDefaultToObserveMode="false"`, which ours does — **so the
  claim IS the tap.** It is now claimed **only by the connect screen** (the "waiting
  to be tapped" state) and dropped on connect, on dispose and on every `onPause`;
  the HCE component ships `android:enabled="false"` so a **closed app has ZERO NFC
  surface** (previously ANY open app claimed NFC priority, including while just
  playing music). Measured:

  | state | preferred | observe mode | AID routed |
  |---|---|---|---|
  | app closed / backgrounded | `null` | `true` | 0 |
  | app on the connect screen | ours | `false` | 1 |

  Observe mode **returns to `true` when we let go** — the phone is not left in a
  payment-hostile state. **Motivation — and its unproven status:** the user's
  contactless payment failed twice, only ever after a dev session. This is **NOT a
  confirmed root cause** and is recorded as **risk reduction only** — the NFC
  telemetry shows observe mode toggled solely by `com.android.nfc` /
  `com.google.android.gms`, **never by our uid**, and it returns to `true` on its
  own. **If payment fails again, capture `dumpsys nfc` AT THE MOMENT OF FAILURE.**

### Acceptance (v1.9.0-rc4, fresh flash, 2026-07-15) — PASS

Cold boot from a fresh flash → setupd armed itself (`setup mode active:
discoverable`), btagent registered as default, blueman absent, Class `0x006c0428`,
no bonds. App (NFC tap path) → bond + `Trusted` + **A2DP authorized** (`0000110d`) →
RFCOMM → **WiFi joined** (192.168.20.149) → `finishSetup` → btagent auto-closed the
pairing window (`enforcing Pairable=False`). **PSK: 0 lines in the journal.** A2DP
live: `bluez_source…a2dp_source s24le 2ch 48000Hz` + PA loopback. Also
user-verified: wrong WiFi password → **ring turns red**; **NFC tap goes straight to
pairing** (the BT device list is only the no-NFC fallback).

### Final acceptance (v1.9.0-rc5, fresh flash, 2026-07-15) — PASS (shipped)

NFC tap delivered → **bond first try (0 failed attempts)** → RFCOMM → **WiFi
joined** → `finishSetup` → pairing window auto-closed → **`NFC: released preferred`**
the moment the device came up. **PSK: 0 log lines.** This is the build v1.9.0 is cut
from.

### Known issues / open (v1.9.0)

- **Pairing flakiness — NOT root-caused.** One run needed **2 failed attempts**
  before succeeding (user-reported); the **three subsequent runs passed first try (0
  failures)**. Suspicion only, nothing confirmed: the app's 30 s `ensureBonded`
  timeout (the phone log shows a ~27 s gap before the successful bond) and/or a
  stale phone-side bond — **that second one is WEAKENED**, since a run with a stale
  phone bond still succeeded first try. A repro needs `bluetoothd -d`. **OPEN.**
- **The contactless-payment link is UNPROVEN.** The NFC-claim scoping (see rc5
  above) is risk reduction, not a fix for a diagnosed fault: observe mode is toggled
  only by `com.android.nfc`/`com.google.android.gms` in the telemetry, never by our
  uid, and it returns to `true` on its own. **If it recurs, capture `dumpsys nfc` AT
  THE MOMENT OF FAILURE.** **OPEN.**
- **The dev image BAKES Petr's WiFi** (`private/access/wifi.nmconnection`), so a
  fresh-flashed **dev** image self-provisions and `nexusq-setup-needed` correctly
  reports "not needed" → **setup mode never arms**. This — not an onboarding bug —
  is why the fresh 07-14 build "wouldn't come up". `PUBLIC_RELEASE=1` images do not
  bake it, so real users get onboarding. Today's acceptance required manually
  deleting the baked profile. **Open task: a `NEXUSQ_NO_WIFI=1` build flag** (skip
  only the wifi bake, keep ssh keys) — promised, **NOT yet written**.
- **The factory WiFi MAC `f8:8f:ca:20:48:e1` is injected NOWHERE** — wlan0 runs the
  chip OTP MAC (`14:7d:c5:3a:35:b5`, Murata OUI; nvram `bcmdhd.cal` says
  `00:90:4c:c5:12:38`) and its DHCP lease carries an **empty hostname**. **Look the
  lease up by the OTP MAC `14:7d:c5:3a:35:b5`** — the documented
  `f8:8f:ca:20:48:e1` is **stale**. BT MAC is fine (DTS `local-bd-address`). NB
  `firmware/README.md`'s claim that WiFi identity is "pinned at the NetworkManager
  layer" is **retired-pending-fix**. **Open task**, unrelated to onboarding.
- ⚠️ **Starting `blueman-applet` by hand breaks pairing again** until it exits.
- **Thermal: 102.8 °C measured under bounded dual-core load** (diag sweep
  2026-07-15) — **above the documented 94–99 °C envelope** and past the **100 °C
  passive trip**. Throttling engaged correctly and the 125 °C critical trip was
  never approached, but the envelope in the docs understates the real ceiling.
  **True idle is fine**: 72–75 °C, 52 % residency at 350 MHz. **OPEN.**
- **librespot boot race — 5 restarts at boot** (`wlan0 has no IPv4 after 30s`): the
  wrapper hard-binds `--zeroconf-interface`, so it must wait for the WiFi IP.
  **Self-heals once associated**, but the restart burst is noise. **OPEN.**
- **`onboard` SIGSEGVs every boot** in its native `osk` module. **NOT** the old
  flash-corruption class — `python3 -S -c ''` is rc 0. **OPEN.**
- Full record:
  `docs/2026-07-15-bt-onboarding-root-caused-blueman-agent-and-bond-first.md`.

## [1.8.2] — 2026-07-13 — idle power: conservative governor + pid-1 churn killed (kernel r43, device r40)

> **The "hot idle" AI-handover task, attacked measurement-first — and the measurement
> rewrote the problem.** A 686 s true-idle study on v1.8.1 showed the ~74–76 °C "idle
> floor" was an **observer artifact** (any ssh/diag session heats the die to 74–79 °C
> in seconds; cooling constant ~10 s; true unobserved floor ~65–66 °C). The REAL
> faults found instead: **74 % of idle spent at ≥700 MHz/≥1203 mV** (ondemand
> jump-to-max on ~1000 microburst wakeups/s → a 17.5 trans/s sawtooth) and **pid 1 as
> the top userspace idle consumer (steady 3.4 %)** — caused by OUR nq-healthd's
> systemctl polling, which had ALSO silently broken librespot monitoring since device
> r31. Ships: kernel **r43** (`#44-postmarketOS`, defconfig-only — no new patch, 42
> patches unchanged), `device-google-steelhead` **r40** (r39 was burned
> mid-iteration, see Fixed). Flashed + acceptance-swept PASS
> (`nq-captures/20260713-102339/`). Full write-up:
> `docs/2026-07-13-idle-power-governor-and-pid1-churn.md`.

### Changed

- **Default cpufreq governor → `conservative`** (defconfig
  `CONFIG_CPU_FREQ_DEFAULT_GOV_CONSERVATIVE=y`, ondemand still built; kernel
  **r43**). Decided by a live A/B/C test (8-min windows, settings restored after):
  **conservative wins** (350 MHz residency 51.5 %, 1.2 GHz 9.6 %, 4.16 trans/s,
  coolest avg 65.1 °C); tuned ondemand
  (`sampling_rate=100000`/`up_threshold=80`/`sampling_down_factor=5`) was a
  **REGRESSION** (parks at high OPPs, 350 MHz only 21 %); `powersave_bias=100`
  dithers (39.9 trans/s). **Lesson: slower ondemand sampling does NOT tame
  microburst load** (~1000 wakeups/s × ~1.1–1.4 ms dwell: twd tick 168/s, WiFi
  SDIO 29.5/s, AVR i2c 15.5/s, DISPC 4.9/s → ondemand's 20 ms window +
  `up_threshold=95` = jump-to-max 3.7×/s) — conservative's gradual `freq_step`
  climb does. This re-reverses the v1.6.6 "back to ondemand" defconfig change;
  that call predates any idle-residency measurement.
- **nq-healthd rewritten process-first** (device **r40**): cached MainPID +
  `/proc` liveness per 5 s sample; **one** `systemctl show` (3 props, single bus
  connection) only on transitions (a unit restart always changes MainPID, so
  `NRestarts` bumps are still caught). Was 5 systemctl execs per sample — every
  root systemctl forces pid 1 to re-register its private-bus object tree, holding
  pid 1 at a steady ~3.4 % idle CPU.
- **Baked `/var/lib/systemd/linger/root`** (≡ `loginctl enable-linger root`,
  device r40): root's user manager stays resident — each ssh login was building +
  tearing down the whole `user@0.service` session (~7.5 s CPU per login/logout
  cycle; 31 logins in the studied boot).

### Fixed

- **librespot monitoring was silently DEAD r31–r38** (`ls_active`/`ls_restarts`
  always `unknown`/`0` — librespot restart detection never fired): nq-healthd
  queried `librespot.service` on the SYSTEM manager, where it hasn't existed
  since it became a uid-10000 USER unit (device r31) — worse, pid 1 loaded +
  GC'd the nonexistent unit from disk on every poll. Now queried on the
  uid-10000 user manager via `systemctl -M user@ --user show …` (verified
  on-device 2026-07-13). **GOTCHA that burned r39:** root cannot borrow the
  user's `XDG_RUNTIME_DIR` — systemd 261 refuses cross-user private-socket
  connections (`Operation not permitted, consider using --machine=<user>@.host`);
  r39 shipped that broken form (`ls_active=unknown` again), was caught by the
  post-flash acceptance sweep, and fixed as r40 + rebuild + reflash.

### Documented

- **Measured payoff (542 s idle re-study on the final v1.8.2):** 350 MHz
  residency 25.6 → **56.7 %**, ≥700 MHz 74 → **43.3 %**, 1.2 GHz → **3.5 %**,
  transitions 17.5 → **4.25/s**, pid 1 3.4 → **0.10 %**, idle temp avg 66.4 →
  **65.8 °C**, idle now **settles at 350 MHz** (was a ~920 MHz hover). The
  remaining ~65 °C structural floor is C1-only MPUSS — unchanged, blocked on
  serial (deep cpuidle C2+ backlog).
- **Idle-temp diag rule:** judge idle temperature only from an on-device
  self-logging capture with **no live ssh session** — an interactive read
  measures the measurement (74–79 °C within seconds of connecting).
- **NEW known-external journal residual (#4):** one-shot `NetworkManager:
  sd-event.c:4488 assertion failed` exactly at the RTC→NTP clock step — NM's
  **vendored libsystemd** asserting on the huge CLOCK_REALTIME jump (no RTC
  battery; the clock jumps years at NTP sync). NM continued fine, WiFi
  associated the same second. Dispositioned in
  `docs/2026-07-02-boot-error-inventory.md`; a real fix (upstream NM /
  clock-step ordering) is backlog, not cleanly ours-fixable in-tree.
- **Acceptance sweep PASS** (`nq-captures/20260713-102339/`): all v1.8.1
  regressions-to-watch clean — DPLL_ABE 98.304 MHz, sDMA GCR `0x00011010`, WiFi
  `.184`, BT 0 frame-reassembly, dmesg err/warn EMPTY, 0 failed units; thermal
  peak 97.2 °C under bounded load (inside the known ~94–99 °C watch band, no
  throttle).
- **v1.8.2 artifacts** (`output/nexusq-v1.8.2.sha256`; flashed to the device):
  `nexusq-boot-v1.8.2.img` sha256
  `1c589a70ffc10e4ac0ea7197a420e5168d43da64d0e902160dcf90a0ee977d0c`
  (5,545,984 B, ramdisk-less), `nexusq-rootfs-v1.8.2-sparse.img` sha256
  `6538e0ba225f63585551604f0323ad4d3bdfa8d67347e27e15acbeebdddb8a02`.
- **Durable lessons:** `timeout N sh -c "yes & yes & wait"` **ORPHANS** the
  `yes` children when timeout kills the wrapper — timeout each load process
  individually; healthd's `dmesg_err` matcher counts info-level brcmfmac
  `clm_blob` lines (cosmetic refinement candidate); the uid-10000 user manager
  (`systemd --user`) is now the #2 idle consumer at 1.28 % (minor watch item).
- **Remaining idle backlog:** HDMI desktop idle policy (DPMS never blanks at the
  DRM level — DISPC stays awake; Todoist p3), deep cpuidle C2+ (p4, blocked on
  serial), `user@10000` manager watch.

## [1.8.1] — 2026-07-12 — crackle CLOSED (kernel r42, hardware-verified)

> **The playback crackle ("lupance") investigation is CLOSED — it was TWO independent
> faults stacked, both fixed and hardware-verified 2026-07-12:** (a) load-correlated
> bus/DMA contention → kernel **r41** (patch `0041`, commit `fc7e280`); (b) a
> metronomic ~1/s load-independent click from **two free-running crystals** → kernel
> **r42** (patch `0042`, commit `9f76754`). Final state: user-confirmed **perfectly
> clean playback** on kernel `#43-postmarketOS` (*"bez jedinyho zaskobrtnuti"*).
> **v1.8.1 ships kernel r42** (rootfs content otherwise identical to v1.8.0; an
> intermediate r41-only build of the same version passed the gate earlier that day
> but was superseded and overwritten before release — user decision). ⚠️ The first
> full flash exposed a machine-setup gotcha: the Windows machine's gitignored
> `./firmware/` overlay was empty → the rootfs shipped the **empty
> firmware-google-steelhead fallback** (no wlan0, no BT firmware). Overlay populated;
> the **FINAL v1.8.1 image was rebuilt on Ubuntu the same evening** (full docker
> build, all gates PASS incl. `Staged BCM4330 firmware` + a complete
> `/lib/firmware/brcm/`), **flashed, and acceptance-swept 10/10**
> (`nq-captures/20260712-233542/`): both audio fixes live (DPLL_ABE 98.304 MHz
> under sys_clkin; sDMA GCR `0x00011010` + CCR bit6), WiFi + BT restored, dmesg
> err/warn EMPTY, 0 failed units, CPU 1.2 GHz @ 1380 mV. Full
> write-up: `docs/2026-07-12-audio-crackle-closed-sdma-priority-and-dpll-abe.md`.

### Fixed

- **Crackle layer A — load-correlated drops → sDMA HIGH read priority** (kernel
  patch `0041`, `linux` r41, commit `fc7e280`). The fix owed since 2026-07-08/09:
  `drivers/dma/ti/omap-dma.c` defines `CCR_READ_PRIORITY` (`BIT(6)`) but never
  applies it; 0041 sets it on the **cyclic (audio) channel** and reserves a
  high-priority GCR thread (`HI_THREAD_RESERVED=1`) so the McBSP2 FIFO-refill reads
  outrank SDIO/USB at the sDMA/L3 port. **Verified live:** `GCR = 0x00011010`,
  active audio channel ch20 CCR bit6 = 1. After r41 the crackle became
  **load-INDEPENDENT** (ssh/scp no longer affected it) — the behavioral change that
  isolated layer B.
- **Crackle layer B — the metronomic ~1/s click = two free-running crystals →
  DPLL_ABE relocked from sys_clkin** (kernel patch `0042` — DTS `assigned-clocks`
  on `&mcbsp2` — `linux` r42, commit `9f76754`). Mainline `clk-44xx.c` reparents
  `CM_ABE_PLL_REF_CLKSEL` (`abe_dpll_refclk_mux_ck`) to **sys_32k** for deep-idle
  PM (states steelhead never enters — C1-only, patch 0024), while the TAS5713 MCLK
  (auxclk1 12.288 MHz) derives from DPLL_PER on the **38.4 MHz** system crystal —
  so the McBSP2 frame clock and the amp MCLK drifted at the crystals' relative ppm
  (~21 ppm ≈ **1 sample slip/s at 48 kHz**). Stock **x-loader AND bootloader** force
  the mux to SYS_CLK and lock DPLL_ABE at exactly **98.304 MHz** (M=64/N=24) and the
  stock kernel never touches it — **our port was actively undoing the bootloader's
  correct setting** (audit evidence: xloader `prcm_init` tail offsets
  `0x5c7c–0x5ca0` — `bic #1` on `CM_ABE_PLL_REF_CLKSEL` `0x4a30610c`; bootloader
  `0x1e0c–0x1e30`; `steelhead_init` `clk_set_parent` chain at `0xc0016770`+ in
  `reverse-eng/vmlinux.bin`). Fix: reparent `abe_dpll_refclk_mux_ck` →
  `sys_clkin_ck` + relock `dpll_abe_ck` at 98304000 — single reference crystal for
  the whole audio path, stock topology. **Verified on device** (kernel
  `#43-postmarketOS`): `clk_summary` shows the reparent + 98.304 MHz lock; playback
  clean, user-confirmed.
- **Fast kernel build hardened** (`scripts/build-kernel-boot.sh`, commit `554175b`):
  the apk is now picked by **exact `pkgver-pkgrel`** from the staged APKBUILD (the
  newest-glob selection grabbed a **stale** kernel apk from the work-volume repo);
  no more `ls | head` (SIGPIPE → rc 141 under `pipefail`); and the kernel is found
  by **globbing `vmlinuz*`** (newer `postmarketos-installkernel` names it
  `boot/vmlinuz-<kernelrelease>`).

### Documented

- **⚠️ REPO GOTCHA — editing `kernel/dts/omap4-steelhead.dts` alone is a silent
  no-op:** the DTS enters the kernel tree **via `kernel/patches/`** (0003 +
  follow-ups) — that is what the build scripts stage. The first r42 build shipped
  the OLD DTB until the DTB verification caught it; the change had to become patch
  `0042`. Any DTS change must land as a patch and the built DTB must be verified.
- **Windows build-host gotchas (durable):** MSYS/Git-Bash mangles the docker `-v`
  path (`/src` → `C:/Program Files/Git/src`) — launch the build via PowerShell;
  CRLF breaks sed-parsed APKBUILD vars and the dos2unix whitelist —
  `core.autocrlf=false` set machine-locally + worktree renormalized to LF.
- **v1.8.1 FINAL artifacts** (kernel r42; Ubuntu rebuild with the populated
  firmware overlay, verification-gate-passed + flashed + acceptance-passed
  2026-07-12 evening; `output/nexusq-v1.8.1.sha256`):
  `nexusq-boot-v1.8.1.img` sha256
  `6d55b3485e9b1704ec398348ed8e30e8fb50b4628f69a8337f1d60d6bfd42157` (5,543,936 B,
  ramdisk-less; DTB in the packed image verified to carry the 0042
  assigned-clocks), `nexusq-rootfs-v1.8.1-sparse.img` sha256
  `ec3d47a0…c748d` (all-RAW, 23 chunks; round-trip == raw `d4f1bba5…3d6f2e`).
  The earlier Windows-build hashes (boot `51748379…`, sparse `ab6bc0dc…`) are
  **SUPERSEDED** — same r42 source, but that rootfs lacked WiFi/BT firmware; the
  byte differences are rebuild artifacts.
- **WiFi DHCP lease can move (durable):** the router reassigned the device's
  wlan0 lease `.195` → `192.168.20.184` on 2026-07-12 even with the pinned
  factory MAC `f8:8f:ca:20:48:e1` — never hardcode the WiFi IP; re-discover by
  hostname `steelhead` / factory MAC.

## [1.8.0] — 2026-07-09 (tagged 2026-07-10; BT fix verified live via boot.img)

> **v1.8.0 — Bluetooth A2DP now works reliably (root cause found + fixed) + the
> playback crackle ISOLATED to the output path + the burned v1.7.4 bake reverted to a
> safe subset.** Working successor to the unusable **v1.7.4** (see the note below —
> left intact). Package delta: `linux` r39 → **r40** (patch `0040`),
> `device-google-steelhead` r37 → **r38** (r38 was the burned v1.7.4 pkgrel; it is
> reused for this clean release since v1.7.4 was never committed/tagged). The **BT
> fix is verified LIVE** after a boot.img flash; the **full rootfs image is BUILT and
> pending on-device verification** (a full build runs in parallel). Full write-up:
> `docs/2026-07-09-bluetooth-uart-max-speed-and-crackle-isolation.md`.

### Fixed — v1.8.0

- **Bluetooth A2DP now stays connected and plays cleanly — ROOT CAUSE was a missing
  BT HCI UART `max-speed`** (kernel patch `0040`, `linux` r40). The BCM4330 BT HCI
  runs over **UART2**; our DTS BT node had **no `max-speed`**, so `hci_bcm` left
  `oper_speed = 0` and **never synced the host UART to the baud the BCM4330 firmware
  operates at** → host/controller drift → a stream of `Bluetooth: hci0: Frame
  reassembly failed (-84)` (EILSEQ), HCI command tx timeouts, a **phantom
  "Connected"** state, and A2DP audio in **corrupt bursts** (~1 s sound then seconds
  of silence) until the phone dropped the link (HCI reason `0x13`). Fix: set
  `max-speed = <3000000>` (stock ran the BT UART at **3 Mbaud**; RTS/CTS already muxed
  in `uart2_pins`). **Verified on device** (boot.img flash): `Frame reassembly failed`
  count **0** (was 26+), controller address correct unicast **F8:8F:CA:20:49:E5**
  (`local-bd-address` honoured), pairing + A2DP playback stable, user-confirmed
  (*"bluetooth jede, perfektni prace"*). This — **NOT** WiFi/BT coexistence and
  **NOT** HFP/SCO (both earlier wrong guesses) — was the real cause of every past
  "BT won't stay connected / reports wrong state" symptom.

### Added — v1.8.0

- **Bluetooth A2DP sink is now a real, baked audio capability.** Path:
  `phone → BT → PulseAudio bluez_source (s24le / 48 kHz, no resample) → looped to the
  TAS5713 sink`. Joins the PA-centric audio model as another input alongside
  librespot.

### Changed — v1.8.0

- **Audio crackle ("lupance") ISOLATED to the common OUTPUT path** (diagnostic
  result, no code change beyond the mitigation below). Bringing up A2DP gave a second,
  independent **input** path: A2DP (`phone → BT → PA → TAS5713`) shows the **SAME**
  periodic drops as librespot (`WiFi → librespot → PA → TAS5713`). Therefore the
  crackle is **NOT** in the app, **NOT** in librespot, **NOT** in WiFi/network — it is
  in the shared **PulseAudio → TAS5713 → sDMA → McBSP2** output path, directly
  confirming the 2026-07-08 bus/DMA-contention hypothesis. **Outstanding fix (NOT done
  yet):** the OMAP4 sDMA `HIGH_PRIORITY` patch (`CCR_READ_PRIORITY` on the McBSP2
  cyclic DMA channel). _(Done 2026-07-12 as kernel r41 patch 0041 — plus a second,
  independent clock-drift layer fixed by r42 patch 0042; see [Unreleased] above.)_
- **The burned v1.7.4 crackle-bake is REVERTED to a safe subset** in the device
  package (`device-google-steelhead` r38). REMOVED: the McBSP2 THRESHOLD op-mode
  service (`nexusq-mcbsp-threshold.service` — garbled audio), the 600 ms PA buffer
  (`60-nexusq-latency.conf` — user-rejected), and the RT scheduling configs
  (`10-nexusq-rtprio.conf` + `CPUSchedulingPolicy` on the user units — crashed
  pulseaudio/librespot with `214/SETSCHEDULER`). KEPT as the working crackle
  mitigation: **`tsched=0`** baked into `/etc/pulse/default.pa` via the apk **trigger**
  (the device package now also triggers on `/etc/pulse`; patches `module-udev-detect`
  → `module-udev-detect tsched=0`), the **TAS5713 Speaker-unity pin**, and the
  **+24 dB volume ceiling** (both from v1.7.2/v1.7.3).

## [Unreleased] — investigations (not shipped, not baked, not committed)

### Diagnosed — audio crackle ("lupance") = memory-bus / DMA contention (2026-07-08)

> **No code change shipped.** The tuning below is **config-persistent on the running
> rootfs** (it survives a reboot) but a **reflash wipes it** — none of it is in the
> device package, and the root-cause fix is **not yet implemented**. Recorded so it
> isn't re-derived. Full write-up: `docs/2026-07-08-audio-crackle-dma-contention.md`.

- **Root cause found.** The Spotify-playback crackle (`librespot → PA → TAS5713`) is
  **memory-bus / DMA contention on the L3/EMIF interconnect**: the audio SDMA that
  refills the **McBSP2 FIFO underflows in hardware** when other bus masters (WiFi
  SDIO, the USB-ethernet LAN9500A, memory-heavy tasks) contend for the interconnect.
  Proven by elimination — **0** PulseAudio XRUN, **0** dmesg underruns, low CPU,
  clean librespot logs (not a PA-buffer/CPU/network problem); stopping the LED tap
  **and** NFC didn't fix it; it worsens with **any** concurrent activity — even ssh
  over **ethernet** (which is USB on this device), so it is **not WiFi-specific** —
  and a CPU + memory-bandwidth stress test made it "definitely worse". It sits
  **below** the PA buffer (DMA→FIFO refill is hardware-timed) and **below** thread
  scheduling (the SDMA is a DMA engine + hardirq, and WiFi RX is a softirq/NAPI that
  runs above all userspace SCHED_FIFO). `cpu_dma_latency=0` did not help → bus
  arbitration, not idle-retention latency.
- **Live-only mitigations (config-persistent, NOT baked into the image, NOT
  committed) → "dramatically better, occasional glitch remaining":** `tsched=0` in
  `/etc/pulse/default.pa` (biggest win — stops PA timer-scheduling periodic clicks);
  a ~400 ms PA buffer (`60-nexusq-latency.conf`); PA priority (`nice -11` + a
  `user@10000.service.d/10-nexusq-rtprio.conf` `LimitRTPRIO=95` drop-in so rtkit can
  grant RT). A manual `chrt -f -p 55` on the PA IO thread further helped but is
  **runtime-only (lost on reboot)**.
- **Not yet done (next):** a **kernel audio-DMA-priority fix** (OMAP4 sDMA
  `HIGH_PRIORITY`/`DMA4_CCR` on the McBSP2 channel, L3 NoC / EMIF QoS, omap-mcbsp
  FIFO threshold + the mainline omap-mcbsp PM-QoS patch); and **baking** the live
  tuning into the device package **plus a permanent RT-thread-promotion mechanism**.

### Regressed — the v1.7.4 bake attempt is an UNUSABLE artifact (NOT shipped) (2026-07-08)

> **v1.7.4 (device `r38`) baked the crackle tuning but REGRESSED — the built image is
> unusable, DO NOT flash it.** Two of the baked items are broken. The repo service
> files were corrected afterwards, but the **v1.7.4 artifact still carries the bad
> config.** Nothing shipped/tagged. Full write-up: "Update 2" in
> `docs/2026-07-08-audio-crackle-dma-contention.md`.

- **THRESHOLD op-mode is HARMFUL — reverted to `element`.** Baking McBSP2
  `dma_op_mode=threshold` (via `nexusq-mcbsp-threshold.service`) made playback
  "completely broken / interrupts exactly like originally" with **0 PA XRUN / 0 dmesg
  XRUN** → audio **corruption/garble, not underrun** (matches the stock-parity
  auditor's channel-shift warning: mainline stereo runs ELEMENT `pkt_size=2`;
  THRESHOLD raises maxburst/threshold and can shift channels). The earlier "threshold
  helped" reading was **confounded** by RT + WiFi-PM applied at the same time.
  **Threshold must not be used on this hardware.** Action still owed: remove/disable
  `nexusq-mcbsp-threshold.service` from the device package.
- **RT via systemd `CPUSchedulingPolicy=rr` on the USER services CRASH-LOOPS audio.**
  `pulseaudio.service` + `librespot.service` fail with
  `214/SETSCHEDULER: … Operation not permitted` → neither starts → **NO AUDIO**. Even
  with `LimitRTPRIO=95` on the user manager and per-service, a user service can't
  `sched_setscheduler(SCHED_RR)` (system `DefaultLimitRTPRIO=0`; user-session RT needs
  `CAP_SYS_NICE`). The `CPUSchedulingPolicy` lines were **removed from the repo
  service files** — but the v1.7.4 image still has them. A permanent RT mechanism must
  be a **root promoter** (a system service that `chrt`s the PA `alsa-sink` + librespot
  threads), not user-service `CPUSchedulingPolicy`.
- **Keepers (live-confirmed):** `tsched=0` (biggest), **WiFi runtime-PM off**, a
  **~400 ms** PA buffer (600 ms adds LED-visualizer lag), and the **RT `chrt`**
  (FIFO ~55 audio / ~45 librespot) → "dramatically better, occasional glitch".
- **New clues:** the first 1–2 s of the first stream after a cold boot is broken then
  "catches" — classic **librespot ramp-up** (0.8 has no native PA backend), so
  librespot may be a separate contributor. **Next diagnostic: Bluetooth A2DP sink** to
  localize source-vs-output (BT bypasses librespot + WiFi; pairing not yet completing).

## [Unreleased] — v1.7.3 (BUILDING, not yet flashed)

> **v1.7.3 — completes the volume fix + adds bidirectional (dial→app) volume sync.**
> Framed for **v1.7.3** (versioning is tag-only). **BUILT, NOT yet flashed as an
> image, NOT tagged** — but the fix itself is **verified LIVE on device** (the r35
> path pin applied on the running v1.7.2 device; measured + user-confirmed). Package
> delta: `device-google-steelhead` **r34 → r35**, `nexusq-control` **r7 → r8**. Full
> analysis (§4 Resolution): `docs/2026-07-08-audio-volume-scale-and-bootlog-cleanup.md`.

### Fixed — v1.7.3

- **Volume fix COMPLETED — PA now drives only the TAS5713 Master, not Master+Speaker
  stacked** (`device-google-steelhead` r35 post-install). Kernel patch `0038`
  (v1.7.2) shifted the Master dB scale but the amp was still deafening: on-device
  measurement showed PA drives **BOTH** the Master (numid 1) **and** the per-channel
  Speaker (numid 2), because `analog-output-speaker.conf` marks both as
  `volume = merge`. PA **stacks** them — Master (0..+24 dB) then Speaker (another
  0..+24 dB) = **+48 dB at PA 100 %** (the shifted Master TLV made PA recruit Speaker
  *sooner*, so 0038 alone was insufficient). Fix: the post-install `sed`s
  `[Element Speaker] volume = merge → volume = zero` (pins Speaker at unity, 0 dB;
  in-place, idempotent, same pattern as the bluez/avahi path patches). **Measured
  live (v1.7.2 + this pin):** PA 20 % = −17.5 dB · 50 % = +6 dB (comfortable,
  mid-dial) · 100 % = +24 dB (was +48); Speaker pinned 0 dB throughout; Base Volume
  100 %; spreads cleanly 0-100 %. **User confirmed by ear: "this is good."** Closes
  the audio-gain-cap polish item (no separate lower ceiling needed).

### Added — v1.7.3

- **Bidirectional volume sync — the physical dome dial and LXQt applet now update the
  companion app slider** (`nexusq-control` r8, bridge `pa_watch_thread`). A
  `pactl subscribe` loop detects sink volume/mute changes made **outside** the bridge
  (dome dial via `nq-vol` → `pactl set-sink-volume`, and the panel applet) and
  broadcasts `volumeChanged` to app clients so the slider tracks the knob. Re-reads
  the active sink on each `on sink #` event but broadcasts **only on an actual
  level/mute change** — the sink run-state transitions from the v1.7.1 LED-tap
  gating don't spam clients. Verified live.

## [1.7.2] — 2026-07-08 (kernel flashed/on device; volume completed by v1.7.3)

> **v1.7.2 — TAS5713 volume-scale rework (no PA software boost) + boot-log cleanup.**
> Kernel (`linux` r37 → **r39**, patches **0038** + **0039**) **flashed and on
> device**; the volume-scale shift is measured correct but was **insufficient by
> itself** — completed by the v1.7.3 Speaker-pin (see [Unreleased] above). Full
> analysis: `docs/2026-07-08-audio-volume-scale-and-bootlog-cleanup.md`.

### Changed — v1.7.2

- **TAS5713 Master volume maps to PA 0-100 % with no software boost** (kernel patch
  `0038`, `linux` r38). The TAS5713 gets its **own** ALSA controls instead of
  sharing mainline `tas5711_controls`. The mainline `tas5711_volume_tlv` tops out at
  **+24 dB**, so PA's 100 % sat above the hardware max: Master saturated at **~PA
  45 %**, PA added **software gain** above (dead zone + quality loss), and the
  desktop icon read "45 %" at the real ceiling. Fix: shift **only** the Master dB
  scale (`tas5713_volume_tlv = -12750`) so the hardware max register maps to PA
  0 dB / 100 % (spreads 0-100 %, no software boost, icon reads full, hardware/dB
  throughout). ⚠️ **Insufficient alone** — on-device measurement found PA *also*
  drives the per-channel Speaker control (`analog-output-speaker.conf` merges both),
  stacking a second +24 dB (+48 dB at 100 %); **completed in v1.7.3** by pinning
  Speaker at unity. See [Unreleased] v1.7.3 and §4 of the note.

### Fixed — v1.7.2

- **Boot log no longer floods with NFC SHDLC frame dumps** (kernel patch `0039`,
  `linux` r39). `SHDLC_DUMP_SKB()` used `print_hex_dump(KERN_DEBUG)`, which writes
  to the ring buffer regardless of loglevel; the continuous pn544 poll for NFC
  tap-to-send emitted **~200 "shdlc: .." lines/boot**. Switched to
  `print_hex_dump_debug()` (no-op without `CONFIG_DYNAMIC_DEBUG`, which this image
  lacks).
- **Kernel cmdline trimmed of debug-forcing flags** (`kernel/configs/steelhead_defconfig`
  `CONFIG_CMDLINE`, `scripts/repack-bootimg.sh`, `build-noramdisk.sh`): removed
  `earlyprintk` + `ignore_loglevel`, `loglevel=7` → `loglevel=4`. `ignore_loglevel`
  was forcing ALL debug prints (gpiolib "can't parse scl-gpios" + the shdlc dumps)
  onto the HDMI console. The diag boot scripts (`build-diag-boot2.sh`,
  `manual-export.sh`) were intentionally LEFT verbose.

## [1.7.1] — 2026-07-08

> **v1.7.1 — idle-CPU/thermal fix: the LED audio tap is gated on playback.**
> SHIPPED and **verified live on device**. Package delta: `nexusqd` **r7 → r8**
> (commit `af7fa0e`). Notes:
> `docs/2026-07-08-audio-volume-scale-and-bootlog-cleanup.md`.

### Fixed — v1.7.1

- **Idle CPU ~7 % → ~1 %: gate the LED music-visualizer tap on PA activity**
  (`userspace/nexusqd`, `pmos/nexusqd` r8). The tap (`arecord -D pulse` on
  `tas5713.monitor`) was an uncorked PA source-output, so suspend-on-idle could
  never suspend the sink — at silence the `tas5713` sink stayed **IDLE (clocked)**
  and PA + arecord burned ~7 % (the top idle-heat contributor). nexusqd now polls
  `pactl list short sink-inputs` and only runs arecord while a real playback stream
  exists; when idle it stops arecord so the sink **suspends**. Gate signal is
  sink-input **count, not audio level** (a quiet passage keeps the tap on); pactl is
  polled only around a transition, never while music flows. `audio_open()` returns
  the arecord pid, `audio_close()` SIGTERMs it. New dep `pulseaudio-utils`.
  **Verified on device (v1.7.1):** idle → arecord=0, sink SUSPENDED, nexusqd 0 %;
  playback → arecord=1, sink RUNNING; after playback → arecord=0 (re-gated), sink
  IDLE→SUSPENDED. Satisfies the AI-handover "idle temperature / performance" task.

## [1.7.0] — 2026-07-08

> **v1.7.0 — NFC tap-to-send: tap a phone on the dome and the Nexus Q hands it a
> short message over NFC, shown in the companion app.** This is the tagged
> release; it bundles everything built-but-never-tagged since **v1.6.10** (the
> last tag): the new **NFC tap-to-send** headline, the full **PA-centric audio
> system** (v1.6.14–16 — multi-input → PulseAudio → app-selectable output, LED
> AGC, SPDIF 48 kHz, the McBSP2 pinmux that first made the speaker audible), the
> **physical volume dial → PulseAudio + tray icon** (v1.6.16), the companion
> app's **auto-reconnect on resume/drop**, ethernet-as-default + the desktop-audio
> sink fix (v1.6.12). **Package state shipping in v1.7.0:**
> `device-google-steelhead` **r33**, `linux` **r37** (37 patches — new pn544 RATS
> fix 0037), `nexusqd` **r7**, `nexusq-control` **r7**, plus the Flutter companion
> app with native HCE. NFC was VERIFIED end-to-end on device 2026-07-08; full
> record `docs/2026-07-08-nfc-tap-to-send-reverse-hce.md`.

> **v1.6.15 — the PA-centric audio system: multi-input → PulseAudio hub →
> app-selectable output, with a volume-independent LED visualizer.** Framed for
> **v1.6.15** (the release step flips this heading to `[1.6.15]`; versioning is
> tag-only). **BUILT 2026-07-07 and about to be flashed — the final
> flash-verify (clean-flash acceptance sweep) is still PENDING**; the individual
> capabilities below were each confirmed live on the device during bring-up (see
> the VERIFIED markers). Builds on the v1.6.13 SPDIF/McBSP2 **kernel** (`linux`
> pkgrel **36**, the DTS/defconfig audio work below, already flashed as a test
> build) + v1.6.14. Package delta shipping in v1.6.15: `device-google-steelhead`
> **r31**, `nexusq-control` **r6**, `nexusqd` **r7**, `linux` **r36**. This
> replaces the old direct-ALSA `type multi` fan-out: every audio **input**
> (librespot now; Bluetooth-A2DP / Tidal / casting later) is a PulseAudio client,
> the active **output** (TAS5713 speaker / optical SPDIF / HDMI) is the PA default
> sink chosen from the companion app, and the LED music-visualizer taps the active
> output's PA monitor with an auto-gain stage so it reacts to the music regardless
> of listening volume. Full record:
> `docs/2026-07-07-audio-outputs-spdif-mcbsp2-and-pa-routing.md`.

> **v1.6.12 — ethernet is the default deploy path; WiFi characterized; desktop
> audio sink fixed.** Framed for **v1.6.12** (the release step flips this heading
> to `[1.6.12]`; versioning is tag-only). **Note on the version bump:** the
> ethernet-default work below was built + flashed as **v1.6.11** for live testing
> on 2026-07-07 but was **never git-tagged/released**; the next public release is
> **v1.6.12** and folds in BOTH the ethernet-default change (device
> `device-google-steelhead` **r29**) AND the desktop-audio fix (**r30**) — so the
> shipped delta over v1.6.10 is **r28→r30**. No kernel change and no boot
> behaviour change. Three things this session, all measured live on the v1.6.10/
> v1.6.11 device 2026-07-07: (1) the direct-cable **ethernet path is now the
> default** deploy/control transport — fastest, most stable, and the only one
> with a fixed IP; (2) the old **"WiFi is flaky" framing is retired** — 5 GHz is
> healthy and the ~34 Mbit/s bulk cap is a hardware ceiling of the 2010-era
> BCM4330, not a bug; (3) the LXQt/labwc **Wayland desktop had a red-cross
> (no-sink) audio tray icon** — root-caused and fixed (PA never started + wrong
> default sink). Notes:
> `docs/2026-07-07-wifi-characterization-and-ethernet-default.md`,
> `docs/2026-07-07-desktop-audio-pulseaudio-fix.md`.

### Added — v1.7.0: NFC tap-to-send (reverse-HCE, Q → phone)

> The v1.7.0 headline. **VERIFIED end-to-end on device 2026-07-08.** Package
> delta: kernel `linux` **r37** (new patch **0037**), `device-google-steelhead`
> **r33**, companion app (native Kotlin HCE + Dart listener). Full investigation
> and design: `docs/2026-07-08-nfc-tap-to-send-reverse-hce.md`.

- **Tap the dome with your phone → the Nexus Q pushes a short UTF-8 text to it
  over NFC**, surfaced as a Holo-dark SnackBar in the companion app. Sends **once
  per tap** (re-arms when the phone leaves the field). The payload is a static
  greeting for now (`NQ_NFC_MESSAGE`, default `Ahoj z Nexus Q!`).
- **Why it had to be reverse-HCE (the hard part).** The 2011 **PN544 canNOT be a
  passive tag / host-card-emulate** — its card-emulation RF path routes only to a
  hardware Secure Element over SWP, which this device does not have (host CE only
  arrived with the next chip gen PN547 + Android 4.4); and Google removed **Android
  Beam** (NFC P2P push) in Android 14. So "tap a bare phone and it reads the Q like
  a sticker" is impossible on this hardware, and passive stickers were rejected.
  The working path inverts the roles: the **phone runs a HostApduService (HCE**,
  fully supported on modern Android), the **Q is the ISO-DEP reader**, and data
  flows Q→phone as APDUs. Requires the companion app installed + foreground.
- **The key kernel fix — pn544 RATS-activate all ISO-DEP targets (patch 0037,
  `linux` r37).** The mainline pn544 driver only sent RATS (ISO 14443-4 layer-4
  activation, via `CONTINUE_ACTIVATION`) for Mifare DESFire (`sens_res == 0x4403`)
  per its own TODO; an Android HCE phone (**ATQA 0x0004 / SAK 0x20**) never matched,
  so the reader transceived against a still-layer-3 target and the chip returned
  `ANY_E_NOK` — the phone entered card emulation but `processCommandApdu` was never
  called. Fix: RATS-activate **any** ISO-DEP target (`target->sel_res & 0x20`),
  keeping the DESFire ATQA match as belt-and-suspenders. This was THE missing piece
  (the chip already does reader-side ISO-DEP — DESFire works through the same path).
- **Device side (`device-google-steelhead` r33):** `/usr/bin/nexusq-nfc-send` — a
  Python reverse-HCE reader daemon (raw `PF_NFC` generic-netlink poll on `nfc0` +
  an ISO-DEP `NFC_SOCKPROTO_RAW` socket; custom **AID `F0010203040506`**; SELECT +
  payload APDU `80 10 00 00 <Lc> <utf8>`) run by `nexusq-nfc.service`
  (`NQ_NFC_LOOP=1`, `NQ_NFC_MESSAGE`, enabled in `nexusq.preset`). **neard is NOT
  installed** — the daemon owns the kernel NFC device directly. The reader is a
  working **Python prototype** (a C rewrite is possible future polish).
- **Companion app (Flutter) side:** native Kotlin `NqHceService` (HostApduService,
  AID `F0010203040506`, category `other`, **`android:shouldDefaultToObserveMode="false"`
  — CRUCIAL on Android 15**, which otherwise defaults HCE to observe-mode and won't
  answer APDUs); `HceBridge` (persists the last message with **`.commit()` — NOT
  `apply()`**, which lost the message when the service was killed before the async
  flush — and delivers it to Flutter); `MainActivity` Event/MethodChannel +
  `setPreferredService` on resume (unambiguous routing, no app-chooser); Dart
  `HceListener` showing the SnackBar. **VERIFIED trail:** `NqHceService: received
  text` → `HceBridge: post: persisted (sink=true)` → `flutter: [HCE] show
  (messenger=true)` → the user saw the SnackBar.
- **Usage gotchas (durable):** tap **and hold steady ~5–10 s** — RATS NOKs if the
  phone moves mid-activation; the companion app must be **foreground** (preferred
  HCE routing) with the **screen on**. Reader dev/test note: `systemctl stop neard`
  was needed only when neard was live-installed — the shipped image has no neard.

### Deferred / future — NFC (honest, not in v1.7.0)
- **Payload is a static greeting** (`NQ_NFC_MESSAGE`). The useful next step is
  sending the device's **connection info** (IP / mDNS) so the app could
  auto-connect — the original "tap to onboard" intent — but that needs app-side
  parsing plus mDNS re-discovery (also still owed to the app reconnect path).
- **Q-side reader is a Python prototype** — a C daemon would be cleaner for the
  shipped image.
- **Continuous NFC polling keeps the RF field active** (minor power/thermal on
  this thin-headroom OMAP4); revisit if it matters.

### Added — v1.6.16: physical volume dial → PulseAudio + tray icon

- **The Nexus Q's capacitive volume dial now drives PulseAudio** (was ALSA
  softvol) and the LXQt/labwc tray volume icon follows the active output
  selection. Device pkg **r32**, kernel + labwc glue. Built + flashed 2026-07-07.

### Changed — companion app: auto-reconnect on resume/drop

- **The app now recovers a dropped/backgrounded connection with no app kill.**
  It previously connected once and never recovered — when Android backgrounded it
  and tore down (or half-opened) the TCP socket, returning left a dead connection.
  New: idempotent socket teardown + per-socket done/error guards (a stale socket's
  late close can't kill a fresh connection), a foreground-only backoff reconnect
  supervisor (1→2→4→8→15 s cap) with full re-hydration (subscribe→getState→
  listOutputs) on every reconnect, a resume-time active `getState` probe (a
  half-open post-doze socket looks alive until written to), a 25 s heartbeat, and a
  Holo-dark reconnecting/disconnected banner. **Verified on-device:** background→
  resume re-attaches with no app kill.

### Added — v1.6.15: the PA-centric audio system (multi-input → PulseAudio → selectable output)

> Built 2026-07-07; each capability confirmed live during bring-up (VERIFIED
> markers). **Final clean-flash acceptance sweep still PENDING.** Replaces the old
> direct-ALSA `type multi` fan-out. Package delta: `device-google-steelhead`
> **r31**, `nexusq-control` **r6**, `nexusqd` **r7** (kernel `linux` **r36** from
> the v1.6.13 audio bring-up below).

- **librespot → PulseAudio** (was: direct ALSA `type multi` fan-out to the
  speaker + a snd-aloop tap). librespot is now a systemd **USER** unit in the
  uid-10000 session (`librespot.service` moved to `/usr/lib/systemd/user/`,
  enabled via a `default.target.wants/` symlink like `pulseaudio.service`) so it
  shares that session's PulseAudio. New wrapper `/usr/bin/librespot-nexusq`:
  `--backend alsa --device pulse` (librespot 0.8.0 has no native PA backend →
  route via the ALSA `pulse` plugin), `--zeroconf-interface <wlan0 IP>` (0.8.0
  ships only the libmdns zeroconf backend, which otherwise advertised the usb0
  gadget IP — unreachable from a WiFi phone; the wrapper resolves the live wlan0
  IPv4 at start), `--ap-port 443` (VLAN20 blocks Spotify's default AP port 4070),
  `--disable-credential-cache`. avahi additionally pinned to wlan0
  (`allow-interfaces=wlan0`, patched into `avahi-daemon.conf` by the post-install).
  **VERIFIED end-to-end:** Spotify Connect discoverable + connectable + plays into
  PA (a sink-input on the default sink).
- **App-selectable output** (TAS5713 "Reproduktor" / SPDIF "Optický výstup" / HDMI):
  `nexusq-control` gained `listOutputs` / `setOutput` (+ an `outputChanged` event).
  `setOutput` = `pactl set-default-sink` **plus** move every existing sink-input
  onto it (input-agnostic — a playing stream follows) + a class-D amp Speaker
  on/off safety toggle (amp powered only when `speaker` is active) + points PA's
  default **source** at the active sink's `.monitor` (so the LED tap follows the
  output). Volume/mute reworked `amixer`→`pactl` on the active sink. The bridge
  runs as root and reaches the user-session PA via `PULSE_SERVER`/`PULSE_COOKIE`.
  The Flutter companion app gained an OUTPUT selector (Holo-dark segmented
  control). **VERIFIED end-to-end:** app switch → device default sink changes +
  amp Speaker toggles.
- **SPDIF pinned to 48 kHz** (`/etc/pulse/daemon.conf.d/50-nexusq-48k.conf`): PA
  runs every sink at 48000 and resamples 44.1 kHz sources (Spotify). The McASP DIT
  + McBSP2 clock only the 48 kHz family cleanly — at 44.1 kHz the McASP logs
  "Sample-rate is off by 88435 PPM" (the 48000/44100 ratio) → detuned optical out.
  **VERIFIED:** both PA sinks report 48000 Hz on a fresh boot.
- **LED music-visualizer re-tapped + auto-gain (AGC).** The visualizer tap moved
  off the (now-removed) snd-aloop loopback to a **PA monitor source** (nexusqd
  `arecord -D pulse` on the active sink's monitor — follows output selection).
  Added an **AGC** (nexusqd r7, `audiocap.c`): the monitor is post-volume, so raw
  level scales with listening volume; the AGC normalizes it to a stable target
  (`AGC_TARGET 0.15`, fast attack / slow release, noise-gate for silence) so the
  LED reacts to the music at any volume. **VERIFIED live:** steady
  `audio DETECTED vol=0.150` (== AGC_TARGET), no flicker (the pre-AGC symptom was
  the visualizer flickering ↔ breathing at low volume).
- **Architecture is input-agnostic + future-proof:** output selection + the LED
  monitor tap work for ANY PA input. Bluetooth-A2DP (bluez + pulseaudio-bluez, both
  present) / Tidal (unofficial Linux daemon) / casting (AirPlay via shairport-sync)
  can join later as further PA input clients with no further routing work.

### Added — v1.6.13 kernel: SPDIF bring-up + the McBSP2 pinmux fix (shipped as `linux` r36)

> The kernel foundation for the audio system above — DTS + defconfig only, no C
> driver work. Built + flashed as the v1.6.13 test build; the `rc2` SPDIF-probe
> fix is folded in and the DTB is verified.

- **MAJOR: the banana-terminal speaker (TAS5713) was SILENT the whole project —
  root-caused to a wrong McBSP2 pinmux, now fixed → the speaker actually plays**
  (user-confirmed audible, 2026-07-07). `mcbsp2_pins` was muxing pads
  `0x110/0x114/0x116`, which are the **`abe_dmic_*`** balls, NOT McBSP2 — so the
  real McBSP2 I2S balls sat in `safe_mode` and the amp got no clock/data/frame
  (`aplay` returned `rc=0` but nothing was driven). Fixed to the stock McBSP2
  pads **`0x0f6` clkx / `0x0fa` dx / `0x0fc` fsx** at `MUX_MODE0` (confirmed vs
  `reverse-eng/stock-omap-mux-full.txt` + a live pinctrl read). **This
  recontextualizes every prior "TAS5713 audio works" claim as
  software-pipeline-only** — the driver/PCM/softvol chain was correct but nothing
  ever reached the physical amp until now. Files: `kernel/dts/omap4-steelhead.dts`
  (`mcbsp2_pins`), regenerated `kernel/patches/0003-ARM-dts-omap4-add-steelhead.patch`.

- **SPDIF (optical TOSLINK) output brought up** (no C driver work — mainline
  `davinci-mcasp` already supports `ti,omap4-mcasp-audio` + DIT/IEC958).
  defconfig: **`CONFIG_SND_SOC_DAVINCI_MCASP=m` + `CONFIG_SND_SOC_SPDIF=m`**.
  DTS: `&mcasp0` enabled (`status=okay`; node lives in `omap4-l4-abe.dtsi`), new
  `mcasp_spdif_pins` = `OMAP4_IOPAD(0x0f8, PIN_OUTPUT|MUX_MODE2)`
  (`abe_mcbsp2_dr` → `abe_mcasp_axr`, serializer AXR0 out — mirrors stock
  `board-steelhead.c`), new `sound_spdif` simple-audio-card (`mcasp0` DIT ↔
  `spdif_dit` codec, card name `NexusQ-SPDIF`).
  - **SPDIF probe fix (folded in as `rc2`).** The initial v1.6.13 test build
    failed to probe: `davinci_mcasp 40128000.mcasp: ASoC: error at
    snd_soc_dai_set_fmt -22` — the simple-audio-card passed a DAI fmt with the
    FORMAT field = 0 → `davinci_mcasp_set_dai_fmt()` hit `default:`/`-EINVAL`.
    Fixed by giving `sound_spdif` **`simple-audio-card,format = "i2s"`** +
    `bitclock-master`/`frame-master = <&spdif_cpu>` (the `mcasp0` CPU DAI). Kernel
    `pkgrel` kept at **36** across the fix so module vermagic still matches the
    rootfs. DTB verified.

- **HDMI audio** (recorded earlier, unchanged): the HDMI card is the real
  `omap-hdmi-audio` (not a stub); PCM open returns `-EINVAL` only because the
  attached display is a **Philips 190C DVI monitor** (128-byte EDID, no CEA
  extension, no audio). Very likely works on an audio-capable HDMI sink (TV/AVR)
  with no code change — **UNTESTED**. It joins the output list as `hdmi` once its
  `PULSE_IGNORE` udev rule is lifted against a real audio sink.

### Known issues / deferred polish (NOT in v1.6.15 — need care/hardware)
- **Volume gain-cap.** The TAS5713 amp is very hot (app ~8% ≈ deafening) — the
  bridge sends a plain linear pactl % for now; a usable-range gain cap on the
  Master/Speaker control needs calibration with the user at a safe volume /
  reconnected speaker.
- **Boot default output.** Should default to the speaker; PA picked spdif/sink0 on
  boot in testing — ensure the speaker sink is the boot default and not muted.
- **Speaker CRACKLE.** A McBSP2/TAS5713 dropout was heard when the speaker path
  first became audible (the mcbsp2 pinmux fix un-silenced it). The old `type multi`
  async-tap back-pressure theory is now moot (the tap moved to a PA monitor source,
  which can't back-pressure the sink) — re-diagnose from measurement with the
  speaker safe-disconnected, and check whether the 48 kHz pin already reduced it.

### Fixed
- **Fast kernel-only build path no longer hangs at "Entering fakeroot…"**
  (`scripts/build-kernel-boot.sh`, new Phase 6b2). Under `--no-cross` the kernel
  `package()` runs in the armv7 chroot where abuild's `faked` busy-loops forever
  under qemu — the same trap already fixed for the full `docker-build.sh`. The fix
  patches pmbootstrap `backend.py` to run **abuild as root** (`-F`,
  `HOME=/home/pmos`) so `FAKEROOT=""` skips fakeroot and produces correct
  root:root files. (Needed to build the pn544 RATS kernel `r37` on the fast path.)
- **Desktop audio: red-cross "no sound sink" on the LXQt/labwc Wayland desktop
  fixed** (diagnosed + fixed live 2026-07-07, device pkg **r29→r30**; verified
  across a reboot). Two layers:
  - **PulseAudio never started.** Alpine's pulseaudio ships no systemd user
    unit — it relies on the XDG autostart `/etc/xdg/autostart/pulseaudio.desktop`
    (`Exec=start-pulseaudio-x11`, `X-GNOME-HiddenUnderSystemd=true`), which never
    fires in this systemd + LXQt/labwc **Wayland** session (systemd's
    `xdg-desktop-autostart.target` stays dead, the .desktop is hidden-under-systemd
    deferring to a native unit that did not exist, and `autospawn=no` per
    `50-nexusq-no-autospawn.conf`). → no PA daemon → `/run/user/10000/pulse/native`
    missing → every PA client (LXQt volume applet, `pactl`) got "Connection
    refused" → red cross. **Not** a PipeWire-owns-the-session problem (PipeWire was
    already correctly suppressed). **Fix:** ship a native **`pulseaudio.service`
    systemd USER unit** (`pulseaudio --daemonize=no --log-target=stderr`,
    `ConditionUser=!root`, `Restart=on-failure`), enabled for every session via a
    `/usr/lib/systemd/user/default.target.wants/` symlink. NOT socket-activated (a
    `pulseaudio.socket` double-binds the native socket PA's own `default.pa`
    creates → "bind(): Address in use"); `--log-target=journal` is rejected by this
    Alpine PA build, `stderr` is captured into the journal by systemd; `autospawn=no`
    stays.
  - **Wrong default sink.** Once running, PA auto-loaded `module-alsa-card` for the
    snd-aloop **Loopback** card and (being card index 0 on some boots) made
    `alsa_output.platform-snd_aloop.0.analog-stereo` the DEFAULT sink — desktop
    audio would go into the internal loopback plumbing instead of the speaker, and
    PA holding the Loopback risks EBUSY against the librespot→speaker / companion-tap
    chain. **Fix:** extend `91-pulseaudio-hdmi-ignore.rules` to also PULSE_IGNORE
    the Loopback via `KERNELS=="snd_aloop.0"` (platform-name match — ALSA card index
    is probe-order-unstable, observed Loopback=card0 with HDMI/tas5713 shuffling).
    PA's ONLY sink is now the **TAS5713 speaker** → correct deterministic default;
    the Loopback stays pure ALSA plumbing for librespot (`nexusq_soft`) + the
    companion tap. Verified live post-reboot: PA `is-active`, sole sink
    `alsa_output.platform-sound-tas5713.stereo-fallback`, and it is the default.
  - Files: `pmos/device-google-steelhead/pulseaudio.service` (new),
    `91-pulseaudio-hdmi-ignore.rules` (2nd rule), `APKBUILD`
    (source/sha512sums/package + pkgrel **29→30**).

### Changed
- **Ethernet (direct PC↔Nexus cable, `10.42.0.2`) is now the DEFAULT
  deploy/control path**, replacing the USB gadget. Measured 2026-07-07:
  **~80 Mbit/s, 0.62 ms, 0 % loss** — beats WiFi (~34 Mbit/s) and the USB gadget
  (~64 Mbit/s crypto), and unlike the gadget (whose `enx*` iface renames every
  reboot with no host IP) it has a fixed name/IP.
  - `eth-direct.nmconnection` is now **`autoconnect=true`** (was `false`) at
    `autoconnect-priority=5`, `autoconnect-retries=1`; `eth-lan.nmconnection`
    priority **5→10** and `dhcp-timeout` **30→10 s**. On a real LAN `eth-lan`'s
    DHCP wins (higher priority); on the serverless direct cable `eth-lan` fails
    its single DHCP attempt (~10 s) and NM falls through to the static
    `eth-direct` → **10.42.0.2 comes up on its own, no manual
    `nmcli c up eth-direct`**. Device pkg **r28→r29**.
  - `scripts/diag/nqctl`: ethernet is the first-tried path (eth → usb → wifi);
    added `NQ_ETH_HOST` + an ssh-agent-independent `SSH_OPTS`
    (`IdentityAgent=none` + `-i $NQ_SSH_KEY`) so it works when the host ssh-agent
    is unavailable.
  - Connect agent/skill briefs updated: `eth-direct` is the #1 transport, USB
    gadget demoted to fallback.

### Documented
- **WiFi (BCM4330) characterized — 5 GHz is healthy, NOT flaky; bulk ~34 Mbit/s
  is a HARDWARE CEILING** (measured 2026-07-07, not fixable in software).
  - 5 GHz `Svatovitske-Internety-5g`: −48 dBm, link 62/70, **0** discarded/retry/
    frag packets, jitter **2.6 ms avg / 6 ms max, 0 % loss**.
  - The ~34 Mbit/s bulk cap is intrinsic to the 2010-era **1×1 802.11n** combo
    chip on SDIO (last firmware Jan-2013, 5.90.195.114): 2 parallel streams
    *aggregate* to ~29 Mbit/s (less — contention, so not per-flow); the same
    cipher does ~80 Mbit/s over ethernet (so crypto/CPU ≈ 80, WiFi is the limit);
    `powersave=2` gave no change; SDIO `mmc4` already at 50 MHz/4-bit/SD-high-speed
    (raw ~200 Mbit/s headroom). It is ~100× the appliance's real need.
  - 2.4 GHz retested: also **stable (0 % loss), not flaky**, but strictly worse —
    main AP is 802.11g-only (54 Mbit) → ~14 Mbit/s; the chip *does* do 2.4 GHz 11n
    (joined the `_EXT` mesh node at 130 Mbit negotiated) but still only
    ~13–16 Mbit/s (backhaul + congested ch6). Idle BT-coexist impact was minor.
  - **The old "flaky BCM4330 / deploy over the USB gadget" guidance is
    superseded:** use 5 GHz for WiFi, ethernet for bulk.
- **Process lesson: run the FULL `nexusq-diag` sweep after every flash + boot.**
  The desktop-audio red-cross regression (above) was caught only because the user
  noticed the tray icon — the post-flash check was too narrow. Post-flash
  acceptance must sweep the whole subsystem surface (incl. desktop audio: PA
  running + a real default sink), not just the boot log / units.

## [1.6.10] - 2026-07-07

> **v1.6.10 — the genuinely clean boot log.** Framed for **v1.6.10** (PUBLIC
> build + release in progress, handled separately — **no git tag from here**;
> the release step flips this heading to `[1.6.10]`). Picks up where v1.6.9 left
> off (the gkr-pam + HDMI-audio noise): **every one of the ~15 err/warn lines
> still on the v1.6.9 boot was root-caused and fixed with a REAL fix** — plus two
> authorized exceptional downgrades and two genuinely-external lines documented
> honest. **Final state, verified by a clean-flash acceptance on device pkg
> `r28` / kernel pkgrel `35` (uname `#36`): `dmesg -l err,warn` is EMPTY, and
> `journalctl -b -p warning` contains ONLY the 3 genuinely-external residuals**
> below. Device pkg **r28**, kernel `linux-google-steelhead` pkgrel **35** (uname
> **`#36`**), firmware pkg `firmware-google-steelhead` **r1**. boot.img grew
> **~0.3 MB** (the BPF core) → still well under the 8 MB boot partition.
> **Thermal watch-item** unchanged: sustained dual-core load peaks **~94–99 °C**
> (below the 100 °C passive trip, no throttle) — thin headroom on the fanless
> sphere.

### Fixed
- **Boot log is now genuinely clean (device pkg r22→r28, kernel patches
  0033–0036, defconfig + DTS).** Each remaining err/warn line individually
  root-caused (grouped by subsystem):
  - **kernel/DTS**
    - `armv7-pmu … no interrupt-affinity property, guessing.` — DTS `&pmu`
      `interrupt-affinity = <&cpu0 &cpu1>`.
    - `gpmc_mem_init: disabling cs 0 mapped at 0x0-0x1000000` — DTS `&gpmc`
      `status = "disabled"` (there is no GPMC device on steelhead).
    - `brcmfmac … brcmfmac4330-sdio.clm_blob failed with error -2` /
      `no clm_blob available` — kernel **patch 0033**: the driver requests the
      OPTIONAL CLM/txcap blobs with `firmware_request_nowarn` (the BCM4330 CLM is
      in-firmware; there is no separate blob to load).
    - `hw-breakpoint: Failed to enable monitor mode on CPU 0.` — kernel
      **patch 0034** drops the `HAVE_HW_BREAKPOINT` arch select. The OMAP4460 is a
      fused HS part with secure debug locked, so `enable_monitor_mode()` can never
      set `DSCR.MDBGEN`; perf/ptrace HW watchpoints cannot function on this silicon
      regardless, and stock 3.0.8 did not build the feature. **No functional loss.**
    - Bluetooth `BD_ADDR` (the real correctness bug found while investigating the
      cosmetic bluetoothd MGMT line): the controller shipped the non-unique,
      group-bit-set Broadcom placeholder `43:30:A0:00:00:00`. Fixed by DTS
      `local-bd-address = [e5 49 20 ca 8f f8]` (stock `f8:8f:ca:20:49:e5`, DT LE
      order) **plus** kernel **patch 0036** — btbcm now recognizes the `43:30:A0`
      BCM4330 placeholder so the DT address is actually programmed (the DT alone
      didn't take: btbcm only knew the `43:30:B1` signature). Verified live:
      controller stays `F8:8F:CA:20:49:E5`.
  - **defconfig**
    - journald `Failed to set ACL … Not supported` — `CONFIG_EXT4_FS_POSIX_ACL=y`
      (also makes per-user `journalctl` work).
    - `unit configures an IP firewall, but the local system does not support
      BPF/cgroup firewalling` **+** the `unprivileged_bpf_disabled` sysctl warn —
      **BPF ENABLED** (`CONFIG_BPF_SYSCALL=y` + `BPF_JIT=y` + `CGROUP_BPF=y`).
      **The whack-a-mole insight:** that notice is emitted once for the FIRST unit
      with `IPAddressDeny`, so fixing units one-by-one just moved the line to the
      next unit — enabling BPF kills it for ALL units at once, makes systemd
      IP-address hardening (`IPAddressDeny=any`) actually functional, and exposes
      the `kernel.unprivileged_bpf_disabled` knob. (The interim per-unit
      journald/udevd no-ipfirewall drop-ins were consequently **removed** — with
      BPF present the default `IPAddressDeny=any` is real hardening.)
    - `TCP: request_sock_TCP: Possible SYN flooding` / `tcp_syncookies` sysctl
      warn — `CONFIG_SYN_COOKIES=y`.
  - **firmware pkg**
    - `brcmfmac … brcmfmac4330-sdio.google,steelhead.bin failed with error -2` —
      `firmware-google-steelhead` (r1) ships board-named symlinks so the
      device-specific probe hits instead of falling through to the generic name.
  - **device pkg (userspace, r22→r28)**
    - PulseAudio `pid.c: Daemon already running.` — ship
      `/etc/pulse/client.conf.d` disabling client autospawn (PA is started once by
      the XDG autostart).
    - `50-dns-filter.sh` NM dispatcher exit 1 on `lo` — NM `conf.d` marks the
      loopback unmanaged so the dispatcher never runs for `lo` (the upstream
      postmarketos-base script lacks an `lo` guard — worth an upstream bug).
    - bluetooth `ConfigurationDirectory` 755-vs-555 — drop-in
      `ConfigurationDirectoryMode=0755`.
    - librespot boot restart / mixer race — `librespot.service` `ExecStartPre` is
      now a readiness gate (waits for both ALSA cards + the `NexusQ` softvol
      control) with **no** timeout wrapper (busybox `timeout` leaked an orphaned
      process).
    - `bluetoothd: Failed to set default system config for hci0` — device
      post-install populates bluez's `/etc/bluetooth/main.conf` `[LE]` section with
      sane defaults (MinConnectionInterval etc.) so the MGMT system-config TLV is
      non-empty and the call succeeds. (bluez was logging a failure though it never
      sent anything on an empty main.conf — corrects the v1.6.9
      "documented-benign" framing of this line.)

### Changed
- **L2C `platform modifies aux control register` notice → `pr_debug`** (kernel
  **patch 0035**, ×2 lines). **AUTHORIZED exceptional downgrade** (Petr approved
  masking genuinely-unfixable lines): Linux legitimately enables L2 prefetch via
  the secure SMC over a ROM value that leaves it off — the readback delta IS the
  prefetch bits; the immutable stock bootloader + no DT/upstream reconciliation
  path make it otherwise unremovable without a perf regression. Exhaustively
  verified 2026-07-06: the register end-state is identical to stock.
- **`systemd-nsresourced` disabled** (a low-priority preset
  `20-nexusq-nsresourced-off.preset` `disable` + device post-install removes the
  enable symlinks). `nsresourced` logged `bpf-lsm not supported, can't lock down
  user namespace` every boot; BPF-LSM isn't built and the appliance uses no
  unprivileged-userns delegation. (systemd's `configure` had enabled the socket
  before our preset existed, and the build's preset pass didn't re-evaluate it —
  hence the post-install symlink removal alongside the preset.)

### Known issues — the 3 genuinely-external residuals (not cleanly fixable)
- **eth-lan DHCP fail on a DHCP-less direct PC cable** — environmental; making
  `eth-lan` `autoconnect=false` would break real-LAN plug-and-play.
- **kscreen `.service` D-Bus naming** — upstream libkscreen packaging lint (hard
  dep via lxqt-config).
- **avahi `No NSS support for mDNS`** — `nss-mdns` is not packaged in the
  pmOS/Alpine repos (`apk: no such package`); avahi's publish path (librespot
  Spotify-Connect zeroconf) works fine.
- Plus the standing **~94–99 °C** sustained-load thermal watch-item (not a fault).

## [1.6.9] - 2026-07-06

> Boot-log cleanup: the two residual once-per-boot / per-ssh log-noise items
> are gone (gkr-pam keyring, PulseAudio HDMI card) — the boot log is now clean.
> Device pkg r23; kernel unchanged `#33-postmarketOS` (boot.img byte-identical
> to v1.6.8). Cosmetic only, no functional change.

> Framed for **v1.6.9** (PUBLIC build + release in progress, handled
> separately — no git tag from here). All cosmetic boot-log cleanup, **no
> functional change**; device pkg **r23**, kernel **unchanged** `6.12.12-r32`
> (uname `#33`). Acceptance **ACCEPT on r23** (clean fastboot flash): **0 failed
> units**, gkr=0, HDMI-audio noise=0, ethernet cold-init works (100Mbps/Full),
> WiFi/NFC/CPU healthy, no new regression; the residual err/warn are all the
> known-benign set. Watch-item: under sustained dual-core load the SoC peaked
> **~98–99 °C** (below the 100 °C passive trip, no throttle) — the known thin
> thermal headroom.

### Fixed
- **Boot-log cleanup (cosmetic, device pkg r23; no functional change).** Two
  once-per-boot / per-ssh log-noise items on an otherwise-clean boot, both
  root-caused and fixed (not masked):
  - **`gkr-pam: couldn't unlock the login keyring`** on every key-based ssh
    session — `/etc/pam.d/base-auth`+`base-session` now shadow the Alpine base
    to drop the desktop-keyring PAM lines (gnome-keyring is a hard dep of
    nm-applet/gvfs/webkit so it stays installed; nothing here uses the user
    keyring; `pam_systemd`/`pam_rundir` → `XDG_RUNTIME_DIR` preserved, and every
    base-session line is `-session optional` so a stale copy can never block
    login). Verified: **0 gkr lines across fresh logins, sessions register**
    (`loginctl`).
  - **PulseAudio `module-alsa-card: Failed to find a working profile`** on the
    omap-hdmi-audio card every boot — a `PULSE_IGNORE` udev rule tells PA to
    skip it (the card is a snd-soc-dummy-DAI with no usable IEC958 sink; HDMI
    carries desktop video only, device audio is TAS5713 + snd-aloop).
    - **r22 → r23 correction:** the first attempt (r22) pinned
      `KERNEL=="card1"` and was **rejected in acceptance** — the ALSA card index
      is **probe-order dependent** (HDMI enumerated as `card2` that boot), so the
      rule tagged the wrong card and PA still errored. r23 matches the backing
      **platform device** instead: `SUBSYSTEM=="sound", KERNEL=="card*",
      KERNELS=="omap-hdmi-audio.1.auto"` — index-independent. Verified on r23:
      `PULSE_IGNORE=1` lands only on the HDMI card, **0 module-alsa-card errors**.
    - **Lesson:** ALSA card indices are probe-order dependent — a per-card udev
      rule (`PULSE_IGNORE` and friends) MUST match by backing device (`KERNELS=`)
      or card id, **never** by `cardN` index.
- `bluetoothd: Failed to set default system config for hci0` is left as
  **documented-benign**: bluez sends `MGMT_OP_SET_DEF_SYSTEM_CONFIG` regardless
  of `main.conf` and the BCM4330B1 rejects the batch, but the controller
  initialises and works (`Powered: yes`) — no clean suppression exists.

## [1.6.8] - 2026-07-06

> Ethernet works from a cold boot at last: the LAN9500A cold-init bug (task
> #17) is fixed and gold-validated (clean fastboot flash + true cold
> power-cycle → eth0 100Mbps/Full, 0 failed units). Kernel `#33-postmarketOS`
> (r32), device pkg r21.

> Framed for **v1.6.8** (PUBLIC build + release in progress). Kernel
> `linux-google-steelhead` pkgrel **32** (uname **`#33`**); no device-pkg change.

### Fixed
- **ETHERNET COLD-INIT FIXED — task #17 FULLY CLOSED (2026-07-06).** The
  LAN9500A now enumerates from a **true cold boot** after a clean flash. Root
  cause (same class as the NFC pinmux bug): `gpio_1` NENABLE — the LAN9500A
  power-enable — is pad **`kpd_col2` at CORE padconf offset `0x186`**, but the
  DTS `ethernet_gpios` node muxed only `gpio_62` NRESET (`0x08c`); `0x186` was
  omitted (a prior comment wrongly placed `gpio_1` in the wkup padconf). So
  gpiolib drove the `gpio_1` DATAOUT latch (debugfs read "asserted") while the
  pad stayed in **safe_mode** and NENABLE never reached the chip → the LAN9500A
  was never powered, never drove D+, and the port sat at **PORTSC CCS=0** on
  every cold boot. The healthy USB3320 PHY (its pads ARE muxed) masked it. Stock
  muxes both pads (`omap_mux_init_gpio` 1 & 62 @ VA `0xc00178d0`/`dc`, value
  `0x0e03`). **Fix:** DTS `ethernet_gpios` += `OMAP4_IOPAD(0x186, PIN_OUTPUT |
  MUX_MODE3)` (patch 0003; kernel pkgrel **32**, uname **`#33`**). Proven three
  ways: (a) a live mmio write of the pad register `0x4A100184` → `eth0` attach at
  100Mbps from the cold-failed state; (b) bidirectional causality (pad set →
  attach, pad cleared → detach); (c) **GOLD STANDARD** — a clean fastboot flash
  of `#33` + a **true cold power-cycle** → `eth0` enumerates **100Mbps/Full,
  0 failed units** (clean-flash warm boot #1 also enumerated). Commit
  **e33a1b4**. Together with the r21 NM eth profiles (v1.6.7, the
  serverless-DHCP-loop fix), ethernet is now fully working from cold: enumerate +
  link + no DHCP retry loop. `docs/2026-07-06-eth-coldinit-resolved.md`.
  - **Correction — the 2500ms "attach-ready settle" (kernel `#31`, commit
    6c869e8, "closes #17") was a FALSE POSITIVE, not a fix.** Those "5/5" boots
    all descended from a stock RAM boot via warm reboots that never cut LAN9500A
    power, so the stock-initialized chip just stayed attached; a clean flash /
    true cold boot without stock still failed. e33a1b4 **reverts** the patch 0006
    power block to stock timing (`udelay(100)`/`udelay(2)`, dropping the disproven
    200ms/50ms/2500ms delays) and removes the non-stock `gpio_159` (`0x164`) pad
    mux + `steelhead-eth-phy-reset-gpios` property (stock leaves that pad in
    safe_mode; not wired to the LAN9500A).
  - **Lesson (for future gpio bring-up):** debugfs / `gpiolib` reporting a line
    "asserted" only means the **DATAOUT latch** is driven — NOT that the pad is
    routed to the pin. Always verify the **IOPAD mux** against a live stock
    `omap_mux` dump (`reverse-eng/stock-omap-mux-full.txt`); a healthy sibling
    (here the USB3320 PHY) can mask a completely unmuxed control line. Probe live
    with the aligned `/root/mmio` helper + ULPI viewport reads — **never** python
    mmap (it wedges INSNREG05).
- **eth0 hw MAC is random per boot** — the LAN9500A has no MAC EEPROM, so on a
  real LAN the DHCP lease/IP changes every boot (match by hostname, not eth MAC).

## [1.6.7] - 2026-07-05

> Device pkg **r21** (kernel unchanged: `6.12.12-r28`, `#29-postmarketOS`).
> Flashed + accepted 2026-07-05: zero failed units across 3 boots (the baked
> eth profiles handle both a present and an ABSENT ethernet chip gracefully —
> `NetworkManager-wait-online` green either way), `led_static` guard verified
> live (33× info, zero false CRIT in 91 samples), NFC clean probe, WiFi factory
> MAC/.195, CPU/power nominal.

### Known issues
- **LAN9500A enumeration intermittency is BACK (task #17 REOPENED, narrowed):**
  on the acceptance boots the chip did not enumerate at all (USB CCS=0, 0/3
  boots; the 2026-07-03/04 boots enumerated 3/3 with the byte-identical
  kernel). The NM retry-loop half of #17 IS fixed (this release); the
  remaining half is the kernel/ehci bring-up race — the direct-cable
  `eth-direct` workflow was verified end-to-end on 2026-07-04 on an
  enumerated boot and is unaffected when the chip appears.
  _(RESOLVED 2026-07-06 in [Unreleased]/v1.6.8 — the enumeration half was the
  unmuxed `gpio_1` NENABLE pad; task #17 FULLY CLOSED, gold-validated from a
  true cold boot.)_

### Fixed
- **ETHERNET NM-LAYER RESOLVED (2026-07-04; task #17 narrowed, see Known
  issues).** The `#29` "partial
  comeback / carrier flap" was fully explained and fixed. The LAN9500A/driver
  is **fully healthy** (revived by batch 2b): with NM detached, carrier held
  90+ s with **zero transitions**, 100Mbps/Full, 0 rx/tx errors, under
  `ondemand` (rules out the cpufreq-timing theory for the current image). The
  "flap" was **NetworkManager's auto-generated "Wired connection 1" DHCP retry
  loop** on a wire with no DHCP server (the direct PC↔Nexus cable): 45 s DHCP
  timeout → deactivate resets the cloned "stable" MAC → the MAC write bounces
  the LAN9500A carrier → the carrier event resets NM's autoconnect-retries
  counter → reactivate — self-arming, ~47 s period, 14 811 journal lines in
  29 h; it also failed `NetworkManager-wait-online` (the one failed unit in the
  `#29` acceptance). Fix (`device-google-steelhead` **r21**, also hot-deployed
  to the running device): `eth-no-auto-default.conf` (`no-auto-default=eth0`) +
  baked `eth-lan.nmconnection` (DHCP, `dhcp-timeout=30`,
  `autoconnect-retries=1`, **`cloned-mac-address=permanent`** — no MAC churn →
  no carrier bounce → the retry counter sticks) + `eth-direct.nmconnection`
  (static 10.42.0.2/24 + 10.0.0.2/24, never-default, manual activation). Host
  side: persistent NM profile `eth-direct-host` on petronijus-PC `enp7s0`
  (10.42.0.1/24 + 10.0.0.1/24) — the direct-cable workflow needs zero ad-hoc
  setup on either end. Verified live 2026-07-04: eth0 settles at
  "disconnected" quietly (0 re-activations), carrier stable, **`nm-online -s`
  rc=0**, `nmcli c up eth-direct` → ping 3/3 (0.77 ms avg) → **`ssh
  root@10.42.0.2` works**. Caveat: eth0's hw MAC is **random per boot** (no
  MAC EEPROM) — on a real LAN the DHCP lease/IP changes per boot; pin a fixed
  cloned MAC in eth-lan if stable LAN identity is ever wanted.
  `docs/2026-07-04-ethernet-resolved-and-led-guard.md`.
- **`led_frozen` static-by-design guard (2026-07-04)** — the other open item
  from the `#29` acceptance. `nq-healthd` (r21, hot-deployed + restarted) now
  emits crit `led_frozen` **only when the frozen frame co-fires with distress**
  (`nq_resp=0` or `nq_progress=0`); a static frame with a healthy daemon emits
  **info `led_static`** (the screensaver locks a static frame by design).
  `scripts/diag/nq-health-report` mirrors the logic and splits the summary into
  `led_frozen_events` / `led_static_events`. Regression-tested on the
  `nq-captures/20260703-144228/` capture: verdict **CRIT → OK** with
  `led_static … 25 occasion(s)`.

> Deployment note: device pkg **r21** is baked in this image; the 2026-07-04
> hot-deploy is superseded — the device runs the flashed v1.6.7 image since
> 2026-07-05 (no regression window). No kernel change in this batch.

## [1.6.6] - 2026-07-04

> The whole 2026-07-02 boot-error fix batch below was **flashed 2026-07-03 and
> the acceptance run PASSED** — uname `#27-postmarketOS`, zero failed units,
> **9/10 targeted dmesg error classes gone** (only the `twl: not initialized`
> line survived, mutated into the new B22 burst). Kernel
> `linux-google-steelhead` pkgrel **26** (patches 0023–0028),
> `device-google-steelhead` pkgrel **19**. Inventory + per-item verification:
> `docs/2026-07-02-boot-error-inventory.md` ("FLASH-VERIFIED 2026-07-03");
> stock-parity evidence: `docs/2026-07-02-stock-parity-voltage-wifi-idle.md`.
>
> **Batch 2 shipped as batch "2b" — FLASHED AND ACCEPTED 2026-07-03**: during
> the flash cycle the scheduled **stock RAM-boot NFC discrimination test** found
> the real NFC bug (**wrong pinmux pads** — see the headline Fixed entry), so
> patch 0003 was regenerated once more and the kernel went out at pkgrel **28**
> (uname **`#29-postmarketOS`**, patches 0029–0031 + the NFC pinmux fix; all 31
> patches apply GNU-patch-clean) with `device-google-steelhead` pkgrel **20**.
> Acceptance on `#29` PASSED: **NFC detects cleanly**, B22/B23 lines gone
> (`twl: not initialized` count = 0), all batch-1 wins holding, the **factory
> WiFi MAC `f8:8f:ca:20:48:e1` on air** — final IP **`192.168.20.195`** — ring
> fingerprint via the readable `frame` attr, CPU/power nominal (ondemand,
> 1200 MHz @ 1 380 mV exact). One new finding: **ethernet partial comeback**
> (see Known issues). Capture `nq-captures/20260703-144228/`; full story:
> `docs/2026-07-03-nfc-pinmux-fix-and-batch2b-acceptance.md`. This image
> **is v1.6.6** (kernel `#29-postmarketOS`, r28 + device r20).

### Fixed
- **NFC (PN544) IS FIXED AND WORKING — the DTS muxed the WRONG PADS (B15,
  closed for real 2026-07-03).** `nfc_pins` used IOPAD `0x1b4`/`0x1b6`/`0x1b8`
  — the **dpm_emu3/4/5 debug pads** — while the real PN544 pads for
  gpio162/163/164 are **`usbb2_ulpitll_dat1/2/3` at `0x16a`/`0x16c`/`0x16e`**:
  the GPIO controller drove the right lines but the pads were never muxed to
  GPIO, so VEN/FW/IRQ never reached the chip and it looked electrically dead
  from every mainline probe (both prior verdicts — "dead hardware" 2026-07-02
  and "software parity complete, suspect board-level" — retracted). Found by
  the **stock RAM-boot discrimination test** (`fastboot boot
  output/stock-adb-boot.img` + musl i2c-tools over adb: chip ACKs at 0x28 with
  VEN high, exact 6-byte core-reset frame accepted rc=0, silent with VEN low)
  and the live **`omap_mux` debugfs dump from the working stock kernel**
  (`0x16a`/`0x16c` = `0x0003` OUTPUT|MODE3, `0x16e` = `0x011b`
  INPUT_PULLUP|MODE3; full dump preserved locally at
  `reverse-eng/stock-omap-mux-full.txt`). Fix: `nfc_pins` corrected + the
  `pn544@28` node re-enabled (patch 0003 regenerated, kernel pkgrel **28**).
  Verified on `#29`: `NFC: nfc_en polarity : active high` — **clean, no
  fallback** — and `/sys/class/nfc/nfc0` exists. Tag-read test pending.
  `docs/2026-07-03-nfc-pinmux-fix-and-batch2b-acceptance.md`.
- **twl6030 `OUT OF RANGE! non mapped vsel for 1375000` ×4 + `twl: not
  initialized` ×4 (B12)** — two stock-parity kernel patches: **0023** stops
  latching a failed early SMPS_OFFSET efuse read as valid (and seeds steelhead
  with the efuse value read live over i2c: `SMPS_OFFSET=0x7f`, `SMPS_MULT=0x52`);
  **0027** replaces mainline's blanket 1 375 000 µV VC ON/ONLP with the stock
  per-domain voltages (MPU 1 375 000 / IVA 1 188 000 / CORE 1 200 000 µV — the
  ×4 was the IVA+CORE VC channels ×(on,onlp)) and retargets the 4460 core VC
  channel VCORE3→VCORE1 (`0x55`/`0x56`; stock unmaps VCORE3).
- **`failed to register cpuidle driver` (B13)** — patch **0024** registers a
  C1-only (WFI) cpuidle driver on steelhead and `cpuidle.off=1` is dropped from
  `CONFIG_CMDLINE`. (Stock has C1–C4; C2+ needs the HS secure dispatcher
  services 0x1c/0x1d/0x21 — a future project.)
- **clkctrl `device ID is greater than 24` ×3 (B14)** — patch **0025**: ti-sysc
  child named clocks registered via `clkdev_add()` (no 24-char device-ID limit).
- **hsusb1-phy `dummy supplies not allowed for exclusive requests (id=vbus)`
  (B20)** — patch **0026**: usb_phy_generic gets its optional vbus supply with
  `devm_regulator_get_optional()`.
- **bcm4330-pwrseq ~25 s deferred probe (B17)** — `CONFIG_CLK_TWL=m`→`y` (the
  module deferred the pwrseq's 32k clock provider; WiFi only came up ~31 s) +
  the **CLK32KG naming-trap fix**: WiFi pwrseq + BT clocks `<&twl 1>`→`<&twl 0>`
  (stock enables TWL6030 **CLK32KG** 0x8C under the misleading consumer name
  "clk32kaudio" — our old CLK32KAUDIO value gated the wrong pin, so the BCM4330
  LPO never ran) + `clk-settle-delay-ms = <300>` (patch **0028**, new optional
  `mmc-pwrseq-simple` property) matching stock's clk→300 ms→WLAN_EN→200 ms.
  Parity correctness — 5 GHz WiFi already worked; no throughput claims.
  Verified 2026-07-03: pwrseq probes @4.31 s, mmc pwrseq allocated @6.10 s
  (was ~27 s).
- **`40132000.target-module` permanent deferred probe (B18)** — the
  `omap4-mcpdm.dtsi` include is dropped: McPDM's pdmclk provider is the dead
  TWL6040, and McPDM is unusable without the codec. _(2026-07-03: "dead"
  corrected to "absent" — the TWL6040 is unpopulated/unused on steelhead, see
  under Changed; the fix stands either way.)_
- **tas571x `PVDD_A..D not found, using dummy regulator` ×4 (B19)** — new
  `amp_pvdd` fixed regulator wired to the four PVDD supplies (deliberately no
  voltage props: rail unmeasured, TAS5713 spec 8–26 V, driver only enables).
- **PulseAudio-vs-PipeWire session conflict (U4)** — config-topology fix:
  PulseAudio is the pmOS backend and pipewire is only a library dep, but its XDG
  autostart double-started a second sound server and `pipewire-pulse.socket` had
  no service package behind it. Now: `Hidden=true` autostart overrides in
  `/etc/xdg/nexusq/` (via an `XDG_CONFIG_DIRS` prepend in `nexusq-wayland.sh`)
  + the orphaned user socket masked. (The PA HDMI-audio profile failure is a
  separate open item.) `device-google-steelhead` pkgrel 19 (was written up at
  18; the flashed apk is r19). Verified on device 2026-07-03: only pulseaudio
  in `ps`, no pipewire/wireplumber, no socket error.
- **Wandering WiFi IP** — the device's WiFi IP changed every boot because
  NetworkManager used a randomized locally-administered MAC (fresh DHCP lease
  per boot; this masqueraded as "WiFi dead" on 2026-07-02). New
  `wifi-stable-mac.conf` pins `cloned-mac-address=permanent` + disables scan
  MAC randomization. Verified 2026-07-03: WiFi auto-joins the baked profile,
  **stable IP `192.168.20.175`**. Note the on-air MAC is now the chip's OTP
  `14:7d:c5:3a:35:b5`, not the factory `f8:8f:ca:20:48:e1` (brcmfmac never
  reads the factory-cal MAC) — boot-stable; optionally bake `macaddr=` into
  the nvram to restore the factory identity (open decision).
- **Access regression (root ssh unreachable after a flash)** — `docker-build.sh`
  Phase 6 now stages `private/access/authorized_keys` → `/root/.ssh` +
  `/etc/skel/.ssh` (0600) and `private/access/wifi.nmconnection` →
  `/etc/NetworkManager/system-connections/` (0600, skipped when empty), so a
  clean reflash comes up reachable. The WiFi profile is generated per machine by
  the new `scripts/gen-wifi-profile.sh` (PSK from 1Password at run time; output
  gitignored even in the private overlay). Verified 2026-07-03: key-based
  `ssh root@` works over both the USB gadget (`172.16.42.1`) and WiFi after a
  clean flash. (A reflash regenerates the device ssh host key — `ssh-keygen -R`
  the stale entries.)
- **`twl: not initialized` ×22 burst @0.78 s (B22)** — patch **0030** _(verified
  GONE on `#29` 2026-07-03 — zero occurrences in the whole boot)_: `mfd: twl-core` exports a
  **`twl_is_ready()`** predicate; OMAP4 `omap_twl.c` gates the SMPS_OFFSET
  efuse read attempt AND the patch-0014 retask poll on it, and the retask work
  latches the real efuse the moment twl is up. Full call-site accounting of the
  ×22: per domain (IVA, CORE) 3 nonzero VC voltages ×2 read attempts (the
  `uv_to_vsel` path reads once directly and once via its `vsel_to_uv` range
  check) + the zero off-voltage ×1 + 2 VP limits ×2 = 11, × 2 domains = 22;
  the +2 poll repeats came from the 0014 retask probe.
- **`Skipping twl internal clock init and using bootloader value (unknown osc
  rate)` (B23)** — patch **0031** _(verified GONE on `#29` 2026-07-03)_: twl-core
  `clocks_init()` gated to the **twl4030 class**. The originally planned DTS fix
  (twl `fck = <&sys_clkin_ck>`) was investigated and **REJECTED as actively
  harmful**: on twl6030 the CFG_BOOT/PROTECT_KEY offsets resolve to unrelated
  Phoenix PM registers (absolute `0x24`/`0x2D`, next to PHOENIX_DEV_ON); no
  mainline twl6030 board wires an fck; stock printed the same line.
- **nq-healthd `led_frozen` permanent false CRIT** — patch **0029** _(verified on
  `#29` 2026-07-03: frame attr readable, fingerprint changes while animating,
  `led_sum=4416` sampled — but see the NEW static-by-design guard item under
  Known issues)_ makes the `leds-steelhead-avr` `frame` bin_attr **readable
  (0644)** — the system previously had NO readable ring-state source (nexusqd
  renders exclusively through the write-only `frame`, so the classdev
  `brightness` files stay 0) — and `nq-healthd` (r20) fingerprints the frame
  attr (md5 + byte sum), keeping the brightness loop only as a pre-0029
  fallback.
- **nq-healthd `vdd_mismatch` false warnings** (`device-google-steelhead` r20,
  _verified on `#29` 2026-07-03: no false vdd warnings in the acceptance
  capture_) — freq/vdd were sampled non-atomically, so a DVFS
  transition between the reads fabricated adjacent-OPP mismatches (17/71
  samples in the 2026-07-03 acceptance capture, healthy power path);
  `vdd_mismatch` is now evaluated only when `scaling_cur_freq` holds across the
  vdd read.
- **WiFi factory-MAC identity restored** _(verified on `#29` 2026-07-03:
  `f8:8f:ca:20:48:e1` on air, final IP **`192.168.20.195`** — closes the
  "open decision" from the acceptance run)_ — a live driver-reload test proved
  **brcmfmac/firmware IGNORES the nvram `macaddr=`** (the chip's OTP
  `14:7d:c5:3a:35:b5` always wins), so the fix is at the **NM layer**: the
  baked profile + `scripts/gen-wifi-profile.sh` now pin
  `cloned-mac-address=F8:8F:CA:20:48:E1`. After the flash the device appears
  under the factory MAC — new DHCP lease, the IP changes one final time from
  `192.168.20.175`.

### Changed
- **Default cpufreq governor back to `ondemand`** (+`CONFIG_CPU_FREQ_STAT=y` for
  `time_in_state`) — the v1.5.0 switch to `conservative` was deliberate but its
  rationale was disproven 2026-06-28. Verified on device 2026-07-03: governor
  `ondemand`, `time_in_state` present, 1200 MHz @ 1 380 000 µV under load /
  920 MHz @ 1 317 000 µV idle (exact OPP tracking).
- **NFC (PN544) node disabled in the DTS** — the chip was proven **electrically
  dead** on the reference unit (no i2c ACK at 0x28 with VEN high/low/fw-download,
  core-reset frame NAKed; pins/polarity/timing stock-verified MATCH first). Same
  dead-HW category as the TWL6040. Was "driver binds, chip untested".
  **RETRACTED 2026-07-03** (was "dead hardware", now **under investigation** —
  never conclude dead hardware): the stock-parity regulator audit closed the
  last software suspicion — stock has **NO software power path** for the PN544
  (pdata = 3 gpios only, `pn544_probe` makes zero regulator calls; VBAT/PVDD
  ride hardwired rails) and the full stock `steelhead_twldata` regulator array
  matches our live mainline regulator state bit-for-bit, so software parity is
  COMPLETE and the no-ACK is **unexplained**, not explained-as-dead. Next
  discriminator: NFC test on this unit under the stock RAM boot
  (`output/stock-adb-boot.img`), scheduled for the imminent flash cycle. Node
  stays disabled meanwhile; the DTS comment is rewritten accordingly. Evidence:
  `docs/2026-07-02-stock-parity-voltage-wifi-idle.md` §4/§6.
  **RESOLVED 2026-07-03 — the stock RAM-boot test found it: the chip is
  HEALTHY, our pinmux was wrong** (dpm_emu pads instead of usbb2_ulpitll_dat).
  The node is **re-enabled** and NFC **works** — see the headline entry under
  Fixed.
- **TWL6040 was NEVER a "dead codec" — the chip is unused/unpopulated on
  steelhead** _(flashed + boot-verified on `#29` 2026-07-03)_: the stock 3.0.8 kernel contains
  **ZERO** twl6040/AUDPWRON code (whole-image string+symbol sweep over
  `reverse-eng/vmlinux.bin`), the twldata codec pdata slot is NULL
  (`steelhead_twldata+0x24` @ `0xc0719b30`), and stock's i2c1 board info
  registers only `twl6030@0x48` — the missing ACK at `0x4b` (the 2026-06-10
  "dead chip" verdict) is **stock-correct behaviour**. The twl6040 node, the
  ABE sound card and `twl6040_pins` are **DELETED** from the DTS (explanatory
  comment left in place; the removed node's `ti,audpwron-gpio` gpio_127 had no
  stock evidence either), and the defconfig drops `TWL6040_CORE` /
  `SND_SOC_TWL6040` / `SND_SOC_OMAP_ABE_TWL6040` / `CLK_TWL6040`. DTB compiled
  with zero twl6040 refs (verified in the binary).
- **i2c1–4 scl/sda pads `PIN_INPUT_PULLUP` → `PIN_INPUT`** _(flashed on `#29`
  2026-07-03)_ — stock-exact (mux `0x100`; the board has external pulls).
- `device-google-steelhead` depends + `i2c-tools`, `gptfdisk` (both needed for
  live diagnostics/GPT work).

### Known issues
- **2026-07-02 last-boot error inventory + 2026-07-03 acceptance**
  (`docs/2026-07-02-boot-error-inventory.md`): the dmesg/`journalctl -p err`
  sweep of the v1.6.5-era boot (`6.12.12 #26`) opened **B12–B21 / U4–U7**; the
  fix batch above was flash-verified 2026-07-03 on `#27`
  (B12/B13/B14/B15/B17/B18/B19/B20/U4 + B8 all confirmed gone). Opened by the
  acceptance run and **fixed by batch 2b — flashed + re-accepted on `#29`
  2026-07-03**: **B22** `twl: not initialized` ×22 burst @0.78 s (patch 0030 —
  count 0 on `#29`), **B23** `Skipping twl internal clock init…` (patch
  0031 — NOT the originally planned twl-fck DTS wiring, which proved harmful),
  the two **nq-healthd tooling bugs** (`led_frozen` false CRIT — patch 0029 +
  healthd r20 frame fingerprint; `vdd_mismatch` non-atomic sampling — healthd
  r20), and the **WiFi factory-MAC** identity (NM `cloned-mac-address` pin;
  brcmfmac ignores nvram `macaddr=`; on air on `#29`, final IP
  `192.168.20.195`). Still genuinely open: **U5** bluetoothd
  config error (did not reproduce on `#27`/`#29` — watching), BT BD_ADDR is the
  default-pattern `43:30:A0:00:00:00` (no per-device address); the PulseAudio
  **HDMI-audio UCM profile**, **U6** gkr-pam ssh-session noise, **U7**
  nsresourced bpf-lsm, **B16** ramoops invalid-buffer error (cold boot), **B21**
  minor L2C/gpmc/pmu/journald batch, **B4** (clm/txcap blobs + the
  `brcmfmac4330-sdio.google,steelhead.bin` probe miss), **B10** hw-breakpoint,
  deep cpuidle C2+ (HS secure dispatcher). **B8** (Alternate GPT invalid) is
  **FIXED on-device 2026-07-03** (p13 shrunk 33 sectors + backup GPT relocated,
  atomic `sgdisk`; survived the reboot — no "Alternate GPT" line on `#27`).
  Thermal headroom is thin under sustained dual-core
  load: peak **91.8 °C** vs the 100 °C passive trip (~8 °C) — genuine but
  expected; watch it.
  _(The morning claim "WiFi dead on the live unit" was **wrong** — the IP had
  moved due to the randomized-MAC DHCP lease; corrected same day.)_
- **Ethernet PARTIAL COMEBACK on `#29` (2026-07-03)** — `eth0` shows
  **carrier=1 / operstate up for the first time since the v1.4.0 regression**
  (task #17): `smsc95xx … eth0: Link is Up - 100Mbps/Full` @74.5 s — but the
  link **flaps** (Down within ~1 s, NM disconnect/connect loop) and DHCP never
  completes, making `NetworkManager-wait-online.service` the one failed unit
  of the boot. Likely one of the batch clock changes revived enumeration — a
  strong new lead for task #17. Open follow-ups: root-cause the flap; ship an
  eth0 NM profile with may-fail semantics so wait-online tolerates a
  flapping/cable-less port. _(RESOLVED 2026-07-04 — the flap was NM's
  auto-generated-profile DHCP retry loop, the link itself is healthy; see
  [Unreleased] and `docs/2026-07-04-ethernet-resolved-and-led-guard.md`.)_
- **`led_frozen` still needs a static-by-design guard** — the r20 frame
  fingerprint works, but the screensaver intentionally locks a **static**
  frame after ~300 s idle and the keepalive re-commits identical bytes, so
  `led_frozen` CRIT fires on a healthy idle device (the 2026-07-03 acceptance
  capture's verdict=CRIT was exactly this). Fix direction: only CRIT when
  `nq_resp=0` or `nexusqd_no_progress` co-fires (`nq-healthd` +
  `scripts/diag/nq-health-report`). Until then, expect this false positive on
  idle devices. _(SHIPPED 2026-07-04 exactly as described — healthd r21 +
  nq-health-report emit info `led_static` for a healthy static frame; see
  [Unreleased].)_

## [1.6.5] - 2026-07-01

> The whole batch below ships as a single release **v1.6.5**. An interim **v1.6.4** was
> built + flashed internally to test the LED-ring AVR keepalive but was **never published**;
> it was folded, with the librespot softvol fix + breathing themes + the visualisation
> picker, into v1.6.5. The 1.6.3 → 1.6.5 version-number gap is intentional.

Device-side fixes and companion features on the v1.6.3 image, verified on a **clean flash**:
the **LED ring no longer goes dark after a long idle** (AVR starvation), the **companion
bridge is now reachable over WiFi**, **librespot no longer crash-loops on a fresh boot**
(softvol bootstrap), color themes are now a **breathing** animation, and the **5 music
visualisations are selectable from the app**. `boot.img` is **byte-identical** to
v1.6.2/v1.6.3 (kernel unchanged; md5 `36a3dec2c4a493710dffa18c4d796236`), so an already
up-to-date device only needs the userdata reflash. Final pkgrels: `nexusqd` **r5**,
`nexusq-control` **r4**, `device-google-steelhead` **r17**. The companion APK is rebuilt +
reinstalled separately (not part of the device image). See
`docs/2026-07-01-led-ring-avr-starvation-keepalive.md` and
`docs/2026-07-01-librespot-softvol-bootstrap-and-breathe-scenes.md`.

### Fixed
- **librespot crash-loops on a fresh boot — "Could not find Alsa mixer control"
  (`device-google-steelhead` pkgrel 17).** The ALSA `NexusQ` **softvol** control
  (`asound.conf`) does not exist until the `nexusq_soft` PCM is first opened, and it is
  recreated empty every boot, but librespot opens its ALSA mixer control **before** the
  sink → it exits and `Restart=on-failure` respawns it into the same missing-control state
  forever (a reboot never helps). Fix: `librespot.service` gained
  `ExecStartPre=-/bin/sh -c 'timeout 5 aplay -q -D nexusq_soft -f cd -d 1 /dev/zero'`,
  which opens `nexusq_soft` once (1 s of silence) to create the control before librespot's
  mixer opens. Also fixes companion **volume** (the bridge's `amixer NexusQ set` needs the
  same control to exist).
- **LED ring goes dark after long idle — fixed with a 1 Hz AVR keepalive (`nexusqd`
  pkgrel 5; the keepalive itself landed at r3, later rels add `breathe`/`muted` below).**
  The `steelhead-avr` MCU firmware (fw `0x00`) **starves**: it stops lighting
  the ring if the host sends no frame *commit* for too long (a host-frame watchdog). The
  kernel driver `frame_write` (`kernel/drivers/leds-steelhead-avr.c`, sysfs
  `/sys/bus/i2c/devices/1-0020/frame`) sends `SET_RANGE` + `COMMIT` on **every** write, but
  `nexusqd`'s render loop pushed a frame only when it **changed** (a `memcmp(pk, lastpk)`
  gate). Once the idle screensaver locks to a **static** frame (`SS_LOCK_S = 300 s` →
  `ledAlpha` constant `0.1`, breathing stops) and blanks (`SS_BLANK_S = 600 s`), the frame
  stops changing → `memcmp` identical → `nexusqd` stops committing → the AVR starves → ring
  dark until `nexusqd` restarts (~20 h to manifest on the live unit). **Not** hardware
  (a direct sysfs write lights the ring), **not** a commit-mode issue (both
  `AVR_COMMIT_IMMEDIATE=0` and `AVR_COMMIT_INTERPOLATE=1` display fine at 1 write / 4 s),
  **not** a regression. Fix: a keepalive — re-commit the current frame every
  `AVR_KEEPALIVE_S = 1.0 s` even when unchanged. Adds nothing during animation (the frame
  already changes each tick); idle costs ~1 cheap 96-byte-payload i2c frame write/s.
  _(Caveat: mechanically deployed and running, but the "never wedges again" proof needs an
  overnight idle soak — the wedge took ~20 h.)_

### Added
- **Color themes are now a breathing override, not a solid fill** (`nexusqd` pkgrel 5,
  `nexusq-control` pkgrel 4). New `nexusqd` control command **`breathe R G B`**
  (`CTL_BREATHE`) drives the **compositor manual layer (priority 8)** with a new `breathe`
  flag: it pulses the ring in the theme hue using the **same throb envelope as the idle
  screensaver** (`screensaver_throb`, `A = 0.1 + 0.35*(1 - throb)`) but at priority 8 it is
  **always visible** — over the music visualizer and over a blanked/idle screensaver. This
  fixes "pick a color, ring stays dark" (the earlier screensaver-retint approach was
  invisible once the screensaver blanked or while music played, and was **reverted** —
  `screensaver.c/.h` no longer carry `br/bg/bb`/`screensaver_set_color`). A companion color
  theme now maps (in the bridge) to **just** `breathe R G B` (no `auto`). Theme set redefined
  to breathing hues: **blue** (`#0099CC`, the original) / **warm** (`#FF5A0A`) / **cool**
  (`#00C88C`) / **rose** (`#FF285A`) / **smoke** (`#6E7387`) / **off** (blank); the stale
  `spectrum`/`trackinfo` themes were dropped.
- **Five music visualisations selectable from the app** (`nexusq-control` pkgrel 4 +
  companion app). `nexusqd` already had `scene 0..4` (the 5 RenderEngine effects
  waveform / waveformsolid / circles / pointmorph / starfield, shown while audio plays);
  the bridge gained **`setScene` / `listScenes`** (maps a name → `auto` + `scene N`) and a
  `scene` field in `getState`, and the Flutter app gained a separate **VISUALIZATION**
  picker. A color theme (breathing override hue, priority 8) and a visualisation
  (music-reactive effect, priority 7) are now two **independent** controls.
- **App-mute now lights the device mute LED** (`nexusqd` pkgrel 5, `nexusq-control`
  pkgrel 4). New `nexusqd` command **`muted 0|1`** (`CTL_SETMUTED`) sets the mute state and
  calls the same `apply_mute_led()` (dim-teal `#001E28`/`#006B8E` AVR mute LED) the hardware
  mute key drives. The bridge's `setVolume`/`adjustVolume`/`setMuted`/`toggleMute` path now
  also sends `muted 0|1`, so a companion mute has a device-side ring indicator.
- **Companion bridge reachable over WiFi.** New nftables drop-in
  `pmos/device-google-steelhead/55_nexusq-control.nft` opens **TCP 45015 on `wlan*`** so the
  companion app reaches the `nexusq-control` bridge over WiFi (previously only over the
  USB-gadget net; it had been live-patched but not baked). mDNS `_nexusq._tcp` discovery
  reuses the UDP 5353 rule from `60_spotify.nft`. `device-google-steelhead` pkgrel 17.
  Verified live: `getState` returns the "Nexus Q" state over WiFi.

## [1.6.3] - 2026-06-30

A **companion app** and its on-device control bridge — a phone/desktop remote for the
Q (volume, LED theme + brightness, now-playing), replacing the dead 2012 Google
companion app. See `companion/` and `docs/2026-06-30-companion-app-RE.md`.

### Added
- **`nexusq-control` — a LAN control bridge** (new noarch aport `pmos/nexusq-control`).
  A pure-Python3 daemon on TCP **45015**, advertised over mDNS **`_nexusq._tcp`**,
  speaking a v1 JSON protocol (`companion/PROTOCOL.md`). It fans out to: ALSA softvol
  (volume/mute), `nexusqd` over `/run/nexusqd.sock` (LED theme + brightness), and a
  `librespot --onevent` hook (now-playing metadata). Enabled via the device package.
- **Software master volume.** `asound.conf` gains a `nexusq_soft` **softvol** PCM with a
  single ALSA control **`NexusQ`**, layered on top of the v1.6.2 audio tee
  (`nexusq_soft` → `nexusq` tee → TAS5713 speaker **and** the visualizer loopback). One
  knob is shared by librespot (`--mixer alsa --alsa-mixer-control NexusQ`) and the
  companion, so Spotify-Connect volume and companion volume stay in lockstep — and the
  LED visualizer still tracks the (post-volume) output.
- **`nexusqd brightness <0-255>`** control command + a software ring-brightness scalar
  (no firmware change).
- **Companion app** (`companion/app`) — a cross-platform Flutter remote (sphere UI,
  animated LED ring, mDNS auto-discovery; volume + LED theme/brightness + now-playing).
  Built and installed separately on the phone — **not** part of the device image.
- Reverse-engineering of the original Google Nexus Q companion app
  (`com.google.android.setupwarlock`) — its control-RPC vocabulary informed the v1
  protocol (`docs/2026-06-30-companion-app-RE.md`).

### Changed
- `librespot.service` now plays via `--device nexusq_soft --mixer alsa
  --alsa-mixer-control NexusQ --onevent /usr/bin/nexusq-onevent`.
- `device-google-steelhead` pkgrel 15 (`depends nexusq-control`; the bridge is
  enabled durably via a systemd **preset** `95-nexusq.preset` — the aport's
  `/usr/lib` vendor wants and a bare `/etc` symlink were both stripped by the
  image build's `systemctl preset-all` + postmarketOS's `disable *` catch-all).

### Known issues
- **Transport (play/pause/next) is `unavailable` in v1** — librespot is a
  Spotify-Connect receiver with no local transport API; control happens from the
  Spotify app.

## [1.6.2] - 2026-06-30

The **LED music visualizer** now reacts to Spotify playback. v1.6.1 routed
librespot straight to the speaker, so nexusqd's audio tap (the snd-aloop loopback)
got nothing and the ring stayed idle while music played.

### Fixed
- **LED visualizer is fed from playback (audio TEE).** The `nexusq` ALSA PCM is now
  a tee (`multi` + `route`) that duplicates librespot's stereo to BOTH the TAS5713
  speaker AND the snd-aloop loopback (`hw:Loopback,0`), all at 48 kHz. nexusqd's
  existing tap (`arecord` on `hw:Loopback,1` @ 48 kHz, `userspace/nexusqd`) drives
  the FFT/beat visualizer while the speaker plays. The speaker is the timing
  master; the loopback slave is `plughw`, so it adapts to whatever rate the cable
  is at (nexusqd's arecord may have set it) and never blocks playback — verified:
  the tee opens whether the tone-playback or nexusqd's arecord grabs the loopback
  first, and the tone reaches `hw:Loopback,1` at 48 kHz.

### Added
- **snd-aloop auto-loaded.** New `/etc/modules-load.d/snd-aloop.conf` (the kernel
  ships `CONFIG_SND_ALOOP=m`); without it the `Loopback` card doesn't exist and the
  visualizer tap can't open. `device-google-steelhead` pkgrel 12.

### Known issues
- The Spotify Connect session can briefly go "inactive" on the first play and
  reconnect (librespot "context is not available" — a single-track-vs-playlist
  context quirk; no ALSA error); playback is stable afterwards.

## [1.6.1] - 2026-06-29

Working **TAS5713 speaker audio** and **Spotify Connect**, baked into the build. The
v1.6.0 speaker path played exactly 2× too fast (root-caused and fixed here);
`librespot` is now part of the image, so the Spotify "Nexus Q" target survives a
flash. See `docs/2026-06-29-spotify-connect-and-tas5713-2x-speed.md`.

### Fixed
- **TAS5713 amplifier played EXACTLY 2× too fast — fixed (kernel patch 0022).**
  Root cause: with `simple-audio-card` driving the McBSP2 → TAS5713 I2S link in
  bit/frame-master mode, the generic card only sets `mclk-fs` and never calls
  `snd_soc_dai_set_clkdiv()`, so `omap-mcbsp` left `CLKGDV = 0` (bit clock = the
  *undivided* 24.576 MHz functional clock) and sized the frame as `in_freq/rate =
  256` BCLK → **FSYNC = 96 kHz for a 48 kHz stream = 2× too fast**. Tracks reached
  their end in half the real time, so librespot auto-skipped ~40 s in. Fix:
  `kernel/patches/0022-ASoC-omap-mcbsp-derive-CLKGDV-from-fclk-simple-card.patch`
  derives `CLKGDV` from the real functional-clock rate (`mcbsp->fclk`) and uses a
  minimal `wlen*channels` I2S frame when the machine driver supplied no explicit
  divider — reproducing the factory kernel's registers exactly (CLKGDV = 15, BCLK
  1.536 MHz, 32-BCLK frame, FSYNC 48 kHz). **Verified on hardware:** 60 s of audio
  to the speaker now plays in **60.00 s (ratio 1.000×)** — was ~30 s (0.50×). Method
  was pure timing (no speaker needed). Cross-checked against `reverse-eng/vmlinux.bin`
  (stock-parity audit). The earlier "B7 TAS5713 MCLK 16 vs 12.288 MHz" concern is a
  red herring for this bug — the mainline `tas571x` codec has no `.set_sysclk`, so
  MCLK never gates FSYNC.

### Added
- **Spotify Connect (librespot) baked into the build.** `device-google-steelhead`
  now `depends` on `librespot` (Alpine edge/testing, 0.8.0, `libmdns` zeroconf
  backend — coexists with `avahi-daemon` on UDP 5353 via `SO_REUSEPORT`) and ships:
  - `/etc/systemd/system/librespot.service` (enabled) — `librespot --name "Nexus Q"
    --device nexusq --bitrate 320 --format S16 --ap-port 443 --zeroconf-port 37879
    --cache /var/cache/librespot`.
  - `/etc/asound.conf` — defines the `nexusq` PCM (`plug` → `hw:CARD=NexusQSpeaker,0`
    forced to **48000 Hz**). The McBSP2/TAS5713 link only clocks the 48 kHz family
    cleanly, so 44.1 kHz Spotify is resampled to 48 k; with patch 0022 that is an
    exact 48 kHz (correct pitch).
  - `/etc/nftables.d/60_spotify.nft` — opens `wlan*` UDP 5353 (mDNS) + TCP 37879
    (zeroconf HTTP) so the phone can discover "Nexus Q".
  Discovery + auth + streaming verified over 5 GHz WiFi; `--ap-port 443` dodges
  VLAN20 blocking librespot's default AP port 4070.

### Changed
- **Audio is addressed by card NAME, not number.** The TAS5713 speaker and HDMI race
  for card 0/1 across boots, so `asound.conf`/librespot use `hw:CARD=NexusQSpeaker,0`
  (via the `nexusq` PCM) — a hardcoded `plughw:1,0` would have played into HDMI after
  an unlucky reboot.
- **TAS5713 25 W speaker amp: now working** (was "software-verified, listening test
  pending"). First fully verified speaker playback.

## [1.6.0] - 2026-06-28

First release with a **working `python3` on the device**, hardware-verified from a
clean flash. Over 1.5.0: a working armv7 python3 — the actual fix was the
`raw2simg.py` byte-exact (all-RAW) flash; the on-device SIGSEGV was a flash bug, not
a build bug (a local `python3` rebuild supersedes Alpine's broken `-r2`, with a
build-integrity gate + ship gate kept as a safety net) — plus zram compressed swap,
user namespaces, on-device `gdb`/`python3-dbg`, and a live re-confirmation of
dual-core SMP + cpufreq-to-1.2 GHz power/thermal.

### Added
- **zram compressed swap.** Kernel `CONFIG_ZRAM=m` plus
  `deviceinfo_zram_swap_algo="lzo-rle"` brings up `postmarketos-zram-swap`. The
  mainline ZRAM module here only carries the lzo/lzo-rle backend, so the service's
  default **zstd** failed (`zramctl: failed to set algorithm: Invalid argument`)
  and swap never came up; lzo-rle is also the CPU-cheap pick for this Cortex-A9.
  Verified live: `/dev/zram0` lzo-rle, 1.4 G, active `[SWAP]`. (linux APKBUILD
  pkgrel 23→24.)
- **User namespaces** — `CONFIG_USER_NS=y`. Verified live:
  `max_user_namespaces=7716`, `unshare --user` works.
- **Dual-core SMP re-confirmed on the full-rootfs image** — `nproc=2`,
  `cpu/online=0-1`, both Cortex-A9 in `/proc/cpuinfo`. (SMP shipped in 1.2.0; this
  corrects any stale "CPU1 not brought up / SMP is groundwork" framing — it is done
  and working on the current image.)
- **CPU power/thermal health confirmed live** — scales 350/700/920/1200 MHz,
  reaches 1.2 GHz under load, VDD_MPU tracks the OPP exactly (1200→1380, 920→1317,
  350→1025 mV; abb_mpu FBB@Nitro 1375 mV). Idle ~70 °C, peak 95 °C under sustained
  2-core load (no throttle; 100 °C passive trip not reached).

### Changed
- **Build infra: local `python3` override aport + gated Phase 7d.**
  `docker-build.sh` stages `pmos/python3/` → `main/python3` (Phase 6) and builds it
  (`pmbootstrap --no-cross build python3 --arch armv7`, Phase 7d) so a higher pkgrel
  (now r5) supersedes Alpine's broken `python3-3.14.5-r2` in the rootfs. The override
  drops `--with-lto` + `--enable-optimizations` and the `!gettext-dev` makedepends
  token (pmbootstrap's apk wrapper rejects `!` entries), keeps stock `-O2` and the
  **default linker (bfd)**. Phase 7d gates every built libpython with
  `scripts/verify-libpython-clean.py` and rebuilds on residual corruption (pkgrel-exact
  apk selection, no stale-apk glob); Phase 10 re-gates the installed rootfs libpython
  before emitting an image — a build-integrity safety net (the on-device crash was a
  flash bug, see Fixed; this only guarantees the build feeding the flash is clean).
- **`device-google-steelhead` no longer masks `sleep-inhibitor.service`; adds
  on-device debug tools.** The `/dev/null` mask was removed in favour of fixing the
  root cause (the python crash, now fixed below); the image also ships `gdb` (16.3) +
  `python3-dbg` (used to coredump-debug the crash on hardware; gdb links `libpython`,
  so it works once python links a clean libpython). (device APKBUILD pkgrel 6→10.)

### Fixed
- **Flash: the rootfs sparse image is now byte-exact (all-RAW, no `DONT_CARE`).**
  `raw2simg.py` (raw ext4 → Android sparse for the 2012 U-Boot fastboot, which lacks
  FILL-chunk support) used to emit every all-zero 4 KiB block as a `DONT_CARE` chunk to
  shrink the image — but fastboot **skips** `DONT_CARE` blocks, which is only correct
  on a **pre-erased** partition. The Nexus Q's U-Boot does **not** erase `userdata`, so
  each skipped block kept STALE data from the previous flash, re-corrupting on-device
  file zero-regions — specifically libpython's `.PyRuntime` / `.data.rel.ro` (PROGBITS,
  read during `Py_Initialize`) — which was **the actual and only root cause of the
  on-device armv7 python SIGSEGV (rc 139)**, even though the flashed (and built) image
  was provably clean. Forensic signature distinguishing flash- from build-corruption:
  the on-device libpython differed from the (gate-CLEAN) flashed image in **exactly 47**
  4 KiB blocks, **all** "image-zero → device-garbage", 0 other
  (`.PyRuntime longest_run 30652`); the image gated CLEAN, the device gated CORRUPT, and
  `scp`-ing the clean image libpython over the device's → `python3 -S -c ''` rc 0
  instantly — proof it was the flash, not the build. **Fix:** `raw2simg.py` now encodes
  **every** block as RAW (no `DONT_CARE`), so the flash is byte-exact regardless of prior
  eMMC content (sparse ≈ raw size; correctness over compression). Verified by a de-sparse
  round-trip (md5 of de-sparsed == raw image) **and** on hardware: a fresh flash (no
  live-patch) of a default-linker (bfd) build gives `/usr/lib/libpython3.14.so.1.0` md5
  `79a0d4ace1358bb2d94c8a4d72479da9`, `SYSPY_OK 3.14.5 … [GCC 15.2.0]`, `SYS_PY_RC=0`.
  Lesson: integrity-verify what the **device** runs, not just the built artifact. See
  `docs/2026-06-28-session-findings.md`.
- **armv7 `python3` works on the device — the on-device SIGSEGV was the FLASH bug
  above, not a build bug.** Alpine's `python3-3.14.5-r2` SIGSEGVed deterministically on
  the Cortex-A9 (`python3 -S -c ''` → rc 139 during `Py_Initialize`), taking down
  `onboard`, `blueman-applet`, `sleep-inhibitor.service` and `gdb` (it links
  `libpython`). The **single root cause** was the `raw2simg.py` `DONT_CARE` flash bug
  (above): a re-flash over non-erased eMMC left stale garbage in libpython's
  should-be-zero `.PyRuntime` / `.data.rel.ro`, landing on
  `interp->types.builtins.num_initialized` (read back as `0xf0012b00`) → wild
  type-index deref → SIGSEGV. v1.6.0 ships a local `pmos/python3/` override (same 3.14.5
  at a higher pkgrel, **r5**, **default linker / bfd**) so it supersedes Alpine's `-r2`;
  the override drops `--with-lto` + `--enable-optimizations` and the `!gettext-dev`
  makedepends token, keeps stock `-O2`. **A qemu-user "linker mmap zero-fill corrupts
  the build" theory and a gold-linker workaround (`-fuse-ld=gold
  -Wl,--no-mmap-output-file`, `binutils-gold` makedep) were investigated and DROPPED as
  unnecessary** — the build was never reproducibly corrupt: 6 independent default-linker
  builds were all integrity-gate-clean, and a bfd build (gold-note absent, libpython md5
  `79a0d4ace1358bb2d94c8a4d72479da9`), flashed via the corrected all-RAW `raw2simg`, ran
  `python3 -S -c ''` rc 0 on the real device (6/6 clean would be ~1.6 % if a real 50 %
  build coin-flip existed). Retained — **not** as a "gold fix" but as a cheap
  **build-integrity safety net** that catches zero-region corruption from any source:
  `scripts/verify-libpython-clean.py` (flags long non-zero runs in those zero-regions;
  clean ≤52 B, corrupt ≥22000 B, threshold 256), run in a Phase-7d gate+retry loop and
  again as a Phase-10 ship gate, with pkgrel-exact apk selection. Other early suspects
  also disproven: LTO/PGO, LDREXD alignment, gnu2/TLSDESC, optimization level. The
  all-RAW flash fix above is what actually fixed the device; the gate only guarantees the
  build feeding it is clean. See `docs/2026-06-28-session-findings.md`.
- **Build-pipeline: rootfs python ≠ the verified apk — fixed.** Phase 7d's old bare
  `python3-3.14.5-r*.apk` glob could match a *stale* apk in the persistent work-volume
  repo rather than the one just built, so the rootfs could install a different build than
  the one gated. Fixed by selecting the **exact `pkgver-pkgrel`** apk, gating that file,
  and re-gating the **installed** rootfs libpython at ship time (the version-only check
  that green-lit a mismatch is gone). _(The apparent "two r4 builds, one crashes / one
  runs" that first surfaced this was almost certainly a post-flash device pull — the
  flash bug above — misread as build corruption, not a real build coin-flip.)_

### Known issues / in progress
- **On-board LAN9500A Ethernet still down** — the v1.4.0 cpufreq boot-timing
  regression is unchanged: `smsc95xx` registers but the device never enumerates, no
  `eth0`. Use WiFi / the USB gadget. (Fix tracked for 1.4.1.)

## [1.5.0] - 2026-06-27

### Added
- **NFC: the PN544 stack is built into the kernel** (NFC / HCI / PN544 / PN544_I2C
  `=y`) with stock-faithful tweaks — a 20 ms VEN settle and a level-triggered IRQ.
  The chip is proven alive (it ACKs i2c when powered); full NFC functionality is a
  follow-up.
- **Nexus Q diagnostics suite.** `nq-healthd` continuously watches the things that
  silently fail in the field (LED-ring / nexusqd hangs, VDD_MPU-vs-OPP drift,
  thermal throttle, kernel errors) and logs to `/var/log/nq-health`;
  `nq-diag-snapshot` captures a full one-shot device snapshot. Both ship enabled in
  the device image, with host-side helpers (`scripts/diag/`) and a `nexusq-diag`
  skill to collect and analyse it over the best available link.
- **nexusqd** now signals systemd readiness + watchdog via `sd_notify`
  (self-contained, no libsystemd dependency), so the LED-ring daemon runs as a
  proper `Type=notify` unit.
- **SSH out of the box** — the device image now ships `openssh` (server + client),
  so the Nexus Q is reachable over the network and the USB gadget without any
  manual install.
- **Composite USB gadget** — a deterministic RNDIS network (`172.16.42.1`) **plus**
  an ACM serial console, bound every boot from configfs. This is the reliable
  fallback link when the on-board ethernet is down, and replaces the old, fragile
  RNDIS→ACM swap that could leave the gadget unbound (no net and no console).

### Changed
- **DTS regulators now point at the real board rails** — DSS `vdda_video`→vcxio,
  tmp101 `vs`→v1v8, the Bluetooth `vbat`/`vddio`, and the TAS5713 amp `AVDD`/`DVDD`→a
  3V3 rail replace placeholder dummies. The spurious "supplying voltage" warnings
  drop from 10 to 5.
- **Default cpufreq governor → `conservative`** (vs `ondemand`). _(Correction
  2026-06-28: this entry's claim that idle "settles at 350 MHz" is not what the
  live device does — idle actually hovers ~920 MHz because `nexusqd`'s LED-ring
  polling keeps the CPU busy, dipping to 350 MHz only briefly. ~70 °C idle. See
  `docs/2026-06-28-session-findings.md`.)_
- **Ethernet (LAN9500A) is reliable again** — it came up on every boot tested in
  v1.5.0 (the v1.4.0 cpufreq-build bring-up intermittency was not reproducible),
  sustaining full ~100 Mbit/s line-rate throughput.
- **Device image UI:** added `nm-tray` (network applet), `blueman` (Bluetooth
  manager) and `breeze-icons` to the LXQt-Wayland session.

### Fixed
- **WiFi: the BCM4330 radio no longer sleeps when idle.** brcmfmac forced the
  firmware `mpc` (Minimum Power Consumption) iovar on, powering the radio down
  between packets — ~30 % packet loss and 270–530 ms latency. A new brcmfmac `mpc`
  module parameter plus a device modprobe.d conf (`mpc=0`) keep it awake (the
  Nexus Q is mains-powered): loss 30 %→0 %, latency 270–530 ms→4–59 ms. Stock-proven
  to be a driver gap — the same firmware + nvram works under the vendor `bcmdhd`.
- **WiFi: disabled brcmfmac P2P** on the BCM4330 — the firmware advertises P2P but
  cannot create the P2P_DEVICE interface, which spammed the log with failed p2p-dev
  creations and orphaned "event handler failed (72)" errors.
- **boot: silenced the benign ti-sysc active-timer `-EBUSY`** probe error for
  GPTIMER1 (an always-on system clockevent owned by the timer core).
- **boot: the systemd rootfs no longer drops to emergency mode.** pmbootstrap
  generated an `/etc/fstab` with a `/boot` entry for a separate boot partition that
  this single-partition (root-only) flash layout does not have; systemd failed that
  mount → `emergency.target`, and `root` was locked so the console was unusable. The
  image build now strips the `/boot` fstab line and unlocks `root`.
- **the device image now actually ships systemd** (explicit
  `deviceinfo_systemd="always"`). Without the opt-in pmbootstrap defaulted to
  OpenRC, silently dropping the entire systemd device integration — nexusqd,
  nq-healthd and the USB-gadget units never ran.

### Known issues
- **WiFi 2.4 GHz bulk throughput** is limited by Bluetooth coexistence (the BCM4330
  combo shares one 2.4 GHz antenna) on a g-only AP — **use 5 GHz for full speed**
  (~26–30 Mbit/s, 802.11n). See
  `docs/2026-06-26-wifi-mpc-fix-and-bulk-bufferbloat.md`.

## [1.4.0] - 2026-06-26

### Added
- **MPU CPU frequency scaling — on-demand up to 1.2 GHz (3.4× the old floor).** 🚀
  The OMAP4460 was pinned at its 350 MHz boot OPP; it now scales across
  350 / 700 / 920 / 1200 MHz under the `ondemand` governor. Built up in small,
  hardware-validated stages, each cross-checked against this unit's
  reverse-engineered stock kernel:
  - VDD_MPU is handed from the TWL6030 VCORE1 SMPS to the external **TPS62361**
    regulator over the PRM Voltage-Controller SR-i2c — the same hand-over stock does.
  - A thin "VC-bridge" `cpu-supply` regulator lets `cpufreq-dt` scale the rail
    through the OMAP voltage layer (VP force-update), at the stock-measured nominal
    voltages (1025 / 1203 / 1317 / 1380 mV).
  - At the 1.2 GHz OPP, **Forward Body Bias** is engaged on VDD_MPU via the on-chip
    ABB LDO — required for stable 1.2 GHz operation.
  - **Thermal throttling**: at the 100 °C trip the CPU cooling drops the frequency
    and ramps it back as it cools, so sustained full load stays safe.
- **USB serial debug console.** The USB gadget is now an ACM serial console
  (`/dev/ttyACM0` on the host, with a `steelhead login:` prompt) that survives
  reboots and leaves fastboot untouched.

### Changed
- The USB gadget no longer exposes a host-side network interface — it was swapped
  from the RNDIS network gadget to the serial console above. Use the on-board
  ethernet / WiFi for networking.

### Known issues
- **On-board LAN9500A USB-Ethernet is down — a regression from 1.3.0.** 🌐 The
  Ethernet that 1.3.0 fixed no longer enumerates on these cpufreq builds: the
  LAN9500A fails to connect (the EHCI port's `PORTSC` connect-status stays 0). It
  is a boot-timing side-effect of the voltage/cpufreq changes, which tipped the
  formerly-marginal connect timing into consistent failure. WiFi works in the
  meantime; a fix (a settle delay in the ethernet bring-up, or reordering the
  voltage init) is tracked for 1.4.1.

## [1.3.0] - 2026-06-24

### Fixed
- **On-board LAN9500A USB-Ethernet now works on mainline 6.12** 🌐 — the
  long-standing "intermittent / never enumerates" problem is **resolved**. The
  chip enumerates on every boot (`0424:9e00` → `smsc95xx … eth0`), the link comes
  up at 100 Mbps/Full and passes traffic cleanly. Verified on hardware: 5/5
  reboots all enumerate, 600 sustained pings at **0 % loss**, 410 MB moved with
  **zero** rx/tx/CRC/drop errors. Root cause was two combined bugs, both found by
  stock-parity auditing against the factory Android kernel:
  - **Patch 0012** (`mfd: omap-usb-host`): mainline only enables the per-port
    UTMI functional clock (`usb_host_hs_utmi_pN_clk` — the L3INIT CLKCTRL
    OPTFCLKEN gate) for **TLL/HSIC** port modes. An external-PHY (`ehci-phy`)
    port falls through to `default:` and never gets its clock, so the port-1 UTMI
    link block ran unclocked (`clk_summary` showed it disabled) and the
    controller never latched the downstream connect (PORTSC CCS stuck 0). Added
    `OMAP_EHCI_PORT_MODE_PHY` to the clock enable/disable paths.
  - **Patch 0006** (`usb: ehci-omap`): stock's `omap_ehci_soft_phy_reset` (the
    UHH softreset / gpio pulse / clock re-park / ULPI register burst) is **not**
    the EHCI `.reset` hook — it is a runtime `ehci_hub_control` *recovery*
    handler that only fires when a port reset/resume times out, **after** a
    device has connected. We were running that whole sequence at bring-up, which
    blocked the very first connect. The `.reset` hook is now a plain
    `ehci_setup()` bring-up (the USB3320's reset defaults already put it in host
    mode); the ULPI/UHH recovery helpers are retained for a future hub_control
    hook.

### Changed
- All kernel patch headers now carry `petronijus@bastla.com` (was a work email /
  placeholder).

## [1.2.0] - 2026-06-23

### Added
- **Second CPU core (dual-core SMP) now works** 🧠 — the OMAP4460 ES1.1 **HS**
  ("steelhead") had always silently dead-locked with `CONFIG_SMP=y`. Two changes:
  - Kernel patch `0009-ARM-OMAP4-steelhead-SEV-in-prepare-wake-cpu1` — stock
    issues a `dsb_sev()` at the end of `omap4_smp_prepare_cpus` after writing
    `AUX_CORE_BOOT_1`; mainline omitted it, so CPU1 (parked in the ROM WFE
    holding pen) never re-read the boot address. Adding the SEV releases it.
  - `cpuidle.off=1` on the cmdline (stock = `cpuidle44xx.disallow_smp_idle`) —
    OMAP4 secondary deep-idle faults → "Attempted to kill the idle task" panic
    on `swapper/1`. Disabling cpuidle keeps SMP stable.
  - `CONFIG_SMP=y`, `CONFIG_NR_CPUS=2`, `CONFIG_HOTPLUG_CPU=y`, `cpu@1` restored
    in the DTS. **Verified on hardware**: both cores online (`nproc` = 2), load
    spreads across CPUs, idle desktop ~70 % idle (the second core absorbs the
    software-rendered compositor that saturated single-core).
  - Kernel switched to **LZMA** compression to keep the now-larger SMP image
    under the ~6.6 MB U-Boot boot-partition ceiling.
- **HDMI EDID now reads + the desktop is visible.** DDC pads
  (`hdmi_scl 0x09c` / `hdmi_sda 0x09e`) changed from `PIN_INPUT_PULLUP` to
  `PIN_INPUT` — the forced internal pull-up fought the board's external DDC
  pull-ups and corrupted the I²C, so EDID never read. Then patch
  `0010-drm-omapdrm-hdmi4-cap-pixel-clock-steelhead` adds `.mode_valid` to the
  hdmi4 bridge capping the pixel clock at 75 MHz: the wlroots compositor was
  selecting the monitor's native 1440×900 @ 106.5 MHz (which the OMAP4 HDMI PLL
  can't generate → blank), and `video=` only constrains fbcon, not the
  compositor. With the cap, wlroots picks **1280×720 @ 60 Hz** and the
  LXQt-Wayland desktop renders. **Verified on hardware.** Native 1440×900 is a
  follow-up (omapdrm PLL).
- **Rotary volume + mute keys work again** 🎛️ — patch
  `0011-leds-steelhead-avr-drain-key-fifo-at-probe`. The `steelhead-avr` keys
  were dead: the AVR holds INT low while its KEY_FIFO is non-empty, the driver
  requests an `IRQF_TRIGGER_FALLING` irq, so a FIFO with stale entries at probe
  left INT already-low → no falling edge → the irq never fired → the FIFO was
  never drained (a latent driver bug; "worked sometimes" = a boot that probed
  with an empty FIFO). Draining the FIFO in probe releases INT and arms the edge.
  **Verified on hardware**: the IRQ fires (0 → 118), `KEY_VOLUMEUP/DOWN` stream as
  you rotate the dome, and the LED ring (driven by `nexusqd`) responds again. The
  AVR was detecting keys all along — confirmed by reading its KEY_FIFO directly
  over i²c. (Mapping the keys to actual audio volume + fixing the
  pulseaudio/wireplumber audio stack is a remaining userspace follow-up.)

### Changed
- **WiFi (BCM4330) power-save disabled by default** — NetworkManager drop-in
  `wifi.powersave = 2` shipped by the device package. Fixes severe latency jitter
  (ping avg ~175 ms, spikes 545–660 ms → stable ~15 ms). Bulk throughput is a
  separate firmware limitation, untouched.

### Added (ethernet, partial)
- Kernel patch `0006` gains stock's **1 ms `udelay(1000)` ULPI pre-reset settle**
  in `omap_ehci_soft_phy_reset` (stock VA `0xc0329ba4`). Real stock parity, but
  not sufficient to make LAN9500A enumeration deterministic — see Known issues.

### Tooling / docs
- `scripts/build-kernel-boot.sh` — fast docker kernel-only rebuild + boot.img
  repack reusing the warm `nexusq-workdir` volume (skips the rootfs).
- Comprehensive writeups: `docs/SMP-second-core.md`,
  `docs/2026-06-22-smp-session-findings.md`, `docs/ethernet-bringup-procedure.md`,
  `docs/2026-06-23-session-findings.md`,
  `docs/2026-06-23-ethernet-continuation.md`.
- `reverse-eng/` ground-truth: stock 3.0.8 SMP `vmlinux.bin` extracted for the
  stock-parity-auditor (gitignored; recreation in `reverse-eng/README.md`).

## [1.1.0] - 2026-06-22

### Added
- **Ethernet (LAN9500A) now works** 🎉 — the soldered on-board SMSC LAN9500A
  USB-ethernet enumerates and carries traffic. Two kernel changes did it:
  - `0006-usb-ehci-omap-steelhead-keep-ethernet-port-alive-ulp` — steelhead
    host-init in `ehci-omap`: INSNREG01 burst thresholds, a ULPI Function-Control
    soft reset of the USB3320 PHY *before* `usb_add_hcd()`, and
    `usb_disable_autosuspend()` on the root hub so the idle port is not
    clock-gated away.
  - `0008-mfd-omap-usb-host-steelhead-UHH-HOSTCONFIG-connect` — program
    `UHH_HOSTCONFIG` to the vendor's `0x11c` (set `P1_CONNECT_STATUS`, leave
    `APP_START_CLK` clear) so the EHCI latches the port-1 connect. Measured
    mainline default was `0x1c`; the stock Android 3.0 kernel uses `0x11c`.

  The long-standing "ethernet is dead hardware" verdict was **wrong** — the stock
  kernel enumerates the same chip on this unit, proving the HW is fine and the bug
  was ours. **Verified on hardware** (#8 kernel): `eth0` (`0424:9e00` → `smsc95xx`)
  links at 100 Mbps/Full and passes bidirectional traffic — 0% packet loss over a
  direct cable, zero rx/tx/CRC/frame errors after ~660 MB moved. Throughput
  ~30–60 Mbps (USB2 / single-core OMAP4 bound, not a link fault). Reach the device
  over ethernet with the persistent `eth-direct` NetworkManager profile
  (static `10.42.0.2/24`).
- Kernel patch `0007-clk-ti-composite-implement-divider-round-set-rate` — OMAP4
  `ti,composite-clock` nodes (gate + divider) had stub `round_rate`/`set_rate`
  returning `-EINVAL`, so any `clk_set_rate()` on them failed. Delegated both to
  `ti_clk_divider_ops` (as `recalc_rate` already did). Fixes the TAS5713
  amplifier MCLK: `dpll_per_m3x2_ck` now sets to 61.44 MHz →
  `auxclk1_ck` = 12.288 MHz (256 × 48 kHz). **Verified on hardware** (#4 kernel):
  clock rates correct, ALSA card 0 `NexusQ-Speaker` registers cleanly, no
  `couldn't set dpll_per_m3x2_ck` error.
- `CONFIG_SRAM=y` in the defconfig (OMAP4 on-chip SRAM driver).
- Tooling: `scripts/regen-dts-patch.sh` (regenerate patch 0003 from the working
  DTS) and `scripts/extract-and-repack.sh` (pull kernel+DTB from the build
  chroot pkgdir and repack a partition-sized boot image — a fast path that skips
  the rootfs build).
- **Build fix:** the recurring `abuild create_apks` "Permission denied" on
  `/home/pmos/packages//pmos/armv7/...apk` is fixed. On a reused `nexusq-workdir`
  volume `$WORK/packages` was owned by the container `pmos` (uid 1000) while
  abuild inside the chroot runs as uid 12345, so it could not write its `.apk`.
  `docker-build.sh` Phase 7a now `chown`s `$WORK/packages` to 12345 before the
  build, so `linux-google-steelhead-*.apk` is created cleanly and `pmbootstrap
  install` runs. `extract-and-repack.sh` is kept as a fast path, no longer a
  required workaround.
- **Build fix:** clearing the armv7 ccache out-of-band leaves its directory owned
  by uid 1000, so abuild inside the chroot (uid 12345) then hits `ccache: error:
  Permission denied` at `make olddefconfig`. `docker-build.sh` Phase 7a now also
  `chown`s `$WORK/cache_ccache_armv7` to 12345 (alongside `$WORK/packages`).

### Changed
- DTS: delete the upstream `cpu@1` node to match the single-core build
  (`CONFIG_SMP=n`). Clears the early-DT `nodes greater than max cores 1` warning
  and the resulting kernel taint (was 512, now 0). Re-add together with the
  deferred OMAP4460 SMP / CPU1 bring-up. Patch 0003 regenerated accordingly.
- Device root password is now read at runtime from a gitignored `.nexus_pw`
  (no hard-coded credential in the SSH/flash helpers).

### Known limitations
- Rootfs image build (`pmbootstrap install`, Phase 9) currently fails on a
  `device-google-steelhead` post-install step (exit 127); the kernel `.apk` and
  boot image build fine, so kernel/DTB iteration is unaffected. Reflash boot only.

## [0.1.0] - 2026-06-10

First public milestone — **postmarketOS userspace boots on the Nexus Q**.

### Working
- Mainline Linux 6.12 LTS boots on TI OMAP4460 (`steelhead`); postmarketOS
  (systemd) comes up from the userdata partition.
- SSH access over USB gadget and over WiFi (BCM4330, original calibration).
- Audio amplifier path (TAS5713) and BT auto-firmware load; sensors.
- HDMI framebuffer console, eMMC + all partitions detected.
- Device tree, defconfig and kernel patches under `kernel/`; pmbootstrap build
  pipeline (`docker-build.sh`) and flashing helpers (`build-and-flash.sh`).
- Release images: `nexusq-boot-v0.1.0.img` + `nexusq-rootfs-v0.1.0-sparse.img`
  (see `INSTALL.md`).

### Known limitations
- Single-core only (SMP disabled due to a U-Boot bug).
- Ethernet is dead hardware on this unit.
- TAS5713 amplifier bring-up is the next roadmap item (`PLAN.md`).

See `HANDOFF.md` for technical notes and root-cause analysis.
