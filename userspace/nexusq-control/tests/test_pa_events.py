"""pa_watch_thread handles `pactl subscribe` a burst at a time (GitHub #12).

One volume write fires several sink events (volume, mute, run state), and a
slider drag ~30 writes a second; reading the sink back once per line cost two
pactl processes each, on two Cortex-A9 cores that also play the music. A
burst is now one batch, and each kind of change in it is acted on once.
"""

import importlib.machinery
import importlib.util
import os
import threading
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
DAEMON = os.path.join(HERE, "..", "nexusq-control")


def load_daemon():
    spec = importlib.util.spec_from_loader(
        "nexusq_control_paev", importlib.machinery.SourceFileLoader("nexusq_control_paev", DAEMON)
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


MOD = load_daemon()


class TestEventBatches(unittest.TestCase):
    def test_a_burst_is_one_batch_and_a_pause_splits_it(self):
        r, w = os.pipe()
        self.addCleanup(os.close, r)

        def feed():
            for _ in range(10):
                os.write(w, b"Event 'change' on sink #1\n")
            time.sleep(0.3)
            os.write(w, b"Event 'change' on server #-1\nEvent 'change' on sink-input #5\n")
            os.close(w)

        threading.Thread(target=feed).start()
        batches = list(MOD.pa_event_batches(r, settle_s=0.1))
        self.assertEqual(len(batches), 2)
        self.assertEqual(len(batches[0]), 10)
        self.assertEqual(batches[1], ["Event 'change' on server #-1", "Event 'change' on sink-input #5"])

    def test_a_line_split_across_reads_is_kept_whole(self):
        r, w = os.pipe()
        self.addCleanup(os.close, r)
        os.write(w, b"Event 'change' on si")
        os.write(w, b"nk #1\n")
        os.close(w)
        self.assertEqual(list(MOD.pa_event_batches(r, settle_s=0.05)), [["Event 'change' on sink #1"]])

    def test_a_batch_names_each_kind_once(self):
        kinds = MOD.pa_batch_kinds(
            [
                "Event 'change' on sink #1",
                "Event 'change' on sink #1",
                "Event 'change' on sink-input #4",
                "Event 'new' on card #2",
                "Event 'change' on server #-1",
                "Event 'new' on card #3",
            ]
        )
        self.assertEqual(
            kinds,
            {
                "cards": [2, 3],
                "sink_input": True,
                "server": True,
                "sink": True,
                "sinks_changed": False,
                "source_new": False,
            },
        )

    def test_a_burst_of_sink_events_reads_the_sink_once(self):
        from unittest import mock

        from pa_pipe import PipeStdout

        reads = []

        class B:
            def _reconcile_volume(self):
                reads.append(1)

            def _reconcile_source(self):
                pass

            # the late boot output (test_volume_reconcile.py): never pending here
            _boot_output_late = MOD.Bridge._boot_output_late

            def bt_volume_resync(self):
                pass

        class Proc:
            stdout = PipeStdout(["Event 'change' on sink #1"] * 12)

            def kill(self):
                pass

        class Stop(Exception):
            pass

        def sleep(_):
            raise Stop

        with (
            mock.patch.object(MOD.subprocess, "Popen", return_value=Proc()),
            mock.patch.object(MOD.time, "sleep", sleep),
        ):
            with self.assertRaises(Stop):
                MOD.pa_watch_thread(B())
        self.assertEqual(len(reads), 2)  # once on subscribe, once for the burst


if __name__ == "__main__":
    unittest.main()
