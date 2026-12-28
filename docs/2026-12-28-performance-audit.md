# 2026-12-28: performance audit of both units

Read-only. Cottage Q: kernel r17, device r144, 34 h after its reboot. Prague Q:
kernel r34, device r144, up 8 days. Captures: `nq-captures/perf-20261228-cottage/`,
`nq-captures/perf-20261228-prague/`, playback from `nq-captures/20261226-233344/`.

## Verdict

No regression from r144 / r84 / r9. Idle is good on both units. Playing over
Bluetooth is the expensive state, and the health log's `busy_ms` cannot be trusted.

| | cottage idle | Prague idle | cottage, TV over Bluetooth |
|---|---|---|---|
| 350 MHz share | 99.9 % | 98.8 % | 86.4 % |
| C3 share of idle | 81 % | 70 % | 0 % |
| die temperature, average / max | 44.5 / 46.1 °C | 53.5 / 67.0 °C | 64.6 / 74.3 °C |
| forks per minute | 15 | 72 | 51 |
| largest consumers, % of one core | nexusqd 0.7 | uac2-in 2.7, nexusqd 1.0, roon-idle 0.9 | pulseaudio 29.9, nexusqd 13.5, control 2.4 |

The rooms differ, so the temperatures compare within a unit only. Memory is flat:
MemAvailable about 836 MB over 34 h, `nexusq-control` 18 MB. Boot takes 30 s.

## Findings

1. **`busy_ms` reports load that is not there.** On the cottage Q it went from 2.6 %
   to 10.4 % of a core at 05:41 and stayed. The services' exact run time did not
   follow (system.slice 1.85 % before, 2.03 % after), nor did temperature or
   interrupts; C3's share of idle slipped from 81 to 80 %. A `sched_switch` trace over 30 s found tasks running
   **5.4 %** of a core while `/proc/stat` claimed **18.2 %** in the same window.
   The kernel samples CPU time at the 100 Hz tick, so periodic work (the ring
   renders about 20 times a second) can be counted many times over. The
   per-service figures come from the cgroups' exact run time and are right.
   This is the third false idle jump (`docs/2026-09-08-the-idle-jump-that-was-a-broken-denominator.md`).
2. **Bluetooth playback never sleeps deeply.** A 170 us latency request is held for
   the whole session, so C2 and C3 are never picked. The die runs 20 °C warmer than at
   idle; how much of that is the missing sleep and how much the load (25 % of both
   cores) was not separated.
3. **PulseAudio takes 29.9 % of a core on Bluetooth.** The loopback input ran at
   44.1 kHz while the sink runs at 48 kHz, so everything is resampled. How much of
   the cost that is, and which codec was in use, was not measured: the projector was off.
4. **nexusqd takes 13.5 % while music plays** (33 renders/s plus the visualiser).
5. **Prague's largest idle cost is the USB Audio guard** (2.7 %), then the Roon idle
   guard (0.9 %, most of the forks). Both run although nothing plays.
6. **Not a fault:** Spotify's cache holds 2.0 GB of the cottage Q's root (73 % full).
   That is its cap (`--cache-size-limit 2080M`, `librespot-nexusq`).

## Worth doing, in this order

- [ ] healthd: take busy time from the cpuidle residency instead of `/proc/stat`.
- [ ] Bluetooth: read codec and rate while the projector plays, try 48 kHz end to end,
      measure PulseAudio before and after.
- [ ] Bluetooth: find who holds the 170 us request and whether 44.1/48 kHz A2DP needs it.
- [ ] USB Audio and Roon guards: wait for an event instead of polling.
- [ ] nexusqd: profile the visualiser during playback.
