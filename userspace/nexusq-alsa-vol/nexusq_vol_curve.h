/*
 * nexusq_vol_curve.h -- the Nexus Q's volume curve. THE ONLY COPY.
 *
 * The number everybody sees (the app, the dome, Home Assistant, Spotify,
 * AirPlay, a Bluetooth remote) is a percent, 0..100. PulseAudio's own percent
 * is cubic in amplitude, dB = 60 log10(percent / 100), which is coarse exactly
 * where a living room listens: one point is 2.5 dB at 10 %, 1.8 dB at 14 % and
 * 0.3 dB at 90 %. So the Q's percent is not PulseAudio's. It is spread evenly
 * in dB between the points below, a little finer in the quiet half:
 *
 *       1 %   -66 dB     0.61 dB a point up to
 *      50 %   -36 dB     0.72 dB a point up to
 *     100 %     0 dB     the same maximum as before
 *       0 %   silence
 *
 * PulseAudio keeps its honest dB. Only this file turns one percent into the
 * other: the ALSA control (ctl_nexusq_vol.c, for librespot and shairport-sync)
 * and the nexusq-volume command (everything else) are both built from it.
 * To retune the Q, change nqv_curve[] and bump the pkgrel.
 * docs/2026-12-28-volume-curve.md
 */
#ifndef NEXUSQ_VOL_CURVE_H
#define NEXUSQ_VOL_CURVE_H

#include <math.h>
#include <pulse/volume.h>

/* Rising in both columns; the first point is the quietest level that is not
 * silence, the last one is 100 % = 0 dB. */
static const struct { double percent, db; } nqv_curve[] = {
	{ 1.0, -66.0 },
	{ 50.0, -36.0 },
	{ 100.0, 0.0 },
};
#define NQV_POINTS ((int)(sizeof nqv_curve / sizeof *nqv_curve))

/* PulseAudio's volume at a dB figure, not rounded. */
static inline double nqv_db_to_pa(double db)
{
	return PA_VOLUME_NORM * pow(10.0, db / 60.0);
}

/* The Q's percent -> PulseAudio's volume. Below the first point the volume
 * falls in a straight line to 0: no front end asks for that, a player's mixer
 * may pass through it. */
static inline pa_volume_t nqv_percent_to_pa(double percent)
{
	if (!(percent > 0.0))
		return PA_VOLUME_MUTED;
	if (percent >= 100.0)
		return PA_VOLUME_NORM;
	if (percent < nqv_curve[0].percent) {
		long v = lround(nqv_db_to_pa(nqv_curve[0].db) * percent / nqv_curve[0].percent);
		return v > 0 ? (pa_volume_t)v : 1;
	}
	int i = 1;
	while (i < NQV_POINTS - 1 && percent > nqv_curve[i].percent)
		i++;
	double t = (percent - nqv_curve[i - 1].percent) / (nqv_curve[i].percent - nqv_curve[i - 1].percent);
	return (pa_volume_t)lround(nqv_db_to_pa(nqv_curve[i - 1].db + t * (nqv_curve[i].db - nqv_curve[i - 1].db)));
}

/* PulseAudio's volume -> the Q's percent, not rounded. PulseAudio allows more
 * than 100 %; the Q never asks for it and shows it as 100. */
static inline double nqv_pa_to_percent(pa_volume_t v)
{
	if (v == PA_VOLUME_MUTED)
		return 0.0;
	if (v >= PA_VOLUME_NORM)
		return 100.0;
	double first = nqv_db_to_pa(nqv_curve[0].db);
	if (v < first)
		return nqv_curve[0].percent * v / first;
	double db = 60.0 * log10((double)v / PA_VOLUME_NORM);
	int i = 1;
	while (i < NQV_POINTS - 1 && db > nqv_curve[i].db)
		i++;
	double t = (db - nqv_curve[i - 1].db) / (nqv_curve[i].db - nqv_curve[i - 1].db);
	return nqv_curve[i - 1].percent + t * (nqv_curve[i].percent - nqv_curve[i - 1].percent);
}

/* The whole number a front end shows. A sink that is not silent never shows 0. */
static inline int nqv_pa_to_whole_percent(pa_volume_t v)
{
	long p = lround(nqv_pa_to_percent(v));
	return v != PA_VOLUME_MUTED && p < 1 ? 1 : (int)p;
}

#endif
