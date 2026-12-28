/* The curve and the scale: the Q's percent <-> PulseAudio's volume <-> the
 * ALSA control's integer. Every volume a front end can set (whole percents)
 * must survive every round trip, or a program that reads the volume and writes
 * it back would move it by itself. */
#include <stdio.h>
#include "nexusq_vol_scale.h"

static int fails;
#define CHECK(c) do { if (!(c)) { fails++; printf("  FAIL %s:%d: %s\n", __FILE__, __LINE__, #c); } } while (0)

static double db(int percent) { return pa_sw_volume_to_dB(nqv_percent_to_pa(percent)); }

int main(void)
{
	/* the curve: silence, the quietest level, the bend, the maximum */
	CHECK(nqv_percent_to_pa(0) == PA_VOLUME_MUTED);
	CHECK(nqv_percent_to_pa(-4) == PA_VOLUME_MUTED);
	CHECK(fabs(db(1) - -66.0) < 0.01);
	CHECK(fabs(db(50) - -36.0) < 0.01);
	CHECK(nqv_percent_to_pa(100) == PA_VOLUME_NORM);
	CHECK(nqv_percent_to_pa(130) == PA_VOLUME_NORM);
	/* what it is for: small, even steps, never coarser when quiet than loud */
	double prev_step = 0;
	for (int p = 2; p <= 100; p++) {
		double step = db(p) - db(p - 1);
		CHECK(step > 0.5 && step < 0.8);
		CHECK(step > prev_step - 0.01);
		prev_step = step;
	}

	/* every whole percent, both ways, through the curve and the control */
	for (int p = 0; p <= 100; p++) {
		pa_volume_t v = nqv_percent_to_pa(p);
		CHECK(nqv_pa_to_whole_percent(v) == p);
		CHECK(nqv_raw_to_pa(nqv_pa_to_raw(v)) == v);
	}
	/* a sink that is not silent never reads as 0 */
	CHECK(nqv_pa_to_whole_percent(PA_VOLUME_MUTED) == 0);
	CHECK(nqv_pa_to_whole_percent(1) == 1);
	CHECK(nqv_pa_to_raw(1) >= 1);

	/* the control's endpoints; above 100 % reads as the top, never beyond it */
	CHECK(nqv_pa_to_raw(PA_VOLUME_MUTED) == 0);
	CHECK(nqv_raw_to_pa(0) == PA_VOLUME_MUTED);
	CHECK(nqv_raw_to_pa(-3) == PA_VOLUME_MUTED);
	CHECK(nqv_pa_to_raw(PA_VOLUME_NORM) == NQV_RAW_MAX);
	CHECK(nqv_raw_to_pa(NQV_RAW_MAX) == PA_VOLUME_NORM);
	CHECK(nqv_raw_to_pa(NQV_RAW_MAX + 5) == PA_VOLUME_NORM);
	CHECK(nqv_pa_to_raw(PA_VOLUME_NORM * 3 / 2) == NQV_RAW_MAX);
	CHECK(nqv_pa_to_whole_percent(PA_VOLUME_NORM * 3 / 2) == 100);

	/* every PulseAudio volume from 1 % up round-trips exactly through the
	 * control (below that the integers are too far apart, under -66 dB) */
	int lost = 0;
	for (pa_volume_t v = nqv_percent_to_pa(1); v <= PA_VOLUME_NORM; v++)
		lost += nqv_raw_to_pa(nqv_pa_to_raw(v)) != v;
	CHECK(lost == 0);
	/* monotonic both ways, also across the points of the curve */
	long prev = -1;
	double prev_p = -1;
	for (pa_volume_t v = 0; v <= PA_VOLUME_NORM; v++) {
		long r = nqv_pa_to_raw(v);
		double p = nqv_pa_to_percent(v);
		CHECK(r >= prev && p > prev_p);
		prev = r;
		prev_p = p;
	}
	/* the control's dB is 60 log10 of the Q's percent, so librespot's cubic
	 * mapping and shairport-sync's 60 dB range both land on that percent */
	for (int p = 1; p <= 100; p++) {
		double tlv_db = 20.0 * log10((double)nqv_pa_to_raw(nqv_percent_to_pa(p)) / NQV_RAW_MAX);
		CHECK(fabs(100.0 * pow(10.0, tlv_db / 60.0) - p) < 0.01);
	}
	printf("test_scale: %s (%d failure%s)\n", fails ? "FAIL" : "ok", fails, fails == 1 ? "" : "s");
	return fails != 0;
}
