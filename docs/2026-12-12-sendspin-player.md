# 2026-12-12 — Sendspin: Music Assistant's own protocol on the Q

## Why

Music Assistant (2.10.16 here) reaches the Q over AirPlay 1, the only one of
its protocols the image answers. That path works, and it is the weakest one
the Q has:

- Music Assistant sends 44.1 kHz/16-bit ALAC whatever the source is;
- shairport-sync takes ~20 % of a core on the Q (soxr interpolation, the ALSA
  `pulse` PCM write);
- with the shipped 0.2 s `audio_backend_buffer_desired_length_in_seconds`
  the ALSA -> PulseAudio write ran dry in bursts while the A9 sat at 350 MHz
  under the conservative governor (shairport's `-vv` statistics: no missing
  packets, ALSA underruns into `pulse`), heard as pops on full-range speakers.
  1.0 s stopped the underruns; a short blip at the start of every stream
  stayed.

[Sendspin](https://www.sendspin-audio.com/) is Music Assistant's own
streaming protocol (Open Home Foundation, spec 1.0.0-rc2): a WebSocket per
player, Noise-encrypted, FLAC/Opus/PCM, with the server timing every player
for multi-room sync. `sendspin-cli` (sendspin-cpp-cli, Apache-2.0) is its
reference headless player in C++.

## Measurement

On a contributor's Q (v2.1.1 image + the 2.2.0 System update, device r138),
with Music Assistant 2.10.16 on another host of the LAN. sendspin-cli 1.0.1
against sendspin-cpp v0.10.0, built for armv7/musl in Alpine edge, run by hand
as a transient user unit. Not quite the shipped setup: that Q is on **Ethernet**,
with a local nft drop-in and avahi opened to `eth0` (the image opens both on
Wi-Fi only), and the player connected out to the server (`-s ws://...`) rather
than being found through mDNS:

| | AirPlay 1 (shairport-sync 5.5.2) | Sendspin (sendspin-cli 1.0.1) |
|---|---|---|
| what the Q receives | ALAC 44.1 kHz/16-bit | FLAC 44.1 kHz/24-bit |
| player, % of one core | ~20 | ~7 |
| whole system idle while playing | ~48 % | ~65 % |
| underruns | bursts at 0.2 s buffer, none at 1.0 s | none in the log |
| start-of-stream blip | yes | none heard |

(`top -bn2 -d3`, CPU at 1.2 GHz during playback; PulseAudio itself ~12 %,
resampling the 44.1 kHz stream to the 48 kHz sink with speex-float-1.)

The player's identity (keypair, client id) is kept in
`~/.local/state/sendspin-cli`, so unlike AirPlay -- whose device id follows
the Ethernet MAC, random on every boot for the LAN9500A -- Music Assistant
keeps one entry for it across reboots.

The format list (`--audio-format flac:48000:24:2,...`) is a preference, not a
limit: Music Assistant still sent a 44.1 kHz file as FLAC 44.1 kHz/24-bit, and
PulseAudio resampled it on the Q (the ~12 % above).

The one volume works both ways: Music Assistant's slider moves the sink (the
log shows `mixer 'nexusq_vol:Master' changed to ...`), and the app's slider
shows up in Music Assistant. Dragging the app's slider clicked the stream
(15 `Lost sync` in a 4 s, 30/s burst): that was the companion bridge running
`pactl` for every step, fixed separately in `nexusq-control` r77 (0 in the same
burst).

On the Prague Q (2026-12-17, the packaged unit on Ethernet), against the Python
reference server (`sendspin serve`): FLAC 48 kHz/24-bit, nothing logged as lost,
the PulseAudio stream gone once it ended, the volume unchanged. Idle, the player
takes 2 % of a core and 100 context switches a second.

## What ships (device r141, sendspin-cli 1.0.1-r0)

- `pmos/sendspin-cli`: the release tarball, built with ALSA and avahi's
  `dns_sd` only (no TUI, PortAudio, PipeWire or tests). CMake fetches the
  pinned sendspin-cpp and its dependencies at configure time (`options=net`).
- Patch 0001: `--alsa-mixer` attached only `hw:<card>`; it now falls back to
  the name as a CTL device, so `--alsa-mixer nexusq_vol:Master` drives the
  one volume (docs/2026-09-27-one-volume.md), as librespot and shairport-sync
  do. To be offered upstream.
- `sendspin.service` + `/usr/bin/sendspin-nexusq`: a user unit in the
  uid-10000 session like the other players; name from `device.json`; lists
  48 kHz formats first (a preference, see above); listens on 8928 and
  advertises `_sendspin._tcp` through avahi, so Music Assistant finds it and
  connects in (the spec's preferred direction).
- `63_sendspin.nft`: 8928/tcp on `wlan0` and `eth0`, like the other players' drop-ins.
- **Off by default**, like Roon and USB audio; switched on in the app. The
  player's main loop sleeps 10 ms at a time for its whole life, so it wakes the
  CPU 100 times a second with nothing playing (the shairport-sync poll we
  patched out did 91/s). Default-on waits for that loop to block.
- `nexusq-control` lists `sendspin` in `listServices` and restarts it after an update replaced its binary once
  it holds no PulseAudio stream. Not in the diagnostics mode: the bridge has no
  now-playing for Sendspin, so that mode could not tell it was playing.
- `nexusq-persist-sendspin.mount`: the identity and pairings live in nq-persist's
  store, so a reflash keeps the Q the same player in Music Assistant.

## Open

- **Pairing.** The unit runs with `--allow-unpaired`: the same trust as
  AirPlay 1 and Spotify zeroconf on the Q (anyone on the LAN can play). A
  paired player shows its pairing code in `sendspin-cli status`; the app
  could show it (the control socket is in `$XDG_RUNTIME_DIR`).
- **App.** The companion app does not list Sendspin as a source or show its
  now-playing; sendspin-cli has a control socket and `--hook-start/-stop`.
- **Idle wakeups.** See above: a patch or an upstream change to the 10 ms loop.
- **Pairing key in the journal.** At `info` the player logs its pairing key and
  token, so the launcher runs it at `warn`. Diagnostics mode still uses `debug`
  and logs them; harmless while `--allow-unpaired` is set, not after.
- **Fetched sources.** sendspin-cpp is pinned by commit; its own dependencies
  are pinned by tag, and nothing checks their content.
