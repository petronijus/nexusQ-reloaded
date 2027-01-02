# 2026-12-26: one volume over Bluetooth

## Symptom

The cottage projector (XGIMI Horizon 20, Android 14) plays into the cottage Q
over Bluetooth. Its remote changed the loudness, but not the Q's volume: the
app, the dome and Home Assistant kept their number, and turning the dome left
the projector showing its own.

## Cause

The projector uses AVRCP absolute volume: it sends the audio unattenuated and
its volume as a level, 0..127, for the speaker to apply. PulseAudio 17
(`module-bluez5-device`, `avrcp_absolute_volume=1` by default) applied that
level to the Bluetooth **source**, in series with the sink. Measured: source
94 %, sink 11 %. `docs/2026-09-27-one-volume.md` had taken the second stage out
of Spotify and AirPlay; Bluetooth still had it.

Nothing was wrong on the projector, and nothing runs there.

## The fix (device r144, `nexusq-control` r84, `nexusq-btagent` r9)

- **PulseAudio leaves the level alone:** the package trigger loads
  `module-bluetooth-discover avrcp_absolute_volume=0` in `default.pa`. BlueZ
  still offers absolute volume to the sender.
- **`nexusq-btagent`** watches `MediaTransport1.Volume` of the stream into the Q
  and writes it (`PeerVolume`). BlueZ signals a write of ours exactly like the
  sender's key, so own writes are remembered until their signal returns.
- **`nexusq-control`** keeps the two the same (`BluetoothVolumeFollow`): a key
  press is a `setVolume`; a settled change from anywhere else goes to the sender.
- **The input is held at 100 %.** PulseAudio restores a source to its last
  level, which was a stale 11 % on the first try: 11 % of 11 %.

### Rules that keep it safe

- **The level a sender names on connect is a memory, not a command.** The first
  level of a connection, and any within 3 s of it, is answered with the Q's own.
  The projector remembered 94 % for a Q standing at 11 %. (What "connect" is was
  wrong until r11, see below.)
- **Nothing is followed unless the running module says
  `avrcp_absolute_volume=0`.** On a PulseAudio that still applies the level,
  opening the input would send 100 % to the sender, and following that would
  put the amplifier at 100 %.
- The Q's mute is not sent. A sender's mute key names no level (seen on the
  projector: its own number went to 0, the level stayed), so the Q does not
  show it.

## The Q must not call a sender back as its source

The same evening the link came up the wrong way round: PulseAudio had a
`bluez_sink` for the projector, and the projector played its own sound itself.
The projector is A2DP source and sink both. Its connection attempt on wake-up
timed out (`LMP_RESPONSE_TIMEOUT`, 17:37:27), the Q called back five seconds
later, the source profile was `Resource busy`, and the sink profile connected.

BlueZ's default `[Policy] ReconnectUUIDs` contains Audio Sink (0000110b). The
trigger now sets the list without it. The Q has no use for it: Bluetooth
speakers are not one of its outputs.

**Corrected 2026-12-29:** it came back on 2026-12-28 with this fix in place. The
list is read after a lost link only; the call is BlueZ 5.88's own fallback, which
ignores it (`docs/2026-12-29-bluetooth-reversed-link.md`).

The collision itself could not be reproduced on purpose. What was verified is
the ordinary reconnect, twice (below).

## On the hardware (cottage Q + projector, 2026-12-26)

Measured on files copied by hand. The packages with the same code went onto the
Prague Q (19:00, no Bluetooth sender there) and the cottage Q (23:30, with a
reboot) the same day.

| Action | Projector | Q sink | Input |
|---|---|---|---|
| connected | 11 | 11 % | 100 % |
| remote: up, up | 13 | 13 % | 100 % |
| remote: down | 12 | 12 % | 100 % |
| Q set to 11 % with `pactl` | 11 | 11 % | 100 % |
| Bluetooth off/on, Q moved to 13 % meanwhile | 11 → 13 | 13 % | 100 % |

Reconnect took about 4 s, in the right role. "Remote" was
`input keyevent` over adb, which takes the same path as the remote's keys.

**Never unload `module-bluez5-discover` in a running PulseAudio 17 and load it
again:** it asserts (`dbus_connection_register_object_path`) and dumps core.
Change `default.pa` and restart `pulseaudio.service`.

**A PulseAudio restart by hand also drops the Roon and USB Audio inputs:** their
services load the modules once, at their own start. Restart `roon.service`,
`nexusq-uac2-in.service` and `nexusq-roon-idle.service` (user units) after it. An
update does not need this, it ends in a reboot.

## The 3 s started too early (`nexusq-btagent` r11, 2026-12-31)

On the cottage Q, twice on 2026-12-29 as the projector connected:

    could not tell the sender the volume: ... Socket not connected (-107)

The stream and the volume are two channels. The agent said "connected" with the
stream; AVRCP, which carries the volume, came later (the profile was up 3 s after the
stream both times). The Q's one message to the sender went into a closed channel, and
the 3 s in which a remembered level is not taken were over about when the sender could
first name one.

What BlueZ 5.88 does here (`profiles/audio/transport.c`, `avrcp.c`):

- **The level of a new stream is BlueZ's guess:** the last one the sender set, or
  127 after a restart. It was taken for the sender's first word.
- **A refused write is kept.** The level is stored and signalled first, then found
  to have no listener. So trying again does nothing: the level is "already there",
  and BlueZ says yes without sending. A sender that starts to listen is answered
  with the stored level.
- **After each change the sender has to register again,** and a write in between is
  refused with `No such file or directory`. The agent took the signal of such a
  write for a volume key of the sender.

So the agent now says "connected" when the channel opens
(`MediaControl1.Connected` on the device; its methods are deprecated, but nothing
else in BlueZ says it), and a refused write that BlueZ kept counts as made. The
bridge did not change: its 3 s are right once they start there.

**Checked:** unit tests with the bridge's own `BluetoothVolumeFollow`, ten deliberate
breaks of the logic that each turn them red, and the whole agent on Alpine edge over
a real D-Bus against a stand-in for BlueZ with the three rules above. A sender that
opens its volume channel 5 s after the stream and then names 94 %:

| agent | Q | sender is told |
|---|---|---|
| r10 | 9 % → **94 %** | 9 %, before it named its own |
| r11 | 9 % | 9 %, after it named its own |

**Not yet on a unit.** After installing r11 on the cottage Q: turn the projector on
and compare the two levels; the journal must have no `could not tell the sender`.

## Not yet tried

A phone as the sender, audio playing while the volume moves, and the projector
after the cottage Q's reboot.
