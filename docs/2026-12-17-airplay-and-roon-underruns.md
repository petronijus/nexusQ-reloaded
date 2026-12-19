# 2026-12-17 — AirPlay underruns, an AirPlay crash, and Roon's realtime priority

Measured on the Prague Q (device r140, shairport-sync 5.5.2-r102), over Ethernet.

## AirPlay pops: the 0.2 s buffer (GitHub #11)

`shairport-sync.conf` did not set
`audio_backend_buffer_desired_length_in_seconds`, so the alsa backend kept its
default of 0.2 s. The reporter heard pops and cured them with 1.0 s.

**Method.** A temporary shairport-sync instance with our configuration, log
verbosity 1 and `ignore_volume_control`, fed for 75 s by pyatv from a desktop
with +-1 LSB noise (inaudible). Counted: `alsa: underrun while writing`. The
stream was uncompressed ALAC, so decoding real music costs somewhat more CPU.

| buffer | minimum CPU clock | first 8 s | after that |
|---|---|---|---|
| 0.2 s (default) | 350 MHz | 11 | **23** |
| 0.2 s (default) | 350 MHz | 42 | **19** |
| 0.2 s (default) | 700 MHz | 5 | 0 |
| 0.5 s | 350 MHz | 7 | 0 |
| 0.5 s | 350 MHz | 1 | 0 |
| 1.0 s | 350 MHz | 13 | 0 |
| 1.0 s | 350 MHz | 0 | 0 |

Three earlier runs counted the whole stream only: 31 (default), 7 (1.0 s),
1 (0.5 s).

- The steady underruns are the short buffer at the 350 MHz clock: either a
  longer buffer or a higher clock removes them (the clock was tried once).
- **1.0 s ships** (device r141). 0.5 s measured the same; 1.0 s has more margin
  under load, is what the reporter runs, and fits in AirPlay's 2 s latency. The
  clock is left alone: raising it costs power and heat all the time.
- **Open: the start of a stream.** Underruns in the first seconds occur with
  every setting and vary widely between runs. The buffer is not their cause.

## A malformed stream crashed the player

A first version of the test sender put raw PCM where ALAC was announced, and
shairport-sync died with SIGSEGV, the running service included (systemd had it
back in 5 s). The core shows `memset(n=260096)` in `entropy_rice_decode`: the
ALAC decoder ("hammerton", the one Alpine builds) takes the length of a run of
zeros and a frame's sample count from the stream and never checks them against
its buffers. AirPlay 1 on the Q accepts anyone on the LAN.

`pmos/shairport-sync/0003` (r103) bounds both, the predictor's coefficient count
and every read from the packet, whose length the decoder never knew. The buffers themselves are sized from the ANNOUNCE's `fmtp`
line, also unchecked upstream (a frame count of 0x40000000 wrapped the allocation
to 0), so an ANNOUNCE outside 1-4096 frames of 16-bit stereo now gets the standard
format instead (shairport answers every request 200 OK, so the sender is not told). Fuzzed on a PC with AddressSanitizer, frames and format random: the original
overflows at once, the patched decoder passed 1,000,000 frames, and valid audio
decodes to the same samples as before. On the Q (r103) the same malformed streams
no longer crash it, and a valid 75 s stream through the new configuration had no
underrun at all. Not reported upstream yet.

## Roon's realtime priority (GitHub #16)

The issue is right: `LimitRTPRIO=50` does not do what our notes said.
RAATServer asks for SCHED_RR 95, above the limit, is refused and runs at normal
priority.

**The limit stays at 50.** 95 would put Roon above every threaded IRQ and the
watchdog (FIFO 50), and nothing measurable is gained. A silent 14 s writer into
Roon's loopback, with both cores loaded for 12 s:

| buffer | normal priority | SCHED_RR 45 |
|---|---|---|
| 40 ms | 0 underruns | 0 |
| 1 s | 0 | 0 |

The writer was `aplay`, not RAATServer, so this covers scheduling of the
loopback, not Roon's network side. The limit is still used: `nq-pa-rt` puts
PulseAudio's loopback threads on SCHED_RR 5.
