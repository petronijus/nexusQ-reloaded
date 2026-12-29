# 2026-12-29: a Bluetooth link the wrong way round

## Symptom

On 2026-12-28 at 22:30 the cottage projector (XGIMI Horizon 20) connected to the
cottage Q and played nothing. Both ends said "connected". On the Q PulseAudio had
a `bluez_sink` for the projector and its `a2dp_source` profile was
`available: no`: the Q was set up to play into the projector.

It is the fault of 2026-12-26 again (`docs/2026-12-26-bluetooth-one-volume.md`),
on a Q that had that day's fix.

## Cause

Pairing has no direction. It is chosen at each connection, from the roles both
ends offer, and here both offer both: the projector can also be a Bluetooth
speaker, and PulseAudio 17 registers both ends on the Q with no switch for it.

BlueZ 5.88 has a new fallback in its policy plugin (`f3f03d7285`, 2026-07-16).
When a bonded device connects and no audio profile is up 2 s later
(`GRACE_TIMEOUT`), it calls `btd_device_connect_services(dev, NULL)`, which means
every profile the device has:

| time | journal | what it is |
|---|---|---|
| 22:30:23.430 | `avdtp_connect_cb() connect to <projector>: Connection reset by peer` | the Q's call collides with the projector's own |
| 22:30:23.431 | `a2dp-source profile connect failed … Resource busy` | the right direction fails |
| 22:30:29.056 | `…/sep2/fd0: fd(25) ready` | the next profile in the list: the projector as a speaker |

The fallback does not read `ReconnectUUIDs`. That list is for a lost link only,
so taking Audio Sink out of it on 2026-12-26 could not prevent this. It stays
out: it is right for a lost link.

**How sure this is.** BlueZ does not log the fallback, so it was found by
elimination. The call came from the Q (`btd_service_connect`). The other callers
in 5.88 are a D-Bus client (only our agent, on a request from the app), the
retries after a lost link (over within minutes; the projector had been off for
22 hours) and a profile's own retry, which needs an earlier attempt. A capture of
the next failure with `btmon` would prove it.

Upstream's latest `policy.c` still has it, and no setting turns it off.

## The fix (`nexusq-btagent` r10)

`StreamDirection` watches the streams BlueZ reports. When the Q's end is Audio
Source and the device can be a source itself, it disconnects the device's Audio
Sink profile and connects its Audio Source: the two calls that brought the sound
back by hand on 2026-12-28 at 22:57.

- **A device that is only a speaker is left alone.**
- **A device that has disconnected is never called back**, not even between the
  two calls.
- **At most 4 attempts in 5 minutes per device**, then the link stays as it is
  and the journal says so.
- With both directions up, only the outward one goes.

The wrong link can still come up. It should last a few seconds instead of until
somebody notices.

### Considered and not done

- **Not offering Audio Source at all** would be the clean answer. PulseAudio 17
  has no option for it, and a patched PulseAudio would have to be carried.
- **`bluetoothd --noplugin=policy`** also takes away the reconnect after a lost
  link and powering the adapter on.
- **BlueZ's admin allow list** names what is allowed, so every other profile
  (keyboards, mice, setup) would have to be listed and kept up to date.

## Verified

- Unit tests; ten deliberate breaks of the logic each turn them red.
- The whole agent on Alpine edge over a real D-Bus, against a stand-in for BlueZ
  that replays the reversed link and refuses each call once: turned round in 9 s
  with the two refusals.

**Not yet on a unit.** After installing r10 on the cottage Q: wake the projector
a few times and look for `direction:` in `journalctl -u nexusq-btagent`.
