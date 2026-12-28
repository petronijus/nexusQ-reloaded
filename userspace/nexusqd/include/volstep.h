/* userspace/nexusqd/include/volstep.h */
#ifndef NEXUSQD_VOLSTEP_H
#define NEXUSQD_VOLSTEP_H
#include <sys/types.h>

/* The front-panel ring's turn -> the Q's volume, and back.
 *
 * The daemon does not know the volume: the app, Home Assistant, a player or a
 * Bluetooth remote move it too. It used to count its own detents from an
 * invented 50 % and draw that. Now `nexusq-volume step` moves the real level
 * from wherever it is and prints where it landed, and the overlay draws the
 * answer (about 20 ms on the A9).
 *
 * One step runs at a time. Two at once would read the same level and one of
 * them would be lost; turns made meanwhile are owed and go into the next step. */

#define VOL_STEP       2       /* the Q's percent per detent (the ring emits many events/turn) */
#define VOL_APPLY_S    0.05    /* min seconds between counted turns: coalesces a detent's
                                * event burst into one and caps a fast turn's rate */
#define VOL_OWED_MAX   5       /* most detents one step may catch up: a PulseAudio that was
                                * stuck for a second must not come back 40 % louder */
#define VOL_TIMEOUT_S  2.0     /* an unanswered step is given up, or the ring would stay dead */

#define VOLSTEP_NONE   (-1)    /* nothing to report */
#define VOLSTEP_FAILED (-2)    /* the step did not happen: PulseAudio is not there */

struct volstep {
    int    dir;       /* the newest turn not counted yet: +1, -1, 0 = none */
    double next;      /* when it may be counted */
    int    owed;      /* detents counted but not in a step yet */
    int    fd;        /* the running step's stdout, -1 = none is running: poll it */
    pid_t  pid;
    double since;     /* when it was started */
    char   buf[16];
    int    len;
};

void volstep_init(struct volstep *v);
/* a detent event: up or down */
void volstep_turn(struct volstep *v, int up);
/* Count the pending turn and start a step when one is due. Every loop.
 * VOLSTEP_FAILED when a running step had to be given up, else VOLSTEP_NONE. */
int volstep_tick(struct volstep *v, double now);
/* Seconds until volstep_tick has something to do, or -1. */
double volstep_wait(const struct volstep *v, double now);
/* `fd` is readable: the level the step left, 0..100, VOLSTEP_FAILED, or
 * VOLSTEP_NONE while it is not finished. */
int volstep_read(struct volstep *v);
#endif
