"""The volume path under concurrency (fleet review of r78, GitHub #12).

pa_watch_thread, the writer thread, its on_idle reconcile and every request
thread all touch the sink. Pinned here:
  * one pactl write at a time, in request order, also when a mute or another
    direct write lands in the middle of a drag;
  * a sink read that a write overtook is thrown away, never taken into the
    state or the saved volume (it could predate a mute);
  * an endless burst of PulseAudio events still comes out in slices, and one
    batch that fails does not end the watch;
  * the volume path reads the sink list from a short-lived cache, dropped when
    a sink comes or goes.
"""

import importlib.machinery
import importlib.util
import os
import threading
import time
import unittest
from unittest import mock

from pa_pipe import PipeStdout

HERE = os.path.dirname(os.path.abspath(__file__))
DAEMON = os.path.join(HERE, "..", "nexusq-control")


def load_daemon():
    spec = importlib.util.spec_from_loader(
        "nexusq_control_races", importlib.machinery.SourceFileLoader("nexusq_control_races", DAEMON)
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


MOD = load_daemon()


class SlowPactl:
    """pactl and nexusq-volume that take `delay` seconds and record overlap."""

    def __init__(self, delay=0.1):
        self.delay = delay
        self.lock = threading.Lock()
        self.inflight = self.peak = 0
        self.calls = []

    def __call__(self, *args, timeout=4):
        with self.lock:
            self.inflight += 1
            self.peak = max(self.peak, self.inflight)
            self.calls.append(args)
        time.sleep(self.delay)
        with self.lock:
            self.inflight -= 1
        return mock.Mock(returncode=0, stdout="", stderr="")


class TestOneWriteAtATime(unittest.TestCase):
    def test_a_mute_in_a_drag_never_runs_beside_the_writer(self):
        pactl = SlowPactl(0.1)
        with mock.patch.object(MOD, "_pactl", pactl), mock.patch.object(MOD, "_nq_volume", pactl):
            mx = MOD.Mixer()
            idle = threading.Event()
            mx.on_idle = idle.set
            mx.set_volume_soon("s", 10, unmute=False)  # the writer takes 10
            time.sleep(0.03)
            mx.set_volume_soon("s", 20, unmute=False)  # queued
            mute = threading.Thread(target=mx.set_muted, args=("s", True))
            mute.start()
            time.sleep(0.15)  # the mute's exclusive write is writing 20 now
            mx.set_volume_soon("s", 30, unmute=True)  # a step after the mute
            mute.join(5)
            deadline = time.monotonic() + 5
            while mx.busy() and time.monotonic() < deadline:
                time.sleep(0.02)
        self.assertEqual(pactl.peak, 1)
        self.assertEqual(
            pactl.calls,
            [
                ("set", "10", "s"),
                ("set", "20", "s"),
                ("set-sink-mute", "s", "1"),
                ("set", "30", "s"),  # asked for after the mute
                ("set-sink-mute", "s", "0"),
            ],
        )

    def test_a_direct_level_waits_for_the_writer(self):
        pactl = SlowPactl(0.1)
        with mock.patch.object(MOD, "_pactl", pactl), mock.patch.object(MOD, "_nq_volume", pactl):
            mx = MOD.Mixer()
            direct = threading.Thread(target=mx.set_volume, args=("s", 25), kwargs={"unmute": False})
            direct.start()  # e.g. the first-volume cap
            time.sleep(0.03)
            mx.set_volume_soon("s", 40, unmute=False)  # an app step meanwhile
            direct.join(5)
            deadline = time.monotonic() + 5
            while mx.busy() and time.monotonic() < deadline:
                time.sleep(0.02)
        self.assertEqual(pactl.peak, 1)
        self.assertEqual(pactl.calls, [("set", "25", "s"), ("set", "40", "s")])


class StaleMixer:
    """A sink read that a write overtakes."""

    def __init__(self):
        self.gen = 0

    def busy(self):
        return False

    def get(self, sink):
        self.gen += 1  # a mute was written while this read ran
        return 40, False


class TestStaleReads(unittest.TestCase):
    def test_a_read_overtaken_by_a_write_is_dropped(self):
        class B:
            pass

        b = B()
        b.lock = threading.Lock()
        b.mixer = StaleMixer()
        b.state = {"output": "speaker", "volume": 30, "muted": True}
        b.volumes = mock.Mock()
        b.sent = []
        b.broadcast = lambda e, d: b.sent.append((e, d))
        b.airplay_volume = mock.Mock()
        b._active_sink = lambda: "sink"
        self.assertFalse(MOD.Bridge._reconcile_volume(b))
        self.assertEqual(b.state["muted"], True)
        self.assertEqual(b.sent, [])
        b.volumes.note.assert_not_called()


class TestEventSlices(unittest.TestCase):
    def test_an_endless_burst_comes_out_in_slices(self):
        r, w = os.pipe()
        self.addCleanup(os.close, r)

        def feed():
            end = time.monotonic() + 0.7
            while time.monotonic() < end:
                os.write(w, b"Event 'change' on sink #1\n")
                time.sleep(0.02)  # never quiet for settle_s
            os.close(w)

        threading.Thread(target=feed).start()
        stamps = []
        for _ in MOD.pa_event_batches(r, settle_s=0.05, max_age_s=0.2):
            stamps.append(time.monotonic())
        self.assertGreaterEqual(len(stamps), 3)

    def test_a_failing_batch_does_not_end_the_watch(self):
        seen = []

        class B:
            def __init__(self):
                self.pulse = mock.Mock()
                self.n = 0

            def _reconcile_source(self):
                pass

            # the late boot output (test_volume_reconcile.py): never pending here
            _boot_output_late = MOD.Bridge._boot_output_late

            def bt_volume_resync(self):
                pass

            def _reconcile_volume(self):
                self.n += 1
                seen.append(self.n)
                if self.n == 2:  # the first batch's reconcile
                    raise ValueError("boom")

        lines = ["Event 'change' on sink #1"]

        class Proc:
            stdout = PipeStdout(lines)

            def kill(self):
                pass

        class Stop(Exception):
            pass

        def sleep(_):
            raise Stop

        b = B()
        real = MOD.pa_event_batches

        def two_batches(fd, **kw):
            yield from real(fd, **kw)
            yield ["Event 'change' on sink #1"]

        with (
            mock.patch.object(MOD.subprocess, "Popen", return_value=Proc()),
            mock.patch.object(MOD.time, "sleep", sleep),
            mock.patch.object(MOD, "pa_event_batches", two_batches),
            mock.patch.object(MOD, "log"),
        ):
            with self.assertRaises(Stop):
                MOD.pa_watch_thread(b)
        self.assertEqual(seen, [1, 2, 3])  # subscribe, the failing batch, the next one


class TestSinkCache(unittest.TestCase):
    def setUp(self):
        self.calls = []

        def pactl(*args, timeout=4):
            self.calls.append(args)
            return mock.Mock(
                returncode=0, stdout="0\talsa_output.platform-sound-tas5713.stereo-fallback\tx\n", stderr=""
            )

        p = mock.patch.object(MOD, "_pactl", pactl)
        p.start()
        self.addCleanup(p.stop)

    def lists(self):
        return sum(1 for a in self.calls if a[:2] == ("list", "short"))

    def test_the_volume_path_reads_the_list_once(self):
        pulse = MOD.Pulse()
        for _ in range(30):
            pulse.sinks(max_age=5)
        self.assertEqual(self.lists(), 1)

    def test_other_callers_read_it_fresh(self):
        pulse = MOD.Pulse()
        pulse.sinks(max_age=5)
        pulse.sinks()
        self.assertEqual(self.lists(), 2)

    def test_a_sink_coming_or_going_drops_it(self):
        pulse = MOD.Pulse()
        pulse.sinks(max_age=5)
        pulse.forget_sinks()
        pulse.sinks(max_age=5)
        pulse.load_module("module-alsa-sink")
        pulse.sinks(max_age=5)
        pulse.unload_module("7")
        pulse.sinks(max_age=5)
        self.assertEqual(self.lists(), 4)

    def test_a_new_or_removed_sink_event_drops_it(self):
        kinds = MOD.pa_batch_kinds(["Event 'new' on sink #9"])
        self.assertTrue(kinds["sinks_changed"])
        b = mock.Mock()
        MOD.pa_handle_batch(b, kinds)
        b.pulse.forget_sinks.assert_called_once_with()
        self.assertFalse(MOD.pa_batch_kinds(["Event 'change' on sink #9"])["sinks_changed"])


if __name__ == "__main__":
    unittest.main()
