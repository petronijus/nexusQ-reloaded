/* userspace/nexusqd/tests/test_volstep.c */
#define _GNU_SOURCE
#include "test.h"
#include "volstep.h"
#include <poll.h>
#include <signal.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

/* `nexusq-volume` is a stub on PATH that keeps the level in a file, so what is
 * tested is the real spawn, pipe and parse. */
static char dir[] = "/tmp/volstepXXXXXX";

static void stub(const char *body) {
    char p[64]; snprintf(p, sizeof p, "%s/nexusq-volume", dir);
    FILE *f = fopen(p, "w"); fprintf(f, "#!/bin/sh\n%s\n", body); fclose(f); chmod(p, 0755);
}
static void level(int n) {
    char p[64]; snprintf(p, sizeof p, "%s/level", dir);
    FILE *f = fopen(p, "w"); fprintf(f, "%d\n", n); fclose(f);
}
static int calls(void) {
    char p[64]; snprintf(p, sizeof p, "%s/calls", dir);
    FILE *f = fopen(p, "r"); int n = 0, c;
    if (!f) return 0;
    while ((c = fgetc(f)) != EOF) n += c == '\n';
    fclose(f); return n;
}
static void good(const char *delay) {
    char b[512];
    snprintf(b, sizeof b,
             "cd %s; echo \"$*\" >> calls; %s\n[ \"$1\" = step ] || exit 2\n"
             "n=$(($(cat level) $2)); [ $n -gt 100 ] && n=100; [ $n -lt 0 ] && n=0\n"
             "echo $n > level; echo $n", dir, delay);
    stub(b);
    char p[64]; snprintf(p, sizeof p, "%s/calls", dir); unlink(p);
}
/* wait for the running step's answer */
static int answer(struct volstep *v) {
    for (int i = 0; i < 100 && v->fd >= 0; i++) {
        struct pollfd pf = { .fd = v->fd, .events = POLLIN };
        if (poll(&pf, 1, 100) > 0) {
            int r = volstep_read(v);
            if (r != VOLSTEP_NONE) return r;
        }
    }
    return -99;
}

static void test_the_answer_is_the_real_level(void) {
    struct volstep v; volstep_init(&v);
    good(""); level(14);            /* moved by the app since: nobody told us */
    CHECK(volstep_wait(&v, 1.0) < 0);
    CHECK(volstep_tick(&v, 1.0) == VOLSTEP_NONE && v.fd < 0);   /* no turn, no step */
    volstep_turn(&v, 1);
    CHECK(volstep_tick(&v, 1.0) == VOLSTEP_NONE && v.fd >= 0);
    CHECK(answer(&v) == 14 + VOL_STEP);
    CHECK(v.fd == -1);
    volstep_turn(&v, 0); volstep_tick(&v, 2.0);
    CHECK(answer(&v) == 14);
    level(99); volstep_turn(&v, 1); volstep_tick(&v, 3.0);
    CHECK(answer(&v) == 100);       /* stops at the top, and still answers */
    volstep_turn(&v, 1); volstep_tick(&v, 4.0);
    CHECK(answer(&v) == 100);
}

static void test_a_burst_is_one_detent(void) {
    struct volstep v; volstep_init(&v);
    good(""); level(20);
    for (int i = 0; i < 6; i++) volstep_turn(&v, 1);
    volstep_tick(&v, 1.0);
    CHECK(answer(&v) == 20 + VOL_STEP);
    volstep_turn(&v, 1);
    volstep_tick(&v, 1.0 + VOL_APPLY_S / 2);        /* too soon: kept, not lost */
    CHECK(v.fd < 0);
    double w = volstep_wait(&v, 1.0 + VOL_APPLY_S / 2);
    CHECK(w > 0 && w < VOL_APPLY_S);
    volstep_tick(&v, 1.0 + VOL_APPLY_S);
    CHECK(answer(&v) == 20 + 2 * VOL_STEP);
}

static void test_no_turn_is_lost_while_a_step_runs(void) {
    struct volstep v; volstep_init(&v);
    good("sleep 0.2"); level(20);
    double t = 1.0;
    volstep_turn(&v, 1); volstep_tick(&v, t);
    int fd = v.fd;
    for (int i = 0; i < 3; i++) {   /* three more while it runs */
        t += VOL_APPLY_S; volstep_turn(&v, 1); volstep_tick(&v, t);
        CHECK(v.fd == fd);          /* never a second one beside it */
    }
    CHECK(answer(&v) == 20 + VOL_STEP);
    volstep_tick(&v, t);
    CHECK(answer(&v) == 20 + 4 * VOL_STEP);         /* caught up in one */
    CHECK(calls() == 2);
}

static void test_a_stuck_pulseaudio_does_not_come_back_louder(void) {
    struct volstep v; volstep_init(&v);
    good("sleep 0.2"); level(20);
    double t = 1.0;
    for (int i = 0; i < 30; i++) { volstep_turn(&v, 1); volstep_tick(&v, t); t += VOL_APPLY_S; }
    CHECK(answer(&v) == 20 + VOL_STEP);
    volstep_tick(&v, t);
    CHECK(answer(&v) == 20 + (1 + VOL_OWED_MAX) * VOL_STEP);
}

static void test_a_failed_step_is_no_level(void) {
    struct volstep v; volstep_init(&v);
    const char *bad[] = { "exit 1", "echo Connection refused", "echo 250", "echo 25 30", "echo -3",
                          "echo 000000000000000000025", "printf 25; exit 1" };
    for (unsigned i = 0; i < sizeof bad / sizeof *bad; i++) {
        stub(bad[i]);
        volstep_turn(&v, 1); volstep_tick(&v, 1.0 + i);
        v.owed = 3;
        CHECK(answer(&v) == VOLSTEP_FAILED);
        CHECK(v.fd == -1 && v.owed == 0);
    }
    char p[64]; snprintf(p, sizeof p, "%s/nexusq-volume", dir); unlink(p);
    volstep_turn(&v, 1); volstep_tick(&v, 50.0);
    CHECK(answer(&v) == VOLSTEP_FAILED);            /* the command is not there */
}

static void test_a_hung_step_is_given_up(void) {
    struct volstep v; volstep_init(&v);
    stub("exec sleep 30");
    volstep_turn(&v, 1); volstep_tick(&v, 1.0);
    pid_t pid = v.pid;
    CHECK(volstep_wait(&v, 1.0) <= VOL_TIMEOUT_S && volstep_wait(&v, 1.0) > 0);
    CHECK(volstep_tick(&v, 1.0 + VOL_TIMEOUT_S - 0.1) == VOLSTEP_NONE);
    CHECK(volstep_tick(&v, 1.0 + VOL_TIMEOUT_S) == VOLSTEP_FAILED);
    CHECK(v.fd == -1);
    int gone = 0;
    for (int i = 0; i < 50 && !gone; i++) {
        gone = kill(pid, 0) != 0;
        nanosleep(&(struct timespec){ 0, 20000000 }, NULL);
    }
    CHECK(gone);
    good(""); level(40); volstep_turn(&v, 0); volstep_tick(&v, 9.0);
    CHECK(answer(&v) == 40 - VOL_STEP);             /* and the ring works again */
}

int main(void) {
    signal(SIGCHLD, SIG_IGN);       /* as the daemon */
    if (!mkdtemp(dir)) return 1;
    char path[512]; snprintf(path, sizeof path, "%s:%s", dir, getenv("PATH"));
    setenv("PATH", path, 1);
    RUN(test_the_answer_is_the_real_level);
    RUN(test_a_burst_is_one_detent);
    RUN(test_no_turn_is_lost_while_a_step_runs);
    RUN(test_a_stuck_pulseaudio_does_not_come_back_louder);
    RUN(test_a_failed_step_is_no_level);
    RUN(test_a_hung_step_is_given_up);
    signal(SIGCHLD, SIG_DFL);       /* system() waits for its child */
    char rm[64]; snprintf(rm, sizeof rm, "rm -rf %s", dir); if (system(rm)) return 1;
    return REPORT();
}
