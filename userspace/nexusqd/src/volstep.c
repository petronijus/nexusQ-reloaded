/* userspace/nexusqd/src/volstep.c */
#define _GNU_SOURCE
#include "volstep.h"
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

void volstep_init(struct volstep *v) {
    memset(v, 0, sizeof *v);
    v->fd = -1;
    v->pid = -1;
}

void volstep_turn(struct volstep *v, int up) { v->dir = up ? 1 : -1; }

/* Same spawn shape as audio_open(): stdout -> non-blocking CLOEXEC pipe, stderr
 * -> /dev/null, the child reaped by the daemon's SIGCHLD=SIG_IGN. PULSE_SERVER
 * and PULSE_COOKIE are in the daemon's environment (nexusqd.service). */
static int spawn(struct volstep *v, int percent, double now) {
    int pf[2];
    if (pipe(pf) != 0) return -1;
    pid_t p = fork();
    if (p < 0) { close(pf[0]); close(pf[1]); return -1; }
    if (p == 0) {
        dup2(pf[1], STDOUT_FILENO);
        close(pf[0]); close(pf[1]);
        int dn = open("/dev/null", O_RDWR);
        if (dn >= 0) { dup2(dn, STDIN_FILENO); dup2(dn, STDERR_FILENO); if (dn > 2) close(dn); }
        char n[8]; snprintf(n, sizeof n, "%+d", percent);
        execlp("nexusq-volume", "nexusq-volume", "step", n, (char *)NULL);
        _exit(127);
    }
    close(pf[1]);
    fcntl(pf[0], F_SETFL, O_NONBLOCK);
    fcntl(pf[0], F_SETFD, FD_CLOEXEC);
    v->fd = pf[0]; v->pid = p; v->since = now; v->len = 0;
    return 0;
}

static void finish(struct volstep *v) { close(v->fd); v->fd = -1; v->pid = -1; }

/* What was owed belonged to a turn that did not work: it must not come back as
 * a jump once PulseAudio does. */
static int fail(struct volstep *v) { v->owed = 0; v->dir = 0; return VOLSTEP_FAILED; }

int volstep_tick(struct volstep *v, double now) {
    if (v->fd >= 0 && now - v->since >= VOL_TIMEOUT_S) {
        /* the pipe is still open, so the child is alive and the pid is its own */
        kill(v->pid, SIGKILL);
        finish(v);
        return fail(v);
    }
    if (v->dir && now >= v->next) {
        v->owed += v->dir;
        if (v->owed > VOL_OWED_MAX) v->owed = VOL_OWED_MAX;
        if (v->owed < -VOL_OWED_MAX) v->owed = -VOL_OWED_MAX;
        v->dir = 0;
        v->next = now + VOL_APPLY_S;
    }
    if (v->owed && v->fd < 0) {
        int n = v->owed * VOL_STEP;
        v->owed = 0;
        if (spawn(v, n, now) != 0) return fail(v);
    }
    return VOLSTEP_NONE;
}

double volstep_wait(const struct volstep *v, double now) {
    double at = -1.0;
    if (v->fd >= 0) at = v->since + VOL_TIMEOUT_S;
    if (v->dir && (at < 0.0 || v->next < at)) at = v->next;
    if (at < 0.0) return -1.0;
    return at > now ? at - now : 0.0;
}

int volstep_read(struct volstep *v) {
    for (;;) {
        char more[16];
        ssize_t r = read(v->fd, more, sizeof more);
        if (r < 0) {
            if (errno == EINTR) continue;
            if (errno == EAGAIN) return VOLSTEP_NONE;
            break;
        }
        if (r == 0) break;
        for (ssize_t i = 0; i < r; i++)     /* one longer than a level fits is no level */
            if (v->len < (int)sizeof v->buf - 1) v->buf[v->len++] = more[i];
    }
    finish(v);
    v->buf[v->len] = 0;
    char *end;
    long n = strtol(v->buf, &end, 10);
    if (end == v->buf || strcmp(end, "\n") || n < 0 || n > 100) return fail(v);
    return (int)n;
}
