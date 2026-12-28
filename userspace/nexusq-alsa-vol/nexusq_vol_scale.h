/*
 * nexusq_vol_scale.h -- the integer ctl_nexusq_vol shows to the players.
 *
 * A player works in dB over the control's range, so the control has to have a
 * dB scale. That scale is the player's side of the bargain, not the room's:
 *
 *     raw = RAW_MAX * (percent / 100)^3      dB shown = 60 log10(percent / 100)
 *
 * where `percent` is the Q's own (nexusq_vol_curve.h). The integer is linear in
 * "amplitude", so its TLV is an exact DB_LINEAR, and librespot's cubic mapping
 * over it is the identity: Spotify's N % is the Q's N %. What N % sounds like is
 * the curve's business alone.
 *
 * Header-only and free of ALSA/PulseAudio calls, so the round trip is tested
 * on any host (tests/test_scale.c).
 */
#ifndef NEXUSQ_VOL_SCALE_H
#define NEXUSQ_VOL_SCALE_H

#include "nexusq_vol_curve.h"

/* 2^30: fits a 32-bit long, and puts the smallest step at 20 log10(2^-30) =
 * -180.6 dB -- deep enough that librespot's cubic floor is ~1e-3. */
#define NQV_RAW_MAX (1L << 30)

static inline long nqv_pa_to_raw(pa_volume_t v)
{
	double x = nqv_pa_to_percent(v) / 100.0;
	long raw = lround(x * x * x * (double)NQV_RAW_MAX);
	return v != PA_VOLUME_MUTED && raw < 1 ? 1 : raw;
}

static inline pa_volume_t nqv_raw_to_pa(long raw)
{
	if (raw <= 0)
		return PA_VOLUME_MUTED;
	if (raw >= NQV_RAW_MAX)
		return PA_VOLUME_NORM;
	return nqv_percent_to_pa(cbrt((double)raw / (double)NQV_RAW_MAX) * 100.0);
}

#endif
