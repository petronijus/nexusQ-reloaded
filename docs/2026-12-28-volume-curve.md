# 2026-12-28: one volume curve, finer where the room listens

## Why

The Q has had one volume since 2026-09-27 (`docs/2026-09-27-one-volume.md`): the
active output's PulseAudio sink, moved by the app, the ring, Home Assistant,
Spotify, AirPlay and a Bluetooth sender, and applied to every input, Roon and
USB audio included. The number everybody showed was PulseAudio's percent, which
is cubic: dB = 60 log10(percent / 100). Its steps are coarsest at the bottom, and
the cottage Q is used at 10 to 18 %. One detent of the ring (3 points) from 14 %
was 5 dB.

## The curve

Even steps in dB, slightly finer in the quiet half, with the same maximum. There
is no new ceiling.

| the Q's percent | level | a point is |
|---|---|---|
| 0 | silence | |
| 1 | -66 dB | 0.61 dB |
| 50 | -36 dB | 0.61 dB below, 0.72 dB above |
| 100 | 0 dB | 0.72 dB |

| before (PulseAudio's %) | the same loudness now | a point before | a point now |
|---|---|---|---|
| 10 | 11 | 2.5 dB | 0.6 dB |
| 14 | 25 | 1.8 dB | 0.6 dB |
| 20 | 40 | 1.3 dB | 0.6 dB |
| 50 | 75 | 0.5 dB | 0.7 dB |

A given number is therefore quieter than it was. 1 % is what 8 % used to be;
anything quieter is mute.

## One place

`userspace/nexusq-alsa-vol/nexusq_vol_curve.h` holds the points and the two
conversions. Nothing else on the Q knows them. Two things are built from it, in
one package:

- **`nexusq-volume`** (`get`, `set N`, `step ±N`, `table`): every read and write
  by `nexusq-control`, the ring (`nexusqd`), librespot's start
  (`pulse_volume_percent`) and `nexusq-mqtt`'s fallback. Before, each of them
  parsed `pactl`'s percent itself.
- **the `nexusq_vol` ALSA control**: librespot and shairport-sync.

The app, Home Assistant and Bluetooth talk to the bridge in the same percent, so
none of them changed. To retune the Q, change `nqv_curve[]` and bump the pkgrel.

PulseAudio keeps its honest dB. Declaring a false scale in the amplifier driver
was the alternative that touches no program at all. It was rejected: PulseAudio
fills the gap between two amplifier steps in software, from the declared
figures, so the real level would run backwards between steps. It would also
leave the optical and HDMI outputs, which have no hardware volume, on the old
curve.

`pactl` and the desktop's panel applet still show PulseAudio's percent.

## What follows from it

- **The players see the Q's percent.** The control's integer is
  2^30 · (percent / 100)^3, so librespot's cubic mapping is still the identity
  (Spotify's N % is the Q's N %), and shairport-sync's 60 dB range still spans
  10 to 100 %.
- **The saved level keeps its loudness.** `volume.json` held PulseAudio's percent
  under `outputs`. The bridge converts it once and writes the new numbers under
  `levels`. It keeps writing `outputs` too: the store outlives the system slot,
  and an older bridge after a rollback would otherwise read 25 as PulseAudio's
  25 %, 15 dB too loud.
- **A detent of the ring is 2 points** (1.2 dB). `nexusqd` r29 runs the step
  itself and its overlay draws the level the step answers with. Before, the
  overlay counted detents from an invented 50 % and never learned the real level.
- **A never-seen speaker starts at 55** instead of 30: the same loudness.
- **librespot is restarted when the control is replaced**, once it is idle. It
  keeps the library loaded and would go on using the previous curve.
- **A Bluetooth remote needs about three times the presses** for the same change:
  a press is one of 128 levels, about 0.5 dB.
