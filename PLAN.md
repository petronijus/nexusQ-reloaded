# Nexus Q Reloaded -- Hardware Status & Plan

Status as of **2026-06-10** (after the boot/WiFi debugging session, see
HANDOFF.md "Session 2026-06-10" for root causes and access paths).

> ## 🎯 IN PROGRESS (2026-09-20/21) — sleep states: the ladder, and where it stands
>
> The Q never asks for MPU/CORE retention: C1 (WFI) is the only state registered,
> so the orb idles warm. The design is a **ladder** (R0 cut the wakeup rate → R2
> register C2/C3 → R3 `freeze` → R4 suspend-to-RAM), each rung independently
> useful. → `docs/2026-09-20-sleep-states-design.md`
>
> - **R0 — a design decision, not a bug hunt.** The two largest idle wakeup
>   sources are deliberate: shairport-sync's `alsa_buf_mon` (~29-35/s,
>   unconditional ~11.6 ms poll, no knob — needs a package patch) and
>   `nq-uac2-silence`'s `arecord` on the aloop (~6-9/s, owns it while ASLEEP by
>   design so a first non-zero frame wakes promptly). Both trade wakeups for wake
>   latency on purpose, so the open question is **how much wake latency we give up
>   for depth — Petr's call, not made.** Shipped on this rung: `nexusqd` **r21**
>   (the sink-input gate's timed safety net was unreachable; now unconditional),
>   installed by apk and verified on the device.
> - **R2 — UNBLOCKED, and the next rung.** It was deferred on "no serial console,
>   so a hang after registering C2/C3 cannot be debugged blind". **ramoops works
>   and always did** (see the block below), so a hang is readable from
>   `/var/lib/systemd/pstore/` on the next boot. Serial stays unavailable forever;
>   R2 rests on ramoops alone.
> - **R3 / R4 — BLOCKED, measured.** `freeze` hangs the box and suspend-to-RAM
>   never comes back: the TWL6030 cannot wake s2idle by construction. Everything up
>   to `syscore_suspend()` works — the failure is localised, not universal.
> - ⚠️ **Do not quote 308 exits/s.** That 2026-09-20 reading is contaminated
>   (`nexusqd` had restarted ~2 min earlier, screensaver still animating into the
>   AVR over i2c). **466 exits/s** (§4h) is the last trustworthy figure, and a
>   re-run needs **>300 s of settle** after any daemon restart.

> ## ✅ RESOLVED (2026-09-20) — ramoops was never broken; the crash archive is `/var/lib/systemd/pstore`
>
> `systemd-pstore.service` copies every record out of pstorefs at boot and
> **unlinks it** (`Unlink=yes`), so `/sys/fs/pstore` is empty by design — every
> "pstore is EMPTY" reading, and the two sessions of theory built on them, came
> from the wrong directory. A deliberate `sysrq` panic was captured in full
> (`dmesg-ramoops-0`, 76 kB, panic line + `unwind_backtrace`). Kernel
> **6.18.48-r3** carries `ramoops.mem_type=1`, built as the fix for a bug that did
> not exist: harmless, kept, **unproven**. → CHANGELOG [Unreleased] ·
> `docs/2026-09-20-sleep-states-design.md` §4i · B16 in
> `docs/2026-07-02-boot-error-inventory.md`
> ⚠️ Open (forward-looking): **the diag tooling reads `/sys/fs/pstore`** —
> `nq-healthd` (`pstore` field, `pstore_new` crit), `nq-diag-snapshot` and
> `scripts/device-nexus-diag.sh` therefore report "no crash" forever, HA panel
> included; they must read `/var/lib/systemd/pstore/`. And that directory is on
> the **rootfs**, so a flash wipes the crash history — it belongs in the per-unit
> persist store next to the ssh host keys and BT bonds.

> ## ✅ SHIPPED (2026-09-26, v1.19.0 — kernel 6.18.48-r17 · device r109 · firmware r3 · nexusqd r21 · nexusq-mqtt r7) — both cores asleep, and the WiFi that stopped dropping
>
> Stock's C-state table on by default (C2 = both CPUs OFF, C3 = MPU/CORE
> retention; 86 % of idle in C3 over an 8 h soak, 0 XRUNs in an hour of
> playback), and stock's own BCM4330 WiFi firmware in place of the linux-firmware
> blob that stopped delivering unicast. Cut on the MacBook (full build 69 min, of
> which the kernel 56 min on a host deep in swap). Cutting it found that
> `firmware-google-steelhead` had never been in the OTA set, so the firmware fix
> would have reached flashes only — now listed. Boot image **6 723 584 B** → U-Boot
> headroom **90 KiB**. → CHANGELOG [1.19.0] ·
> `docs/2026-09-20-sleep-states-design.md` ·
> `docs/2026-09-23-wifi-unicast-wedge-firmware.md`
> ⚠️ Open (forward-looking): librespot 0.8.0's re-auth loop after a dealer reset;
> `nq-kernel-ota reconcile` cannot fall back to a staged local apk; healthd's
> `dmesg_err` baseline of 5 and the "crash dump" label on a clean reboot's
> console record (CHANGELOG [1.19.0] Known issues).

> ## ✅ SHIPPED (2026-09-20, v1.18.0 — device r104 · nexusq-control r48 · app 1.22.0+60) — HDMI audio: the output that was never offered
>
> GitHub issue #5. The hardware path had always worked; the app could never show
> HDMI (the row was dropped whenever PA had no sink for the deliberately
> `PULSE_IGNORE`'d card) and HDMI audio needs the HDMI **video** output running,
> which on this appliance it is not. `nq-hdmi` holds it up, `nq-cec` claims a
> logical address and announces us, `outputsChanged` pushes availability. Kernel
> **6.18.48-r2** unchanged. → CHANGELOG [1.18.0] ·
> `docs/2026-09-20-hdmi-audio-the-output-that-was-never-offered.md`
> ⚠️ Open (forward-looking): the Q **cannot wake a sink that has dropped HPD**
> (measured, by forcing the PHY to `TXON` behind the driver — the sink never
> noticed); receivers that keep HPD asserted in standby should answer CEC.

> ## ✅ DONE (dev, 2026-09-19 — device r103 · nexusq-control r46 · nexusq-setupd r5) — the flash that forgot the unit
>
> A per-unit **persist store** on the `cache` partition (p12, ext4 `nq-persist`
> at `/var/lib/nexusq/persist`, which a flash never writes): source toggles, WiFi
> profiles, BT bonds, name, ssh host keys and the site's NTP server survive a
> reflash; `eth-lan`/`eth-direct` moved to `/usr/lib/NetworkManager`;
> `device.json` is a symlink written through by both daemons. 48-check container
> test. Not yet released or OTA-published. → CHANGELOG [Unreleased] ·
> `docs/2026-09-19-the-flash-that-forgot-the-unit.md`
> ⚠️ Open (forward-looking): **Phase 2** — the A/B initramfs takes the unit's
> WiFi/BT MAC from the store and patches the DTB at boot, so one generic
> `boot.img` serves every unit and the flash-time DTB patch
> (`docs/2026-08-28-per-unit-bt-wifi-identity.md`) goes away; the three packages
> must ship together (unversioned depends — pmbootstrap resolves by aport name).

> ## ✅ DONE (v1.17.0, kernel 6.18.48-r2) — the TWL6030 RTC never ran: MSECURE was never driven high · (2026-09-16) the first install nobody here could still perform
>
> Issue #4 (a factory, never-unlocked unit) found two real doc bugs — a locked
> bootloader needs `fastboot oem unlock` + `oem unlock_accept` within **5 s**, and
> the palm gesture was **backwards** (power on untouched, palm when the mute LED
> lights, lift off at red; held >10 s = recovery) — both fixed in INSTALL.md
> §1b/§1d and the README quick start. Its third claim (a baked machine-id) was
> **false**, settled by mounting the published rootfs, and chasing it exposed the
> real defect: the RTC counter never ran. _(This block said "🔴 QUEUED — not
> fixed, stock-parity audit first" on 2026-09-16.)_ The audit (9 MATCH / 1
> MISMATCH) found it on 2026-09-17: the TWL6030 drops every write to its RTC
> block while **MSECURE** is low; stock drives gpio_wk6 high via pad `0x054`,
> our DTS named the signal on pad `0x050`, referenced by nothing. **Fixed in
> kernel 6.18.48-r2** (DTS only), delivered to the Prague Q by kernel OTA and
> autopromoted to slot A the same evening; RTC verified running.
> ⚠️ Open (forward-looking): ~~the r2 apk is **not published** to the OTA repo and
> no release is cut~~ — both done since: v1.17.0 was tagged 2026-09-17 and
> `linux-google-steelhead-6.18.48-r2.apk` is live in the OTA repo (verified on
> `gh-pages` 2026-09-21, alongside device r104 / `nexusq-control` r48 /
> `nexusqd` r20). The cottage Q is still on v1.15.2 (r1 units keep the
> build-epoch clock until they take the kernel OTA); there is no backup cell, so
> a mains unplug still resets the RTC until NTP — `/usr/lib/clock-epoch` stamped
> with the image build date remains the cheap, optional interim for that window.
> Release tooling hardened 2026-09-16: versioned `sha256sums-$VER.txt`, an
> INSTALL.md **body** gate, first-boot-identity gates (machine-id, dbus id,
> random-seed, journal, **ssh host keys**) in the no-secrets preflight.
> → CHANGELOG [Unreleased] ·
> `docs/2026-09-16-out-of-box-unlock-palm-gesture-and-the-rtc-that-never-ticks.md` §4 + addendum

> ## ✅ SHIPPED (2026-09-16, v1.16.0 — kernel 6.18.48-r1 · device r101 · nexusqd r20) — the health monitor that logged in 830 times, and the ring that never idled
>
> One health sweep, six fixes: `nq-healthd` over systemd **varlink** (it had
> opened a PAM login session every 5 min — ~830 of them, a 645 MB journal);
> `nexusqd`'s 0 ms `poll` busy-spin (idle CPU **1.60 % → ~0.05 %**, new
> `nexusled debug`) and the unchanged-`vol` overlay that held the ring for three
> days; two diag tools that reported untruths; `init-ab` progress demoted from
> WARNING + journal capped 1 G → 128 M; `CONFIG_CGROUP_PIDS` + `CONFIG_PSI`.
> Build: crossdirect `argv[0]` fixed at the source, and a failed daemon build now
> fails the pipeline (8 min 4 s full run). Boot image **6 719 488 B** — the
> U-Boot headroom flagged under v1.15.0 is now **92 KB** (v1.17.0, 6 721 536 B). On the Prague Q by
> flash 2026-09-16 (verified in its apk db 2026-09-17).
> ⚠️ Open (forward-looking): the `init-ab` change ships **only by flash** (kernel
> OTA keeps the slot's ramdisk by design); PulseAudio's default *source* is
> `roon_in`, not the active sink's monitor (unconfirmed live); the client that
> spammed `vol` on that boot was never identified; the cottage Q is still on
> v1.15.2 as last recorded. → CHANGELOG [1.16.0]

> ## ✅ SHIPPED (2026-09-05, v1.15.2 — device r93 + nexusq-kernel-ota r5) — six days dark, and the OTA that renamed a unit
>
> The cottage Q sat healthy but linkless for six days: the watchdog's heal
> (`nmcli device disconnect` + a `connect` that failed on an empty scan cache)
> blocked NM autoconnect and the `down` branch did nothing by design. **r93** adds
> a `reconnect` path (NM state 30/120 for `NQ_WIFI_DOWNS`=4 checks → rescan +
> connect). Its first kernel OTA then renamed it to the Prague unit on both radios:
> **kernel-ota r5** carries the booting slot's DTB identity onto the new kernel.
> Cut end to end on the MacBook (first time), which surfaced two more: the fleet
> key had been installed for signing but not for **trust** (`config_apk_keys/`),
> and the release scripts needed bash 4. Both units on r93 + r5 the same evening.
> ✅ Same evening, OTA-only: **`nexusq-control` r36** — a system update that
> upgraded systemd itself left PID 1 unable to start any service (`status=127`,
> silent) until `daemon-reexec`; the restart tail now re-execs first when
> systemd changed, `daemon-reload`s otherwise, then restarts in a fixed order;
> `installSystemUpdate` reports `systemdChanged`. → CHANGELOG [Unreleased].
> ⚠️ Open (forward-looking): **122 TX-wedge heals followed a runtime MAC change**
> — mechanism unknown; the **cause** of the post-systemd-upgrade exec failure is
> measured, not explained (window closed, not understood); kernel apk files carry
> gid 12345 (harmless, fix at the next kernel pkgrel); the pipeline should
> `--force` every OTA aport whose pkgrel changed.
> → CHANGELOG [1.15.2] ·
> `docs/2026-09-05-six-days-dark-and-the-ota-that-renamed-the-cottage.md`

> ## ✅ SHIPPED (2026-09-01, v1.15.1) — the input PulseAudio was moving behind our back
>
> USB audio (and Roon) could go silent while every check passed. Stock
> `module-switch-on-connect` moves existing source-outputs onto each newly
> appeared source, so whichever input came up last stole the other's loopback.
> Fixed with `source_dont_move=true` on both loopbacks (device **r92**); the
> sink-input stays movable, so an input still follows the output the app picks.
> Regression test `pmos/device-google-steelhead/tests/test_loopback_source_pinned.sh`.
> → CHANGELOG [1.15.1] · `docs/2026-09-01-loopback-source-stolen.md`

> ## ✅ SHIPPED (2026-08-31, v1.15.0) — mainline 6.18 LTS, and a build that cross-compiles
>
> Kernel **6.18.48-r0** (was 6.12.12): 46 patches rebased, **44 applied**, 0004
> and 0032 dropped because upstream fixed both. Booted via the kernel-OTA trial
> slot in 48 s with zero dmesg errors and stock VDD_MPU voltages. Everything is
> now cross-compiled — a full build **4080 s → 399 s**.
> ⚠️ Still open, and forward-looking: **the boot image grew ~200 KB** (staged
> 6 709 248 B; 6 719 488 B in v1.16.0 → 94 KB; 6 721 536 B in v1.17.0 → 92 KB; **6 723 584 B in v1.19.0 → 90 KB**), leaving ever less U-Boot headroom — the next LTS bump
> (due ~Nov/Dec 2026) has to be measured against that ceiling before it is
> planned. Ethernet from cold, HDMI, fastboot-over-ssh (0044) and USB-host
> re-probe are **unverified on 6.18**, and the kernel-OTA rollback fix was seen
> failing but not yet seen working.
> → CHANGELOG [1.15.0] ·
> `docs/2026-08-31-kernel-6.18-lts-and-the-rollback-that-disarmed-itself.md`

> ## ✅ SHIPPED (2026-08-24) — parametric 7-band EQ with a live curve
>
> Petr, after using the bass/treble card: *"chtěl bych nějakej lepší equalizer, aby
> byla vidět křivka a bylo tam víc handlů, prostě takovej ten pěknej moderní
> standard"* — plus **presets**, and **on the home screen**. Chosen shape:
> **fully parametric, draggable handles** (freq × gain, Q as a second gesture).
>
> **The hardware allows exactly this.** The TAS5713's main EQ bank is **7 biquads
> per channel** (`CH1/CH2 - Biquad 0..6`); today only two are used (low shelf
> 100 Hz, high shelf 8 kHz), so **five sit idle**. A 7-band parametric EQ fits
> entirely in the amp's DSP — still zero CPU, still post-mix, still every source.
> Measured 2026-08-24: engaging the EQ costs **nothing** (PulseAudio 22.24 % flat
> vs 22.11 % at bass+6/treble+6; the biquad is in the path either way). The only
> cost is the one-off ~300 ms write when a handle is released.
>
> ### Band model (stereo-linked: CH1 mirrored to CH2)
> `{type, freq_hz, gain_db, q, enabled}` per band, 7 bands.
> Defaults: band 0 **lowshelf 80 Hz**, bands 1–5 **peaking** at 200 / 500 / 1250 /
> 3150 / 8000 Hz, band 6 **highshelf 12.5 kHz**. Limits: freq 20 Hz–20 kHz,
> gain ±12 dB, Q 0.3–8. Coefficients stay RBJ at the chain's pinned 48 kHz.
>
> ### Preamp — part of "the modern standard", and a real safety item here
> Seven bands can stack to well past +12 dB and clip. The amp's only gains
> (`Master Volume`, `Speaker Volume`) are the **user's volume** and must not be
> hijacked, so the preamp folds into **band 0's `b` coefficients** — exact and
> free. `getEq` also returns the computed **`headroom_db`** (the summed response's
> peak) so the app can offer one-tap auto-preamp. ⚠️ 3.23 is bounded to ±4.0, so
> `_eq_pack` must gain a **range refusal** alongside its existing stability
> refusal — a coefficient that would wrap is worse than a filter that is declined.
>
> ### Protocol §14 v2 — extend, do not break
> `getEq` → `{bands[], preamp_db, headroom_db, max_bands, supported}` **and still
> `bass_db`/`treble_db`** derived from bands 0/6, so the shipped **1.14.0** app
> keeps working. `setEq` accepts either shape. New `listEqPresets`; applying a
> preset is just `setEq` with its bands, so there is one write path, not two.
>
> ### App
> Custom-painted curve (log-f 20 Hz–20 kHz × ±12 dB) with the summed magnitude
> response, 7 draggable handles, Q gesture, headroom readout, preset chips. Full
> editor in **Settings → Sound**; a compact read-only-ish card **on the home
> screen**. The response math is already unit-tested on the device side — port the
> same formulas so the drawn curve cannot disagree with what the amp does.
>
> ### Delivered
> `nexusq-control` **r32** (7 bands, preamp, presets, §14 v2, 32 tests) and app
> **1.15.3+39** (curve, 7 draggable handles, preset chips, preamp + auto,
> home-screen placement, 45 tests). Verified on the hardware by reading the
> coefficients back off the amp: a low-shelf −6 / +8 dB peak at 900 Hz / −5 dB dip
> at 3.8 kHz curve measured **within 0.25 dB everywhere**, auto-preamp cancelled
> the peak to −0.00 dB, both channels identical, Flat returned 14/14 unity.
>
> ### Three UI faults after the first release — and why the tests missed them
> Petr hit all three; each had a test that was already green.
> 1. **The curve could not be dragged, the page scrolled instead.** A `pan`
>    recognizer accepts after `kPanSlop` (36 px) but a scrollable's vertical drag
>    after `kTouchSlop` (18 px), so the scroll wins fairly. Overriding
>    `rejectGesture` to accept does **not** take the gesture back — the arena has
>    already awarded it, so BOTH ran and everything moved twice. Fixed by
>    competing on equal terms: vertical + horizontal drag recognizers, inner ones
>    accept first. *The drag test's host was a scroll view with nothing tall
>    enough to scroll, so it never entered the arena and tested nothing.*
> 2. **"EQ unavailable: not connected" on a cold start** — the card loads in
>    `initState`, before the link is up, and reported that as an EQ fault.
> 3. **Dead after the first drag.** A real `setEq` is ~300 ms (14 I2C writes) and
>    the card both disabled itself and dropped anything arriving during it.
>    *The fake client replied instantly, so the "sending" state never existed in
>    tests.* Fixed by staying live and queueing the newest write.
>
> **The standing lesson, learned twice in one day:** a test you have not watched
> fail is not a safety net. Every fix above was kept only after reverting the
> code and confirming the test goes red.
>
> ### ⛔ Rejected: writing only the bands that changed
> A single-band drag rewrites all 14 registers (~300 ms) where ~2 would do (~40 ms).
> **Petr, 2026-08-24: "to nemusí být okamžité, ať to zbytečně nezatěžujeme."**
> The write queue already makes the UI feel fine, and skipping registers means the
> daemon must track what the amp last received — new state that goes wrong the
> moment anything else writes a coefficient (`i2cset`, a second client, a recovery).
> Do not implement this without a reason better than latency nobody is waiting on.

> ## ✅ FIXED (2026-08-24) — Hardware EQ (GitHub issue #2): write path repaired in kernel r50
>
> **Deployed and unusable.** Kernel r49 exposes the 14 biquad controls and
> `getEq` reports `supported: true`, but **every write through them puts
> `0xFFFFFFFF` into the amp's coefficient RAM regardless of the value asked for** —
> confirmed on the I2C wire with ftrace, not inferred.
>
> Cause: mainline's `tas571x_coefficient_info()` sets the control max to
> `0xffffffff`, and ALSA carries bounds in a `long` — **32-bit on armv7**, so the
> max becomes **−1** and every write clamps to `0xFFFFFFFF`. An upstream bug that
> cannot appear on 64-bit. `amixer cget` shows it plainly: `min=0,max=-1`.
>
> ⚠️ The amp **keeps its coefficients across a warm reboot** — `systemctl reboot`
> does not power-cycle the TAS5713 — so garbage stays loaded until overwritten.
> All 14 biquads have been restored to unity with `i2cset -f` and verified.
> `/etc/nexusq/eq.json` is back to flat, which is what stops
> `eq_restore_thread` re-applying it at boot.
>
> **✅ Fixed by patch 0046, shipped as kernel r50** (deployed, auto-promoted).
> `amixer cget` now reports `max=67108863` instead of `max=-1`. Verified twice:
> on the wire (`[29-00-80-00-00-…]` for unity, and `1000,2000,3000,4000,5000`
> landing byte-exact) and by evaluating the coefficients read back **off the amp**
> as a transfer function — **+3.00 dB @ 20 Hz** for bass +3, half the gain exactly
> at the 100 Hz / 8 kHz design frequencies, independent bands, flat = true unity.
> Full record: `docs/2026-08-24-eq-biquad-write-broken.md`.
>
> **✅ COMPLETE 2026-08-24.** App **1.14.0+35** built (23/23 tests, EQ verified
> present in the binary), released as `app-v1.14.0`, and the OTA manifest points at
> it — Petr updated over OTA, tried the sliders and confirmed: *"testoval jsem to a
> funguje to výborně."* Issue #2 is done end to end: request → hardware EQ in the
> amp's DSP → kernel r50 → app → heard and approved.
>
> ## 🎯 ORIGINAL PLAN (2026-08-23) — Hardware EQ (GitHub issue #2)
>
> **Request:** issue #2 (terierbread360) asks for an EQ in the app — mainly a
> bass control (their Q drives a JBL Partybox donor speaker). Petr's call:
> best possible quality ⇒ **hardware EQ in the TAS5713**, no software DSP.
>
> **Why hardware:** the TAS5713 has **22 programmable biquads** (the main
> per-channel EQ bank = 7+7 biquads at I2C regs `0x29–0x2F`/`0x30–0x36`,
> coefficients in 3.23 fixed point) plus a programmable 2-band DRC. Filtering
> happens in the amp die, **post-mix**: one EQ applies to every source
> (Spotify/AirPlay/Roon/USB) at once, zero CPU, zero added latency, and the
> chain before the amp stays bit-exact. A PA-based EQ would reopen exactly the
> CPU/latency box the alsaloop work closed. Sample rate is a non-issue: the
> whole sink chain is **pinned to 48 kHz** (`50-nexusq-48k.conf`,
> default+alternate rate, avoid-resampling=false) — coefficients are computed
> for fs=48000, with the sink rate asserted at apply time.
>
> **Plan (bottom-up):**
> 1. **Kernel — patch 0045**: mainline `tas571x` already has the full biquad
>    control plumbing — TAS5707 exposes `CH1/CH2 - Biquad 0–6` ALSA integer
>    array controls at the **same addresses the 5713 uses**. Our `tas5713_chip`
>    (patch 0001) points at `tas5711_controls` (volume-only); give it its own
>    controls array = volume/mute + the 14 `BIQUAD_COEFS`, and make sure the
>    regmap config treats the biquad regs like tas5707's does. Bump kernel
>    pkgrel. `CONFIG_SND_SOC_TAS571X=m` ⇒ the change ships in the kernel apk's
>    `/lib/modules` — **`nq-kernel-ota` installs modules too** (nq-kernel-ota
>    lines 220–226), so delivery is the normal health-gated kernel OTA; a dev
>    shortcut is a direct `.ko` swap (same KERNELRELEASE) + reboot.
> 2. **Device — `nexusq-control` §14 `getEq`/`setEq`**: two user knobs first,
>    `bass_db` / `treble_db` (±12 dB, low-shelf ~100 Hz / high-shelf ~8 kHz,
>    RBJ cookbook → 3.23 two's complement), written identically to both
>    channels via `amixer -c NexusQSpeaker cset 'CHx - Biquad 0/1'`; unused
>    biquads stay pass-through. Persist to `/etc/nexusq/eq.json`, re-apply at
>    control start (after the codec probes) and on every set; `getEq` returns
>    the dB values + whether the kernel exposes the controls (feature-detect →
>    the app can grey the UI on an old kernel). Unit tests in the control suite.
> 3. **App**: EQ card (bass/treble sliders + Flat reset) driven by §14, hidden
>    when the device reports no EQ support. Own version track, **release only
>    after Petr's approval** (self-installs on his phone).
> 4. **Later (phase 2, not now):** DRC as speaker protection / loudness,
>    presets, per-source EQ memory if ever wanted.
>
> **Status 2026-08-24:** the sequencing constraint is lifted — the overnight
> USB-idle study is fetched and analysed
> (`docs/2026-08-24-usb-audio-idle-cost.md`). Remaining: deploy (kernel OTA +
> control apk OTA), then a **low-volume** listening check (≤1–2 %, no risky
> speaker tests) before handing the sliders to Petr. That same session should
> carry the `down_threshold=60` listening test — one check, both changes.

> ## 🎧 IN PROGRESS (2026-08-24) — PulseAudio burns ~25 % of a core on silence
>
> **Where we are:** `down_threshold=60` fixed the *power* (6.03× → 1.07×, 84 →
> 68 °C, live on the device). What it did NOT fix is that the box still *does*
> ~25 % of a core of work for a stream of digital silence. Petr: "to že se pořád
> počítá ticho není úplně dobrej stav."
>
> **The one number that frames everything:** `alsaloop` moves the same 48 kHz
> stereo stream one hop for **23 cycles/sample**; PulseAudio's sink thread costs
> **664**. ~30× for the same job, so this is not "audio is expensive".
> Full measurements: `docs/2026-08-24-usb-audio-idle-cost.md` § Follow-up.
>
> **Ground rules for this whole sequence:**
> - **Everything below is measured on SILENCE**, so a badly-chosen resampler or
>   latency cannot damage anything. Only the *final* config needs Petr's listening
>   test. That is what makes it safe to be aggressive with the experiments.
> - **One change at a time, measured before and after.** Two wrong guesses were
>   already made on this problem by reasoning instead of measuring (`tsched=0` as
>   a "leftover"; PA "restart-looping"). Do not repeat that.
> - Baseline to compare against, per PA thread @ 350 MHz, USB Audio live, ring
>   blanked: **sink 17.80 %, aloop source 4.47 %, PA main 3.67 %, alsaloop 0.63 %**;
>   sink does **200 wakeups/s** and **664 cycles/sample**; period 1200 frames
>   (25 ms), buffer 4800, `default-fragments=4 × 25 ms`, `resample-method=auto`,
>   `tsched=0`, everything pinned to 48 kHz.
>
> ### Step 1 — get a profiler ✅ DONE 2026-08-24
> The kernel already had `CONFIG_PERF_EVENTS`; only userspace was missing.
> `apk add perf` → **perf 7.1.5-r0** from `edge/main`, 3 packages
> (`libtraceevent`, `libtraceevent-plugins`, `perf`), no upgrades, no conflicts.
> Works against our 6.12.12 kernel. ⚠️ Installed **live only** — a reflash wipes
> it; add it to the image if profiling becomes routine.
>
> ### Step 2 — split the 17.80 % ✅ DONE 2026-08-24 — it is the RESAMPLER
> `perf record -t <sink tid> -F 499` for 45 s, 7791 samples:
>
> | DSO | share of the sink thread |
> |---|---|
> | **`libspeexdsp`** | **58.86 %** |
> | `libpulsecommon` | 14.01 % |
> | `libpulsecore` | 11.39 % |
> | `[kernel]` + `[snd_pcm]` | 10.46 % |
> | everything else | ~5 % |
>
> **≈10.5 % of a core is the speex resampler alone**, converting 48000 → 48003 to
> track drift between snd-aloop and the amp. `resample-method = auto` →
> `speex-float-1`.
>
> ### Step 2b — resampler NEON build ✅ DONE 2026-08-24 — shipped, 1.34–2.86x, but NOT the answer
> Confirmed two independent ways, not inferred:
> - ELF attributes of `libspeexdsp.so.1.5.2`: `Tag_FP_arch: VFPv3-D16` and
>   **no `Tag_Advanced_SIMD_arch` tag at all**.
> - Disassembly of the hot loop (0x5868–0x58ea): scalar `s`-registers only
>   (`vmov s14`, `vcvt.f32.u32`, `vdiv.f32`) — no NEON `q`-register SIMD.
>
> That is Alpine's doing, not a bug: the `armv7` target is built for the common
> denominator VFPv3-D16, because some ARMv7 parts have no NEON. **The OMAP4460
> does** (`Features: … neon vfpv3`), and **we build our own image**, so this is
> ours to fix. speexdsp ships NEON inner-product paths (`resample_neon.h`) that
> only compile when the build enables NEON.
>
> **The `speex-fixed-1` A/B was investigated and dropped — it would be a regression.**
> `libspeexdsp` here is a **float build** (the hot loop runs `vmla.f32`/`vmul.f32`
> on scalar `s`-registers; a FIXED_POINT build would use integer `smull`/`smlal`).
> In a float build, `speex_resampler_process_int` — which is what PA's
> `speex-fixed-N` calls — converts int16→float **internally and scalar**, instead
> of letting `libpulsecommon`'s NEON `pa_sconv` do it. It moves work from
> vectorised code into scalar code. Not worth three PA restarts to prove a
> negative. Also note `module-loopback` has **no `resample_method` argument** — the
> method is daemon-global, so any A/B costs a full PA restart.
>
> **So the fix is the NEON rebuild, and it is the only item here.** Rebuild
> `speexdsp` with NEON in a `pmos/speexdsp/` overlay: same math, vectorised, no
> quality trade-off, and it speeds up **real** playback too (Spotify is 44.1 kHz
> and hits this resampler on every track). speexdsp ships NEON inner-product
> paths that only compile when the build enables them.
> **Done:** `pmos/speexdsp/APKBUILD` (`1.2.1-r100`, `--enable-neon`), wired into
> `docker-build.sh` validation + the pmaports copy + the dos2unix sweep + a new
> **Phase 7c6** that must run before Phase 8, the OTA publish set (that list moved
> out of `publish-ota-repo.sh` into `pmos/ota-packages.list` on 2026-08-30, so the
> release parity gate reads the same set), and a **Phase 10 SHIP CHECK** that reports whether the rootfs
> actually got our `-r100` or fell back to Alpine's `-r2`. Two build gates stop a
> silently-scalar rebuild: `#define USE_NEON` in `config.h`, and
> `Tag_Advanced_SIMD_arch` on the linked `.so`.
>
> ⚠️ `pkgrel=100` is a version pin so apk prefers ours. **It only holds while
> `pkgver` matches — an upstream `pkgver` bump makes Alpine's win again and we
> silently lose NEON.** Re-base the aport on any upstream bump.
>
> **Measured and deployed** (`speexdsp-1.2.1-r100` live on the device, published):
>
> | ratio | Alpine r2 | ours | speed-up |
> |---|---|---|---|
> | 48000 → 48003 (USB drift) | 2657 ns | 1898 ns | **1.40×** |
> | 48000 → 48000 (1:1) | 1368 ns | 478 ns | **2.86×** |
> | 44100 → 48000 (Spotify) | 2820 ns | 2105 ns | **1.34×** |
>
> Faster in every ratio that occurs here. But **this does not solve the problem
> Step 6 exists for** — a 1.4× cheaper resampler still resamples silence forever.
> Treat it as a win for real playback (every Spotify track) that happens to shave
> the idle case too.
>
> **Two measurement traps this burned, both now fixed in the tooling:**
> 1. **Never measure a resampler change in situ.** `module-loopback`'s rate
>    controller wanders between exactly 48000 and ~48003 Hz, and those ratios take
>    different code paths — so two PA samples minutes apart compare different
>    workloads. Use `scripts/diag/bench-speex-resampler.py`.
> 2. **Pin the CPU frequency, or the governor invents your result.** Three
>    unpinned runs of the same comparison gave 0.75×, 0.95× and 1.26× — the first
>    briefly "proved" the NEON build was a regression, and that near-wrong
>    conclusion nearly got the package reverted. Pinned at 350 MHz, repeats agree
>    to ~1.5 %. The tool now pins and restores automatically.
>
> Rejected on the same rig: **r101** (NEON via `CFLAGS` without `--enable-neon`) —
> 0.99× / 2.15× / 0.98×, i.e. no better than stock except at 1:1. `--enable-neon`'s
> `-O3 -march=armv7-a` is what carries the non-NEON interpolate path. Deleted from
> the build volumes so a later publish cannot pick it up as "newest".
>
> ⛔ **Do NOT lower the resampler quality** (`speex-float-0`). `resample-method`
> is global, so it would degrade Spotify's 44.1 → 48 conversion — audible on real
> music — to save CPU on silence. Wrong trade.
>
> ### Step 3 — chase the 5× wakeups ⬜
> The sink wakes **200×/s** where a 25 ms period needs **40**. With `tsched=0` the
> extra wakeups should be `module-loopback` pushing ~5 ms chunks plus rewinds.
> Levers to test: an explicit `latency_msec` on the loopback (the journal shows it
> losing the argument — `Cannot set requested sink latency of 40.00 ms, adjusting
> to 100.00 ms`, and `Configured latency of 120.00 ms is smaller than minimum
> latency`), and `default-fragment-size-msec`. Also check the odd **96000-frame
> period** on the snd-aloop capture side — a 2 s period there looks wrong.
> **Done when:** wakeups/s explained, and reduced or proven irreducible.
>
> ### Step 4 — listening test ✅ PASSED 2026-08-24 (Petr) — for the governor + NEON, NOT the EQ
> **Petr ran it and passed it** — "za mě dobrý". It covers what is live in the
> audio path: **`down_threshold=60`** and the **NEON resampler**. Backed by data
> from the same window: **94.28 % @ 350 MHz**, die **67 °C**, **777 governor
> transitions (0.37/s)** — so the clock really was moving up and down during
> playback, not sitting still — and **zero xrun/underrun/dropout** in dmesg and
> journal. ⛔ It does **NOT** cover the hardware EQ, which is broken and was
> deliberately excluded.
> **Do NOT touch `tsched=0`** as part of this — it is a deliberate fix for the
> periodic playback crackle on this OMAP4 (`device-google-steelhead.trigger`),
> not a leftover. It only moves if a listening test says so, on its own.
>
> ### Step 5 — deploy nexusqd r14 ⬜
> Independent of everything above, already built, worth **−5.24 % of a core**
> (of which two thirds is nexusqd's socket chatter with PA, not audio). Gates the
> LED render tap on silence instead of on "a sink-input exists".
>
> ### Step 6 — stop computing silence at all ✅ SHIPPED 2026-08-25 (device r82)
> Detect that the UAC2 stream carries nothing worth playing and cork or tear down
> the loopback, so the loaded `module-suspend-on-idle` can finally suspend the sink
> **and the amp powers down**. Worth ~20 % of a core plus the amp's own draw, and
> it is the only step that addresses Petr's actual objection — that the work
> happens at all. ⚠️ Delicate: must not clip the start of real audio; this is the
> path that took r65→r70 to stabilise.
>
> **Measured end to end 2026-08-25 on the live device, box genuinely idle. The
> design below is determined by data, not assumed:**
>
> ⚠️ **Correction to the 2026-08-24 note that briefly stood here.** It claimed
> "digital silence does not exist here — peak 541, 96.5 % of samples non-zero".
> That capture was taken while **Petr was playing music**; it measured his
> content, not the idle floor. Re-measured with the source genuinely idle:
> **960 000 samples, every one exactly 0, one distinct value in the whole
> record.** The step's original assumption was right. This matters a lot — an
> exact-zero test needs **no threshold**, so it can never mistake a quiet passage
> for silence, and calibration disappears from the problem.
>
> **1. Idle really is exact digital silence.** `parec` on `usb_in`, 10 s, box
> idle: peak 0, rms 0, 0/960 000 non-zero. Detection is a zero-test, not a level
> gate.
>
> **2. The host never closes the stream.** The gadget capture advances 96 432
> frames per 2 s and its `hw_ptr` covers the entire uptime, so the box streams
> from boot to forever. UAC2 altsetting-0 detection — where the host itself would
> declare "not playing" — is therefore unavailable. Worth re-testing against a
> different source before ruling it out permanently.
>
> **3. What it costs, and what each remedy recovers** (60 s / 45 s arms, per
> process, box idle throughout):
>
> | state | pulseaudio | nexusqd | alsaloop | total | amp sink | resume |
> |---|---|---|---|---|---|---|
> | today's idle | 27.17 % | 1.15 % | 0.52 % | **28.83 %** | RUNNING | — |
> | unload `module-loopback` | 0.02 % | 0.07 % | 0.32 % | **0.40 %** | SUSPENDED | module rebuild |
> | `suspend-sink` only | 9.11 % | 1.20 % | 0.51 % | **10.82 %** | SUSPENDED | 0 ms |
> | **`suspend-source` + `suspend-sink`** | 0.02 % | 0.04 % | 0.33 % | **0.40 %** | SUSPENDED | **0 ms** |
>
> Percentages are of ONE core. So the idle cost is **28.8 %**, above the ~20 %
> this step was written around, and PulseAudio's resampler is essentially all of
> it. Suspending the sink alone is not enough: the loopback keeps pulling and
> resampling into a suspended sink, wasting 9 %.
>
> **4. ✅ The lever, decided.** Suspending the **source and the sink together**
> gives the full 72× saving *and* returns in 0 ms, with every module left loaded —
> no teardown, no rebuild, and none of the volume/mute restoration the service
> needs after a fresh `module-loopback` load. `module-suspend-on-idle` is loaded
> and works here (SPDIF sits SUSPENDED as proof). `alsaloop` keeps running at
> 0.33 %, which is wanted: the gadget stays drained and the aloop ring stays fresh
> for an instant restart. (A `module-loopback` reload also measured 0 ms, but
> suspend/resume avoids rebuilding state at all.)
>
> ### The design that follows
>
> Sleep on N seconds of exact zeros → `pactl suspend-source usb_in 1` +
> `suspend-sink <tas5713> 1`. Wake on the first non-zero sample → the same two
> calls with `0`.
>
> **The open problem is WHO WATCHES, and it is asymmetric.** Going to sleep may be
> lazy and conservative; waking must beat the ~80 ms the aloop ring holds, or the
> front of the track is lost.
>
> - ⛔ **nexusqd cannot do the wake half.** Its visualizer tap is an `arecord` on
>   the active sink's **monitor** (`nexusqd.c:45`) — downstream of the sink, so a
>   suspended sink produces nothing to watch. It already has a silence gate
>   (`AGC_NOISE_FLOOR`) and an r13 sink-input gate, and it is worth reusing for the
>   sleep half, but it is structurally blind to the return of audio.
> - ⛔ A `parec` watcher on `usb_in` cannot watch while asleep either: connecting a
>   stream to a suspended PA source **resumes it**, undoing the sleep.
> - ✅ **While asleep the aloop capture is free** — PA has closed
>   `hw:Loopback,1,0` — so a watcher can own it directly, read, and on the first
>   non-zero close it and un-suspend. Resume is 0 ms and the ring covers ~80 ms,
>   so nothing should be clipped.
>
> So: a small two-mode watcher — `parec` on `usb_in` (or nexusqd's existing
> verdict) while awake, direct ALSA on `hw:Loopback,1,0` while asleep. Asleep it
> costs about what alsaloop costs; call it ~0.7 % all-in against today's 28.8 %.
>
> **Still to prove when it is built:** that the first note of a track is not
> clipped (record the sink monitor across a wake and compare against the source),
> and that repeated sleep/wake cycles do not drift the resampler or leak modules.
> Not yet measured: whether the amp's own power draw actually falls — the sink
> suspends, but the TAS5713 `Speaker` mixer still read `[on]`, so the analogue
> stage may still be biased. Check the codec's bias level, not just the PCM state.
>
> ### Step 6 — what shipped, and what it measured
>
> `nq-uac2-silence`, spawned and reaped by `nexusq-uac2-in` (device **r82**).
> Silence for 10 s → `suspend-source usb_in`; first non-zero frame → resume.
>
> | | before | after |
> |---|---|---|
> | idle CPU | **28.83 %** of a core | **3.13 %** |
> | relative dynamic power | 1.26× | **1.09×** |
> | PulseAudio alone | 27.17 % | 0.11 % |
> | wake turnaround | — | **1 ms** |
>
> **Never the sink, only the source.** `suspend-sink` is a sticky *user* suspend:
> with it set, a `paplay` stream created a sink-input and the sink still read
> SUSPENDED — the audio went nowhere. Measured, so Spotify/AirPlay/Roon would have
> been silently broken. Suspending only the source lets `module-suspend-on-idle`
> take the sink down by itself, and any other player brings it straight back
> (verified: SUSPENDED → IDLE the moment a second stream appeared).
>
> **The wake latency was 135 ms and is now 1 ms**, and neither number came from
> where it looked. Shortening the ALSA period changed nothing — 512, 1024 and 2048
> frames all measured the same. The 135 ms was **65 ms of waiting for a polite
> SIGTERM to `arecord`** (which must let go of the aloop before PA can reopen it)
> plus **70 ms of forking `pactl`** — the same `pactl` that round-trips in 0 ms
> from a shell, because the cost is forking a Python interpreter on an OMAP4 at
> 350 MHz, not PulseAudio. Fixed with SIGKILL (the readers are pure data pumps)
> and a persistent connection to PA's CLI socket, which `nexusq-uac2-in` now loads
> and owns. Instrument before optimising: the period was the obvious suspect and
> was innocent three times over.
>
> **Verified**: a full sleep → wake → sleep cycle with a 14 s-silence-then-tone
> feed into the same aloop the watcher reads, logged with timings; the real
> service sleeping on the real chain; one `alsaloop`, one source module, one
> loopback module after repeated restarts (no stacking, no leaks).
>
> ✅ **The "remaining prize" turned out not to exist — it was a measurement
> artifact, and correcting it is the main finding of 2026-08-25.** The claim that
> nexusqd's visualiser tap holds the amplifier awake (sink stuck at IDLE, 1.60 %
> of a core) came from a reading taken **45 s after a service restart**. After a
> restart nexusqd animates the breathing screensaver and commits frames to the
> AVR at ~1.4 % of a core; at ~300 s the static-screensaver memcmp gate
> suppresses the writes and it settles to ~0.07 %. Sliced by the minute:
> `1.42, 1.43, 1.22, 0.08, 0.07, 0.07, 0.07`. In steady state the sink reads
> **SUSPENDED** and nexusqd costs **0.10 %** — there was nothing left to fix.
>
> A gate change was built on that artifact anyway (count only UNCORKED
> sink-inputs — a corked input is not feeding the sink, so it should not hold the
> tap open), shipped as nexusqd **r15**, and then judged a regression because a
> settled nexusqd (0.08 %) was compared against a freshly restarted one (1.38 %).
> **The same trap, in reverse**, so the revert (r16) was itself unfounded. The
> change is back in as **r17** — it was never disproved, only its benefit, and
> the streaming "Corked: no" counter carries good tests (six of them, both
> mutations watched failing).
>
> ✅ **Overnight passive measurement, 2026-08-25 23:35 → 06:45 (25 224 s), everything
> settled, source idle throughout** (`ARM_S=25200 SETTLE_S=600`, arm
> `overnight_r17:-:-:-:-:-:-:-` — every knob a dash, so it changed nothing and
> only snapshotted). Raw snaps: `/var/log/nq-opp-study2-r17` on the device.
>
> | | |
> |---|---|
> | 350 MHz residency | **97.57 %** |
> | relative dynamic power | **1.08×** a locked-350 floor — *below* the published 2026-08-19 idle baseline of **1.16×**, and that baseline was plain idle with no USB audio at all |
> | `nexusq-uac2-in` cgroup | **2.158 %** of one core (alsaloop + watcher + its arecord) |
> | `nexusqd` cgroup | **0.148 %** — settled; it was never the problem |
> | governor transitions | 4848 (0.19/s), mean 350 MHz visit 15.6 s |
> | die temp at end | **56.2 °C** |
>
> Source and sink read SUSPENDED for the whole window and the watcher logged no
> transitions, because nothing played. No crashes, no module or process leaks.
>
> **r17 vs r16 is indistinguishable at this resolution.** The settled r16 spot
> reading was ~2.02 % of a core; overnight r17 is ~2.31 % counting nexusqd and PA
> — different windows, so neither is evidence of a difference. That is exactly
> what "the sink already suspends without the change" predicts. r17 is harmless
> and better-reasoned, but its benefit remains unproven; do not claim one.
>
> ### ⬜ NEXT, and it is bigger than anything left above: the USB gadget IRQ floor
>
> With **everything asleep**, `musb-hdrc` fires **~2000 interrupts per second**,
> continuously — two lines at exactly 1000.00/s each, 25.2 million apiece across
> the window, and re-confirmed live at **2006 IRQ/s**. That is the host's
> isochronous stream being serviced once per USB frame whether it carries audio
> or digital silence, which follows directly from the host never closing the
> stream.
>
> The consequences are visible in the same capture and they are large:
>
> * **38 % of all busy CPU is outside every cgroup** (IRQ/softirq/kthreads) —
>   **2.957 % of a core**, MORE than the entire USB-audio service we spent this
>   work shrinking.
> * **cpu0 reaches idle only 32.6 % of the time, mean 297 µs per idle spell**,
>   against cpu1 at **94 % / 833 µs**. Woken roughly every 500 µs, cpu0 can never
>   descend into deep idle at all.
>
> Nothing in PulseAudio, nexusqd or the watcher can touch this — it is below
> userspace. Worth investigating: whether the UAC2 gadget can be told to stop
> servicing the stream (or the UDC suspended) while the watcher knows the audio
> is silent, without the host seeing the device disappear. Measure the actual
> power delta first: 2000 IRQ/s on an OMAP4 may cost more in lost deep-idle
> residency than in CPU time, and the CPU time alone is already 2.96 %.
>
> #### Investigated 2026-08-26 — the lever exists but the kernel forbids it
>
> * **What the two lines are.** OMAP4's musb node carries `interrupt-names =
>   "mc", "dma"`, so it is one endpoint interrupt plus one DMA-completion
>   interrupt **per ISO packet**. Neither is redundant; dropping to PIO would move
>   the copying into interrupt context, which is worse. There is no free 50 %.
> * **RNDIS and ACM contribute nothing** — `usb0` showed zero packets in both
>   directions across the whole window. It is all the audio endpoint.
> * **The interval is a parameter.** `c_hs_bint` (configfs) sets the ISO service
>   interval; ours is `0` = auto, and auto walks bInterval from 4 down to 1 taking
>   the largest that fits, so it lands on 4 = 1 ms = the 1000/s we measure. Our
>   `nexusq-usb-gadget.sh` never sets it.
> * **The arithmetic says there is room.** For 2ch × 16-bit × 48 kHz async with
>   `fb_max=5`, `get_max_bw_for_bint()` gives 196 B at bInterval 4 (1 ms), 388 B
>   at 5 (2 ms), **772 B at 6 (4 ms)** — all under the 1024 B high-speed ISO
>   limit — and 1544 B at 7, which does not fit. So **bInterval 6 is the ceiling,
>   and it would cut USB interrupts 4×**, 2000/s → 500/s.
> * ⛔ **The kernel refuses it anyway.** Tried on the device; the gadget would not
>   bind: `Error: incorrect capture HS/SS bInterval (1-4: fixed, 0: auto)`. It is
>   a bare range check in `afunc_validate_opts()` (`f_uac2.c:1011`) with no
>   bandwidth reasoning behind it — the real bandwidth guard is separate and
>   already clamps anything that does not fit. Reverted cleanly; the device came
>   back with `usb0` re-addressed, one source module, one loopback, both asleep.
> * 💡 Also learned: configfs refuses to change a function's attributes while it
>   is **linked into a config** (`Resource busy`) — unbinding the UDC is not
>   enough, the symlink has to come out first.
>
> #### ⛔ TRIED AND CLOSED 2026-08-26 — the interval cannot be lengthened on this SoC
>
> Kernel patch **0047** lifts f_uac2's own 1-4 cap and works: `c_hs_bint = 6` is
> accepted, and it shipped as **6.12.12-r51** (trial-booted, healthy,
> auto-promoted). The gadget then would not come up:
>
> ```
> configfs-gadget.g1 gadget.0: usb_ep_enable failed for out_ep (-22)
> ```
>
> **The ceiling is not the USB spec's 1024 B — it is musb's per-endpoint FIFO,
> 512 B in the default config.** `musb_gadget_enable()` checks
> `if (tmp > hw_ep->max_packet_sz_rx)` → *"packet size beyond hardware FIFO
> size"* → `-EINVAL`. My arithmetic checked the spec ceiling and never the
> hardware's, which is the whole mistake in one line.
>
> | bInterval | packet | result on the device |
> |---|---|---|
> | 4 (1 ms) | 196 B | works; what auto picks |
> | 5 (2 ms) | 388 B | fits the FIFO, endpoint enables — but the stream collapses to ~3000 of 48 000 frames/s |
> | 6 (4 ms) | 772 B | > 512 B, refused outright |
>
> So even the size that fits does not work. **1 ms is forced, and ~2000 IRQ/s
> with it.** Both attempts reverted cleanly and the host resumed streaming
> immediately each time.
>
> ⚠️ **Only bInterval 6 is fully explained.** The FIFO check accounts for it
> exactly. bInterval 5 was *observed* to break — 3016 of 48 000 frames/s, with no
> `usb_ep_enable` failure in dmesg — but not root-caused; "musb cannot schedule an
> ISO interval longer than one frame" is an inference, not a measurement. Two
> loose threads for anyone who revisits: musb's FIFO table is a platform
> `fifo_cfg` and could in principle give that endpoint more than the default
> 512 B, and at bInterval 6 the HOST reported `Data packet interval: 125 us`,
> which is bInterval 1 and not what we asked for — so the descriptor the host
> actually read may not have carried the value f_uac2 was given. Neither was
> chased, because by then the change was being reverted.
>
> ✅ **Resolved 2026-09-29 — bInterval 5 breaks on the HOST, not in musb.** The
> inference above was wrong. Linux's `snd-usb-audio` (the TV box's Android
> kernel, and any Linux host) accepts a high-speed data interval of bInterval
> 1-4 only: `snd_usb_parse_datainterval()` (sound/usb/helper.c) returns 0 for
> anything else, which is also why it printed `Data packet interval: 125 us`
> (`125 * (1 << datainterval)`, sound/usb/proc.c). The host then sizes every
> packet for 125 µs — 6 frames at 48 kHz — while the endpoint delivers one
> packet per 2 ms: 500 × 6 = **3000 frames/s**, the number measured. So the
> 1 ms interval is the floor any Linux or Android host imposes on a
> high-speed UAC2 device, and upstream f_uac2's own 1-4 cap mirrors it. No
> change on the Q can lengthen it. What is left on the Q's side is how many
> times it wakes per packet: musb's Inventra DMA runs RX in mode 0, an
> endpoint IRQ and then a DMA IRQ per packet (drivers/usb/musb/musb_gadget.c,
> `rxstate()`); mode 1 batches only fixed-size bulk transfers. With a packet
> every 1 ms, C3 (target residency 1100 µs) stays out of reach either way.
>
> ✅ **Done 2026-09-30 — the Q stops taking the packets instead.** Kernel patch
> **0059** (6.18.48-r18) makes u_audio doze after 5 s of exact zeros: no
> requests queued, so musb drops the host's packets without interrupting; the
> capture gets synthesized zeros; a 50 ms probe wakes it on the first sound.
> Prague Q with the TV as host: 2008 → 101 musb interrupts/s, C3 14.6 % →
> 56.5 % of idle; Petr heard the sound start cleanly. `docs/2026-09-30-usb-audio-doze.md`.
>
> 🚨 **A landmine this created, and the lesson in it.** r83 shipped a gadget
> script that *set* bInterval 6 at every boot. On the old kernel that write was
> refused and fell back to auto — which is why it looked safe to ship in either
> order — but on r51 the kernel ACCEPTS it and the endpoint then fails to enable,
> so **USB audio would have been dead after every reboot**. Defused on the device
> within a minute and removed properly in **r84**. The graceful fallback was
> designed for the wrong failure: it handled "the kernel says no" and not "the
> kernel says yes and the hardware says no".
>
> **State: fully reverted, on the device and in the tree.** Patch 0047 is deleted
> and the kernel is back to stock behaviour as **6.12.12-r52** — verified in the
> artifact (`usb_f_uac2.ko` carries `1-4: fixed` again and `1-6` not at all),
> trial-booted in 40 s, auto-promoted, both slots matching. Device **r84** no
> longer sets the interval and carries the measurement table above as a comment
> so nobody retries it. After the reboot: all services active, `c_hs_bint` back
> to auto, host streaming 48 272 frames/s, source and sink SUSPENDED, and **zero**
> `usb_ep_enable` failures.
>
> **What is left, if anything:** the only remaining way to stop the interrupts is
> for the HOST to stop streaming. `dumpsys audio` shows `usb_device(4000)` as the
> active output for every stream and the Amlogic HAL never enters standby, so the
> streaming interface sits in altsetting 1 permanently. That is a change to Petr's
> TV box, not to this repo, and it would remove the interrupts entirely rather
> than by a factor — worth a look if the idle power ever matters more than it
> does now.

>
> ⚠️ **Rule that came out of this:** never A/B a restarted daemon against a
> long-running one. Check `ps -o etimes= -p $(pgrep -x nexusqd)` and wait past
> ~300 s before any idle measurement.
>
> **Steady state as shipped (device r82 + nexusqd r16), source idle, 120 s:**
> pulseaudio 0.03 %, alsaloop 1.01 %, watcher 0.53 %, its arecord 0.35 %,
> nexusqd 0.10 % — **2.05 % of a core, sink SUSPENDED**, against 28.83 % before.
>
> ⚠️ **One link is untested on the real source.** The wake path was proven by
> feeding the aloop directly, because the Xiaomi box refuses adb (`device
> unauthorized` — it wants a dialog accepted on the TV) and it is the only UAC2
> host we have. The untested part is only "alsaloop delivers non-zero when the
> box plays", which is what it does all day; the watcher's own code path is
> identical either way. Still, confirm with 10 seconds of real playback. If USB
> audio ever fails to wake: `systemctl --user restart nexusq-uac2-in`.
>
> ### Step 7 — the latency creep ✅ CLOSED 2026-08-26 — there is no creep
> Written from `module-loopback` logging `Source minimum latency increased to
> 16 → 26 → 36 ms` and read as a slow runaway needing a multi-day capture. The
> journal says otherwise: those three lines arrive **within one second of each
> other**, every time the loopback loads, and always stop at 36 ms —
> `11:09:03 → 16.00`, `11:09:04 → 26.00`, `11:09:04 → 36.00`. It is the module
> discovering the source's minimum latency at start-up and settling, not growth
> over hours. The 11 occurrences since 2026-08-25 are one ramp per reload, and
> that day's experiments reloaded it repeatedly. No window has ever passed
> 36 ms. Nothing to chase.
>
> ### Step 8 — Roon idle cost ✅ FIXED 2026-08-27 (device r85 + r86)
> Found by the 2026-08-26 "everything on, nothing playing" benchmark, which was
> meant to be boring. Four hours, zero playback events in the journal:
>
> | | Roon off | Roon on |
> |---|---|---|
> | pulseaudio | 0.02 % of a core | **34.10 %** |
> | nexusqd | 0.06 % | 7.43 % |
> | die temp | 55–59 °C | **72–78 °C** |
> | CPU busy over the window | ~2 % | **31.42 %** |
>
> RoonBridge holds its aloop stream open while idle, so `roon_in` stays RUNNING,
> its `module-loopback` stays uncorked, PulseAudio resamples forever and the sink
> never suspends. **Structurally identical to what Step 6 removed from USB
> audio.** The watcher behaves correctly throughout — it suspends `usb_in` — but
> cannot help: Roon holds the sink awake, and an awake sink keeps the USB
> loopback uncorked as well. nexusqd's 7.43 % is the same story one level up, its
> visualiser tap running because uncorked inputs exist.
>
> #### 8a. The module leak ✅ FIXED (r85)
> `setService roon off` leaves the unit `inactive`/`disabled` and every Roon
> process gone, but its **PA modules stay loaded** and PulseAudio kept burning
> **34.58 %** from a source with nothing behind it. `roon-nexusq` loads
> `module-alsa-source` + `module-loopback` (see its lines ~85-89) and never
> unloads them. So **turning Roon off in the app leaves the device hot forever**,
> until PulseAudio restarts.
>
> Fixed as `ExecStopPost=/usr/bin/roon-nexusq --teardown` in the unit, not as a
> trap: `roon-nexusq` ends in `exec bwrap`, which replaces the shell, so no trap
> of its own can survive — and the `exec` is right, since signals should reach the
> sandbox directly and there is nothing to supervise. ExecStopPost runs whether
> the unit stopped cleanly or died. Verified: modules 0, `roon_in` gone, sink
> SUSPENDED, PulseAudio 0.00 %.
>
> 🔴 **And it exposed a second, worse fault.** Unloading **any**
> `module-alsa-source` takes our USB `module-loopback` with it — isolated by
> unloading Roon's two modules separately: its loopback leaves ours alone, its
> alsa-source kills ours, reproducibly. The teardown greps were checked and match
> only Roon's own modules, so this is PulseAudio's behaviour, not ours. The effect
> was that **turning Roon off silenced USB audio** while the unit still read
> `active`, `alsaloop` still ran, the source module was still there, and nothing
> logged a thing.
>
> That fix belongs to the USB service, which owns those modules:
> `nexusq-uac2-in` now supervises them in the same 3 s loop that already watches
> alsaloop and the watcher, reloading the source first (a loopback pointing at a
> dead source is useless) and then the loopback with its volume fix-up — which
> became a function so a re-load gets it too, or `module-stream-restore` could
> bring the stream back muted. Verified across a full Roon on/off cycle: the log
> shows `PA loopback module vanished, reloading` and `lb` never left 1.
>
> ⚠️ Clearing the leak by hand also dropped the USB loopback (`lb=0`) — USB audio
> would not have played. After touching PA modules, always re-check
> `src=1 lb=1`; `systemctl --user restart nexusq-uac2-in` rebuilds the hop.
>
> #### 8b. An idle guard for Roon ✅ FIXED (r86) — but NOT the design we expected
> `nq-uac2-silence` was written parameterised — `NQ_UAC2_SOURCE` and
> `NQ_UAC2_ALOOP` — so `roon_in` + `RoonLoop` should need **no new code**, only a
> second instance and a name that no longer says "uac2".
>
> ⚠️ **That assumption was checked first, and it was FALSE — which changed the
> design for the better.** RoonBridge writes nothing at all while idle: it does
> not even open the aloop playback side. With Roon on and nothing playing,
> `/proc/asound/RoonLoop/pcm0p` reads **`closed`, 0 frames/s**. So the cost was
> never "Roon streams silence forever" like the USB host does — it was PulseAudio
> reading an aloop CAPTURE side with **no producer behind it**, which snd-aloop
> answers with generated silence.
>
> So there is nothing to scan. `nq-uac2-silence` gained a second mode,
> `NQ_WATCH_MODE=producer`, which watches whether the producer holds its PCM open
> — one small `/proc` read 5×/s instead of decoding 48 kHz — and suspends
> `roon_in` when it does not. Same suspend machinery, same PA CLI socket, same
> "never leave it suspended on exit" guarantee.
>
> | Roon on, nothing playing | pulseaudio |
> |---|---|
> | before | 12.60 % of a core (34 % with the sink also held up by USB) |
> | **after** | **0.82 %** |
>
> Wake measured at **0 ms**, sink SUSPENDED, all four `RoonLoop` PCMs closed
> while asleep. Wired as `nexusq-roon-idle.service`, which roon.service `Wants=`
> and which `BindsTo` roon.service — **no preset and no enable symlink**, because
> Roon itself is deliberately never auto-enabled. Verified both directions: Roon
> on brings the guard up, Roon off takes it down and leaves zero modules, zero
> processes and the USB chain intact.
>

> ### Measured 2026-08-27 — what each service actually costs ✅
> A 10 h window, 2026-08-26 18:45 → 08-27 04:46, Spotify + AirPlay + USB audio
> on, Roon off and verified gone (unit, processes, PA modules and all four
> `RoonLoop` substreams). Raw: `/var/log/nq-opp-study2-noroon`.
>
> ⚠️ **Not a pure idle window — Petr listened.** The watcher's own log dates it
> exactly: awake 20:08:36 → 20:43:39 and 20:44:28 → 22:35:03, so about **2 h 25
> min of real playback** inside 10 hours, plus an 11-second blip from the box at
> 04:33. That makes this a realistic evening-plus-night figure rather than an
> idle floor, which is the more useful number of the two — but do not quote it as
> idle.
>
> | | |
> |---|---|
> | **relative dynamic power** | **1.04×** a locked-350 floor |
> | 350 MHz residency | 98.36 % |
> | CPU busy | 10.47 % |
> | governor | 0.25 transitions/s, mean 350 MHz visit **9.3 s** |
>
> **1.04× is the lowest we have ever measured — below the 2026-08-19 idle
> baseline of 1.16 %, and with two and a half hours of music inside it.** Not a
> contradiction: the work happened at 350 MHz, where a second is cheap, so more
> CPU time bought less energy. It is the clearest argument yet for judging this
> device by the OPP mix and not by CPU per cent.
>
> **Per service (% of one core, averaged over the window):**
>
> ```
> pulseaudio        6.32 %   <- almost entirely the 2 h 25 of playback
> nexusq-uac2-in    2.54 %
> nexusqd           2.23 %   <- visualiser tap, running while music played
> shairport-sync    0.66 %
> librespot           --     <- does not appear in the cgroup listing at all
> ```
>
> **So leaving Spotify Connect and AirPlay switched on costs nothing worth
> measuring** — librespot is not even visible, shairport-sync is 0.66 %. The only
> service with a real idle cost is **Roon at ~34 %** (Step 8). That is the answer
> to "what does having everything on cost": everything except Roon is free.
>
> The watcher also proved itself in production over that window: **three wakes,
> 2–3 ms each**, and Petr did not notice one.
>

> ### Already queued, unrelated to PulseAudio — ALL LANDED as of 2026-08-26
> Every item here has since shipped; kept so the trail is legible, not as work.
> - **device r81** → superseded; **r84** is installed. The warning attached to it
>   is resolved with it: `down_threshold=60` is no longer live-only and fragile,
>   it ships in the package (`nexusq-cpufreq-tune`) and reads 60 on the device
>   after today's two reboots.
> - **kernel r49 + nexusq-control r31** → kernel is **6.12.12-r52**, control is
>   **r33**, both installed and published.
> - **app 1.14.0+35** → released, and long superseded: **1.16.2+46** is on the
>   phone and in the OTA manifest.

> ## 🔴 NEXT SESSION — a complete COLD build (agreed with Petr, 2026-08-13)
>
> Everything we ship is built on the **warm** `nexusq-workdir` volume, which
> reuses cached aports and can hide an APKBUILD error outright. **No package we
> currently run has ever been clean-built** — nexusqd r13, device r71/r72 and
> nexusq-mqtt r2 included. Run the FULL pipeline on throwaway `-cold` volumes,
> budget **2–4 h**, and expect the Phase 6b `partitions_mount` pattern to need
> re-targeting before Phase 10 can assemble the rootfs. Exact command, evidence
> from the partial cold run, and the post-build verification list are in
> **HANDOFF.md → WHERE TO CONTINUE (2026-08-13), item 7**.
>
> ⚠️ **2026-09-01: the 2–4 h budget predates cross-compilation.** Since v1.15.0
> every package (kernel included) is cross-compiled and a full *warm* build takes
> 399 s, so a cold one costs far less than budgeted here — re-time it instead of
> trusting this estimate. The single-writer rule on `nexusq-workdir` still holds:
> one build at a time, or the victim sees a fake toolchain error.

> ## 🎯 STANDING GOAL — idle OPP residency
>
> **With every streaming service off and nothing playing — the Q just sitting
> there asleep — the CPU should spend as close to 100 % of the time at
> `350 MHz` as possible, and an absolute minimum at any OPP above it.**
>
> This is the number every idle-power change is iterated against. It is not a
> nice-to-have: 350 MHz is the only OPP at 1025 mV, so residency above it is
> where the idle heat and the ~65 °C floor come from.
>
> - ⚠️ **Measure it with "USB Audio" ON.** Every figure below predates that
>   toggle being exercised, and it is a *different regime*: the gadget fires
>   1000 IRQ/s whenever the host is attached, which on 2026-08-24 was found to
>   park the clock at 1200 MHz **90 % of the time / 6.0× the floor / 84 °C** —
>   the entire programme erased by one switch. Fixed the same day by
>   `down_threshold` 40 → 60, which lands **97.3 % @ 350 MHz / 1.07× / 68 °C
>   with USB Audio live**, i.e. *better than the USB-off baseline below*.
>   `docs/2026-08-24-usb-audio-idle-cost.md`. **A "USB Audio off" idle number is
>   no longer a sufficient result.**
>
> - ⚠️⚠️ **And there is a THIRD regime, worse than either: host attached but
>   NOT streaming.** Added 2026-08-30. It is the normal state of the TV box —
>   powered on, not playing — so it is what the Q sits in most of the time, and
>   both figures above are blind to it. Two costs were found there:
>   - the r88 **park probe**: `alsaloop` restarted for ~3 s every 30 s to check
>     whether the host was back, which ran 9.0 % of wall time at **77.3 %
>     @ 1200 MHz** — **99 % of ALL time above 350 MHz was the probe**, for
>     1.13× → **1.54×** relative dynamic power, permanently. Fixed in **r90** by
>     reading the gadget's own `Capture Rate` control instead of starting a
>     bridge to find out: **85.40 % → 90.40 % @ 350 MHz, 1200 MHz 7.05 % →
>     0.17 %, 1.54× → 1.21×**.
>   - before that, the same regime is what wedged the box for **29 h at 0.1 %
>     @ 350 MHz, die 90.6 °C peak** (r88's own bug report; independently
>     re-found from HA history on 08-30).
>   `docs/2026-08-30-release-reaches-nobody-and-the-flag-the-gadget-had.md`.
>   **So the honest idle number is now measured in three states: USB off, USB on
>   and playing, and USB on and idle.** The last one was invisible for weeks.
>
> - ✅ **Measured 2026-08-30 21:59, detached, 240 s, actually playing over USB:
>   90.11 % @ 350 MHz, 0.29 % @ 1200, die 60.2 °C, 1.19× a locked-350 floor** —
>   i.e. **indistinguishable from parked idle (1.21×)**, while doing 3.5× the CPU
>   work (33.7 % of two cores against 9.6 %). All of it lands at 350 MHz, where a
>   second costs 1.0 instead of 6.2, so the energy does not move. A Q *playing*
>   now draws less than a silent one did that morning (1.54× with the probe).
>   ⚠️ Do NOT spot-read this over ssh: an open session reported 1200 MHz / 65.4 °C
>   for the same music. Only a detached sampler is evidence.
>
> - **Baseline to beat: 90.8 % @ 350 MHz** (device r76 / nexusqd r13 / kernel
>   r48, **overnight passive HA window 2026-08-19**, 8 h idle — up from 70.7 %
>   on 08-16, 60.5 % on 08-13, 56.7 % on v1.8.2 and 25.6 % on v1.8.1). Residual:
>   **9.0 % @ 700**, 0.15 % @ 920, **0.04 % @ 1200 MHz**. Flat (p05 90.2 %,
>   min 89.8, max 91.7) and die **52.7 °C mean** (min 51.1) — though ambient is
>   not controlled, so do not attribute all of that to us. Relative dynamic
>   power is now **+16 % over a locked-350 floor**, from +101 % on 08-13.
>   `docs/2026-08-16-idle-700mhz-deep-analysis.md` (mechanism),
>   `docs/2026-08-19-schedutil-ab.md` (governor choice settled).
> - **Measure it from `opp_ms`** in `health.jsonl` (device r68+, kernel
>   `time_in_state` deltas) or the MQTT `opp*_pct` rolling window — the latter is
>   what **`scripts/diag/ha-opp-window.py --days N --since '<clean start>'`**
>   reads out of HA history (passive, never touches the device; it also chunks
>   the query, because **HA silently truncates a long multi-entity history
>   response** — a 3.5 d call returned only the first 24 h, well-formed and
>   wrong). **Never use healthd's `freq` field** — that is a spot read taken
>   inside healthd's own busy tick and is observer-biased: over a 12 h capture it
>   claimed 20.5 % at 350 MHz where the kernel counter said **39.1 %**
>   (`docs/2026-08-11-overnight-telemetry-analysis.md` §4).
> - **Root-caused 2026-08-16 — `docs/2026-08-16-idle-700mhz-deep-analysis.md`.**
>   The idle machine is only **3.8 % busy**, but the CPU arrives as ~one burst
>   per second and `conservative` (20 ms window, `up_threshold` 80) ramps on any
>   run **≥16 ms**. The bursts are **pid 1 (27 runs ≥16 ms/min, longest 59 ms,
>   driven by `systemctl` polling at 0.33/s)** and **nq-healthd (18/min)** — the
>   long-lived daemons never cross the threshold. Measured A/B: production
>   72.4 % → **86.2 %** with `ignore_nice_load=1` + housekeeping `Nice=19` +
>   `down_threshold=40` (ramp responsiveness unchanged) → **98.7 %** if
>   `sampling_rate=100 ms` + `up_threshold=95` is added (needs a listening test
>   first). A `powersave` arm proves **nothing at idle needs more than 350 MHz**.
> - **✅ SHIPPED 2026-08-16 (device r73 / btagent r5 / mqtt r3):**
>   `ignore_nice_load=1` + `down_threshold=40` (new `nexusq-cpufreq-tune` oneshot)
>   + `Nice=19` on healthd/mqtt/btagent/wifi-watchdog/nfc (**not** on
>   nexusq-control, it serves the app's volume RPC) + btagent's `systemctl
>   is-active` replaced by a cgroup-directory test. Measured **72.4 % → 86.2 %** from the governor knobs alone, and
>   **90.99 % verified on the device** once btagent's `systemctl` polling went too
>   (pid 1 fell 1.49–2.15 % → 0.186 % of a core), with **ramp responsiveness for real audio unchanged** (`sampling_rate` 20 ms
>   and `up_threshold` 80 are deliberately untouched).
> - 🔬 **KNOWN POTENTIAL TEST — the aggressive governor variant, NOT shipped.**
>   `sampling_rate=100 ms` + `up_threshold=95` on top of the above measured
>   **98.74 % @ 350 MHz** (920/1200 at zero, 0.04 transitions/s, ≈36 % less
>   dynamic power). It stretches a genuine ramp from ~60 ms to ~300 ms, so it
>   needs **Petr's listening test** — Spotify/AirPlay/USB-audio start plus a
>   volume sweep, `dmesg` watched for XRUNs. Runtime-only trial (reverts on
>   reboot): `echo 100000 > /sys/devices/system/cpu/cpufreq/conservative/sampling_rate`
>   and `echo 95 > .../up_threshold`. If it passes, fold both into
>   `nexusq-cpufreq-tune`.
> - **`schedutil` was MEASURED and REJECTED (2026-08-19)** — do not re-open this
>   without new information. Four 12-min arms on kernel r48 (which finally
>   compiled it in): schedutil reaches **94.75 % @ 350 MHz vs conservative's
>   91.22 %** — i.e. it WINS on the metric this goal is written in — but spends
>   **30× longer at 1200 MHz** (0.05 → 1.63 %), and at 1380 mV that OPP costs
>   6.2× what 350 MHz does, so relative power comes out **1.158 vs 1.157: a
>   wash**. Mean stay at 1200 MHz is 2.6 ms (conservative: 97 ms) — it jumps
>   straight to what utilisation suggests instead of climbing one OPP per tick.
>   `rate_limit_us` does not rescue it (5 ms/20 ms cut transitions 15.4 → 2.5/s
>   but make power 2–3 % WORSE). conservative also does ~20× fewer transitions,
>   which is not free when every OPP change is a voltage ramp.
>   **Lesson: 350 MHz residency alone can mislead — always price the mix.**
>   `docs/2026-08-19-schedutil-ab.md`.
> - **Judge idle only from an on-device self-logging capture with no live ssh
>   session** — an open session pushes the die 74–79 °C within seconds and
>   drags the OPP up with it (2026-07-13 Finding 1). Re-confirmed 2026-08-16:
>   across 3.5 days, **every** contaminated sample (die > 65 °C, peak 82.6;
>   opp350 < 60 %; opp1200 > 3 %, peak 16 %) fell inside the previous session's
>   own ssh window, and nothing outside it came close.

> **✅ DONE (2026-08-13) — the observability layer stopped lying: `nq_progress`
> window (device **r72**) + LED verdict in telemetry (`nexusq-mqtt` **r2**) —
> both SHIPPED via OTA, live-verified. Companion-app half is CODE ONLY.**
> Full record: `docs/2026-08-13-led-stall-verdict-and-progress-window.md`.
> **(a) r72 — a second-order defect created by r13's own success.**
> `nq_progress` was "did nexusqd's `/proc/pid/stat` tick count change since the
> last 5 s sample" — valid only while nexusqd burned 4.4 % of a core (≈22
> USER_HZ ticks/sample). r13 dropped it to 0.165 % ≈ **0.8 ticks/sample**, so a
> zero delta became the ORDINARY reading for a healthy daemon; combined with
> `LED_STALL` reaching 6 being *guaranteed* on a locked/blanked ring (the 1 Hz
> keepalive re-commits identical bytes), healthd's co-signal
> `nq_resp=0 || nq_progress=0` fired **CRIT `led_frozen` on a healthy idle
> device — twice, on the live Q** (`events.jsonl` `t_mono` 214110 and 214497,
> both `resp=1 progress=0`). Fix: `NQ_LAST_TICK_MOVE` + `PROGRESS_STALE_S` (env
> `NQ_PROGRESS_STALE_S`, default 60 s ≈ 10× the ~6 s idle tick interval); the
> window resets when the unit is not running. Post-r72 the same state logs
> **info `led_static` … (resp=1)**. **Lesson: an efficiency win can invalidate a
> monitoring threshold — re-check every "did this process burn CPU recently"
> signal whenever the process gets cheaper.**
> **(b) mqtt r2 — publish the VERDICT, not the counter.** Closes the last open
> action item of `docs/2026-08-11-overnight-telemetry-analysis.md` (§6/§10-2,
> was ⛔ open): every idle Q permanently reported "LED ring frame is stalled"
> ~10 min after the music stopped, because the app thresholded `led_stall >= 6`
> — a counter measuring frame CONTENT staying identical, which the screensaver
> does **by design** (`SS_LOCK_S`=300 s, `SS_BLANK_S`=600 s). New payload
> boolean **`led_stalled`** = `led_stall >= 6` **AND** (`nq_resp` falsy **OR**
> `nq_progress` falsy) — the same distress co-signal healthd uses to pick crit
> `led_frozen` over info `led_static`, so daemon and telemetry agree by
> construction; `led_stall` stays as a diagnostic number. New HA entity
> `binary_sensor` `led` / "LED ring" (problem, diagnostic); an **absent** field
> reads healthy. Live: `binary_sensor.nexus_q_led_ring = off`, payload
> `led_stall=17, led_stalled=False`; 28 pytest tests pass.
> **(c) companion app — NOT RELEASED.** `healthProblems()` reads
> `s['led_stalled'] == true`; two new regression tests pin the idle case
> (`led_stall: 9751` + `led_stalled: false` ⇒ empty) and strict-boolean
> handling; 6/6 pass. **No pubspec bump / no APK / no GitHub release / no
> `app-release.json` bump — Petr must approve the app release** (it self-installs
> on his phone).
> **(d) build infra — `docker-build.sh` OTA package order is no longer
> load-bearing.** The `OTA_PACKAGES_ONLY` loop interleaved `checksum; build` per
> package, so a listed package depending on another listed package hit
> `>>> ERROR: <dep>: <dep> is missing in checksums` (exit 3) — bit
> `nexusq-btagent`→`nexusq-setupd`, then `device-google-steelhead`→`nexusq-mqtt`
> today. Now: one checksum pass over the whole list, then a build pass. (The
> FULL pipeline's Phase 7c3-before-7c4 constraint still stands.)

> **📊 Attribution after the diet (2026-08-13, 240 s, ring blanked) — the next
> targets.** Total busy **8.73 % of one core** (was 18.2 % overnight), forks
> **2.59/s**. Per-cgroup: **nq-healthd 2.43 % (new #1)**, init.scope 1.69 %,
> nexusq-btagent 0.90 %, sshd 0.86 %, nexusq-mqtt 0.47 %, wifi-watchdog 0.36 %,
> avahi 0.30 %, dbus-broker 0.18 %, **nexusqd 0.14 % (confirms r13)**.
> Wakeups/s: **brcmf kworker 33.9**, kworker/0:1-events 13.1, rcu_sched 11.5,
> irq/116-i2c 10.0, dbus-broker 7.4, brcmf_wdog 6.5, avahi 5.8, systemd 4.7,
> btagent 3.3, nexusqd 3.0, healthd 2.6.
> ⚠️ **CAVEAT:** an ssh poll loop (8 logins in the window) inflated **sshd AND
> init.scope** (each login = a pid-1 PAM session), so **pid1/sshd/user.slice are
> NOT trustworthy**; the other daemons' figures are. **Real idle busy ≈ 7.7 %.**
> Two earlier attempts were discarded — one wrote its snapshots to the void
> (empty diffs) and its ~400 `awk` forks heated the die **60 → 67 °C**. **Rules
> for next time:** wait for `led_sum == 0`, run **detached** + fetch **ONCE** (no
> polling), **one** `awk` fork per snapshot.
> **NEXT, in order** *(status 2026-08-23: (1) ✅ done 2026-08-16 — 70.7 % over
> 79 h; (2) ✅ done 2026-08-20 — healthd rewritten in C, device **r77**,
> 3.08 → 0.55 % of a core, forks 2.45 → 0.75/s — plus a rotation leak it
> introduced, fixed **r80** 2026-08-23, see
> `docs/2026-08-23-healthd-rotation-and-ota-holdback.md`; (4) ✅ done
> 2026-08-20 — `nexusq-mqtt` **r4** takes volume from nexusq-control's
> subscribe bridge; (5) governor tunables shipped r73 2026-08-16, schedutil
> rejected 2026-08-19; (3) `brcmf` wakeups still open)*:
> (1) re-measure the overnight opp350 window from HA history,
> **no ssh overnight**; (2) **`nq-healthd` C rewrite** — at 2.43 % it is #1 again
> and what remains is its ~6 forks/tick (`date`, `timeout`+`nexusled`, `od`+`awk`,
> amortized `dmesg`); the right fix is a C daemon in the nexusqd mould
> (in-process socket `connect()` for the liveness probe instead of forking
> `nexusled`, `/dev/kmsg` instead of `dmesg`, in-process hashing instead of
> `od|awk`) — **deliberately NOT started 2026-08-13**, three rewrites of the
> observability layer in one day is unacceptable churn; (3) **WiFi wakeups** —
> `brcmf` ~40/s dominates all other wakeup sources combined; investigate
> mDNS/avahi chatter + the MQTT keepalive; (4) `nexusq-mqtt`'s 30 s `pactl`
> volume poll (≈0.09 %) → take volume from `nexusq-control`'s persistent
> subscribe bridge; (5) governor tunables **LAST**; (6) commit r71 + r13 + r72 +
> mqtt r2 + the app change + `docker-build.sh`.
> **Device-side leftovers:** `/var/log/nq-idle-study/attrib.log` (36 MB) and
> `/usr/local/bin/nq-idle-attrib.sh` remain on the device (service stopped
> 2026-08-13; a local copy of the log was pulled for the analysis).

> **✅ DONE (2026-08-13) — nq-healthd fork diet (device r71) — SHIPPED via OTA,
> live-verified.** Driven by the first clean idle measurement above and its
> same-day attribution (`docs/2026-08-13-idle-opp-residency-measurement.md`):
> total idle busy = 18.2 % of one core, fork rate **13.96/s** (702 759 forks
> overnight), 63 % of busy CPU in short-lived forked children — **nq-healthd
> ~6.3 %** of a core (~5.7 % its forks) was the single biggest consumer,
> ahead of nexusqd ~4.4 % (22 wakeups/s), the leftover nq-idle-study sampler
> ~3.8 % (stopped 2026-08-13), pid 1 ~1.4 % (r68 fix holding), btagent 0.8 %,
> brcmf kworker 0.5 %, pulseaudio+pactl-forker 0.4 %. **r71** rewrites every
> healthd probe fork-free or amortized (builtin `read` for sysfs/procfs,
> fork-free stat/show parsing, one-pass LED fingerprint without md5sum, dmesg
> every 30 s, cgroup-scan librespot liveness, fifo `read -t` tick instead of
> `sleep`; JSONL schema unchanged). On-device A/B: 4212 → **1682 ms CPU/60 s
> (−60 %)**, −517 system forks/min; production after OTA: **2.3 %** of a core
> (was 6.3–7.0 %), system fork rate **3.2/s** (was ~14/s). With the idle-study
> stopped, ~8 pp of one core of constant idle background removed — tonight's
> overnight window is the free A/B (re-measure from HA/MQTT tomorrow morning,
> NO overnight ssh). **Next levers, in order:** ~~nexusqd wakeup audit (22/s for
> a 1 Hz keepalive)~~ **✅ done the same day → nexusqd r13, see the next note**,
> ~~the idle `pactl` forker (volume polling → subscription)~~ **mostly done —
> it was nexusqd's own gate poll (r13); residue = nexusq-mqtt, below**,
> governor tunables last (the 5.1 % @ 1200 MHz may collapse on its own).

> **✅ DONE (2026-08-13) — nexusqd event-driven PA gate + adaptive idle render
> cadence (`nexusqd` r13) — SHIPPED via OTA, live-verified.** The second half of
> the same day's attribution: with healthd fixed, **nexusqd was the top idle
> consumer at ~4.4 % of a core and 22 wakeups/s** on a fully idle box. Two
> causes, both closed. (a) The PA sink-input gate polled `pactl list short
> sink-inputs` every `PA_POLL_S`=1.5 s whenever the tap was off — ~0.67 forks/s
> around the clock, and every short-lived client also woke every OTHER PA
> subscriber (e.g. `nexusq-control`'s bridge) with connect events. Now a
> persistent `pactl subscribe` child (`pa_subscribe_open()`, watched in the main
> `poll()`) drives the re-count on `'new'`/`'remove'` sink-input events; the
> timed re-count is demoted to a safety net (30 s tapping / 60 s idle when the
> subscriber is **proven** ≥ `PA_SUB_PROVEN_S`=2 s, 1.5 s while it is
> down/unproven, respawn every 10 s). (b) The render loop ran a full 20 fps tick
> forever, even with the ring locked/blanked and the frame bit-identical — now
> the deadline stretches to `IDLE_FRAME_S`=1.0 s (matching the 1 Hz AVR
> keepalive) after 40 bit-identical renders **AND** an *intent-idle* test (no
> overlay, no fade, no breathe/spin, screensaver locked or blanked); caps 0.25 s
> with the tap open (a PAUSED stream still holds a sink-input) and 0.5 s while
> the update blink is live; keys / mutating control commands (`CTL_STATUS`
> excluded) / tap off→on force an immediate render.
> **Measured, blanked idle, 120 s, no ssh: 0.165 % of a core (was 4.4 %,
> −96 %), 2.9 wakeups/s (was 22/s, −87 %)**, system fork rate 2.6/s, die
> 59.2 °C; plus a 5-test acceptance suite off the AVR `frame` attr (overlay from
> deep idle in ~8 ms, breath still animating, silent sink-input opens the tap in
> ~200 ms, exactly 1 persistent child). ⚠️ **Never A/B across screensaver
> states** — the first measurement (1.6 % / 54 wake per s) was discarded because
> a fresh `systemctl restart nexusqd` restarts the screensaver and the ring was
> legitimately breathing at 20 fps; wait out `SS_LOCK_S`/`SS_BLANK_S` (548 s).
> **Cumulative for 2026-08-13:** healthd 6.3 → 2.3 %, idle-study stopped
> (~3.8 %), nexusqd 4.4 → 0.165 % ≈ **12 pp of one core** removed since the
> morning's 60.5 % baseline. **Next levers:** (1) re-measure the overnight
> opp350 window tomorrow morning from HA/MQTT, no overnight ssh; (2) the last
> quantified idle forker — `nexusq-mqtt`'s 30 s volume/mute poll (2 forks per
> 30 s ≈ 0.09 % of a core ≈ the 47 s of overnight `pactl` CPU) → take volume
> from `nexusq-control`'s existing persistent `pactl subscribe` bridge instead
> of forking; (3) governor tunables LAST.
> *(Superseded later the same day by the post-diet attribution above: healthd is
> #1 again at 2.43 %, `brcmf` WiFi wakeups are #3, and the `pactl` residue drops
> to #4. r13 also opened the `nq_progress` false-CRIT, fixed by device r72.)*

> **✅ DONE (2026-08-11) — healthd stopped distorting what it measures (device r68).**
> Two fixes out of the 12 h overnight-telemetry analysis
> (`docs/2026-08-11-overnight-telemetry-analysis.md`):
> **(1) the per-sample `systemctl` churn is gone.** With librespot *masked*
> (app's "Spotify off") its MainPID is 0 forever, so the r40 "query systemd only
> on transitions" rule degenerated into querying **every** sample — and each
> `systemctl -M user@` makes pid 1 build and tear down a full PAM login session:
> **~600 sessions/h, pid 1 back to 4 % CPU**, worse than the 3.4 % the r40
> rewrite existed to fix. Both units are now resolved **cgroup-first**
> (`cgroup.procs`, fork-free, instant — the same pattern `nexusq-control` took in
> `098b50f`); systemd is asked only on a real (re)start or once per
> `NQ_UNIT_REFRESH_S` (default 300 s) so `failed`/`inactive`/masked and
> `NRestarts` stay honest. Measured on-device (A/B from `/tmp` with a `systemctl`
> shim counting invocations): over 9 samples **r67 = 10 calls** (9 of them the
> per-sample librespot probe) vs **r68 = 2**; at the default refresh that is
> **60× fewer**, and `NQ_UNIT_REFRESH_S=20` fires exactly 4× in 65 s, so a
> stopped unit's state still cannot go stale.
> **(2) OPP residency is now measured, not guessed:** new `opp_ms`
> (per-OPP ms since the previous sample, from kernel `time_in_state`) and
> `opp_trans` (governor transitions in the same window) — `{}`/`-1` on the first
> sample and after a counter reset rather than a poisoned window. Live-verified:
> `opp_trans` reads **~4.2/s**, matching the independent 2026-07-13 governor
> study. Also `rotate_if_big` now uses `stat` instead of busybox `wc -c`, which
> was reading the whole 4 MB log every 5 s.
> **✅ BUILT + OTA-PUBLISHED + LIVE (2026-08-12, petronijus-PC).** device r68 +
> nonfree-firmware r68 built (warm volume), published to gh-pages `f61d9eb`, and
> installed on the Q (`apk upgrade --available`; mkinitfs/boot-deploy passed —
> Option-A /boot fix holds). Verified on-device: `opp_ms` emits real per-OPP ms
> summing to the sample window, `opp_trans` ≈ 4/s, temp 63–65 °C. `nexusq-mqtt`
> r1 was published in the same push.

> **✅ DONE (2026-08-12) — system update now restarts nq-healthd + nexusq-mqtt
> (nexusq-control r29).** Found while landing r68: `install_system_update` ran
> `apk upgrade --available` but then restarted only a hardcoded list of packages
> whose service name equals their package name — so **nq-healthd** (ships inside
> `device-google-steelhead`) and **nexusq-mqtt** fell through, and neither
> matches `_REBOOT_HINTS`. An app-driven update that changed either left the OLD
> daemon running until an unrelated reboot while the app said "up to date" — i.e.
> r68's whole point (kill 4 % idle CPU + `opp_ms`) would silently not take effect
> via the app button. Fix: a `_PKG_RESTART` package→service map +
> `_services_for_changed()`; `_finish_system_update` restarts `nq-healthd` +
> `nexusq-mqtt` too. 6 new unit tests, suite 19/19 green. **BUILT + OTA-published
> (gh-pages `56aa4d0`) + installed + running on the Q (r29, PID restarted).**

> **✅ DONE (2026-08-10) — MQTT health telemetry → Home Assistant + app (PLANNED-NEXT
> task 2, end-to-end; SHIPPED — commit `b49b536` pushed, device-OTA published as
> gh-pages `cff585f`, app released as `app-v1.12.0` + manifest live).**
> NEW aport **`nexusq-mqtt`** (0.1.0-r0, noarch; `userspace/nexusq-mqtt/`,
> 25 host tests): pure-Python **stdlib** MQTT 3.1.1 publisher (CONNECT+auth+LWT,
> QoS0+retain, PINGREQ dead-link detection, reconnect+backoff) publishing every
> 30 s — retained `nexusq/health/state` JSON, `nexusq/status` online/offline LWT,
> and retained **HA MQTT discovery** (12 sensors + 6 binary_sensors). Data =
> nq-healthd tail (fresh ≤60 s) + own sampling (per-OPP `time_in_state` deltas
> "podíl frekvencí", WiFi RSSI/SSID, volume/mute from whichever mixer owns the
> output, 4 service states, uptime). `/etc/nexusq/mqtt.json` (0600) is a per-home
> SECRET, never baked; unit = `ConditionPathExists`, NO `After=` (ordering-cycle
> rule); enablement self-contained (baked wants-symlink + own 96-preset). Device
> r66→**r67** (`depends += nexusq-mqtt`); docker-build Phase **7c5**;
> `publish-ota-repo.sh` += nexusq-mqtt (apks published, gh-pages `cff585f`).
> ⚠️ broker has NO acl_file.
> **DEPLOYED LIVE: 18 entities in Home Assistant with real values** (79.9 °C,
> 1200 MHz conservative, −28 dBm, volume 45 %); mkinitfs trigger passed — the
> Option-A `/boot` fix holds. **App 1.11.2+30 → 1.12.0+31** (apk released as gh
> release `app-v1.12.0`, manifest live): Settings → "Device health" `HealthScreen`.
> **SAME-DAY FOLLOW-UP (Petr's direction — provisioning architecture changed,
> uncommitted):** the dedicated `nexusq` broker user was REJECTED + deleted
> (1P item too) — the Q connects as the household **`petronijus`** login
> (pw in 1P "MQTT broker"; broker = `mqtt.home.arpa`), and **the companion app
> is the device's ONLY credential provisioner**: `nexusq-control` **r28**
> (PROTOCOL **§13** `setMqttConfig`/`getMqttStatus` + `mqttStatusChanged`;
> atomic 0600 write, password verbatim + never logged/returned; 13 control
> tests green; r28 apk OTA-published gh-pages `e428bef`, source uncommitted)
> + app **1.12.1+32** (Health-panel grey-screen crash fix, null
> cast on absent led_stall/pstore) → **1.13.0+33** (dialog Save also provisions
> the device). Live-proven end-to-end; the **v1.12.0 full image is built, all
> gates PASS** (bakes mqtt r0 + device r67 + control r27 — r28 via System OTA;
> **NOT flashed**). Also uncommitted: **nexusq-mqtt r1** — OPP residency over a
> **rolling 1 h window** (30 s shares swung wildly; 28 daemon tests green; r1
> not yet OTA-published). Known: `connect_gate_setup_entry_test` is NOT hermetic (real
> mDNS — fails with a live Q on the LAN); an internet-only outage still bounces
> the Q off the LAN (watchdog pings the gateway; self-healed on new lease
> `.246`). Record: `docs/2026-08-10-mqtt-health-telemetry.md` (§7 = follow-up).
> **Task (1) — USB audio back into PA via snd-aloop — REMAINS (see PLANNED NEXT
> below).**
>
> **✅ DONE (2026-08-09/10) — System OTA spurious "system update failed" + weak app
> reporting.** The "failed" was a concurrent `apk` CHECK (the app polling
> checkNexus/SystemUpdate) racing the install's `apk upgrade` → `Unable to lock
> database`. **Fixed:** `nexusq-control` r27 — a dedicated `_apk_lock` serializes
> the `apk` subprocess (kills the DB-lock race for check-vs-check AND
> check-vs-install), and `_nexus_install_lock` now only marks "install in
> progress" (checks TEST it → busy only during a real install). r26 first made
> checks TAKE the install lock, which regressed to "update already in progress" on
> a routine check-during-check (app runs checkNexusUpdate on open) — r27 split the
> two locks. **App reporting** (v1.11.2+30): live phase messages while installing
> (downloading→applying/restarting→reconnecting n/8), a `busy` reply shows "update
> in progress" not an error, and the post-install verdict is honest (a leftover
> upgradable package = "a few still pending", not a blanket "failed"). Live +
> OTA-published + on Petr's phone.
>
> **FOLLOW-UPS (2026-08-10 late, Petr):** (a) **HA switches for the audio
> services** (Spotify/AirPlay/Roon/USB Audio toggles on the KolacicekAPrdelcicka
> board — a "Nexus Q" view with gauge/vitals/shares/services/history was added
> 2026-08-10) — MQTT command topics + HA `switch` discovery in nexusq-mqtt,
> wired to the same set_service path nexusq-control uses; **deferred until after
> the idle performance work**. (b) **Idle load/heat investigation → RESOLVED by
> the 2026-08-11 overnight telemetry (device r68).** The real idle-load driver was
> **`nq-healthd` itself**, not the ssh/adb observer-effect hypothesis first noted
> here: with librespot *masked* it ran `systemctl -M user@` **every 5 s**, opening
> and tearing down a full PAM login session per tick (~600/h → pid 1 back to 4 %
> CPU). Fixed r68 (cgroup-first unit state, 60× fewer `systemctl` calls); see
> `docs/2026-08-11-overnight-telemetry-analysis.md` §5. *(Original hypothesis, kept
> for context: pid 1 D-state in `cgroup_lock_and_drain_offline` / `brcmf_escan_timeout`
> storms — the 12 h capture found WiFi flawless, so the escan storms are a separate
> occasional dmesg finding, not the load cause.)* Idle-goal residency is now read
> honestly from `opp_ms`; baseline to beat was **56.7 % @ 350 MHz** at the time
> (superseded 2026-08-13 → **60.5 %**; see STANDING GOAL).
>
> **PLANNED NEXT (2026-08-10) — two tasks, decided with Petr — task (2) ✅ DONE
> 2026-08-10 (see the top note); task (1) remains:**
>
> **(1) ✅ DONE 2026-08-12 (device r70, v1.12.0) — live-verified by Petr: plays,
> lip-sync holds (~130 ms), mixing works, LED visualizer pulses.** The r69 build
> played silence until the r70 fix: `module-loopback`'s sink-input came up
> muted/0 % from `module-stream-restore`; the service now forces it unmuted + 100 %
> after load. USB Audio back into PulseAudio via a stable-clock snd-aloop hop:
> `UAC2Gadget → alsaloop --sync=simple → hw:Loopback,0,0 → PA module-alsa-source
> usb_in → module-loopback → default sink` (mirrors Roon; the alsaloop up front
> converts the async gadget clock to the aloop's stable one, so PA never reads the
> async endpoint — that was the r65 runaway). Reuses the vestigial Loopback aloop
> card (PULSE_IGNORE'd, spare substreams → no new card / no index reshuffle / drift
> sidestepped). No suspend-sink → mixing + unified volume + visualizer restored.
> nq-vol reverted to the pure PA `@DEFAULT_SINK@` path (unified volume, per Petr);
> per-source `usbaudio-master` memory dropped. asound.conf tee retired to a stub.
> BUILT + OTA-published (gh-pages `7131f8c`) + installed on the Q; **structural
> test PASS** (start → usb_in+loopback+alsaloop load; stop → clean teardown, sink
> IDLE). **STILL TO VERIFY WITH PETR:** real listening — mixing, lip-sync (tune
> `NQ_UAC2_LOOPLAT`, start 120 ms), LED visualizer, and no delay-runaway over a
> 30+ min session; needs the Xiaomi in USB-host mode. Original design notes below.
>
> **(1-orig) USB Audio back into PulseAudio — "the proper way" (supersedes the r65
> direct-ALSA path).** r65 made USB audio EXCLUSIVE (alsaloop → hw:NexusQSpeaker,
> PA sink suspended): efficient + no delay, but it lost MIXING with
> Spotify/AirPlay/Roon, lost the unified PA volume (nq-vol was re-plumbed to the
> hardware amixer), and killed the LED music visualizer (it taps the PA monitor).
> Root cause of the ORIGINAL PA breakage was `module-alsa-source` reading the UAC2
> gadget's ASYNC HOST clock directly → the smoother diverged (runaway delay) and
> the loopback never corked (idle burn). **Fix = put a stable-clock snd-aloop
> between the gadget and PA — exactly the pattern Roon already uses successfully**
> (`RAAT → snd-aloop → PA roon_in → mix`): `UAC2 gadget → alsaloop --sync=simple →
> snd-aloop → PA (usb_in) → mix → TAS5713`. alsaloop rate-matches the async gadget
> to the aloop's stable clock (bounded buffers → no runaway); PA then reads a
> stable-clocked source (smoother happy, corks on idle → no burn). Result: low CPU
> + no delay AND back to mixing + unified volume (revert the nq-vol amixer branch)
> + working visualizer. Needs: build the aloop+alsaloop chain, wire PA usb_in like
> roon_in, revert nq-vol/USB-volume-memory to the PA path, and long-session
> re-validation (delay, idle, mixing). Superior architecture; deferred only for
> effort/validation time.
>
> **(2) ✅ DONE 2026-08-10 — MQTT health telemetry → Home Assistant + the app**
> (shipped as planned — see the top note +
> `docs/2026-08-10-mqtt-health-telemetry.md`; original plan text kept below).
> The Q already samples
> health (`nq-healthd`: die temp, cur freq + per-OPP residency "podíl frekvencí",
> load, governor, WiFi RSSI, uptime, active services, volume). Add a small
> publisher (`nexusq-mqtt`, or extend nq-healthd) that publishes those every
> ~30–60 s to `nexusq/health/*` with **Home Assistant MQTT discovery**
> (`homeassistant/sensor/nexusq_*/config` → HA auto-creates the sensors). Broker =
> Petr's HA Mosquitto (creds from 1Password). The companion app subscribes to
> `nexusq/health/#` (Flutter MQTT client) for a live health panel — decoupled, it
> reads the broker rather than needing a direct control-socket link. So: Q → MQTT →
> HA (sensors/dashboard/automations) AND the app reads the same feed.

> **2026-08-08 — ✅ OTA PUBLISHED (nexusqd r12 + device r63); ⚠️ USB-Audio-in delay finding.**
> `publish-ota-repo.sh` pushed to `gh-pages`: **`nexusqd` r12** (front-panel volume
> **ring applied headless** via `nq-vol` — Petr confirmed the ring changes volume) +
> **`device-google-steelhead` r63** (+ firmware r63): **desktop OFF by default**
> (`default.target` → `multi-user.target`) + dropped duplicated labwc audio keybinds;
> `nexusq-control` r25 / `btagent` r4 / `setupd` r4 unchanged. Build fix **`024d928`**
> (committed, **pushed**): r63 APKBUILD `install -dm755 $pkgdir/etc/systemd/system`
> before the `default.target` symlink (clean build was failing) + a
> **`OTA_PACKAGES_ONLY=1`** two-package build gate in `docker-build.sh`. **⚠️ NEW
> ISSUES (2 diagnosed on-device 2026-08-08, both now RESOLVED):**
> **(1) ✅ FIXED (2026-08-09, device r65, committed `2dccd3a` + pushed; OTA published gh-pages `d983b3f`):
> USB-Audio-in delay + idle CPU/heat.** Was: ~3 min playback drift over a long session
> (`module-alsa-source` reported a bogus uptime-growing latency that poisoned
> `module-loopback`'s resampler, pegging the ±1 % rail) AND steady CPU + heat in
> **silence** (never-corked loopback sink-input → `module-suspend-on-idle` couldn't
> sleep the amp; DAC/clock/DMA/resampler ran 24/7). **Fix:** rewrote the bridge as a
> **direct `alsaloop -C hw:UAC2Gadget -P hw:NexusQSpeaker --sync=simple` — no PulseAudio
> in the audio path** — rate-matched from the real hardware pointers with bounded ALSA
> buffers so the delay can't run away. Live: lip-sync correct (Petr-confirmed), ~0 % CPU,
> die 93 °C → 76–79 °C. `--sync=simple` (the device's `alsa-utils` lacks libsamplerate).
> Trade-off: USB audio is now **EXCLUSIVE** (PA sink suspended; `nq-vol` drives the
> TAS5713 hw mixer). Record:
> `docs/2026-08-08-usb-audio-playback-delay-and-ota-publish.md`.
> **(2) ✅ FIXED — System OTA "system update failed"** (Option A) — the
> `postmarketos-mkinitfs` / `boot-deploy` trigger failed (`No kernel found in /boot`)
> because `/boot` was an empty plain dir on this ramdisk-less device. Fixed by putting
> the kernel payload (vmlinuz + dtbs) in `/boot`: live device restored + `apk fix -s`
> clean, and `docker-build.sh` now copies `$ROOTFS/boot` into the exported rootfs
> (pending next-build verify). boot-deploy never flashes a partition
> (`deviceinfo_flash_kernel_on_update` unset). Kernel OTA itself is still Phase 2.
> Record: `docs/2026-08-08-system-ota-mkinitfs-trigger-failure.md`.
>
> **2026-08-03 — ✅ COMPANION APP RUNS ON iOS (app-side only; since committed as `5ba6a9e`).**
> Verified on the **iPhone 17 simulator, iOS 26.5** (Flutter 3.44 / Xcode 26.6;
> `flutter build ios --release --no-codesign` → 18.8 MB Runner.app; app stays
> **1.11.0+28**, no device/image change). Discovery on iOS is **native Bonjour**
> (`BonjourDiscovery.swift`, NWBrowser → `nexusq/bonjour` channel) because
> `package:multicast_dns` needs the restricted Apple multicast entitlement;
> **first-time BT setup + self-update stay Android-only** (no public iOS RFCOMM
> API — the connect gate says so; apk hand-off) — a WiFi'd Q is fully controllable
> from iOS. CocoaPods forced by `open_filex` (Podfiles now tracked). Pending:
> deploy to the physical iPhone (cable + Developer Mode). **Phase-2 candidate: BLE
> GATT setup transport (device-side BlueZ)** to lift the iOS setup limitation.
> Full record: `docs/2026-08-03-ios-companion-port.md`.
>
> **2026-08-02 — ✅ FULL-SYSTEM OTA (Phase 1) + glibc-rt SPLIT + app Update-UX.** On top
> of the daemon-OTA milestone below, the Q now upgrades its **whole system** over the air
> — the "apt upgrade" of the appliance. `nexusq-control` (**r21→r25**)
> `checkSystemUpdate`/`installSystemUpdate` (PROTOCOL **§12b**): `apk upgrade --available`
> for **every** package (base musl/systemd/python from the Alpine·pmOS mirrors + our
> config + daemons from the OTA repo) **MINUS the kernel** (no repo offers a newer one;
> applying a kernel is a boot-partition flash = **Phase 2**, not done). It **reboots when
> base libc/init churns** (musl/systemd/…) and narrates on the ring with the
> **indeterminate spinner** (a slow/unknown-length upgrade froze the determinate bar at
> its ~92 % cap). **Proven live** upgrading systemd **261.1 → 261.2**. Unblocked by the
> **glibc-rt split**: the ~180 MB Roon glibc base moved out of `device-google-steelhead`
> into a new standalone aport **`nexusq-glibc-rt`** (`1.0-r0`, flash-only) — the config
> apk dropped **~191 MB → 58 KB** and is now OTA-shippable (device **r62**; `nexusq-glibc-rt`
> + the kernel stay flash-only). ⚠️ adopting the split needs **one reflash** (a pre-split
> device can't OTA config r62 without the flash-only glibc dep) — done via
> fastboot-over-ssh (**v1.11.9**). **App Update-UX** (companion **1.10.0 → 1.11.0**): the
> Settings **Update cluster is now two items — App update** (phone app + device daemons
> merged into one, install order device-then-app) **and System** (kernel read-only + every
> package). Full record: `docs/2026-08-02-full-system-ota-and-glibc-rt-split.md`.
>
> **2026-08-02 — ✅ DEVICE (DAEMON) OTA PROVEN END-TO-END + LED-narrated updates +
> WiFi `nogw` heal.** The Nexus Q **updates its own software over the air, no
> reflash** — a **signed apk repo on GitHub Pages** (`gh-pages`,
> `petronijus.github.io/nexusQ-reloaded/nexusq`) hosts the four small daemons
> (`nexusq-control`, `nexusqd`, `nexusq-btagent`, `nexusq-setupd`); the device already
> trusts the `pmos@local` build key baked in `/etc/apk/keys`, so `apk` installs our
> signed packages straight from it (no new key). `nexusq-control` **r20**
> `checkNexusUpdate`/`installNexusUpdate` (PROTOCOL **§12**), driven from the app's
> **Nexus Q** Settings section. **PROVEN LIVE** — took the reference Q `nexusqd` r10 /
> control r16 **→ r11 / r19** from the app, no cable. **LED-narrated** (nexusqd
> **r11**, two new primitives `progress`/`mblink`): the **mute LED blinks amber** =
> "update available" while the ring stays on the user's theme; a **determinate ring
> progress bar** while installing; a **green** flash on success. ⚠️ the install
> restarts `nexusq-control` itself so **the app link drops — EXPECTED, not a failure**
> (the app reconnects + re-checks the version). A `_nexus_install_lock` refuses a
> concurrent install (`busy`) rather than racing a second `apk upgrade`. **Scope:**
> daemons only — `device-google-steelhead` is ~191 MB (glibc-rt Roon base), over
> GitHub's 100 MB limit → config OTA waits on a glibc-rt split; the **kernel** stays a
> fastboot flash (the "System" track, next phase). **Companion app self-updates** on
> its own track → **1.9.5** (`versionCode 24`; download-bar + CDN-cache + false-fail
> fixes). Images **v1.11.5**/**v1.11.6** baked (v1.11.6 = control r19 + watchdog fix);
> **v1.11.7** (control r20 + nexusqd r11) baked; OTA repo serves **r11/r20** (live,
> device upgraded to r20 via the app). **WiFi:** the watchdog now also heals the **associated-but-no-route
> `nogw` wedge** (device **r61**, live-caught 2026-08-02) — NM stuck in "getting IP
> configuration" leaves an IP but no default route/gateway; the old code held `fails=0`
> in the `nogw` branch and **never healed the exact case it was built for**, now it
> counts as a bad check and bounces `wlan0`. Full record:
> `docs/2026-08-02-device-ota-and-wifi-nogw-heal.md`.
>
> **2026-08-02 — ✅ USB AUDIO INPUT (the Q as a toggleable USB DAC) + WiFi 5 GHz
> RESOLVED; v1.11.0 tagged.** The Nexus Q has **no optical/HDMI/line audio INPUT** —
> every port is an OUTPUT (DTS McASP0 = DIT/TX → `spdif-dit`; OMAP4 HDMI = DSS
> output-only via TPD12S015A; TI docs + teardown), so **USB is the only no-solder /
> no-Bluetooth digital audio in**. Kernel **r46** (`#47`) gains
> `CONFIG_USB_CONFIGFS_F_UAC2`; `nexusq-usb-gadget.sh` adds a `uac2.0` function
> (`c_chmask=3`/`c_srate=48000`/`c_ssize=2`/`p_chmask=0` — a USB **speaker**, not a
> mic), and **`nexusq-uac2-in`** (long-running user service, `KillMode=mixed`,
> SIGTERM-trap unload) loopbacks the `UAC2Gadget` capture into the default PA sink
> (TAS5713) — **mixes with Spotify/AirPlay/Roon**. A **4th per-service app switch**
> "USB Audio" (`nexusq-control` **r16** `SERVICES` += `nexusq-uac2-in.service`,
> **default-OFF**; app **1.7.0+16**). ⚠️ **`set_service` OFF now `disable`s the
> default-OFF units** (roon, usbaudio) instead of masking — `mask --now` `/dev/null`s
> a unit before stopping it, dropping `KillMode`/`ExecStop` so a module-owning service
> leaks its loopback; `mask` stays only for the vendor-default-ON units
> (spotify/airplay) via a new `vendor_on` flag. **Verified end-to-end on a clean
> v1.11.3 dev flash** (ON → TAS5713 RUNNING, OFF → 0 modules). Device runs dev build
> **v1.11.3** (untagged; device r60, control r16, watchdog r57+, patch 0044); last
> public tag = **v1.11.0** (2026-07-31). **WiFi:** the v1.11.0 "5 GHz TX degrades,
> open" item is **RESOLVED** — `brcmfmac roamoff=1` (device r56) + the new
> **`nexusq-wifi-watchdog`** (device r57, gateway-ping auto-heal, health →
> `/var/log/nq-health/wifi-watchdog.jsonl`) logged a **29 h clean run (2026-08-01)**.
> Full record: `docs/2026-08-02-usb-audio-input.md`.
>
> **2026-07-30 — ✅ FASTBOOT OVER SSH (kernel patch 0044) + v1.11.0 FLASHED and
> live; the device DIED (blown mains fuse) and was repaired.**
> **`systemctl reboot --reboot-argument=bootloader`** now drops the device into
> fastboot in ~15 s (`fastboot reboot` returns to Linux, no loop) — no more
> mains power-cycle. Root cause: mainline `omap44xx_restart()` carried the TODO
> `/* XXX Should save 'cmd' into scratchpad */` and dropped the reboot command, so
> `reboot bootloader` never reached the stock u-boot. RE'd from `vmlinux.bin`
> (`steelhead_reboot_notifier_handler` via `reverse-eng/tools/nqdis.py`): stock
> u-boot reads a NUL-terminated reason string from **SAR RAM `0x4A326A0C`**
> (`"normal"`/`"bootloader"`/`"recovery"`/`"recovery:wipe_data"`) which survives
> the warm reset. Fix = **patch 0044** (kernel r44 → **r45**, uname `#46`),
> guarded to `google,steelhead`, byte-for-byte stock. ⚠️ must be `systemctl` —
> busybox `reboot` doesn't forward the arg. **v1.11.0 flashed** — rootfs
> `v1.11.0-rc3` + boot `v1.11.0-rc4` (kernel `#46`, 44 patches), first v1.11.0 on
> the hardware (rc1–rc3 never flashed — the device died first); carries step-3
> streaming + Settings + brand icons + 0044; app 1.5.2 (own track). **Hardware:**
> the unit went dead-cold (LED dark, no enumerate) = **BLOWN MAINS FUSE**, nothing
> downstream shorted (fuse OL; 400 V cap rail + amp 470 µF caps all OL). The Q has
> an integrated **~35 W mains SMPS (85–265 VAC)**, power board PCB `2400-00053-4`;
> **micro-USB is service-only, cannot power it**. Correct fuse: **Schurter
> `0034.6614` — T800 mA/250 VAC slow-blow (T), TR5 radial, 5.08 mm** (GME 1511926);
> a fast fuse nuisance-blows on inrush. Repaired, **zero collateral damage**.
> Full record: `docs/2026-07-30-fastboot-over-ssh-and-mains-fuse-repair.md`.
>
> **2026-07-16 — ✅ v1.10.1 BUG-FIX RELEASE (5 fixes) — built, flashed,
> hardware-verified** (device **r49** / btagent **r4** / kernel **r44** `#45` /
> control r10 / setupd r4 / nexusqd r10 / firmware r2; app on its own track at
> **1.3.1+9**). (1) **Factory WiFi MAC FIXED** — kernel patch **0043** pins
> `local-mac-address = [f8 8f ca 20 48 e1]` on the DTS `wifi@1` node (mirrors the BT
> `local-bd-address`); `ethtool -P wlan0` now reports the factory MAC as PERMANENT
> (was the chip OTP `14:7d:c5:3a:35:b5`). Stock sourced it from the bootloader cmdline
> (efs/factory) — unreproducible; nvram is a placeholder brcmfmac ignores (chip has a
> MAC in OTP); the only route is DT (`brcmf_of_probe()` programs it over OTP). Also
> closes the onboarding-profile gap (NM `permanent` == factory MAC now). **Lease
> lookups on v1.10.1+ return to the factory MAC / `steelhead` hostname.** (2) **btagent
> fd leak FIXED** (r3 → r4) — `start_control()` was called from the 10 s `_tick` too,
> leaking one fd/tick until exhaustion (~1024) → crash with the socket removed → the app
> saw "bluetooth agent unreachable" every 3 s; `_tick` no longer opens it (fd flat at
> 8). (3) **onboard SIGSEGV every boot FIXED** (device r48 → r49) — the apk trigger now
> neuters onboard's `/etc/xdg/lxqt-tablet/autostart/` file (`Hidden=true`); 0 coredumps.
> (4) **librespot boot-race storm FIXED** (device r48 → r49) — wrapper wlan0-IPv4 wait
> 30 → 180 s; 0 restarts. (5) **App debug mode + Devices poll-error fix** (1.3.1+9, own
> track) — an always-on in-app connection log (method names only, never params) that
> found fix #2 on the first try, and the 3 s Devices poll now logs failures instead of
> flashing the red bar. Full record: `docs/2026-07-16-v1.10.1-bugfixes.md`. Open items
> carry forward — see "Open work".
>
> **2026-07-15 — ✅ SOFTWARE-PHASE STEP 2 SHIPPED: BT pairing from the app, BOTH
> directions, + the HDMI desktop on demand — RELEASED as v1.10.0** (device r48 /
> btagent r3 / control r10 / setupd r4 / nexusqd r10 / kernel r43 / firmware r2;
> app on its own track at **1.2.0+7**). **The framing that matters** (Petr's
> correction, which reframed the whole step): the Q has **no screen and no input
> device**, so **the app is the ONLY way to pair anything to it — it IS the Q's
> Bluetooth settings panel**. The original phase spec only imagined "let a phone
> pair for music"; it missed the half **only the app can do** — **outbound**, where
> the *Q* scans for and pairs a **mouse/keyboard**. That is a **different flow, not
> a variant**: a mouse never connects TO us; we must discover it and call `Pair()`
> on it. Shipped: **btagent r3** (control socket `/run/nexusq-btagent.sock`, 0600 —
> the stdlib-only bridge's only way into BlueZ; async `pair` that owns its own
> discovery), **control r10** (PROTOCOL §9 Bluetooth + §10 Desktop), **device r48**
> (bakes `/var/lib/systemd/linger/user` — load-bearing, or stopping the desktop
> kills the music), **app 1.2.0+7** (Devices screen). **Root cause it is built on:
> v1.9.0's `Pairable == Discoverable` invariant was keyed on the WRONG property**
> and silently broke OUTBOUND bonding — `Pairable` → `HCI_BONDABLE` → SMP bonding
> bit → kernel `store_hint` → bluez persists; without it a mouse pairs, connects,
> genuinely types, and **evaporates on reboot**. Now **ring ⇔ `Pairable`**, off at
> rest. ⚠️ **`bonded`, not `paired`** — `paired` alone LIES. Full record:
> `docs/2026-07-15-step2-bt-pairing-implemented.md`. Known-open: the v1.9.0 pairing
> flake, the factory WiFi MAC, **102.8 °C** under load, and no design review of the
> Devices screen — see "Open work".
>
> **2026-07-15 — ✅ ONBOARDING STEP 1 SHIPPED: BT onboarding ROOT-CAUSED + FIXED,
> RELEASED as v1.9.0** (built from `v1.9.0-rc5`, flashed + hardware-accepted;
> device r47 / setupd r4 / btagent r1 / nexusqd r10 / kernel r43 / firmware r2).
> **TWO independent bugs, BOTH ours, NEITHER hardware:** (1) `blueman-applet`'s
> **DisplayYesNo** agent forced SSP into **Numeric Comparison** → a Confirm/Deny
> dialog on the HDMI desktop that **nothing attached to the Q can click** (every bond
> timed out, mgmt `0x0e`); `RequestDefaultAgent` is last-writer-wins, so it also stole
> the default agent. (2) The app let the RFCOMM socket **bond on demand** — Android's
> implicit bond against an unbonded Just-Works peer collapses (`status 0x5` → `0x0e`)
> and surfaces as the misleading **"incorrect PIN"** toast. Fixes: **NEW
> `nexusq-btagent`** (single **permanent** `NoInputNoOutput` agent — A2DP needs a bond
> long after setupd exits — holding **`Pairable == Discoverable`** so the ring is
> honest: **`Pairable`, not `Discoverable`, gates bonding**), **setupd r4**
> (agent-less, **`RequireAuthentication=True`** → **PSK no longer in the clear**,
> `finishSetup` refused unprovisioned), **device r47** (blueman-applet suppressed —
> package stays; bluez `Class = 0x200428`), **app 1.1.1+5** (bond-first + secure
> RFCOMM; NFC claim scoped to the connect screen). ⚠️ **RETRACTED: "the BCM4330
> cannot complete SSP bonding"** — pairing + A2DP worked 07-09 and were
> **re-verified 07-15**; *never re-derive a hardware limit from a userspace symptom*.
> **rc5 = FAIL CLOSED:** `nexusq-setup-needed` discarded nmcli's exit code, so an NM
> wobble could arm setup mode on a **provisioned** device and leave it discoverable +
> pairable (the agent auto-accepts → a stranger gets a bond); btagent's
> `setupd_active()` now fails to **FALSE** so the ring can never go dark while the
> adapter is pairable. `startSetupMode` re-provisioning **tested + passing**.
> Final acceptance (fresh rc5): tap → **bond first try (0 failures)** → RFCOMM →
> WiFi joined → `finishSetup` → pairing window auto-closed; **0 PSK lines in the
> journal**. **OPEN:** `NEXUSQ_NO_WIFI=1` build flag (the dev image bakes WiFi →
> self-provisions → setup mode never arms; **this, not onboarding, is why the 07-14
> fresh build "wouldn't come up"**), a pairing flake (one run 2 failed attempts, 3
> later runs first-try — **not root-caused**), factory WiFi MAC injected nowhere,
> **102.8 °C under load** (past the 100 °C passive trip), librespot boot race,
> `onboard` SIGSEGV, and an **UNPROVEN** contactless-payment link. Full record:
> `docs/2026-07-15-bt-onboarding-root-caused-blueman-agent-and-bond-first.md`.
>
> **2026-07-14 — v1.9.0-rc3 built + flashed; "NOT autonomous" ⛔ SUPERSEDED by
> 2026-07-15 (above).** The dual-agent hypothesis was RIGHT; the insecure/unbonded
> RFCOMM "workaround to REVISIT" is **RETIRED** — it was **stock parity** (stock never
> bonded during onboarding and accepted a cleartext PSK), and we deliberately moved
> **beyond** stock. Keepers that still stand: Phantasm BT firmware (r2), RFCOMM ch
> 3→22, BT-MAC D-Bus fallback, setup-stays-armed, nexusqd r10 spin-speed + LED
> feedback, device deps/timezone. Record (superseded):
> `docs/2026-07-14-bt-onboarding-state-as-is.md`.
>
> **2026-07-13 — ONBOARDING STEP 1 IMPLEMENTED (13/13 coding tasks, commits
> `ae8f499..cb03cf7`, pushed; targets v1.9.0 — build/flash/acceptance = plan
> Task 14, continues on the LINUX machine).** App-driven WiFi onboarding for
> the display-less Q: NFC tap → BT RFCOMM provisioning → WiFi join →
> name/room/theme → outro. New **`nexusq-setupd`** daemon (BlueZ Profile1
> RFCOMM, UUID `8e1f0cf7-…f3d3a`, Just-Works, `ExecCondition
> nexusq-setup-needed`, psk never logged; 23 host tests), `nexusqd` r9
> **`spin R G B`** setup animation, `nexusq-control` r9 identity file
> `/etc/nexusq/device.json` + **`startSetupMode`**, **NFC payload = live
> connection info** (device r44 — closes the standing backlog item; the unit's
> `NQ_NFC_MESSAGE` override REMOVED, a final-review catch), companion
> **8-screen setup wizard** + Kotlin BT channel + stock-asset pipeline
> (gitignored Google assets; 14 Flutter tests). PROTOCOL.md §8 written.
> Also: repo-wide **`.gitattributes` LF enforcement** (`cb03cf7`) after a CRLF
> worktree broke the dockerized build — committed blobs were never poisoned
> (msys pipe-translation measurement artifact). **Nothing flashed yet** —
> device runs v1.8.2; see HANDOFF.md "WHERE TO CONTINUE" +
> `docs/2026-07-13-onboarding-step1-implementation.md`.
>
> **2026-07-13 — v1.8.2: IDLE POWER — the "hot idle" was an OBSERVER ARTIFACT; the
> real fixes are the governor + OUR healthd.** A 686 s true-idle study (v1.8.1)
> showed any ssh/diag session heats the die to 74–79 °C in seconds (cooling
> constant ~10 s); the true unobserved floor is **~65–66 °C**. Real faults found:
> **74 % of idle at ≥700 MHz/≥1203 mV** (ondemand jump-to-max on ~1000 microburst
> wakeups/s — twd 168/s, WiFi SDIO 29.5/s, AVR i2c 15.5/s — → a 17.5 trans/s
> sawtooth) and **pid 1 as the top userspace idle consumer (3.4 %)** — OUR
> nq-healthd ran 5 systemctl/5 s and queried librespot on the SYSTEM manager where
> it hasn't existed since r31 (**`ls_active`/`ls_restarts` silently broken
> r31–r38**); plus ~7.5 s CPU of `user@0` churn per ssh login. Fixes (kernel
> **r43** `#44` defconfig-only + device **r40**; r39 burned on the systemd-261
> cross-user-socket gotcha — correct form `systemctl -M user@ --user`): default
> governor **`conservative`** (won the live A/B/C: 350 MHz 51.5 %, 4.16 trans/s,
> coolest; tuned-ondemand was a REGRESSION — slower sampling does NOT tame
> microbursts), **nq-healthd rewritten process-first** (cached MainPID + /proc
> liveness; systemctl only on transitions), baked **root linger**. Payoff (542 s
> re-study): 350 MHz 25.6→**56.7 %**, transitions →**4.25/s**, pid 1 →**0.10 %**,
> idle **settles at 350 MHz**. Acceptance PASS (`nq-captures/20260713-102339/`);
> NEW 4th external journal residual (one-shot NM vendored-libsystemd assert at the
> RTC→NTP jump) dispositioned in the boot-error inventory. Remaining floor ~65 °C
> = C1-only MPUSS (C2+ blocked on serial); next idle items: HDMI desktop DPMS
> policy (p3), `user@10000` manager watch (1.28 %).
> See `docs/2026-07-13-idle-power-governor-and-pid1-churn.md`.
>
> **2026-07-12 — CRACKLE CLOSED: TWO INDEPENDENT LAYERS, BOTH FIXED (kernel r41 +
> r42, hardware-verified; user-confirmed perfectly clean playback).** (a)
> load-correlated component → **r41** patch **0041** (sDMA `CCR_READ_PRIORITY` on
> the cyclic/audio channel + GCR `HI_THREAD_RESERVED=1`; verified live
> `GCR=0x00011010`, ch20 CCR bit6=1) — after r41 the crackle was load-INDEPENDENT,
> which isolated (b): a metronomic ~1/s click from **two free-running crystals** —
> mainline reparents the DPLL_ABE reference (`CM_ABE_PLL_REF_CLKSEL`) to sys_32k
> while the TAS5713 MCLK derives from DPLL_PER/sys_clkin 38.4 MHz (~21 ppm ≈
> 1 sample slip/s @ 48 kHz); stock x-loader + bootloader lock DPLL_ABE from
> sys_clkin at exactly 98.304 MHz and our port was undoing it → **r42** patch
> **0042** (DTS `assigned-clocks` on `&mcbsp2`: reparent → `sys_clkin_ck`, relock
> 98304000; `clk_summary`-verified on `#43-postmarketOS`). **v1.8.1 = kernel r42**
> (user decision; the earlier same-day r41-only build of that version was
> superseded and overwritten). First full flash exposed the empty `./firmware/`
> overlay on the Windows machine (rootfs without WiFi/BT firmware) — the **FINAL
> v1.8.1 image was rebuilt on Ubuntu the same evening** (all gates PASS, firmware
> staged), **flashed + acceptance-passed 10/10** (`nq-captures/20260712-233542/`:
> both audio fixes live, WiFi + BT restored — WiFi lease moved `.195`→`.184`
> router-side, don't hardcode it — dmesg err/warn empty, 0 failed units).
> ⚠️ Repo gotcha recorded: the DTS ships **via `kernel/patches/`** —
> editing `kernel/dts/` alone is a silent no-op (the first r42 build was; caught by
> DTB verification). See
> `docs/2026-07-12-audio-crackle-closed-sdma-priority-and-dpll-abe.md`.
>
> **2026-07-09 — v1.8.0: BLUETOOTH A2DP RELIABLE + CRACKLE ISOLATED TO THE OUTPUT
> PATH.** The BCM4330 BT HCI runs over UART2; our DTS BT node had **no `max-speed`**,
> so `hci_bcm` left `oper_speed=0` and never synced the host UART to the firmware
> baud → `hci0: Frame reassembly failed (-84)` (EILSEQ), tx timeouts, phantom
> "Connected", A2DP in corrupt bursts. Kernel **patch 0040** sets
> `max-speed = <3000000>` (stock 3 Mbaud) → **verified live**: reassembly failures 0
> (was 26+), addr correct, pairing + A2DP stable + user-confirmed. **This** (not
> coexistence, not HFP/SCO — both earlier wrong) was the real cause of every past BT
> instability. A2DP is now a baked capability (`phone → BT → PA bluez_source →
> TAS5713`). With A2DP working, the crackle experiment ran: **A2DP crackles the SAME
> as librespot** → the crackle is in the shared **output** path (PA → TAS5713 → sDMA
> → McBSP2), confirming the DMA-contention diagnosis; the **sDMA `HIGH_PRIORITY`
> kernel fix is the outstanding crackle task** _(done 2026-07-12 as r41 — plus the
> second r42 clock-drift layer; see the top note)_. The burned **v1.7.4** bake is reverted
> to a safe subset (kept `tsched=0` + Speaker-unity pin; dropped THRESHOLD service,
> 600 ms buffer, RT configs). Package: `linux` **r40**, `device-google-steelhead`
> **r38**. BT fix verified live (boot.img); full image built, on-device verification
> pending _(v1.8.0 tagged 2026-07-10)_.
> See `docs/2026-07-09-bluetooth-uart-max-speed-and-crackle-isolation.md`.
>
> **2026-07-08 — v1.7.0 (tagged release): NFC TAP-TO-SEND.** Tap a phone on the
> dome → the Q pushes a short text over NFC, shown in the companion app. Uses
> **reverse-HCE** (the 2011 PN544 can't host-card-emulate and Android Beam is gone,
> so the phone runs a HostApduService and the **Q is the ISO-DEP reader**). Enabler:
> kernel **patch 0037** — the pn544 driver now RATS-activates **any** ISO-DEP target
> (was Mifare-DESFire-only), so a modern Android HCE phone (ATQA 0x0004 / SAK 0x20)
> is reachable. Device `nexusq-nfc-send` daemon (owns `nfc0`, neard not installed) +
> companion native HCE. v1.7.0 also bundles the built-but-untagged work since
> v1.6.10 (PA-centric audio v1.6.14–16, volume dial → PA, ethernet-default,
> companion auto-reconnect). Package state: `device-google-steelhead` **r33**,
> `linux` **r37**, `nexusqd` **r7**, `nexusq-control` **r7**. VERIFIED on device.
> See `docs/2026-07-08-nfc-tap-to-send-reverse-hce.md`.
>
> **2026-07-06 — v1.6.10: THE BOOT LOG IS GENUINELY CLEAN (PUBLIC release in
> progress, no tag from here).** v1.6.9 still booted with **~15 err/warn lines**;
> v1.6.10 closes **all** of them — every one root-caused + fixed with a real fix,
> plus two authorized exceptional downgrades and two honestly-documented external
> lines. **Acceptance (clean flash, device `r28` / kernel pkgrel `35` / uname
> `#36`): `dmesg -l err,warn` EMPTY; `journalctl -b -p warning` = ONLY 3
> genuinely-external residuals.** Kernel patches **0033–0036** (brcmfmac
> nowarn-clm, drop HW_BREAKPOINT arch-select, L2C→pr_debug downgrade, btbcm
> 43:30:A0 BD_ADDR), defconfig **BPF** (`BPF_SYSCALL`/`BPF_JIT`/`CGROUP_BPF`) +
> `EXT4_FS_POSIX_ACL` + `SYN_COOKIES`, DTS `&pmu interrupt-affinity` / `&gpmc
> disabled` / `local-bd-address`, device pkg r22→r28 (PA autospawn off, dns-filter
> lo-guard, bluetooth confdir 0755, librespot readiness gate, bluetoothd
> `main.conf [LE]`, nsresourced disabled), new `firmware-google-steelhead` (r1,
> board-named brcmfmac symlinks). boot.img +~0.3 MB (BPF) → still < 8 MB.
> **BD_ADDR** now the real per-device `F8:8F:CA:20:49:E5` (was placeholder
> `43:30:A0:00:00:00`). **Whack-a-mole lesson:** the systemd IP-firewall notice
> fires once for the FIRST unit with `IPAddressDeny` — can't kill it per-unit,
> needs BPF or nothing. **No-serial lesson:** deep cpuidle C2/C3 stays BLOCKED
> (feasible code, but the suspend-to-RAM de-risk HUNG on resume and there is no
> serial console to debug it blind — deferred until serial exists). **3 external
> residuals:** eth-lan DHCP on a DHCP-less direct cable (environmental), kscreen
> `.service` D-Bus naming (upstream libkscreen), avahi No-NSS-mDNS (`nss-mdns`
> unpackaged). Thermal watch: peak ~94–99 °C under sustained load (no throttle).
> See `docs/2026-07-06-bootlog-cleanup.md` (rc1→rc5) + the v1.6.10 update in
> `docs/2026-07-02-boot-error-inventory.md`.
>
> **2026-07-06 — v1.6.9 BOOT-LOG CLEANUP: the boot log is now clean (PUBLIC
> release in progress).** The last two cosmetic log-noise items are fixed
> (device pkg **r23**, kernel **unchanged** `6.12.12-r32`/`#33`; **no functional
> change**): (1) **gkr-pam** "couldn't unlock the login keyring" on every ssh
> session — `/etc/pam.d/base-auth`+`base-session` drop the desktop-keyring PAM
> lines (gnome-keyring stays as an nm-applet/gvfs/webkit dep; `pam_systemd`
> preserved); 0 gkr lines verified. (2) **PulseAudio `module-alsa-card`** on the
> omap-hdmi-audio card — a `PULSE_IGNORE` udev rule; the r22 attempt pinned
> `KERNEL=="card1"` and was REJECTED (ALSA index is probe-order dependent — HDMI
> was card2 that boot), r23 matches the backing platform device
> `KERNELS=="omap-hdmi-audio.1.auto"` (index-independent). **bluetoothd** U5 left
> documented-benign. **Acceptance on r23 = ACCEPT:** 0 failed units, gkr=0, HDMI
> noise=0, eth cold-init works, WiFi/NFC/CPU healthy, no new regression; residual
> err/warn = the known-benign set. **Thermal watch:** peaked ~98–99 °C under
> sustained dual-core load (below the 100 °C trip, no throttle). **Backlog is now
> PROJECTS only:** NFC long-lived userspace (tap-to-pair), deep cpuidle C2+, the
> thermal-headroom watch. See `docs/2026-07-06-bootlog-cleanup.md` and the v1.6.9
> update in `docs/2026-07-02-boot-error-inventory.md`.
>
> **2026-07-06 — ETHERNET COLD-INIT FIXED, task #17 FULLY CLOSED (ships as
> v1.6.8, PUBLIC release in progress).** The LAN9500A "enumeration
> intermittency" was **not a kernel/ehci race** (correcting the note below) — it
> was a **pinmux miss**: `gpio_1` NENABLE (the LAN9500A power-enable) is pad
> `kpd_col2` @ CORE padconf `0x186`, but `ethernet_gpios` muxed only `gpio_62`
> NRESET (`0x08c`), so gpiolib drove the DATAOUT latch (debugfs "asserted")
> while the pad stayed safe_mode → the chip was never powered → PORTSC CCS=0 on
> cold boot. The "3/3 vs 0/3 boots" was stock priming (warm reboots from a stock
> RAM boot kept the chip attached). Fix: DTS `ethernet_gpios` +=
> `OMAP4_IOPAD(0x186, PIN_OUTPUT | MUX_MODE3)` (patch 0003; kernel pkgrel **32**,
> uname **`#33`**, commit **e33a1b4**); the `#31`/6c869e8 2500ms "settle" is
> reverted as a false positive, and the non-stock `gpio_159`/`0x164` mux dropped.
> **Gold-validated:** clean flash of `#33` + a true cold power-cycle → `eth0`
> 100Mbps/Full, 0 failed units. Task #17 is now fully closed (enumerate + link +
> the v1.6.7 NM serverless-DHCP-loop fix). See
> `docs/2026-07-06-eth-coldinit-resolved.md`.
>
> **2026-07-05 — v1.6.7 RELEASED + FLASHED (tag `v1.6.7` = kernel `#29`
> unchanged + device pkg r21: baked eth NM profiles + `led_static` healthd
> guard).** Accepted on device 2026-07-05: 3 clean boots, zero failed units,
> wait-online green, `led_static` guard live (33× info / 0 false CRIT in 91
> samples), NFC clean probe, factory WiFi MAC/.195, CPU/power nominal.
> **Task #17 NARROWED, not closed** (correcting the note below): the NM
> retry-loop half IS fixed and shipped, but the **LAN9500A enumeration
> intermittency is back** — 0/3 acceptance boots enumerated (USB CCS=0) vs 3/3
> on 2026-07-03/04 with the byte-identical kernel; a kernel/ehci bring-up race
> (patches 0006/0008/0012 area), not cpufreq, not r21. With the chip absent
> the boot stays clean (graceful degradation, verified ×3). See the 2026-07-05
> addendum in `docs/2026-07-04-ethernet-resolved-and-led-guard.md`.
>
> **2026-07-04 — v1.6.6 RELEASED (tag `v1.6.6` = the accepted `#29`/r20 image),
> and both post-acceptance open items CLOSED the same day:** (1) **ETHERNET
> RESOLVED, task #17 closed** — the `#29` "carrier flap" was NetworkManager's
> auto-generated-profile serverless-DHCP retry loop (deactivate's MAC reset
> bounced the LAN9500A carrier, the carrier event re-armed autoconnect; ~47 s
> period), not the link: NM detached, carrier held 90+ s / zero transitions /
> 0 errors. Fixed by baked eth0 profiles (device pkg **r21**, hot-deployed):
> `no-auto-default=eth0`, `eth-lan` (DHCP, `cloned-mac-address=permanent`,
> one retry), `eth-direct` (static 10.42.0.2, manual) + host profile
> `eth-direct-host`; `nm-online -s` rc=0, `ssh root@10.42.0.2` works.
> (2) **`led_frozen` static-by-design guard shipped** (healthd r21 +
> nq-health-report): crit only with distress co-signal, healthy static frame →
> info `led_static`. See `docs/2026-07-04-ethernet-resolved-and-led-guard.md`.
>
> **Flashed + acceptance-verified 2026-07-03, released 2026-07-04 as v1.6.6:** the
> boot-error-inventory fix batch — kernel patches 0023–0028 (twl6030 vsel/VC
> voltages, C1-only cpuidle replacing `cpuidle.off=1`, ti-sysc clkdev,
> phy-generic vbus, pwrseq clk-settle), governor back to `ondemand`, `CLK_TWL=y`
> + CLK32KG WiFi/BT clock fix, McPDM include dropped, PVDD supplies, NFC node
> disabled (then called "dead chip" — retracted, see batch 2 below), stable
> WiFi MAC, pipewire-autostart topology fix,
> baked-in ssh/WiFi access. **On device (`6.12.12 #27`, r19): 9/10 targeted
> dmesg error classes gone, zero failed units, governor `ondemand` @ exact OPP
> voltages, key-based `root@` ssh over gadget+WiFi, stable WiFi IP
> `192.168.20.175`.** Newly opened: the B22 `twl: not initialized` ×22 burst,
> B23 twl fck osc-rate, two nq-healthd tooling bugs, optional factory-MAC bake.
> See `CHANGELOG.md` [Unreleased] + `docs/2026-07-02-boot-error-inventory.md`
> §"FLASH-VERIFIED 2026-07-03".
>
> **BATCH 2b — FLASHED + ACCEPTED 2026-07-03 (kernel pkgrel 28 = uname `#29`,
> device r20): NFC IS FIXED AND WORKING.** The stock RAM-boot discrimination
> test (run during the flash cycle) proved the PN544 healthy and exposed the
> real bug: our `nfc_pins` muxed the **dpm_emu debug pads**
> (`0x1b4/0x1b6/0x1b8`) instead of the real `usbb2_ulpitll_dat1/2/3` pads
> (`0x16a/0x16c/0x16e`) — fixed in patch 0003, node re-enabled; `#29` detects
> `nfc_en polarity : active high` cleanly, `nfc0` registered. Batch 2 items all
> verified: B22 gone (patch 0030, `twl: not initialized` count = 0), B23 gone
> (0031), healthd led/vdd fixes live (0029 + r20), **factory WiFi MAC
> `f8:8f:ca:20:48:e1` on air — final IP `192.168.20.195`**. TWL6040 correction
> shipped (nodes/config removed). NEW: **ethernet partial comeback** — carrier
> up for the first time since v1.4.0 but flapping, DHCP never completes
> (task #17 lead); and `led_frozen` still needs a static-by-design guard
> _(both closed 2026-07-04, see the top note)_.
> This image **was released as v1.6.6 on 2026-07-04**. See
> `docs/2026-07-03-nfc-pinmux-fix-and-batch2b-acceptance.md` +
> `docs/2026-07-02-boot-error-inventory.md` §"BATCH 2b".
>
> **v1.6.5 (2026-07-01)** _(superseded by v1.6.6)_**.** A batch of device-side fixes + companion
> features on the v1.6.3 image (an interim **v1.6.4** was flashed internally to test the LED
> keepalive but never published — folded into v1.6.5; the 1.6.3 → 1.6.5 gap is intentional).
> Final pkgrels: `nexusqd` **r5**, `nexusq-control` **r4**, `device-google-steelhead` **r17**;
> `boot.img` byte-identical to v1.6.2/v1.6.3 (kernel unchanged). (1) **librespot no longer
> crash-loops on a fresh boot** — the ALSA `NexusQ` softvol control didn't exist yet when
> librespot opened its mixer (control created lazily on first PCM open, recreated empty each
> boot); `librespot.service` now bootstraps it with an `ExecStartPre` (`aplay … nexusq_soft`)
> — also fixes companion volume. (2) **color themes are now a BREATHING OVERRIDE** — new
> `nexusqd breathe R G B` (`CTL_BREATHE`) pulses the compositor manual layer (priority 8) in
> the theme hue with the same throb as the idle screensaver, **always visible** (over the
> music visualizer / a blanked screensaver); a companion theme maps to **just** `breathe R G B`
> (blue/warm/cool/rose/smoke/off). (The earlier screensaver-retint approach was reverted —
> it was invisible once the screensaver blanked / while music played.) (3) **the 5 music
> visualisations are selectable from the app** — bridge `setScene`/`listScenes`
> (→ `auto` + `scene 0..4`) + a separate app picker; color theme (breathing override, prio 8)
> and visualisation (music, prio 7) are independent. (4) **app-mute now lights the device
> mute LED** — new `nexusqd muted 0|1` (`CTL_SETMUTED`) calls the same `apply_mute_led()` the
> hardware key drives; the bridge's volume/mute path sends it. (5) **the LED ring no longer
> goes dark after a long idle** — the `steelhead-avr` fw starves without periodic frame
> *commits* once the screensaver locked/blanked and `nexusqd`'s `memcmp` write-gate went
> silent; fixed with a 1 Hz keepalive (`AVR_KEEPALIVE_S=1.0`). _(Deployed; "never wedges
> again" still needs an overnight idle soak — the wedge took ~20 h.)_ (6) **the companion
> bridge is reachable over WiFi** — new nftables drop-in `55_nexusq-control.nft` opens TCP
> 45015 on `wlan*`. _(Deferred to **v1.6.6**: companion volume/mute act on the ALSA softvol +
> mute LED but do NOT mirror to the LXQt desktop taskbar — app vs desktop can diverge; see
> HANDOFF.md.)_ See `CHANGELOG.md` ([1.6.5]),
> `docs/2026-07-01-led-ring-avr-starvation-keepalive.md` and
> `docs/2026-07-01-librespot-softvol-bootstrap-and-breathe-scenes.md`.
>
> **v1.6.3 (2026-06-30).** **A companion app and its on-device
> `nexusq-control` LAN bridge now ship** — a phone/desktop remote for the Q (volume,
> LED theme + brightness, now-playing), replacing the dead 2012 Google companion app.
> `nexusq-control` is a pure-Python3 daemon (new noarch aport `pmos/nexusq-control`,
> `userspace/nexusq-control/`) on **TCP 45015**, advertised over mDNS **`_nexusq._tcp`**,
> speaking a line-delimited JSON v1 protocol (`companion/PROTOCOL.md`). It fans out to:
> an ALSA **`nexusq_soft` softvol** (control `NexusQ`, layered on the v1.6.2 tee) for
> volume — the **same knob librespot uses** (`--mixer alsa --alsa-mixer-control NexusQ`),
> so Spotify-Connect and companion volume stay in lockstep — `nexusqd` over
> `/run/nexusqd.sock` for LED **theme + brightness** (new `nexusqd brightness <0-255>`),
> and a `librespot --onevent` hook for **now-playing**. The companion (`companion/app`)
> is a cross-platform **Flutter** app (sphere UI, animated ring, mDNS auto-discovery),
> built on the phone — **not** in the device image. The bridge is enabled at boot via a
> systemd preset (`95-nexusq.preset`) and its unit carries **no `After=`** ordering (an
> `After=nexusqd.service` formed a boot ordering cycle that systemd broke by **deleting
> the bridge's start job**, so it never auto-started — fixed by dropping `After=`).
> **Verified live:** the bridge auto-starts (`active`), answers every protocol method,
> volume works, and the LED visualizer still tracks playback. Transport
> (play/pause/next) is `unavailable` in v1 by design (librespot has no local transport
> API). See `CHANGELOG.md` ([1.6.3]) and `docs/2026-06-30-companion-app-RE.md`.
>
> **v1.6.2 (2026-06-30).** **The LED music visualizer now reacts to
> Spotify playback.** v1.6.1 sent librespot straight to the speaker, so nexusqd's
> snd-aloop audio tap got nothing and the ring stayed idle; v1.6.2 makes the `nexusq`
> ALSA PCM a TEE (`multi` + `route`) that duplicates the 48 kHz stereo to BOTH the
> TAS5713 speaker AND `hw:Loopback,0`, and adds `/etc/modules-load.d/snd-aloop.conf`
> to auto-load the loopback. nexusqd's existing `arecord` on `hw:Loopback,1` drives
> the FFT/beat ring while the speaker plays (speaker = timing master, loopback slave
> is `plughw` so it never blocks playback). `device-google-steelhead` pkgrel 12;
> verified live (ring pulses to music, no ALSA/xrun, NRestarts=0). See `CHANGELOG.md`.
>
> **v1.6.1 (2026-06-29).** **TAS5713 speaker audio works** and
> **Spotify Connect (librespot) is baked into the build.** The v1.6.0 speaker path
> played exactly 2× too fast — fixed by kernel patch 0022 (derives McBSP2 `CLKGDV`
> from the real fclk + a minimal I2S frame); on-device a 60 s clip now plays in
> **60.00 s** (was ~30 s). `device-google-steelhead` (pkgrel 11) now ships the enabled
> `librespot.service`, the `nexusq` ALSA PCM (`asound.conf`, by card NAME) and the
> `60_spotify.nft` drop-in, so the Spotify "Nexus Q" target survives a flash. See
> `CHANGELOG.md` and `docs/2026-06-29-spotify-connect-and-tas5713-2x-speed.md`.
>
> **v1.6.0 (2026-06-28).** Added a **working armv7 `python3`** on the
> device — flash-verified from a clean flash. The fix was the byte-exact all-RAW
> `raw2simg.py` flash (the on-device SIGSEGV was a flash bug, not a build bug); v1.6.0
> ships a plain default-linker (bfd) `python3` rebuild with a build-integrity gate as a
> safety net (a gold-linker workaround was tried and dropped as unnecessary).
> `onboard`/`blueman`/`sleep-inhibitor`/`gdb` are no longer down. Plus zram swap and
> user namespaces. See `CHANGELOG.md` and `docs/2026-06-28-session-findings.md`.

## Open work (2026-07-15) — the repo IS the tracker

> Findings and follow-ups live here, not in a task app.

### Open — after the 2026-11-18 SDIO wedge (device r134, v2.1.4)

Capture: `nq-captures/20261122-142459/` (Prague Q, diag after r134). Context in
`docs/2026-11-21-wifi-sdio-wedge-escalation.md`.

- [ ] **NetworkManager crashed during the wedge**: a SIGSEGV core on the Prague
      Q, `/var/lib/systemd/coredump/core.NetworkManager…zst`, 2026-11-18 08:04:57,
      two minutes after the wedge began. Read it with `coredumpctl info`, find
      whether it fed the outage, record it in the wedge doc and fix it.
- [ ] **A chip reset is followed by one `brcmf_escan_timeout` ~20 s later**: seen
      after each of the three forced resets on 2026-11-21 (374–490 s); every
      reset still recovered in under 40 s. Find whether it is our bring-up order
      after the rebind (stock-parity) before the reset rung meets a real wedge.
- [ ] **The cottage Q logged a WiFi repair**: Home Assistant shows
      `wifi_repairs` = 1 at 2026-11-21 19:15 UTC, on device r133 (no ladder yet).
      Read its watchdog log at the next visit.
- [x] (2026-12-20: not reproduced on v2.4.0, two restarts took 0.6 s and 0.4 s) **Watchdog stop takes ~40 s**: `systemctl restart nexusq-wifi-watchdog`
      after the r134 install hung that long; the shell likely defers SIGTERM
      until its `sleep 30` child exits. Check and make the stop prompt.

### Open — the 2026-11-14 cottage Q findings (Spotify drop, failed upgrade, OTA experience)

Diagnosis in `docs/2026-11-14-spotify-connection-drop.md`; the upgrade and OTA items below.

- [ ] **Take librespot 0.8.0-r100 and nexusq-control r69 to the units**: build (armv7, first Rust
      package in the tree) on the desktop or macOS — not on Omarchy Mac, whose 16K-page kernel breaks
      qemu-arm (2026-11-14) — and only once Alpine edge armv7 has rust 1.100.0 (it had 1.99.1 while the
      other arches had 1.100.0, and crossdirect refuses the skew: `rustc version mismatch`), on a
      fleet-keyed volume; install on the cottage Q, confirm `apk info -v librespot` and that the
      bridge restarted the stale librespot, then a long listen with the journal watched for
      `Connection to server closed (…); reconnecting`; an AP drop forced while playing
      (`ss -K` on librespot's :443 socket, if the kernel has INET_DIAG_DESTROY) must not stop the
      music or move the volume. Full diag sweep after. Then the Prague Q, then publish the OTA.
- [ ] **Pin the overrides on the units.** A Q upgrades against Alpine edge/testing, so a newer
      pkgver of librespot, shairport-sync, speexdsp or alsa-utils at Alpine outranks our build
      between our releases (shairport-sync's did, 2026-10-10). `depends="pkg~ver"` is not an option
      as such: pmbootstrap fails on version operators in depends (device APKBUILD, r103 note).
      Candidate: tag our repo in `/etc/apk/repositories` (`@nexusq`) and keep `pkg@nexusq` in the
      world, set by the bridge before its `apk upgrade`; design and test it in a container.
- [ ] **Track the other overrides** (shairport-sync, speexdsp, alsa-utils) with an
      `upstream/upstream.json` and `APKBUILD.alpine` each, so `scripts/check-overrides.py` covers them.
- [ ] **The diagnostics mode can restart a playing service right after a bridge restart**
      (`Diagnostics.step`, found in the 2026-11-14 review): its `busy` reads only the bridge's
      `nowPlaying`, empty in a new bridge. Use `_unit_streams` there too, as StaleUserServices does.
- [ ] **librespot-nexusq's comment still says `--initial-volume` is SET** (lines 91–97): since
      librespot r101 every Spirc takes `mixer.volume()`, so the flag is only defence in depth. Fix
      the comment with the device package's next revision (not worth a pkgrel of its own).
- [ ] **A round-trip test for every Spirc's read-then-write of the level**
      (`userspace/nexusq-alsa-vol/tests/test_player_mappings.c` checks only Spotify's own grid):
      arbitrary sink levels (15 %, 37 %, raw `pa_volume_t`) must move by a few units at most.
- [ ] (2026-12-20: fixed in device r143 and nexusq-sgx r2; tick once seen on a unit) **First-boot errors seen again on v2.3.1** (`nq-captures/20261214-225827/`):
      `userspace/nexusq-sgx/nq-sgx-fetch` gives the DDK's LICENSE only the TI origin (check whether
      the Maemo mirror carries it), and `pmos/device-google-steelhead/nexusq-wifi-watchdog:420`
      `wc -l < "$LOG" 2>/dev/null` lets ash's redirect error escape on a boot without the log.
- [ ] **Report pmbootstrap's checksum copy-back under abuild 3.19 upstream** (`pmb/build/checksum.py`
      `update()` copies the APKBUILD back with `run.user(["cp", …])`, which cannot read abuild 3.19's
      0600 file of uid 12345): issue or MR, ask Petr before posting; drop `docker-build.sh`'s
      PATCH_CHECKSUM once a `PMBOOTSTRAP_REF` bump carries the fix.
- [ ] **A nexusq-diag check that each override installed is ours** (librespot, shairport-sync,
      speexdsp, alsa-utils at their aport's pkgver-rpkgrel).
- [ ] **Offer 0007 (every Spirc keeps the mixer's volume, r101) upstream, and add the field log to
      librespot PR #1871** — ask Petr before posting.
- [ ] **A system upgrade is killed after 600 s mid-transaction** (`install_system_update`,
      `timeout=600`): on 2026-11-14 the cottage Q's 393-package upgrade from r117 died at package
      260/393 and the app reported "apk upgrade did not respond"; apk 3 writes its database at the
      end, so the files were new and the database old until a second run finished. Never SIGKILL apk
      mid-commit: download first (interruptible), install in its own unit, a stall watchdog.
      **Implemented 2026-11-15** (control r70, docs/2026-11-15-ota-jobs.md); open until a device
      has taken an update as a job (see "Take the OTA jobs to a unit" below).
- [ ] **The OTA experience**: the app gives up on the call after 60 s and then sees only "busy";
      the ring spins indeterminately. Install as a background job with phases and real progress
      (apk 3 `--progress-fd`), pushed to the app, the ring and Home Assistant's update entity,
      surviving the bridge's restart and a reboot, with a result at the end.
- [ ] **`NetworkManager-wait-online` stays failed after a boot without DHCP** (Prague Q, found in the
      2026-11-15 sweep, `nq-captures/20261115-195542/`): after the 2026-11-06 mains cut the router's
      DHCP came up ~11 min after the Q (first lease at 702 s); the WiFi watchdog healed it as designed,
      but the unit sat `failed` for nine days and turns every later sweep WARN. Decide what the unit
      should do when the network is late — nothing on the Q needs network-online to boot — rather
      than mask it.
      **Implemented 2026-11-15** (control r70, mqtt r18, app 1.28.0+70); open until seen on a unit.
- [ ] **Take the OTA jobs to a unit** (control r70, mqtt r18, device r133, rootfs-ab r7, app 1.28.0+70):
      build on macOS or the desktop. **The Prague Q first, never the cottage Q first** (out of reach
      for weeks; a first device run with fault injection is when a unit gets stranded). The first
      update TO r70 runs on the old bridge (r69), so install r70 that way or by `apk add`, then
      publish a test release and watch a job end to end: the ring's two colours, the app card,
      HA's percent, `journalctl -u 'nexusq-ota@*'`. Fault injection there: restart the bridge
      mid-job (the job goes on), reboot mid-download (resumes from the cache), reboot mid-install
      (finishes at the next boot), no network at boot with a resume pending (retries, then the
      cached lists), a near-full disk (refused before the download). Full diag sweep, incl. CPU
      frequency and VDD_MPU against the OPP. Only then the cottage Q, as an ordinary update.
      **2026-11-15:** control r70, mqtt r18 and rootfs-ab r7 built (desktop, fleet key) and
      installed on the Prague Q by `apk add` at 19:54 (from r68 / r17 / r6; the one apk error was
      the transaction's trigger). A hand `apk add` restarts neither daemon: both kept running the
      old code until `systemctl restart nexusq-control nexusq-mqtt` (19:55). Device r133 is not
      built — see the next item; the Prague Q stays on r132 (only the diag's `UPDATE_JOB` section
      is missing, nothing in r70 needs it).
      **2026-11-15, 22:24:** the first System update from the app failed in its plan step,
      "could not work out the update: apk exited 1". apk still flags `postmarketos-mkinitfs`
      (`f:s`, its 2.12.0-r1 trigger), so every apk run exits 1 with "1 error". The install
      tolerated that, the new plan step did not. Fixed in control r71 (CHANGELOG). The flag stays
      on the Prague Q on purpose: the r71 job has to pass with it, and the plan upgrades mkinitfs
      to 2.12.2-r0, which should clear it.
      **22:41:** the second job passed its plan and failed 7 s into the download: `apk fetch`
      takes no `name=version` (apk 3.0.8 and 3.0.9), and the r70 tests used a fake apk that did.
      Fixed in control r72 (fetch by name). The published repo holds control r68 / mqtt r17 /
      rootfs-ab r6, and a System update's `--available` would have gone DOWN to them. So the test
      ran against a temporary signed repo (fleet key) served from the desktop with only control
      r72, mqtt r18 and rootfs-ab r7, added to the Prague Q's `/etc/apk/repositories` and removed
      afterwards. **22:52–23:01: the first job end to end.** Plan 254 changes / 226 MiB, the
      download in about 7 min with the app card's MB, packages and ETA, the install, "base
      libc/init changed, rebooting", up again at 23:01, and the bridge closed the job ("finished
      with the reboot"). 8 min 25 s, a 552 MiB memory peak (39 MiB in swap). The mkinitfs flag is
      gone (`apk` says OK again), and the kernel is still r33. Not seen by anyone: the ring's two
      colours (nobody was at the Q). Still open: HA's percent during a job, the fault injection
      below, then the cottage Q. The full diag after it (`nq-captures/20261115-230258/`) found no
      regression: fwupd came in only as a dependency and stays inactive, PipeWire never started,
      nftables still lets ssh, the bridge, Spotify and AirPlay through, and mDNS works. It left
      `.apk-new` next to our `/etc/pulse/default.pa`, `/etc/avahi/avahi-daemon.conf` and
      `/etc/fstab` (diff them against upstream). The pmOS nftables defaults open 24727 and
      53317 for apps the Q does not run. A job cannot be cancelled from anywhere.
- [x] **The download does not notice a version the plan did not want** (review 2026-11-16, control
      r72; fixed in r73, host tests; on a unit with the next job): the fetch goes by name and takes the highest version the repositories carry. Where the
      plan wants another (a System update going down to the repository's, a tagged repo, a pin),
      the wrong file lands in the cache and the install's `--cache-predownload` adds the right one,
      counted by no room check and without the stall guard. A big package could fill `/` before
      apk aborts (nothing changed, but `/` stays full). Fix: after the fetch, check every plan
      entry has its cache file (the prefix match `_check_space` uses), unlink what the fetch wrote
      that the plan does not name, log it, and check the room again before the install.
- [ ] **The cottage Q's first job** (review 2026-11-16): its interrupted 2026-11-14 update may
      have left a package other than mkinitfs flagged; then every plan fails with "apk keeps X in
      an error state" and only ssh + `apk fix <pkg>` mends it. With a link: `hostname`, then the
      read-only `apk fix --simulate`. Its first update to r72 runs on r68's in-bridge path with
      the 600 s timeout that killed apk on 2026-11-14, so update **Daemons** first (four
      packages), then the System update, which is then a job. Full diag after.
- [ ] **No device package builds while librespot cannot** (2026-11-15): `device-google-steelhead`
      `depends=librespot`, and since librespot became our aport (r100) pmbootstrap builds it before
      any device revision; with Alpine edge armv7 on rust 1.99.1 and x86_64 on 1.100.0, crossdirect
      refuses (`rustc version mismatch`), so device r133 failed in both the full build and
      `OTA_PACKAGES_ONLY`. Every device fix is blocked until edge armv7 has rust 1.100.0, unless the
      build handles a native/target rust skew (e.g. librespot built without crossdirect) — decide
      which; do not pin or drop the aport. Logs: `nq-captures/r133-*build-2026-11-15.log`.

### Open — findings of the 2026-11-01 health check (Prague Q, kernel r33, device r131)

Capture: `nq-captures/20261101-143923/`. Every item was root-caused read-only; none is fixed yet.

- [x] **alsaloop spins at SCHED_FIFO 10 when the USB host stops mid-stream** → `sched: RT throttling
      activated` (2026-10-31 19:36); measured again 2026-11-01 13:14 as 14.7 s CPU/min in the
      `nexusq-uac2-in` cgroup. RLIMIT_RTTIME cannot catch it (reset on every wakeup). Fix: alsaloop
      patch (no busy poll on a ready playback fd while capture is stalled, `pmos/alsa-utils` r101);
      `nexusq-uac2-in` parks on the u_audio `Capture Rate` ctl event instead of after 12 s; correct
      the RTTIME comments (`nexusq-uac2-in:83-95`, `nq-pa-rt`).
- [x] **nexusqd audio detection flaps (~200 transitions/min)**: the drain loop analyses one 21 ms
      segment per ~130 ms arecord burst (`nexusqd.c:694-698`, one `now` per wake) and the AGC noise
      gate at −60 dBFS (`audiocap.c:253`) sits inside quiet music. Also skews the beat tracker
      (~7.7 segments/s, not 20). Fix: decimate by the sample clock (`audiocap_feed`), a separate
      "audio present" detector with hysteresis + hold near digital silence; three failing tests first.
- [ ] **clkctrl enable times out falsely** (keypad `l4-wkup-clkctrl:0058`, ~2 in 23 boots): mainline's
      2000 µs ktime deadline gives up without a final read; stock counts 2000 polls. Fix: patch 1 of
      `docs/2026-10-11-keypad-clkctrl-enable-failure.md` (fresh read after the deadline, roll back
      MODULEMODE + clkdm ref), then 30–50 reboots counted. Not by disabling the node alone.
- [ ] **musb logs `Babble` and restarts a host session on a cable pull**: mainline decides by the
      software `is_host` flag, stock by `devctl & HM` and is silent for non-HS babble. Trace devctl at
      the reset IRQ on a replug first, then a kernel patch classifying it like stock.
      **It strands USB audio (2026-11-01 18:08):** `musb_set_host: could not set host: 99`, then
      `Babble`; the controller stayed `b_idle` / UDC "not attached" with VBUS valid (TWL6030 `vbus`,
      musb `Vbus on`), so the TV could not select the Q. A UDC unbind/rebind only produced another
      Babble; a reboot brought it back (`b_peripheral`, `configured`). Raises this item's priority.
- [ ] **brcmfmac `no clm_blob / txcap_blob available`** is misleading: stock shipped neither and
      5.90.125 has CLM built in (full US channel set live). Fix: kernel patch logging -ENOENT at debug.
- [ ] Optional: drop patch 0036 (BT 4330A0 placeholder) — dead with the stock `.hcd`; revert-test first.
- [x] **Verify v2.1.2 on the device with a USB host** (Petr confirmed 2026-11-02: mute, connection and sound work; diag sweep clean): play, pause with the stream open (alsaloop must
      block in `poll()`, no RT throttling), close (parks at once on the event), reopen (unparks);
      measure nexusqd's playback CPU now that analysis runs 20×/s. Then tick the two items above.
- [ ] **`nq-uac2-silence` costs ~2.4 % of a core while parked** (`nexusq-uac2-in` cgroup 2.77 % after
      r132, capture `nq-captures/20261101-171553/`): its `arecord -D hw:Loopback,1,0` at 48 kHz, against
      the "~0.4 %" its journal claims. Find a cheaper way to watch for silence.

### ✅ DONE (v1.10.0, 2026-07-15) — btagent invariant re-based on `Pairable`
*(was "⛔ btagent invariant is based on the wrong property — fix first")*
**Shipped in btagent r3.** `nexusq-btagent` (v1.9.0) held `Pairable ==
Discoverable`. Measured A/B on a real MX Master 4: `Pairable: no` → pairing
"succeeds" but **stores no keys** and dies on restart; `Pairable: yes` →
`[PeripheralLongTermKey]` + `[IdentityResolvingKey]` on disk, survives. Chain (from
`bluetoothd -d`, not from source): `Pairable` → `HCI_BONDABLE` → SMP bonding bit →
kernel `store_hint` → BlueZ persists. So the invariant silently killed **outbound**
bond persistence (mouse/keyboard re-pair every boot). Inbound always worked because
setup makes the adapter discoverable.
**Fixed as planned:** re-based on **`ring ⇔ Pairable`**, `Pairable` **off at rest**,
opened only for a bounded window — and an **outbound pair now opens a window like
everything else**, so there is one mechanism for both directions. Landed in btagent
+ ~~its tests + README + PROTOCOL (the corrected rule lives in the **new §9.7**;~~
§8.6 carries a superseded-by pointer). Records:
`docs/2026-07-15-step2-bt-pairing-implemented.md` +
`docs/superpowers/specs/2026-07-15-step2-bt-pairing-via-app.md` §4.2.

### ✅ DONE (v1.10.0, 2026-07-15) — desktop on demand, app-toggled
*(was "Desktop on demand (Petr's idea) — app button toggles the HDMI desktop")*
**Shipped**: `setDesktop {on|off}`/`getDesktop` + event `desktopChanged` in
`nexusq-control` **r10** (PROTOCOL §10), and a toggle on the app's new **Devices**
screen (1.2.0+7). The desktop is **`tinydm.service`** (a system service →
start/stop-able) in `session-c1.scope`, while PulseAudio and librespot live in
`user@10000.service` — a *different* cgroup.
**The BLOCKER is cleared:** `/var/lib/systemd/linger/` held **only `root`, not
`user`**, so `user@10000` (where audio lives) existed only because of the desktop
session — stopping the desktop would have **killed audio**. **device r48 now bakes
`/var/lib/systemd/linger/user`.** **Verified live 2026-07-15**: with linger,
`systemctl stop tinydm` leaves **pulseaudio + librespot active, both sinks
present**. Composes with the row above: pair a keyboard + mouse, switch the desktop
on → the appliance is a computer.
**⚠️ Still open from this item:** the **thermal delta was never measured** — the
desktop-vs-headless idle-heat question the toggle was supposed to answer is
unanswered. A diag sweep did measure **102.8 °C under sustained load** (above the
documented 94–99 °C envelope) and 72–75 °C at true idle; see below.
**Also learned:** stopping the desktop **churns logind** hard enough that ssh auth
(`pam_systemd`) hung for ~a minute during testing (it recovered on its own) — hence
`set_desktop`'s 60 s deadline. This still supersedes the older "HDMI desktop idle
policy" item below.

### 🌡 Thermal: 102.8 °C under sustained load — above the documented envelope
A 2026-07-15 diag sweep measured **102.8 °C** under sustained load, **above the
94–99 °C envelope** documented elsewhere in this file. True idle is **72–75 °C /
52 % at 350 MHz**. Not root-caused, not acted on. The desktop-on-demand toggle
(above) is the obvious first lever to measure against.

### ✅ DONE (v1.10.1, 2026-07-16) — factory WiFi MAC pinned in the DTS
*(was "⚠️ Factory WiFi MAC — ROOT-CAUSED, NOT fixed")*
The NM `cloned-mac-address` pin (`gen-wifi-profile.sh`) only reached the **baked dev
profile**; the profile `nexusq-setupd` created via `nmcli connection add` fell back to
`permanent` = the chip **OTP MAC `14:7d:c5:3a:35:b5`**, and the device had no runtime
source for the factory `f8:8f:ca:20:48:e1` (nvram is a generic Broadcom placeholder
brcmfmac ignores). **Fixed as planned — mirror BT:** kernel patch **0043** pins
`local-mac-address = [f8 8f ca 20 48 e1]` on the DTS `wifi@1` node
([[verify-hypothesis-against-stock]] confirmed stock sourced it from the bootloader
cmdline / efs-factory, which we can't reproduce). `brcmf_of_probe()` programs it over
OTP → `ethtool -P wlan0` = the factory MAC as **PERMANENT** on every profile, so no
per-profile clone is needed. **Lease lookups on v1.10.1+ return to the factory MAC /
`steelhead` hostname.** `docs/2026-07-16-v1.10.1-bugfixes.md`.

### ✅ DONE (v1.10.1, 2026-07-16) — librespot boot race + onboard SIGSEGV + btagent fd leak
- ~~**librespot boot race**~~ *(was "5 restarts, self-heals")* — the wrapper's wlan0-IPv4
  wait was 30 s but BCM4330 cold-boot association takes longer → 5× Restart storm; the
  USER-manager `network-online.target` is not wired to real connectivity so the poll IS
  the gate. **Fixed: wait 30 → 180 s (device r49); 0 restarts.**
- ~~**`onboard` SIGSEGVs every boot**~~ *(was open — NOT the old flash corruption)* — its
  native `osk` module, useless on a screenless/inputless appliance. Its autostart is in
  `/etc/xdg/lxqt-tablet/autostart/` (not the plain `autostart/` our XDG shadow covers),
  so **the apk trigger now neuters onboard's own file there** (`Hidden=true`, device
  r49); 0 coredumps. ([[fix-errors-dont-mask]] — neutered its autostart, did not mask
  the crash.)
- ~~**btagent fd leak**~~ — `start_control()` was called from the 10 s `_tick` as well as
  `run()`, leaking one fd/tick until btagent exhausted them (~1024) and crashed with its
  socket removed → the app saw "bluetooth agent unreachable" every 3 s. **Fixed (btagent
  r4): `_tick` no longer opens the socket; `start_control()` is idempotent; fd flat at
  8.** Found on the first try by the app's new debug log.

### ✅ DONE: USB-Audio bridge redesign — direct alsaloop (2026-08-09, device r65, committed `2dccd3a` + pushed; OTA published gh-pages `d983b3f`)
Two on-device findings, **one fix** — the PulseAudio `module-alsa-source` →
`module-loopback` bridge on the async UAC2 capture was replaced wholesale:
- ~~**Was: playback drifts ~3 min late over a long session**~~ — the loopback's
  latency-driven resampler was fed a bogus uptime-growing source latency (5134 s seen),
  pegged the ±1 % rail, backlog grew to minutes. Ruled out clock mismatch (+100 ppm
  normal), the capture buffer (~3 ms), and `tsched=0`.
- ~~**Was: steady CPU + heat in SILENCE**~~ — the loopback sink-input was **never corked**
  (`Corked: no`), so `module-suspend-on-idle` (loaded) could never suspend the TAS5713
  sink → DAC/clock/DMA/speex resampler powered 24/7 (die 78→73 °C when the unit was
  stopped; during streaming the CPU pinned at 1.2 GHz / 91–94 °C).
- ~~**Shipped fix:**~~ a **direct ALSA bridge, no PulseAudio in the audio path** —
  `alsaloop -C hw:UAC2Gadget -P hw:NexusQSpeaker -r 48000 -c 2 -f S16_LE --sync=simple`,
  rate-matched from the **real hardware pointers** (no PA smoother to diverge) with
  structurally **bounded** ALSA buffers so the delay **cannot** run away. Measured live:
  audio plays, lip-sync correct (Petr-confirmed), alsaloop ~0.5 % → ~0 % of one core
  (was 15–20 %), die 93 °C → 76–79 °C. **`--sync=simple`, not `--sync=samplerate`** —
  the device's `alsa-utils` is built without libsamplerate, so `--sync=samplerate` fails
  with `Loopback start failure`; `--sync=simple` uses the gadget's **Capture Pitch**
  control and works.
- ~~**Volume re-plumbed (PA bypassed):**~~ `nexusq-uac2-in` suspends PA's tas5713 sink (USB
  audio is now **EXCLUSIVE** — Spotify/AirPlay/Roon paused while on), enables the
  Speaker switch, sets a safe low Master (`NQ_UAC2_VOL`, 10 %), hands the amp back to PA
  on stop; `nq-vol` detects `alsaloop` and drives the TAS5713 **hardware** mixer so the
  ring still controls USB-audio volume. APKBUILD `pkgrel` 63→65, `depends += alsa-utils`.
  **Known minor:** the nexusqd LED visualizer taps the PA source → won't pulse to USB
  audio. Path: `pmos/device-google-steelhead/nexusq-uac2-in` (+ `.service`), `nq-vol`.
  Record: `docs/2026-08-08-usb-audio-playback-delay-and-ota-publish.md`.

### ✅ FIXED: System OTA "system update failed" — mkinitfs/boot-deploy trigger (2026-08-08, Option A)
The app's **System** update reported **"system update failed"** and `apk fix -s` showed
a **persistent pending `postmarketos-mkinitfs` trigger**: `boot-deploy` found
`No kernel found in /boot` because `/boot` was an empty plain dir on this ramdisk-less
device (kernel lives in the flashed boot partition). **Packages still installed**
(r63/r12 committed) — cosmetic + blocked a clean apk state. **Fixed via Option A** (put
the kernel payload in `/boot`) after confirming boot-deploy never writes a partition
(`flash_updated_boot_parts` gated on the unset `deviceinfo_flash_kernel_on_update`;
the boot.img it generates in `/boot` is inert): **live device** restored from the
`linux-google-steelhead-6.12.12-r46` apk → `apk fix -s` clean; **build** —
`docker-build.sh` Phase-10 now copies `$ROOTFS/boot/{vmlinuz,dtbs,System.map,config}`
into the exported rootfs (pending next-build verify). Real kernel OTA is still **Phase
2** (boot-partition p9 writer + recovery). Record:
`docs/2026-08-08-system-ota-mkinitfs-trigger-failure.md`.

### Carried forward, not root-caused
- ~~**v1.9.0 onboarding pairing flake**~~ — 1 run × 2 failed attempts; 3+ runs first-try
  since. Unexplained (has not recurred).
- ~~**contactless-payment link UNPROVEN**~~ — app 1.1.1 scoped its NFC claim, but the
  telemetry **never showed our uid toggling observe mode**. The fix may be correct;
  it is not demonstrated.
- ~~**`NEXUSQ_NO_WIFI=1` build flag**~~ — still promised-but-unwritten.
- ~~**The Devices screen has had no design review**~~ — functional test only; the copy is
  unreviewed and it has no Flutter tests of its own.

## Hardware Map

| Subsystem | Status | Detail |
|-----------|--------|--------|
| Kernel + boot | ✅ works | mainline **6.18.48** (was 6.12.12 until v1.15.0, 2026-08-31), ≤8 MB image — but the staged boot image is 6 709 248 B, only 104 KB under the U-Boot caution _(v1.16.0: 6 719 488 B, ~94 KB under)_. _(2026-09-01: the long-standing "flaky boot ~1 in 3 (retry helps)" claim is REMOVED — it dated from v1.5 and no longer holds in practice.)_ _(Updated 2026-06-28: now built with Alpine GCC 15.2 and boots — the old "GCC 13.3 only" no longer holds for the pmbootstrap path.)_ _(2026-07-30, v1.11.0: **fastboot is enterable over ssh** — `systemctl reboot --reboot-argument=bootloader` (kernel patch **0044** writes the stock reboot-reason to SAR RAM `0x4A326A0C`); no more mains power-cycle. Must be `systemctl`, not busybox `reboot`.)_ |
| HDMI video | ✅ works | omapdrm, framebuffer console |
| Kernel OTA (A/B slots) | ✅ works | _(2026-08-18, `nexusq-kernel-ota` r3)_ **a kernel can be applied without a cable.** `nq-kernel-ota stage-latest` fetches the kernel apk (`apk fetch`, never `apk add`) → writes the **trial slot** p8 with read-back verify → `try` arms the SAR reason → trial boot → `nexusq-kernel-ota-promote` health-gates it and copies trial→boot p9. **Slot A is never written with an image that has not already booted.** Proven end to end on hardware: `6.12.12` → `6.12.12-r48`, SSH back in 36 s, promoted unattended. ⚠️ The **failure** path still needs physical access — a kernel that boots is safe to deploy remotely, one that does not is a drive to the device (SAR-RAM-vs-power-cycle unresolved). CLI only, no app action yet. `docs/2026-08-18-kernel-ota-phase2.md` _(2026-09-05, **r5**: `stage-apk` carries the booting slot's WiFi MAC / BT address onto the new DTB, or refuses — on r3/r4 a kernel OTA renamed any non-first unit to the DTS's first-unit identity, measured on the cottage Q. `status`/`identity` show what each slot claims to be.)_ |
| HDMI audio | ✅ works, selectable | _(Updated 2026-09-20, device r104 / nexusq-control r48)_ the hardware path was fine all along — a tone on `hw:HDMI,0` is audible and `HDMI_WP_AUDIO_CTRL` goes `0x20`→`0xc05e0020`. What was missing was userspace: PA had no sink (the card is `PULSE_IGNORE`'d, so `_list_outputs` dropped the row that had existed since 4a1a871 and had never once been shown), and the HDMI **video** output must be running for audio to exist at all. `nq-hdmi hold` keeps it lit, `nq-cec` announces us. Cannot wake a sink that has dropped HPD — the PHY needs a LINK_CONNECT interrupt, measured. See docs/2026-09-20-hdmi-audio-the-output-that-was-never-offered.md |
| eMMC + rootfs | ✅ works | postmarketOS (systemd variant) on userdata |
| WiFi (BCM4330) | ✅ works | _(Corrected 2026-07-02)_ the same-day "dead on the live unit" verdict was **wrong** — the DHCP **IP had moved** (NM randomized locally-administered MAC → fresh lease per boot; device was up at `192.168.20.142`). The v1.5.0 `mpc=0` fix cured the idle loss/latency. _(Characterized 2026-07-07: 5 GHz is **healthy, NOT flaky** — −48 dBm, 0 discarded/retry pkts, 2.6 ms jitter, 0 % loss; bulk **~34 Mbit/s is a HARDWARE CEILING** of the 2010-era 1×1 802.11n chip on SDIO, not a bug — same cipher does ~80 over ethernet so the crypto/CPU ceiling ≈80 and WiFi is the limit; 2 streams aggregate to less; `powersave=2` no change; ~100× the appliance's need. 2.4 GHz retested = also stable/not flaky but strictly worse (~13–16 Mbit). See `docs/2026-07-07-wifi-characterization-and-ethernet-default.md`.)_ _(Verified 2026-07-03 on `#27`:)_ `wifi-stable-mac.conf` holds — auto-joins the baked profile, stable IP `192.168.20.175` (on-air MAC = the chip's OTP `14:7d:c5:3a:35:b5`, not the factory `f8:8f:ca:20:48:e1` — _resolved in batch 2b, **verified on `#29` 2026-07-03**: NM `cloned-mac-address=F8:8F:CA:20:48:E1` pin, since brcmfmac ignores nvram `macaddr=`; the **factory MAC is on air** and the **final IP is `192.168.20.195`**_); the CLK32KG stock-parity clock fix + `CONFIG_CLK_TWL=y` retired the ~25 s pwrseq defer (B17 — pwrseq @4.31 s). clm_blob still missing (B4). `docs/2026-07-02-boot-error-inventory.md` _(2026-08-02: the long-uptime **5 GHz TX-dead wedge** — associated but 0 traffic, `brcmf_escan_timeout` flood, the BCM4330 failing in-firmware background roam scans — is FIXED by **`brcmfmac roamoff=1`** (device r56); the new **`nexusq-wifi-watchdog`** (device r57) gateway-pings + auto-bounces wlan0 and logged a **29 h clean run 2026-08-01**. The earlier "5 GHz TX degrades, open" verdict is retired.)_ |
| USB gadget network | ✅ works | RNDIS 172.16.42.1, SSH via nexus-diag.service. _(2026-07-07: demoted to FALLBACK — the direct-cable **ethernet path `10.42.0.2` is now the default** deploy/control transport: ~80 Mbit/s, 0.62 ms, fixed IP; the gadget's `enx*` renames per boot.)_ |
| **TAS5713 amplifier** | ✅ works | _(Updated 2026-07-07, v1.6.13/v1.6.15)_ sound card (ALSA card `NexusQSpeaker`, McBSP2 I2S → TAS5713) plays at **correct pitch/speed** (v1.6.0 2× bug fixed by patch 0022). **⚠️ physically SILENT until v1.6.13** — `mcbsp2_pins` muxed the wrong balls (`abe_dmic_*`), so the amp got no clock/data/frame (`aplay` rc=0); fixed to stock pads `0x0f6/0x0fa/0x0fc` MUX_MODE0 → user-confirmed audible. Since **v1.6.15** it is one selectable **PulseAudio** output (was direct ALSA); librespot feeds PA as an input. **Playback crackle diagnosed 2026-07-08** as **memory-bus / DMA contention** (McBSP2 SDMA FIFO underflows in HW under L3/EMIF contention — not a PA/CPU/network underrun). _(**CLOSED 2026-07-12:** two independent layers, both fixed — kernel **r41** patch 0041 (sDMA read priority; killed the load-correlated part) + **r42** patch 0042 (DPLL_ABE relocked from sys_clkin at 98.304 MHz — the metronomic ~1/s click was two free-running crystals). Hardware-verified, user-confirmed perfectly clean playback. See the 2026-07-12 note at the top + `docs/2026-07-12-audio-crackle-closed-sdma-priority-and-dpll-abe.md`.)_ See `docs/2026-06-29-spotify-connect-and-tas5713-2x-speed.md` + `docs/2026-07-07-audio-outputs-spdif-mcbsp2-and-pa-routing.md` + `docs/2026-07-08-audio-crackle-dma-contention.md` |
| Bluetooth (BCM4330) | ✅ works | _(firmware corrected 2026-07-14; BD_ADDR/config 2026-07-06, v1.6.10)_ `hci0` up, `BCM4330B1.hcd` patchram loads every boot. **The BT firmware was the WRONG board blob (`Proxima - BCM4330B1 NoExtLNA`, build 0482, md5 `16db686…`) through v1.8.2 — replaced 2026-07-14 with the stock steelhead `Google Phantasm BCM4330B1` (build 0749, md5 `7e5bb859…`, 51813 B; firmware-google-steelhead r2).** **BD_ADDR is the real per-device `F8:8F:CA:20:49:E5`** (DTS `local-bd-address` + kernel patch 0036 teaching btbcm the `43:30:A0` placeholder) — was the non-unique, group-bit-set placeholder `43:30:A0:00:00:00`. The U5 `bluetoothd: Failed to set default system config` line is FIXED (bluez `main.conf [LE]` populated so the MGMT TLV is non-empty) — not the earlier "benign" |
| TWL6040 codec | ⚪ not populated/unused | _(Corrected 2026-07-03)_ **never a codec on this board**: stock 3.0.8 has ZERO twl6040/AUDPWRON code, the twldata codec pdata slot is NULL, stock i2c1 registers only `twl6030@0x48` — the 2026-06-10 "dead chip" verdict measured stock-correct behaviour (no chip to ACK at 0x4b). Node + ABE card + pins removed from the DTS, defconfig options off (shipped on `#29`, 2026-07-03). No headset path **by design**; audio = TAS5713 + HDMI. Was "🔴 dead hardware" |
| NFC (PN544) | ✅ WORKS | _(FIXED 2026-07-03 — was "🔴 dead hardware" 2026-07-02, then "🟠 under investigation")_ the chip was always healthy: our `nfc_pins` muxed the **wrong pads** (dpm_emu3/4/5 debug pads `0x1b4/0x1b6/0x1b8` instead of `usbb2_ulpitll_dat1/2/3` @ `0x16a/0x16c/0x16e`), so VEN/FW/IRQ never reached it. Proven by the stock RAM-boot test (ACK at 0x28, core-reset frame rc=0) + the live stock `omap_mux` dump (`reverse-eng/stock-omap-mux-full.txt`). Fixed in patch 0003 (kernel pkgrel 28), node re-enabled; on `#29`: `nfc_en polarity : active high` **clean**, `/sys/class/nfc/nfc0` present. **Tap-to-send shipped v1.7.0 (2026-07-08)** — reverse-HCE (Q = ISO-DEP reader, phone runs HCE), kernel patch 0037 RATS-activates any ISO-DEP target. See `docs/2026-07-03-nfc-pinmux-fix-and-batch2b-acceptance.md` + `docs/2026-07-08-nfc-tap-to-send-reverse-hce.md` |
| TMP101 temp sensor | ✅ works |
| RTC (TWL6030) | ✅ **runs since kernel 6.18.48-r2** _(v1.17.0)_ | The counter never ran from the initial import until r2 (`RTC_CTRL_REG` 0x48:0x10 stuck at `0x00`, `since_epoch` frozen at 946684800, `hwclock -r` timing out — found 2026-09-16, "queued" until 2026-09-17): the TWL6030 drops every RTC write while **MSECURE** is low, and our DTS muxed the msecure group to pad `0x050` instead of stock's `0x054` (gpio_wk6) with no hog. Fixed DTS-only (`msecure_pins` 0x054 + `msecure_hog` + `&twl pinctrl-0` override), verified on the Prague Q: `gpio-6 (msecure) out hi`, `0x10 = 0x01`, `since_epoch` advancing, `hwclock -r` real time. No backup cell: warm reboots keep time, a mains unplug resets it to 2000-01-01 (`twl_rtc … Power up reset detected.` is the expected notice then); through kernel r32 hctosys then set the clock back to 2000 until NTP, from r33 (patch 0081, 2026-10-14) rtc-twl reports the time invalid until it is set and systemd's restored time stands. `docs/2026-09-16-out-of-box-unlock-palm-gesture-and-the-rtc-that-never-ticks.md` §4 + addendum | _(Updated 2026-07-02)_ `lm75` autoloads, `hwmon0: sensor 'tmp101'` (though `temp1_input not attached to any thermal zone`) |
| LED ring (32× RGB) | ✅ works | our in-tree driver `leds-steelhead-avr` (patch 0005, rebased onto every kernel — 6.18.48 today; Plan 1, merged, auto-loads) + `nexusqd` daemon (Plan 2: idle glow, themes, CLI, autostart) -- behind `steelhead-avr` MCU (i2c `1-0020`). _(Updated 2026-07-01, v1.6.5:_ the ring **no longer goes dark after long idle** — the AVR fw starves without periodic frame commits; `nexusqd` now sends a 1 Hz keepalive re-commit. Color themes now **breathe** the hue (`nexusqd breathe R G B`) and the 5 music visualisations are app-selectable. See `docs/2026-07-01-led-ring-avr-starvation-keepalive.md` + `docs/2026-07-01-librespot-softvol-bootstrap-and-breathe-scenes.md`.) |
| Ethernet (LAN9500A) | ✅ works from cold | _(✅ FULLY FIXED 2026-07-06, task #17 CLOSED — was "🟠 enumeration intermittent" 2026-07-05, briefly "CLOSED" 2026-07-04, "🟠 sw bug", and a wrong "dead hardware" verdict)_ fixed in v1.1.0/v1.3.0 (patches 0006/0012), **regressed** in v1.4.0, enumeration+carrier **came back with batch 2b/`#29`** (2026-07-03), the "flap" was root-caused 2026-07-04 as **NM's serverless-DHCP retry loop** (fixed by baked eth0 NM profiles, device r21, v1.6.7: `no-auto-default=eth0` + `eth-lan` + `eth-direct` static + host `eth-direct-host`; `ssh root@10.42.0.2` works). The **enumeration** half was root-caused 2026-07-06 as a **pinmux miss**: `gpio_1` NENABLE = pad `kpd_col2` @ padconf `0x186`, which `ethernet_gpios` never muxed → gpiolib drove the DATAOUT latch (debugfs "asserted") but the pad stayed safe_mode → chip never powered → CCS=0 (the "0/3 vs 3/3" was stock priming, not a race). Fixed by the DTS pad mux (patch 0003, kernel `#33`, commit e33a1b4; 2500ms settle reverted as a false positive). **Gold-validated:** clean flash + true cold power-cycle → `eth0` 100Mbps/Full, 0 failed units. Ships v1.6.8. Caveat: no MAC EEPROM → random hw MAC per boot (LAN lease changes; pin a cloned MAC if needed). `docs/2026-07-06-eth-coldinit-resolved.md` (+ `docs/2026-07-04-ethernet-resolved-and-led-guard.md` for the NM half) |
| SMP (2nd core) | ✅ works | _(Updated 2026-09-20)_ dual-core since v1.2.0 — patch 0009 `dsb_sev()` in prepare; `nproc=2` re-confirmed live. ~~`cpuidle.off=1`~~ was dropped 2026-07-02 for a **C1-only (WFI)** driver, patch 0024 — C1 is still the only state registered, which is rung R2's whole subject (`docs/2026-09-20-sleep-states-design.md`). See `docs/SMP-second-core.md` |

## Plan (by priority)

### 1. TAS5713 amplifier  ✅ DONE 2026-06-29 (v1.6.1 software) · physically AUDIBLE 2026-07-07 (v1.6.13)
The reason this device exists. **✅ speaker audio works at correct pitch/speed — the
v1.6.0 2× too-fast bug was root-caused and fixed (kernel patch 0022).**
> ⚠️ **Correction 2026-07-07:** the v1.6.1 "works" was **software-pipeline-only** — the
> physical amp was SILENT until v1.6.13 because `mcbsp2_pins` muxed the wrong balls
> (`abe_dmic_*`), leaving the real McBSP2 I2S balls in `safe_mode` (`aplay` rc=0 but no
> clock/data/frame). Fixed to stock pads `0x0f6/0x0fa/0x0fc` MUX_MODE0 → user-confirmed
> audible. See `docs/2026-07-07-audio-outputs-spdif-mcbsp2-and-pa-routing.md`.
- [x] DTS: `simple-audio-card` "NexusQ-Speaker" wiring McBSP2 → TAS5713
- [x] DTS: MCLK 12.288 MHz (dpll_per_m3x2 61.44 MHz → auxclk1 /5 → fref_clk1_out
      pad 0x19a); McBSP2 master (clkx/fsx pads OUTPUT), SRG from abe_24m_fclk
- [x] `snd-soc-omap-mcbsp` module enabled (=m) and probing
- [x] `speaker-test -D plughw:NexusQSpeaker` runs clean (rc=0, no dmesg errors)
- [x] **listening/timing test done 2026-06-29 — REVEALED A 2× SPEED BUG.** 10 s of
      `S16_LE` silence to `hw:1,0` plays in **5.00 s** (0.50× = 2× too fast, all
      rates). librespot/Spotify tracks therefore end in half real time and the player
      auto-skips ~40 s in. `func_mcbsp2_gfclk` reads 24.576 MHz (=512×48k, correct),
      so the ×2 is **downstream** (SRG divider / I2S frame width / TAS5713 MCLK
      16 vs 12.288 MHz — B7 family, `docs/2026-06-19-boot-warnings-followup.md`).
- [x] ✅ **FIXED the FSYNC 2× clock bug (kernel patch 0022, v1.6.1).** Root cause: with
      `simple-audio-card` mastering McBSP2, the generic card sets only `mclk-fs` and
      never calls `snd_soc_dai_set_clkdiv()`, so `omap-mcbsp` left `CLKGDV=0` (bit clock
      = the undivided 24.576 MHz fclk) and sized the frame as `in_freq/rate = 256` BCLK
      → **FSYNC = 96 kHz = 2× too fast**. The patch derives `CLKGDV` from the real fclk
      (`mcbsp->fclk`) + a minimal `wlen*channels` I2S frame, reproducing the factory
      registers (CLKGDV=15, BCLK 1.536 MHz, 32-BCLK frame, FSYNC 48 kHz). **Verified on
      hardware:** 60 s of audio plays in **60.00 s** (1.000×; was ~30 s = 0.50×). The
      "B7 TAS5713 MCLK 16 vs 12.288" lead was a **red herring** (mainline `tas571x` has
      no `.set_sysclk`, so MCLK never gates FSYNC). Cross-checked vs
      `reverse-eng/vmlinux.bin`. See `docs/2026-06-29-spotify-connect-and-tas5713-2x-speed.md`.

### 2. Bluetooth  ✅ DONE 2026-06-10
- [x] firmware installed (BCM.hcd + BCM4330B1.hcd); loads automatically at boot
      ("Proxima - BCM4330B1 37.4 MHz Class 1.5" -- device-specific config)
- [x] scan finds devices; controller powered, name "Google Nexus Q"
- [x] pair a BT keyboard when at hand (solves GUI input)

### 3. HDMI audio smoke test  🟠 blocked by monitor
- [x] tested 2026-06-10: ALSA opens fail with -22 because the Philips 190C
      (DVI-era panel) provides no audio EDID ("timeout reading edid").
      Retest against a real TV/AV receiver -- expected to work.

### 4. GUI: lightweight Wayland desktop (weston)  ✅ DONE 2026-06-19
Decision: device runs **primarily headless**; desktop is for occasional
debugging/ops on the HDMI port. Switched X11/XFCE → Wayland/weston so the
future SGX540 GPU path is viable (X11/glamor ES2 is the broken path on the SGX
blobs -- see docs/2026-06-19-gpu-sgx540-acceleration-research.md §5).
- [x] **was** XFCE4 + lightdm (2026-06-10, X11, llvmpipe). **Removed 2026-06-19**
      (`apk del postmarketos-ui-xfce4 lightdm`).
- [x] **now** `postmarketos-ui-weston` + `tinydm` (auto-login, no greeter).
      Reproducible: `docker-build.sh` `ui = weston`; device package ships
      `/etc/xdg/weston/weston.ini` + `weston-nexusq.desktop` session + a
      post-install that sets the default tinydm session.
- [x] **pixman** SW renderer forced (`[core] renderer=pixman` + explicit
      `--config`): lighter than GL-on-llvmpipe on the single A9. Idle bg #000F14.
- [x] headless-tolerant: `require-input=false` (DRM backend otherwise aborts
      with "failed to create input devices" -- no keyboard/mouse attached).
- [x] verified live on `192.168.20.179`: weston auto-starts on HDMI-A-1
      (1024x768@60), survives reboot, ~190 MB RAM.
- [~] input: a **BLE** mouse/keyboard (e.g. Logitech MX Master 4) pairs +
      bonds fine over the BCM4330, but delivers **no input** until the kernel
      has `CONFIG_UHID` — HID-over-GATT (HOGP) needs `/dev/uhid` to spawn the
      input device. Symptom without it: `Paired: yes`/`Connected: yes` yet
      bluetoothd loops `input-hog profile accept failed` and no `/dev/input/event*`
      appears. **Fixed in `steelhead_defconfig` (CONFIG_UHID=y + CONFIG_HIDRAW=y,
      2026-06-19) — pending a kernel rebuild + boot reflash.** `CONFIG_BT_HIDP=m`
      only covers Classic-BT HID, not BLE. The bond lives on the rootfs, so a
      boot-only reflash keeps it; the mouse will just connect once uhid is present.
      Alt: USB OTG mouse/Logi-Bolt receiver (sacrifices the gadget network).

### 5. TWL6040 codec  ⚪ NOT POPULATED — closed 2026-06-10 as "dead HW", CORRECTED 2026-07-03
- [x] root-caused: chip never ACKs on I2C 0x4b (-121/EREMOTEIO) with all
      inputs verified live: V1V8+V2V1 rails enabled, CLK32KG running,
      AUDPWRON (gpio_127) raised, bus healthy (TWL6030 ACKs on 0x48-0x4a).
      Second dead chip on this unit (with ethernet). Headset jack gone;
      TAS5713 speaker path and HDMI audio are unaffected.
- [x] sound + twl6040 nodes disabled in DTS -> clean boot, no deferred loop
- [x] **CORRECTION 2026-07-03: the verdict above was wrong in kind — the chip
      is simply unused/unpopulated on steelhead, not dead.** Stock 3.0.8 has
      ZERO twl6040/AUDPWRON code (whole-image string+symbol sweep), the twldata
      codec pdata slot is NULL (`steelhead_twldata+0x24` @ `0xc0719b30`), stock
      i2c1 board info registers only `twl6030@0x48`, and gpio_127 as AUDPWRON
      had no stock evidence. The missing ACK is stock-correct. Batch 2 (flashed
      2026-07-03 on `#29`) DELETES the node + ABE card + `twl6040_pins` from the DTS
      and drops TWL6040_CORE/SND_SOC_TWL6040/SND_SOC_OMAP_ABE_TWL6040/
      CLK_TWL6040 from the defconfig. Evidence:
      `docs/2026-07-02-stock-parity-voltage-wifi-idle.md` §6.2.

### 6. NFC + temp sensor  ✅ (NFC FIXED 2026-07-03 — wrong pinmux pads)
- [x] TMP101: lm75 module added, binds, reads 41.75 °C on the board
- [x] PN544: NFC modules added (NFC_SHDLC=y was the missing dep), driver
      binds, `nfc0` registers. 🟠 "could not detect nfc_en polarity" warning
      -- chip health unverified until tested with an actual NFC tag
- [x] **CLOSED 2026-07-02: the PN544 is DEAD HARDWARE on this unit.** Live i2c
      probe: no ACK at 0x28 (or anywhere on i2c-2) with VEN high, low, or in
      fw-download mode; the driver's exact 6-byte core-reset frame NAKed —
      after first stock-verifying that our pins/polarity/timing MATCH
      (`nfc_gpios`: en=163 active-high, fw=162, irq=164; 20/60 ms VEN). DTS
      node `status = "disabled"` (flashed 2026-07-03; boot is clean of the
      polarity line). Same category as the TWL6040.
      See `docs/2026-07-02-stock-parity-voltage-wifi-idle.md` §4.
- [x] **RE-OPENED 2026-07-03: the "dead hardware" verdict is RETRACTED** (we
      never conclude dead hardware). The stock regulator audit proved stock has
      NO software power path for the PN544 (pdata = 3 gpios, zero regulator
      calls in `pn544_probe`; VBAT/PVDD hardwired) and our regulator state
      matches stock bit-for-bit → software parity COMPLETE, the no-ACK is
      **unexplained**. Next: NFC test under the stock RAM boot
      (`output/stock-adb-boot.img`), scheduled for the imminent flash cycle;
      then i2c timing/pads diff; VBAT pin measurement as last resort.
      See `docs/2026-07-02-stock-parity-voltage-wifi-idle.md` §6.3.
- [x] **✅ FIXED 2026-07-03 — the stock RAM-boot test settled it: the chip is
      HEALTHY, our pinmux was WRONG.** `nfc_pins` muxed the dpm_emu3/4/5 debug
      pads (`0x1b4/0x1b6/0x1b8`); the real pads are `usbb2_ulpitll_dat1/2/3`
      (`0x16a/0x16c/0x16e` — from the live stock `omap_mux` dump,
      `reverse-eng/stock-omap-mux-full.txt`), so VEN/FW/IRQ never reached the
      chip and every mainline-side probe was meaningless. Under stock: ACK at
      0x28 with VEN high, core-reset frame accepted rc=0. Fixed in patch 0003
      (kernel pkgrel 28, "batch 2b"), `pn544@28` re-enabled; on `#29`:
      `nfc_en polarity : active high` clean, `nfc0` registered.
      See `docs/2026-07-03-nfc-pinmux-fix-and-batch2b-acceptance.md` +
      `docs/2026-07-02-stock-parity-voltage-wifi-idle.md` §7.
- [x] **NFC tap-to-send SHIPPED 2026-07-08 (v1.7.0, device r33 / kernel r37).**
      The RF path is exercised end-to-end via **reverse-HCE** (the Q is the ISO-DEP
      reader, the phone runs a HostApduService): `nexusq-nfc-send` daemon pushes a
      text to the companion app on each tap. Enabler = kernel **patch 0037**
      (RATS-activate any ISO-DEP target, not just DESFire). neard is NOT installed —
      the daemon owns `nfc0`. See `docs/2026-07-08-nfc-tap-to-send-reverse-hce.md`.
      _(Deferred: ~~send IP/mDNS as the payload for tap-to-onboard~~ — **DONE
      2026-07-13** (commit `0307430`, device r44): the payload is now live
      connection-info JSON `{"v":1,"bt","host","ip","prov"}` rebuilt per tap,
      part of onboarding step 1 (**RELEASED as v1.9.0, 2026-07-15** — an NFC tap
      goes straight to pairing, the BT device list is only the no-NFC fallback — see
      `docs/2026-07-15-bt-onboarding-root-caused-blueman-agent-and-bond-first.md`);
      still deferred: C-rewrite the Python reader.)_

### 7. TOSLINK / SPDIF output (audio)  ✅ DONE 2026-07-07 (v1.6.13 kernel / v1.6.15 output)
Optical out is driven by the OMAP4's own McASP block -- fully independent of
the (absent) TWL6040 codec. `spdif_dit` node already exists in the DTS.
- [x] mainline support confirmed — `davinci-mcasp` already knows `ti,omap4-mcasp-audio`
      + DIT/IEC958; NO driver patch needed (defconfig `SND_SOC_DAVINCI_MCASP=m` +
      `SND_SOC_SPDIF=m`)
- [x] wired a second simple-audio-card `sound_spdif` (`NexusQ-SPDIF`): `&mcasp0` DIT →
      `spdif_dit`, new `mcasp_spdif_pins` (`0x0f8` MUX_MODE2, AXR0 out). Probe `-EINVAL`
      fixed with `format="i2s"` + mcasp bit/frame-master
- [x] a selectable PulseAudio output ("Optický výstup") since v1.6.15; PA pinned to
      48 kHz so the DIT locks (44.1 kHz → "off by 88435 PPM")
- [x] listen-test into a real DAC / AV receiver — confirmed by Petr 2026-11-01
- Payoff for a vinyl/music household: bit-perfect digital out into a hi-fi DAC.
  Full record: `docs/2026-07-07-audio-outputs-spdif-mcbsp2-and-pa-routing.md`

### 9. LED ring  ✅ DONE 2026-06-19 (driver + daemon)
The 32 RGB LEDs sit behind the steelhead-AVR MCU (i2c `1-0020`, DT node
`avr@20` compatible "google,steelhead-avr"). The AVR speaks a simple
register-write i2c protocol (from AOSP `drivers/misc/steelhead_avr_regs.h`):
  - 0x02 LED_MODE   (0x02 = HOST full control, 0x00 boot anim, 0x03 power-up)
  - 0x03 SET_ALL    payload R,G,B
  - 0x04 SET_RANGE  start, count, R,G,B...
  - 0x05 COMMIT     (0x00 immediate, 0x01 interpolate)
  - 0x06 SET_MUTE ; 0x07 GET_COUNT ; 0x08 HW_TYPE ; 0x09 HW_REV ; 0x0A FW_VER
- [x] verified from userspace via /dev/i2c-1 (no driver bound): AVR reports
      HW_TYPE=0x01 (SPHERE), LED count=32; "HOST mode + SET_ALL dim-blue +
      COMMIT" lit the whole ring blue. Reads work with plain write-then-read.
- [x] **driver (Plan 1):** mainline 6.12 `leds-steelhead-avr` — multicolor LED
      class for the 32 ring + mute, batch `frame` sysfs channel, mute/volume keys
      via threaded IRQ, AVR-reset restore. Merged to `main`, auto-loads at boot,
      validated live. Plan: `docs/superpowers/plans/2026-06-19-led-ring-kernel-driver.md`.
- [x] **daemon + CLI (Plan 2):** `nexusqd` (C11/musl) — idle glow, theme palettes,
      `/run/nexusqd.sock` control + `nexusled` CLI, mute key, postmarketOS aport,
      systemd autostart (verified across reboot). `userspace/nexusqd/`, `pmos/nexusqd/`.
      Plan: `docs/superpowers/plans/2026-06-19-nexusqd-daemon.md`.
- [x] **Plan 2b (done 2026-06-19):** pixel-perfect volume-ring + mute + true idle
      `#000F14` in the priority-10 reaction-layer seam (exact algo in
      `docs/2026-06-19-volume-mute-RE.md`). Verified live: fade-in + brightness levels +
      mute LED (#001E28/#006B8E) + idle #000F14. Volume ring is a rotary encoder (evtest).
- [x] **Plan 3 idle screensaver (done 2026-06-19):** pixel-perfect port of the factory
      ICS ParticleScreensaver LED path (RE'd from the tungsten-ian67k factory image →
      deodexed Visualizer.odex; `docs/2026-06-19-particle-screensaver-RE.md`). The ring
      breathes a uniform `#0099CC × A` (#000F14 ↔ #007AA3, 10 s cosine), 5 s fade-in,
      locks dim after 300 s without audio, blanks after 600 s. Compositor layer priority 5;
      `nexusled auto` resumes it after a manual override. Verified live (breathing + colors).
- [x] **Plan 3b music-reactive (done 2026-06-20):** all 5 scenes (Waveform/WaveformSolid/
      Circles/PointMorph/StarField) + AudioCapture/FFT/BeatProcessor ported pixel-perfect from
      the decompiled `Visualizer.apk` and wired into `nexusqd` (audio tap = arecord).
      Verified live: a track drives the ring.
      RE: `docs/2026-06-19-music-effects-RE.md`. _(Since **v1.6.15** the tap reads the
      active output's **PulseAudio monitor** — `arecord -D pulse`, follows output
      selection — instead of the snd-aloop loopback, plus an **AGC** so the ring reacts
      to the music at any listening volume; see
      `docs/2026-07-07-audio-outputs-spdif-mcbsp2-and-pa-routing.md`.)_
- [x] **Spotify Connect (librespot) baked into the build 2026-06-29 (v1.6.1)** —
      `librespot 0.8.0` (libmdns backend) advertises "Nexus Q"; phone discovers,
      authenticates and streams over **5 GHz** WiFi (the 2.4 GHz bulk stall no longer
      blocks it). `device-google-steelhead` (pkgrel 11) `depends librespot` and ships
      the enabled `librespot.service`, the `nexusq` ALSA PCM (`asound.conf`, forced
      48 kHz, by card NAME) and `60_spotify.nft` (wlan UDP 5353 + TCP 37879) — survives
      a flash. Audio is now at correct pitch (the §1 2× bug is fixed).
      See `docs/2026-06-29-spotify-connect-and-tas5713-2x-speed.md`.
- [x] **LED follow-on: drive the music-reactive scenes off the live Spotify stream
      ✅ DONE 2026-06-30 (v1.6.2).** Was blocked on WiFi + the audio tap; resolved by
      teeing the `nexusq` PCM to BOTH the speaker and the snd-aloop loopback (`multi` +
      `route`) and auto-loading snd-aloop (`/etc/modules-load.d/snd-aloop.conf`).
      nexusqd's `arecord` on `hw:Loopback,1` now sees the playback and the ring reacts.
      Verified live (ring pulses to Spotify, no ALSA/xrun, NRestarts=0).
      `device-google-steelhead` pkgrel 12. See `CHANGELOG.md`.
- [x] **Idle AVR keepalive ✅ DONE 2026-07-01 (v1.6.5).** The ring went dark after a long
      idle (~20 h): the `steelhead-avr` fw starves without periodic frame *commits*, and
      `nexusqd`'s `memcmp(pk,lastpk)` write-gate suppressed all commits once the idle
      screensaver locked (`SS_LOCK_S=300 s`, `ledAlpha` constant `0.1`) / blanked
      (`SS_BLANK_S=600 s`) to a static frame. Fix: re-commit the current frame every
      `AVR_KEEPALIVE_S=1.0 s` even when unchanged (`nexusqd` pkgrel 5; keepalive landed at
      r3). Not HW / not a commit-mode / not a regression. _(Deployed + running; overnight
      idle soak still pending to prove it never re-wedges.)_ See
      `docs/2026-07-01-led-ring-avr-starvation-keepalive.md`.
- [x] **Breathing color themes + app-selectable visualisations + app-mute LED ✅ DONE
      2026-07-01 (v1.6.5).** New `nexusqd breathe R G B` (`CTL_BREATHE`) drives the
      compositor **manual layer (priority 8)** with a `breathe` flag — pulsing the ring in
      the theme hue with the same throb as the idle screensaver, **always visible** (over the
      music visualizer / a blanked screensaver); a companion color theme maps to **just**
      `breathe R G B` (blue/warm/cool/rose/smoke/off). _(The earlier screensaver-retint
      approach — a `br/bg/bb` base color + `screensaver_set_color` — was reverted as invisible
      once the screensaver blanked / while music played.)_ Separately, the bridge exposes the
      existing 5 `scene 0..4` RenderEngine effects (waveform/waveformsolid/circles/pointmorph/
      starfield) via `setScene`/`listScenes` (→ `auto` + `scene N`) and the app gained a
      VISUALIZATION picker — breathing override (prio 8) and music visualisation (prio 7) are
      independent. And new `nexusqd muted 0|1` (`CTL_SETMUTED`) lights the same
      `apply_mute_led()` mute LED as the hardware key, driven from the bridge's volume/mute
      path. `nexusqd` pkgrel 5, `nexusq-control` pkgrel 4. See
      `docs/2026-07-01-librespot-softvol-bootstrap-and-breathe-scenes.md`.

### 10. SMP / second core  ✅ DONE 2026-06-22 (v1.2.0)
- [x] root cause was **not** a U-Boot CPU1-state problem but two mainline gaps:
      a missing `dsb_sev()` in `omap4_smp_prepare_cpus` (patch 0009) + a secondary
      cpuidle panic (boot `cpuidle.off=1`). Both Cortex-A9 online, `nproc=2`,
      `taint=0`; re-confirmed live 2026-06-28. Full writeup `docs/SMP-second-core.md`.
- [x] **cpuidle C1 (WFI) restored 2026-07-02 — ✅ verified on device 2026-07-03:**
      patch 0024 registers a C1-only cpuidle driver on steelhead and
      `cpuidle.off=1` is dropped from the cmdline (it made `cpuidle_register()`
      log "failed to register cpuidle driver" every boot, item B13). On `#27`:
      `cpuidle/state0` = "C1 - CPUx ON, MPUSS ON", governor `menu`, no
      registration error.
- [x] **deep idle C2/C3 ✅ DONE 2026-09-25** — stock's C-state table (patch 0056) and
      C2/C3 enabled by default (patch 0058) after the 8 h soak (86 % of idle in C3, no
      hang) and an hour of playback with 0 XRUNs. History below.
      Was: follow-on: deep idle C2+ — stock has C1–C4 but C2+ traps into the HS
      secure dispatcher (services 0x1c/0x1d/0x21); this is **rung R2** of the
      sleep ladder, `docs/2026-09-20-sleep-states-design.md` §5.
      ~~**BLOCKED on serial-console access (2026-07-06):** … pstore doesn't
      survive the DRAM re-init …~~ — **UNBLOCKED 2026-09-20.** The premise was
      false: ramoops captures crashes correctly and always did, and the archive is
      `/var/lib/systemd/pstore/` (§4i), so a hang after registering C2/C3 is
      readable on the next boot. There is still **no serial console** and there
      never will be (fastboot + ssh only), so R2 rests on ramoops alone — but
      "do NOT re-attempt C2+ blind" no longer applies: it is no longer blind.
      Note R3 (`freeze`) and R4 (suspend-to-RAM) *are* blocked, measured — the
      TWL6030 cannot wake s2idle by construction (§4c/§4d).
- [ ] C4 (CPUs OFF, MPU CSWR, CORE OSWR) — the last stock state; needs CORE OSWR context
      handling in idle and CORE actually idling, neither of which exists yet (patch 0056).

### 11. Companion app + LAN control bridge  ✅ DONE 2026-06-30 (v1.6.3)
A modern phone/desktop remote for the Q + the on-device bridge it talks to — replacing
the dead 2012 Google "Nexus Q" companion (its Android@Home cloud was killed in 2013).
- [x] **RE'd the original Google companion app** to recover the control-RPC vocabulary
      (`setMasterVolume`/`getMasterMute`/`setBrightness`/`setTheme`/`getPlayState`) →
      drove the v1 protocol. `docs/2026-06-30-companion-app-RE.md`.
- [x] **v1 protocol** (`companion/PROTOCOL.md`) — line-delimited JSON over **TCP 45015**,
      mDNS **`_nexusq._tcp`**; methods getState, setVolume/adjustVolume/setMuted/
      toggleMute, setTheme/listThemes/**setBrightness**, getPlayState, getDeviceInfo;
      events on change. Trusted-LAN, no auth in v1.
- [x] **`nexusq-control` device bridge** (new noarch aport `pmos/nexusq-control`,
      `userspace/nexusq-control/`, pure Python3 stdlib). Fans out to: ALSA `nexusq_soft`
      softvol (volume), `nexusqd` `/run/nexusqd.sock` (theme/brightness), `librespot
      --onevent` hook (now-playing). Degrades gracefully when a backend is down.
- [x] **Software master volume** — `asound.conf` `nexusq_soft` softvol (control `NexusQ`)
      over the v1.6.2 tee; `librespot.service` uses `--device nexusq_soft --mixer alsa
      --alsa-mixer-control NexusQ --onevent` so Spotify-Connect + companion share one knob.
- [x] **`nexusqd brightness <0-255>`** — software ring-brightness scalar (no firmware change).
- [x] **Companion Flutter app** (`companion/app`) — sphere UI, animated LED ring, mDNS
      auto-discovery; volume + LED theme/brightness + now-playing. Built on the phone,
      **not** in the device image.
- [x] **Boot enablement (the hard part).** The bridge is enabled durably via a systemd
      **preset** `95-nexusq.preset` (an aport `/usr/lib` vendor wants and a bare `/etc`
      symlink were both stripped by the image build's `systemctl preset-all` +
      postmarketOS's `disable *` catch-all). Its unit carries **no `After=`** — an
      `After=nexusqd.service` formed a boot ordering cycle (`nexusq-control` → `nexusqd`
      → `multi-user.target` → `nexusq-control`) that systemd resolved by **deleting the
      bridge's start job**, so it was enabled but never auto-started; manual
      `systemctl start` took a different path and masked it. `device-google-steelhead`
      pkgrel 15; `nexusq-control` aport pkgrel 2; `nexusqd` pkgrel 2. Full finding +
      journal evidence: `docs/2026-07-01-companion-bridge-boot-enablement.md`.
- [x] **Verified live on hardware** (clean v1.6.3 flash): bridge `active`, answers all
      methods, volume works, LED visualizer still tracks playback, `systemctl
      is-system-running` = running.
- [x] **Reachable over WiFi ✅ DONE 2026-07-01 (v1.6.5).** The bridge was only reachable
      over the USB-gadget net — over WiFi (the app's normal path) it was firewalled off.
      New nftables drop-in `55_nexusq-control.nft` opens TCP 45015 on `wlan*` (mDNS reuses
      the UDP 5353 rule in `60_spotify.nft`); `device-google-steelhead` pkgrel 17. Verified
      live: `getState` answers over WiFi.
- [x] **`setScene`/`listScenes` + breathing themes + app-mute LED ✅ DONE 2026-07-01
      (v1.6.5).** `setTheme` now maps to **just** `breathe R G B` (a breathing override on the
      compositor manual layer, priority 8, always visible) instead of a solid fill; new
      `setScene`/`listScenes` picks one of the 5 music visualisations (`auto` + `scene 0..4`);
      `getState` gained a `scene` field; and the volume/mute path also sends `nexusqd muted
      0|1` so a companion mute lights the device mute LED. `nexusq-control` pkgrel 4,
      `nexusqd` pkgrel 5. The app gained a VISUALIZATION picker. See
      `docs/2026-07-01-librespot-softvol-bootstrap-and-breathe-scenes.md`.
- [x] **librespot softvol bootstrap ✅ DONE 2026-07-01 (v1.6.5).** librespot crash-looped on
      a fresh boot (`Could not find Alsa mixer control`) because the `NexusQ` softvol control
      is created lazily on first `nexusq_soft` PCM open (and recreated empty each boot) but
      librespot opens its mixer before the sink; `librespot.service` now bootstraps the
      control with `ExecStartPre=-… aplay -D nexusq_soft …` — also fixes companion volume.
      `device-google-steelhead` pkgrel 17.
- [x] **✅ DONE 2026-09-27 — one volume** (`docs/2026-09-27-one-volume.md`, the
      `nexusq-alsa-vol` plugin over the PulseAudio sink). Was: **follow-on (v1.6.6): unify app + hardware + desktop + Spotify volume/mute.** The
      companion volume/mute act on the ALSA `NexusQ` softvol (the Spotify/librespot stream) +
      the mute LED (`nexusqd muted 0|1`), but do **not** mirror to the **LXQt desktop taskbar**
      volume/mute icon. The physical keys emit `KEY_MUTE`/`KEY_VOLUME*` events the desktop
      catches (→ taskbar + desktop audio) and nexusqd reads (→ mute LED); the app path goes
      straight to the softvol, so app vs desktop can diverge. Investigate whether the desktop
      drives ALSA `Master` vs PulseAudio/PipeWire, and whether emitting `uinput` KEY events or
      driving the canonical control is cleaner. **Not done.**
- [x] ✅ DONE — transport: `playPause`/`next`/`previous` routed per source via
      `nowPlaying.transport` (`companion/PROTOCOL.md`). Was: follow-on: transport (play/pause/next) — `unavailable` in v1 (librespot has no
      local transport API); a future backend (e.g. go-librespot HTTP) could fill it in.
