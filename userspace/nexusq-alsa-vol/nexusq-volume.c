/*
 * nexusq-volume -- read and set the Nexus Q's volume in the Q's own percent.
 *
 *     nexusq-volume get [SINK]        "25 unmuted" or "25 muted"
 *     nexusq-volume set N [SINK]      0..100
 *     nexusq-volume step +N|-N [SINK] from the level the sink has now; prints
 *                                     the new one
 *     nexusq-volume table             the whole curve, no PulseAudio needed:
 *                                     "<percent> <PulseAudio volume>", 0..100
 *
 * SINK is a PulseAudio sink name, @DEFAULT_SINK@ when left out. Every program
 * on the Q that shows or sets a volume goes through this command or through the
 * nexusq_vol ALSA control; `pactl set-sink-volume N%` is PulseAudio's percent,
 * a different number (nexusq_vol_curve.h). Mute has no scale: use pactl.
 *
 * A write scales the channels together, which keeps a balance. PULSE_SERVER and
 * PULSE_COOKIE are honoured, as by pactl.
 * Exit: 0 done, 1 PulseAudio cannot say or refused, 2 usage.
 */
#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <pulse/pulseaudio.h>

#include "nexusq_vol_curve.h"

struct job {
	enum { GET, SET, STEP } what;
	int n;
	const char *sink;
	pa_mainloop *ml;
	int found, muted;
	pa_cvolume cv;
	int done, ok;
};

static void info_cb(pa_context *c, const pa_sink_info *i, int eol, void *u)
{
	struct job *j = u;
	(void)c;
	if (eol) {
		j->done = 1;
		return;
	}
	j->found = 1;
	j->muted = i->mute;
	j->cv = i->volume;
}

static void set_cb(pa_context *c, int success, void *u)
{
	struct job *j = u;
	(void)c;
	j->ok = success;
	j->done = 1;
}

/* Run the loop until the operation's callback has fired. */
static int finish(struct job *j, pa_context *c, pa_operation *o)
{
	if (!o)
		return -1;
	while (!j->done && PA_CONTEXT_IS_GOOD(pa_context_get_state(c)))
		if (pa_mainloop_iterate(j->ml, 1, NULL) < 0)
			break;
	pa_operation_unref(o);
	return j->done ? 0 : -1;
}

static int run(struct job *j, pa_context *c)
{
	if (pa_context_connect(c, NULL, PA_CONTEXT_NOAUTOSPAWN, NULL) < 0)
		return -1;
	for (;;) {
		pa_context_state_t s = pa_context_get_state(c);
		if (s == PA_CONTEXT_READY)
			break;
		if (!PA_CONTEXT_IS_GOOD(s) || pa_mainloop_iterate(j->ml, 1, NULL) < 0)
			return -1;
	}
	if (finish(j, c, pa_context_get_sink_info_by_name(c, j->sink, info_cb, j)) < 0 || !j->found)
		return -1;

	int percent = nqv_pa_to_whole_percent(pa_cvolume_max(&j->cv));
	if (j->what == GET) {
		printf("%d %s\n", percent, j->muted ? "muted" : "unmuted");
		return 0;
	}
	percent = j->what == SET ? j->n : percent + j->n;
	percent = percent < 0 ? 0 : percent > 100 ? 100 : percent;
	pa_volume_t want = nqv_percent_to_pa(percent);
	/* a silent sink has no balance left to keep */
	if (want == PA_VOLUME_MUTED || pa_cvolume_max(&j->cv) == PA_VOLUME_MUTED)
		pa_cvolume_set(&j->cv, j->cv.channels, want);
	else
		pa_cvolume_scale(&j->cv, want);
	j->done = 0;
	if (finish(j, c, pa_context_set_sink_volume_by_name(c, j->sink, &j->cv, set_cb, j)) < 0 || !j->ok)
		return -1;
	if (j->what == STEP)
		printf("%d\n", percent);
	return 0;
}

static int usage(void)
{
	fputs("usage: nexusq-volume get [SINK] | set N [SINK] | step +N|-N [SINK] | table\n", stderr);
	return 2;
}

/* A whole number and nothing else, `lo`..`hi`. */
static int number(const char *s, int lo, int hi, int *out)
{
	char *end;
	errno = 0;
	long n = strtol(s, &end, 10);
	if (end == s || *end || errno || n < lo || n > hi)
		return -1;
	*out = (int)n;
	return 0;
}

int main(int argc, char **argv)
{
	struct job j = { .sink = "@DEFAULT_SINK@" };
	const char *cmd = argc > 1 ? argv[1] : "";
	int next = 3;

	if (!strcmp(cmd, "table") && argc == 2) {
		for (int p = 0; p <= 100; p++)
			printf("%d %u\n", p, (unsigned)nqv_percent_to_pa(p));
		return 0;
	}
	if (!strcmp(cmd, "get")) {
		j.what = GET;
		next = 2;
	} else if (!strcmp(cmd, "set") && argc > 2 && number(argv[2], 0, 100, &j.n) == 0) {
		j.what = SET;
	} else if (!strcmp(cmd, "step") && argc > 2 && number(argv[2], -100, 100, &j.n) == 0) {
		j.what = STEP;
	} else {
		return usage();
	}
	if (argc > next + 1)
		return usage();
	if (argc == next + 1)
		j.sink = argv[next];

	j.ml = pa_mainloop_new();
	pa_context *c = j.ml ? pa_context_new(pa_mainloop_get_api(j.ml), "nexusq-volume") : NULL;
	int r = c ? run(&j, c) : -1;
	if (r < 0)
		fprintf(stderr, "nexusq-volume: %s: %s\n", j.sink,
			c ? pa_strerror(pa_context_errno(c)) : "out of memory");
	if (c) {
		pa_context_disconnect(c);
		pa_context_unref(c);
	}
	if (j.ml)
		pa_mainloop_free(j.ml);
	if (fflush(stdout) || ferror(stdout))
		r = -1;
	return r < 0 ? 1 : 0;
}
