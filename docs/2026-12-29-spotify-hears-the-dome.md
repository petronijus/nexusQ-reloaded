# 2026-12-29: Spotify hears about the dome

## Symptom

Cottage Q, 2026-12-28, Spotify playing: Petr turned the volume down on the dome
and then in the Spotify app. The app's first step made the Q louder, and only
the next ones turned it down.

## Cause

Nobody told Spotify about the dome. The dome moves the Q's one volume, and
`nexusq-control` passes a change on to the app, Home Assistant, an AirPlay sender
and a Bluetooth sender. A Spotify app shows a number from Spotify's servers, and
the only one who speaks for the Q there is librespot. librespot 0.8.0 reads its
mixer back in `handle_play` alone, so a change made while music plays stayed
unknown until the next pause and play. Every volume command from the app is an
absolute level, worked out from the number the app shows.

Measured with nothing playing: the Q moved from 6 % to 2 %, and Spotify's device
list went on saying 6 %. After the evening's session the dome's last level was
1 % and librespot's last one 6 %.

It is older than the volume curve: `docs/2026-09-27-one-volume.md` had left it at
"at the next play".

## Who hears about a change

| Input | Told about a change made elsewhere |
|---|---|
| the app, Home Assistant | at once |
| Bluetooth | 0.3 s after it settles; tried with the projector |
| AirPlay | 0.7 s after it settles, not below 10 %; never tried with a real sender |
| Spotify | up to r101 at the next play; since r102 about 0.5 s after it settles |
| Roon | has no volume of its own in a *Fixed volume* zone |
| USB audio | the host keeps its own, not synchronised |

The app also tells Spotify's Web API about its own slider, when a Spotify account
is connected in it.

## The fix (`librespot` r102, `nexusq-alsa-vol` r3)

Upstream's open PR #1851, carried as `pmos/librespot/0008`: librespot watches its
ALSA control and reports a change it did not make. `nexusq_vol` already sent the
events; nothing listened. The bridge needed no change, and the volume is still
set in one place.

`nexusq_vol` had one gap of its own. It reconnected to a restarted PulseAudio only
when a player read or wrote the volume, and a player that just listens does
neither, so it would have heard nothing until librespot's next start. Since r3 the
control reconnects by itself, once a second while PulseAudio is down, and reports
what moved meanwhile.

The alternative was the Web API from the Q. It would need a user's login stored
on the Q, would not work for a guest's account, and Spotify would send every
change back to the Q as a command.

`scripts/check-overrides.py` follows the PR like the other two.

## Tested off the unit

librespot's own mixer from the patched tree, in an Alpine container with a real
PulseAudio and `nexusq_vol`:

- every level 0..100 set with `nexusq-volume` arrives, within 13 ms, as the same
  percent in Spotify's scale;
- 38 writes of its own, as from a dragged slider, are not reported back;
- a fast turn ends on the last level; another output's level is reported;
- it still hears changes after a PulseAudio restart;
- no measurable CPU in 10 s of listening.

`cargo test --workspace --features alsa-backend` passes. The restart is also in
`userspace/nexusq-alsa-vol/tests/run-integration.sh`.

## On the units

Installed by `apk add` on the Prague Q and then the cottage Q on 2026-12-29, both
levels unchanged by it, full diagnostics clean. The watcher thread
(`alsamixer-watch`) exists only while a Spotify client is connected; restarting
librespot drops the connection until somebody picks the Q in the app again.

Cottage Q, the same day, Petr's phone playing, dome and app used in turn
(librespot's reports, 65535 = 100 %; the app moves in multiples of 1024):

| Time | Moved by | Reported | Percent |
|---|---|---|---|
| 14:01:16 | app | 0 | 0 |
| 14:01:19 | dome | 5182 | 8 |
| 14:01:21 | app, down | 2048 | 3 |
| 14:01:26 | app | 14336 | 22 |
| 14:01:29 | dome, down | 7810 | 12 |
| 14:01:30 | dome | 9120 | 14 |
| 14:01:31 | app, down | 0 | 0 |

Both times the app went down from the dome's level, not from its own last one: the
first step is its usual 3072 below 5182, put on its grid, where its own number had
been 0. At the end the Q and Spotify's device list both said 9 %.
