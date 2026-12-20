"""nq-uac2-silence, producer mode: the guard must act on what PulseAudio really
holds open, not on its own memory of the last command it sent.

Background (2026-09-06): the Prague Q ran its amplifier for 4.75 days with
nothing playing. A live module reload had resumed `roon_in` behind the guard's
back on Sep 1; the guard was asleep on paper, the source was RUNNING in fact,
and nothing in the loop ever compared the two. These tests drive the loop with a
fake clock, a fake PulseAudio that honours `suspend`, and /proc files in a temp
dir, so a whole day of polling runs in milliseconds and nothing real is touched.
"""

import importlib.machinery
import importlib.util
import os
import signal
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "nq-uac2-silence")

OPEN = "state: RUNNING\nowner_pid   : 42\n"
CLOSED = "closed\n"


def load(env):
    """Import the script fresh under `env`; MODE/paths are read at import."""
    with mock.patch.dict(os.environ, env, clear=False):
        spec = importlib.util.spec_from_loader(
            "nq_uac2_silence", importlib.machinery.SourceFileLoader("nq_uac2_silence", SCRIPT)
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    return mod


class FakeClock:
    """Deterministic time: sleep() advances monotonic() and runs a per-poll hook
    that plays the outside world (Roon opening its PCM, someone resuming the
    source by hand) and stops the loop when the script is over."""

    def __init__(self, on_poll):
        self.now = 1000.0
        self.polls = 0
        self.on_poll = on_poll

    def monotonic(self):
        return self.now

    def sleep(self, s):
        self.now += s
        self.polls += 1
        self.on_poll(self.polls)


class ProducerLoop(unittest.TestCase):
    POLL = 0.2
    SLEEP_AFTER = 10
    CONFIRM = 5

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.producer = os.path.join(self.tmp.name, "pcm0p-status")
        self.consumer = os.path.join(self.tmp.name, "pcm1c-status")
        self.write(self.producer, CLOSED)
        self.write(self.consumer, OPEN)  # PA starts with the source live
        self.mod = load(
            {
                "NQ_WATCH_MODE": "producer",
                "NQ_PRODUCER_PCM": self.producer,
                "NQ_CONSUMER_PCM": self.consumer,
                "NQ_UAC2_SOURCE": "roon_in",
                "NQ_PRODUCER_POLL": str(self.POLL),
                "NQ_UAC2_SLEEP_AFTER": str(self.SLEEP_AFTER),
                "NQ_CONSUMER_CONFIRM": str(self.CONFIRM),
            }
        )
        self.suspends = []  # every (on) the guard asked for
        self.logs = []
        mock.patch.object(self.mod, "suspend", side_effect=self.fake_suspend).start()
        mock.patch.object(self.mod, "log", side_effect=self.logs.append).start()
        self.addCleanup(mock.patch.stopall)
        self.addCleanup(self.tmp.cleanup)

    def write(self, path, text):
        with open(path, "w") as f:
            f.write(text)

    def fake_suspend(self, on):
        """A PulseAudio that does what it is told: suspend closes the capture
        PCM, resume reopens it."""
        self.suspends.append(on)
        self.write(self.consumer, CLOSED if on else OPEN)
        return True

    def run_loop(self, script):
        """`script` maps poll number -> callable(watcher); the loop stops one
        poll after the highest key."""
        w = self.mod.Watcher()
        last = max(script)

        def on_poll(n):
            if n in script:
                script[n](w)
            if n > last:
                w.stop = True

        clock = FakeClock(on_poll)
        with mock.patch.object(self.mod, "time", clock):
            w.run_producer()
        return w

    def polls(self, seconds):
        return int(seconds / self.POLL)

    # -- the behaviour that already worked -------------------------------------
    def test_idle_producer_is_suspended_after_sleep_after(self):
        w = self.run_loop({self.polls(self.SLEEP_AFTER) + 2: lambda w: None})
        self.assertEqual(self.suspends, [True])
        self.assertTrue(w.asleep)

    def test_producer_opening_resumes(self):
        asleep = self.polls(self.SLEEP_AFTER) + 2
        w = self.run_loop(
            {
                asleep: lambda w: self.write(self.producer, OPEN),
                asleep + 3: lambda w: None,
            }
        )
        self.assertEqual(self.suspends, [True, False])
        self.assertFalse(w.asleep)

    # -- the hole: resumed behind our back --------------------------------------
    def test_external_resume_while_asleep_is_re_suspended(self):
        asleep = self.polls(self.SLEEP_AFTER) + 2
        # someone else (module reload, `pactl suspend-source roon_in 0`) reopens
        # the capture side; the producer stays closed
        w = self.run_loop(
            {
                asleep: lambda w: self.write(self.consumer, OPEN),
                asleep + self.CONFIRM + 2: lambda w: None,
            }
        )
        self.assertEqual(self.suspends, [True, True], "the guard never noticed the source running behind its back")
        self.assertTrue(w.asleep)
        self.assertTrue(any("behind our back" in m for m in self.logs), self.logs)

    def test_external_resume_shorter_than_confirm_is_ignored(self):
        # PA's own suspend is asynchronous: the capture side may read open for a
        # moment after `suspend 1`. A blip shorter than CONFIRM must not fire.
        asleep = self.polls(self.SLEEP_AFTER) + 2
        self.run_loop(
            {
                asleep: lambda w: self.write(self.consumer, OPEN),
                asleep + self.CONFIRM - 2: lambda w: self.write(self.consumer, CLOSED),
                asleep + self.CONFIRM + 4: lambda w: None,
            }
        )
        self.assertEqual(self.suspends, [True])

    def test_external_resume_then_producer_opens_wakes_normally(self):
        # the re-suspend must not eat a real wake that follows it
        asleep = self.polls(self.SLEEP_AFTER) + 2
        w = self.run_loop(
            {
                asleep: lambda w: self.write(self.consumer, OPEN),
                asleep + self.CONFIRM + 2: lambda w: self.write(self.producer, OPEN),
                asleep + self.CONFIRM + 5: lambda w: None,
            }
        )
        self.assertEqual(self.suspends, [True, True, False])
        self.assertFalse(w.asleep)

    # -- the mirror hole: our resume did not take ---------------------------------
    def test_resume_that_did_not_take_is_repeated(self):
        asleep = self.polls(self.SLEEP_AFTER) + 2

        def open_producer_but_pa_ignores_us(w):
            self.write(self.producer, OPEN)
            # the next suspend(False) will be swallowed: PA keeps it closed
            self.mod.suspend.side_effect = self.swallow_once_then_obey

        self.run_loop(
            {
                asleep: open_producer_but_pa_ignores_us,
                asleep + 1 + self.CONFIRM + 2: lambda w: None,
            }
        )
        self.assertEqual(self.suspends, [True, False, False])
        with open(self.consumer) as fh:
            self.assertEqual(fh.read(), OPEN)
        self.assertTrue(any("resumed again" in m for m in self.logs), self.logs)

    def swallow_once_then_obey(self, on):
        self.suspends.append(on)
        self.mod.suspend.side_effect = self.fake_suspend
        return True  # CLI send "succeeded", PA did nothing

    # -- unknown state is not a state ------------------------------------------
    def test_missing_consumer_file_disables_reconciliation(self):
        asleep = self.polls(self.SLEEP_AFTER) + 2
        self.run_loop(
            {
                asleep: lambda w: os.unlink(self.consumer),
                asleep + self.CONFIRM + 4: lambda w: None,
            }
        )
        self.assertEqual(self.suspends, [True])


class HoldWhileAsleep(ProducerLoop):
    """2026-12-15: with roon_in suspended nothing held the aloop capture side, so
    Roon opened the loop at the track's own rate and every 44.1 kHz track was
    silent. The guard now holds the capture side at the source's format while
    the source sleeps, and must let go before PulseAudio needs it back."""

    def setUp(self):
        super().setUp()
        # Same loop, with the hold configured; a fake Hold that does to the
        # /proc file what the real one does to the device.
        self.mod.HOLD_RATE = 48000
        self.events = []  # ("suspend", on) / ("take",) / ("release",) in order
        self.mod.suspend.side_effect = self.ordered_suspend
        mock.patch.object(self.mod.Hold, "take", autospec=True, side_effect=self.fake_take).start()
        mock.patch.object(self.mod.Hold, "release", autospec=True, side_effect=self.fake_release).start()

    def ordered_suspend(self, on):
        self.events.append(("suspend", on))
        return self.fake_suspend(on)

    def fake_take(self, hold):
        self.events.append(("take",))
        # What the device reads while we hold it: open, owned by this process.
        self.write(self.consumer, f"state: PREPARED\nowner_pid   : {os.getpid()}\n")
        hold.pcm = object()
        return True

    def fake_release(self, hold):
        if hold.pcm is None:
            return
        self.events.append(("release",))
        self.write(self.consumer, CLOSED)
        hold.pcm = None

    def run_loop(self, script):
        # Watcher() reads alsa_name(CONSUMER_PCM); the temp path is not a /proc
        # path, so give the hold a device name the way the unit's path would.
        with mock.patch.object(self.mod, "alsa_name", return_value="hw:CARD=RoonLoop,DEV=1,SUBDEV=0"):
            return super().run_loop(script)

    def test_hold_is_taken_once_the_source_sleeps(self):
        asleep = self.polls(self.SLEEP_AFTER) + 2
        w = self.run_loop({asleep + 3: lambda w: None})
        self.assertEqual(self.events, [("suspend", True), ("take",)])
        self.assertTrue(w.hold.held)

    def test_hold_waits_for_pulseaudio_to_let_go(self):
        # PA closes the capture side asynchronously after `suspend 1`: taking it
        # while PA still has it would fail with EBUSY (or block, without NONBLOCK).
        asleep = self.polls(self.SLEEP_AFTER) + 1

        def pa_is_slow(on):
            self.events.append(("suspend", on))
            self.suspends.append(on)
            return True  # the capture side stays open for now

        self.mod.suspend.side_effect = pa_is_slow
        self.run_loop(
            {
                asleep + 2: lambda w: self.assertNotIn(("take",), self.events),
                asleep + 3: lambda w: self.write(self.consumer, CLOSED),
                asleep + 5: lambda w: None,
            }
        )
        self.assertEqual(self.events, [("suspend", True), ("take",)])

    def test_no_hold_while_the_capture_state_is_unknown(self):
        # An unreadable status file (card gone between polls) is not "PA let go":
        # never open a device whose state we have not read.
        asleep = self.polls(self.SLEEP_AFTER) + 1

        def pa_is_slow(on):
            self.events.append(("suspend", on))
            self.suspends.append(on)
            return True

        self.mod.suspend.side_effect = pa_is_slow
        self.run_loop(
            {
                asleep + 1: lambda w: os.unlink(self.consumer),
                asleep + 6: lambda w: None,
            }
        )
        self.assertEqual(self.events, [("suspend", True)])

    def test_no_hold_before_pulseaudio_was_ever_seen(self):
        # First Roon enable: roon_in is not loaded yet (RoonBridge downloading),
        # so the capture side reads closed from the start. A hold taken then
        # makes roon-nexusq's load-module fail with EBUSY.
        self.write(self.consumer, CLOSED)
        # There is no roon_in to resume yet, so a resume opens nothing.
        self.mod.suspend.side_effect = lambda on: self.events.append(("suspend", on)) or True
        asleep = self.polls(self.SLEEP_AFTER) + 2
        self.run_loop(
            {
                asleep + 3: lambda w: self.assertNotIn(("take",), self.events),
                # PA loads the source and opens the capture side ...
                asleep + 4: lambda w: self.write(self.consumer, OPEN),
                # ... and lets go again: now the hold may be taken
                asleep + 4 + self.CONFIRM - 2: lambda w: self.write(self.consumer, CLOSED),
                asleep + 4 + self.CONFIRM + 2: lambda w: None,
            }
        )
        self.assertIn(("take",), self.events)
        # Asked again every second meanwhile, but said once.
        self.assertGreater(self.events.count(("suspend", False)), 1)
        self.assertEqual(sum("pin the format" in m for m in self.logs), 1, self.logs)

    def test_hold_is_released_before_the_resume(self):
        # PA cannot reopen a capture side we hold, so the order is the fix.
        asleep = self.polls(self.SLEEP_AFTER) + 2
        w = self.run_loop(
            {
                asleep + 3: lambda w: self.write(self.producer, OPEN),
                asleep + 6: lambda w: None,
            }
        )
        self.assertEqual(self.events, [("suspend", True), ("take",), ("release",), ("suspend", False)])
        self.assertFalse(w.hold.held)
        self.assertFalse(w.asleep)

    def test_our_own_hold_is_not_a_resume_behind_our_back(self):
        # The capture side reads open while we hold it; that must never be taken
        # for PulseAudio and re-suspended over and over.
        asleep = self.polls(self.SLEEP_AFTER) + 2
        self.run_loop({asleep + 3 * self.CONFIRM: lambda w: None})
        self.assertEqual(self.suspends, [True])
        self.assertFalse(any("behind our back" in m for m in self.logs), self.logs)

    def test_hold_is_taken_again_after_every_sleep(self):
        asleep = self.polls(self.SLEEP_AFTER) + 2
        playing = asleep + 3
        stopped = playing + 5
        self.run_loop(
            {
                playing: lambda w: self.write(self.producer, OPEN),
                stopped: lambda w: self.write(self.producer, CLOSED),
                stopped + self.polls(self.SLEEP_AFTER) + 4: lambda w: None,
            }
        )
        self.assertEqual(
            self.events,
            [
                ("suspend", True),
                ("take",),
                ("release",),
                ("suspend", False),
                ("suspend", True),
                ("take",),
            ],
        )

    def test_shutdown_releases_before_resuming(self):
        asleep = self.polls(self.SLEEP_AFTER) + 2
        w = self.run_loop({asleep + 3: lambda w: None})
        with self.assertRaises(SystemExit):
            w.shutdown()
        self.assertEqual(self.events[-2:], [("release",), ("suspend", False)])

    def test_guard_started_with_the_source_already_suspended_still_holds(self):
        # The guard was killed while asleep and systemd started a new one:
        # PulseAudio still has roon_in suspended, so nothing opens the capture
        # side by itself and the hold was never taken again.
        self.write(self.consumer, CLOSED)
        asleep = self.polls(self.SLEEP_AFTER) + 2
        w = self.run_loop({asleep + 3: lambda w: None})
        self.assertEqual(self.events, [("suspend", False), ("suspend", True), ("take",)])
        self.assertTrue(w.hold.held)
        self.assertEqual(sum("pin the format" in m for m in self.logs), 1, self.logs)

    def test_source_is_resumed_soon_after_a_wedged_producer_closes(self):
        # Roon had the loop at 44.1 kHz, so PulseAudio could not resume. Once
        # Roon closes, the next open may come within seconds: the format has to
        # be pinned before that, not after the 10 s of idleness.
        self.write(self.consumer, CLOSED)
        self.write(self.producer, OPEN)
        closes = 20

        def refuse(on):
            self.events.append(("suspend", on))
            return True

        def roon_closes(w):
            self.write(self.producer, CLOSED)
            self.mod.suspend.side_effect = self.ordered_suspend

        self.mod.suspend.side_effect = refuse
        self.run_loop({closes: roon_closes, closes + self.CONFIRM + 1: lambda w: None})
        with open(self.consumer) as f:
            self.assertEqual(f.read(), OPEN, "a track started now would be silent again")

    def test_a_failing_idle_resume_backs_off(self):
        # PulseAudio crashed and took roon_in with it: every try forks a pactl
        # and logs, so it must not go on once a second until Roon is toggled.
        self.write(self.consumer, CLOSED)
        resumes = []

        def pa_is_gone(on):
            if not on:
                resumes.append(on)
            return False

        self.mod.suspend.side_effect = pa_is_gone
        self.run_loop({self.polls(120): lambda w: None})
        self.assertGreaterEqual(len(resumes), 5, "gave up instead of backing off")
        self.assertLessEqual(len(resumes), 9, "kept hammering a PulseAudio that is not there")

    def test_a_brief_closed_reading_is_not_a_suspended_source(self):
        # Blips shorter than CONFIRM must not add up to a resume.
        script = {}
        for n in range(5, 40, 5):
            script[n] = lambda w: self.write(self.consumer, CLOSED)
            script[n + 2] = lambda w: self.write(self.consumer, OPEN)
        self.run_loop(script)
        self.assertEqual(self.suspends, [])

    def test_each_idle_spell_says_its_resume_once(self):
        self.write(self.consumer, CLOSED)

        def play(w):
            self.write(self.producer, OPEN)

        def stop_with_the_source_closed(w):
            self.write(self.producer, CLOSED)
            self.write(self.consumer, CLOSED)

        self.run_loop({10: play, 20: stop_with_the_source_closed, 30: lambda w: None})
        self.assertEqual(sum("pin the format" in m for m in self.logs), 2, self.logs)

    def test_hold_gets_the_format_of_the_source(self):
        w = self.run_loop({1: lambda w: None})
        self.assertEqual((w.hold.rate, w.hold.channels), (48000, 2))


class HoldDisabled(ProducerLoop):
    def test_hold_rate_zero_holds_nothing(self):
        self.mod.HOLD_RATE = 0
        with mock.patch.object(self.mod.Hold, "take", autospec=True) as take:
            asleep = self.polls(self.SLEEP_AFTER) + 2
            w = self.run_loop({asleep + 3: lambda w: None})
        self.assertFalse(take.called)
        self.assertFalse(w.hold.held)
        self.assertEqual(self.suspends, [True])

    def test_without_a_hold_a_suspended_idle_source_is_left_alone(self):
        # The idle resume exists to get the hold back; with the hold switched
        # off it would only wake the amplifier for nothing.
        self.mod.HOLD_RATE = 0
        self.write(self.consumer, CLOSED)
        self.run_loop({self.polls(self.SLEEP_AFTER) - 2: lambda w: None})
        self.assertEqual(self.suspends, [])


class HoldDevice(unittest.TestCase):
    def setUp(self):
        self.mod = load({"NQ_WATCH_MODE": "producer", "NQ_PRODUCER_PCM": "/proc/asound/RoonLoop/pcm0p/sub0/status"})

    def test_alsa_name_from_status_path(self):
        self.assertEqual(
            self.mod.alsa_name("/proc/asound/RoonLoop/pcm1c/sub0/status"), "hw:CARD=RoonLoop,DEV=1,SUBDEV=0"
        )

    def test_alsa_name_derives_nothing_from_other_paths(self):
        self.assertEqual(self.mod.alsa_name("/tmp/pcm1c-status"), "")
        self.assertEqual(self.mod.alsa_name(""), "")

    def test_hold_without_a_device_or_rate_is_disabled(self):
        self.assertFalse(self.mod.Hold("", 48000, 2).enabled)
        self.assertFalse(self.mod.Hold("hw:CARD=RoonLoop,DEV=1,SUBDEV=0", 0, 2).enabled)
        self.assertFalse(self.mod.Hold("", 48000, 2).take())

    def test_missing_libasound_fails_once_without_raising(self):
        logs = []
        with mock.patch.object(self.mod, "log", side_effect=logs.append):
            with mock.patch("ctypes.CDLL", side_effect=OSError("not found")):
                h = self.mod.Hold("hw:CARD=RoonLoop,DEV=1,SUBDEV=0", 48000, 2)
                self.assertFalse(h.take())
                self.assertFalse(h.take())
        self.assertEqual(len(logs), 1, logs)
        self.assertFalse(h.held)

    def test_missing_ctypes_fails_without_raising(self):
        with mock.patch.object(self.mod, "log"), mock.patch.dict("sys.modules", {"ctypes": None}):
            h = self.mod.Hold("hw:CARD=RoonLoop,DEV=1,SUBDEV=0", 48000, 2)
            self.assertFalse(h.take())

    def test_a_failing_hold_backs_off(self):
        # A failure must not be retried every 0.2 s poll forever.
        clock = FakeClock(lambda n: None)
        with mock.patch.object(self.mod, "log"), mock.patch.object(self.mod, "time", clock):
            with mock.patch("ctypes.CDLL", side_effect=OSError("not found")) as cdll:
                h = self.mod.Hold("hw:CARD=RoonLoop,DEV=1,SUBDEV=0", 48000, 2)
                h.take()
                clock.now += 5
                h.take()
                self.assertEqual(cdll.call_count, 1, "retried within the back-off")
                clock.now += h.RETRY_S
                h.take()
                self.assertEqual(cdll.call_count, 2, "never retried after the back-off")

    # -- the real ALSA calls, against a libasound that records them ----------
    NAME = "hw:CARD=RoonLoop,DEV=1,SUBDEV=0"

    def fake_alsa(self, open_rc=0, params_rc=0):
        lib = mock.Mock()

        def snd_pcm_open(pcm_ref, name, stream, mode):
            if open_rc == 0:
                pcm_ref._obj.value = 0x1234
            return open_rc

        lib.snd_pcm_open.side_effect = snd_pcm_open
        lib.snd_pcm_set_params.return_value = params_rc
        patcher = mock.patch("ctypes.CDLL", return_value=lib)
        patcher.start()
        self.addCleanup(patcher.stop)
        log = mock.patch.object(self.mod, "log")
        log.start()
        self.addCleanup(log.stop)
        return lib

    def test_take_opens_and_configures_exactly_the_sources_format(self):
        # Numbers from alsa/pcm.h: SND_PCM_STREAM_CAPTURE 1, SND_PCM_NONBLOCK 1,
        # SND_PCM_FORMAT_S16_LE 2, SND_PCM_ACCESS_RW_INTERLEAVED 3.
        lib = self.fake_alsa()
        h = self.mod.Hold(self.NAME, 48000, 2)
        self.assertTrue(h.take())
        self.assertTrue(h.held)
        self.assertEqual(lib.snd_pcm_open.call_args.args[1:], (self.NAME.encode(), 1, 1))
        pcm, fmt, access, channels, rate, soft_resample, latency = lib.snd_pcm_set_params.call_args.args
        self.assertEqual(pcm.value, 0x1234)
        self.assertEqual((fmt, access, channels, rate, soft_resample), (2, 3, 2, 48000, 0))
        self.assertGreater(latency, 0)
        lib.snd_pcm_start.assert_not_called()
        h.release()
        self.assertEqual(lib.snd_pcm_close.call_args.args[0].value, 0x1234)
        self.assertFalse(h.held)

    def test_a_refused_format_closes_the_device(self):
        lib = self.fake_alsa(params_rc=-22)
        h = self.mod.Hold(self.NAME, 48000, 2)
        self.assertFalse(h.take())
        self.assertFalse(h.held)
        self.assertEqual(lib.snd_pcm_close.call_count, 1)

    def test_a_busy_device_is_retried_soon(self):
        # A lost race is over in a moment; only a missing library waits RETRY_S.
        clock = FakeClock(lambda n: None)
        lib = self.fake_alsa(open_rc=-16)
        with mock.patch.object(self.mod, "time", clock):
            h = self.mod.Hold(self.NAME, 48000, 2)
            h.take()
            clock.now += 0.2
            h.take()
            self.assertEqual(lib.snd_pcm_open.call_count, 1, "retried on the next poll")
            clock.now += 1
            h.take()
            self.assertEqual(lib.snd_pcm_open.call_count, 2, "a lost race cost a long back-off")

    def signal_during(self, call):
        """Deliver SIGTERM to ourselves inside `call` and return what the
        handler saw of the hold."""
        seen = []
        old = signal.signal(signal.SIGTERM, lambda *_: seen.append(self.h.held))
        self.addCleanup(signal.signal, signal.SIGTERM, old)
        call()
        return seen

    def test_sigterm_while_taking_sees_the_handle(self):
        # shutdown() releases what it can see. A device opened but not yet
        # stored would stay open while PulseAudio is told to resume.
        lib = self.fake_alsa()
        self.h = self.mod.Hold(self.NAME, 48000, 2)

        def set_params(*_):
            os.kill(os.getpid(), signal.SIGTERM)
            return 0

        lib.snd_pcm_set_params.side_effect = set_params
        self.assertEqual(self.signal_during(self.h.take), [True])

    def test_sigterm_while_releasing_waits_for_the_close(self):
        lib = self.fake_alsa()
        self.h = self.mod.Hold(self.NAME, 48000, 2)
        self.h.take()
        order = []

        def close(_):
            os.kill(os.getpid(), signal.SIGTERM)
            order.append("closed")

        lib.snd_pcm_close.side_effect = close
        old = signal.signal(signal.SIGTERM, lambda *_: order.append("handler"))
        self.addCleanup(signal.signal, signal.SIGTERM, old)
        self.h.release()
        self.assertEqual(order, ["closed", "handler"])

    def test_release_interrupted_by_shutdown_closes_once(self):
        # A SIGTERM landing while release() is closing runs shutdown(), which
        # releases again: that inner call must find nothing left to close (a
        # double snd_pcm_close aborts under musl).
        h = self.mod.Hold("hw:CARD=RoonLoop,DEV=1,SUBDEV=0", 48000, 2)
        h._lib = mock.Mock()
        h._lib.snd_pcm_close.side_effect = lambda pcm: h.release()
        h.pcm = object()
        h.release()
        self.assertEqual(h._lib.snd_pcm_close.call_count, 1)
        self.assertFalse(h.held)

    def test_producer_mode_holds_by_default(self):
        # The fix must not depend on the unit file: an OTA replaces the script
        # while systemd may still run the old unit, without NQ_HOLD_RATE.
        env = {k: v for k, v in os.environ.items() if k not in ("NQ_HOLD_RATE", "NQ_UAC2_RATE")}
        with mock.patch.dict(os.environ, env, clear=True):
            mod = load({"NQ_WATCH_MODE": "producer", "NQ_PRODUCER_PCM": "/proc/asound/RoonLoop/pcm0p/sub0/status"})
            self.assertEqual(mod.HOLD_RATE, 48000)
            silence = load({"NQ_WATCH_MODE": "silence"})
            self.assertEqual(silence.HOLD_RATE, 0, "USB-audio (silence mode) must never hold")


class OtherEnd(unittest.TestCase):
    """snd-aloop pairs device 0 with device 1 of the same card."""

    def setUp(self):
        self.mod = load({"NQ_WATCH_MODE": "producer", "NQ_PRODUCER_PCM": "/proc/asound/RoonLoop/pcm0p/sub0/status"})

    def test_pcm0p_pairs_with_pcm1c(self):
        self.assertEqual(
            self.mod.other_end("/proc/asound/RoonLoop/pcm0p/sub0/status"), "/proc/asound/RoonLoop/pcm1c/sub0/status"
        )

    def test_pcm1p_pairs_with_pcm0c(self):
        self.assertEqual(
            self.mod.other_end("/proc/asound/Loopback/pcm1p/sub3/status"), "/proc/asound/Loopback/pcm0c/sub3/status"
        )

    def test_default_consumer_is_derived(self):
        self.assertEqual(self.mod.CONSUMER_PCM, "/proc/asound/RoonLoop/pcm1c/sub0/status")

    def test_path_without_an_aloop_device_derives_nothing(self):
        # aloop has devices 0 and 1 only; anything else is not a cable end
        self.assertEqual(self.mod.other_end("/proc/asound/card2/pcm2p/sub0/status"), "")
        self.assertEqual(self.mod.other_end("/dev/snd/pcmC7D0p"), "")
        self.assertEqual(self.mod.other_end(""), "")


if __name__ == "__main__":
    unittest.main()
