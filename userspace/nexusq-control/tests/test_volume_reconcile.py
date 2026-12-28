"""The volume a client reads at boot is the Q's, not a made-up 50 (control r55).

Found on the Prague Q on 2026-09-27, right after the one-volume install: Home
Assistant showed Volume 50 while the sink, the bridge's own getState and the
room were all at 30. The sequence:

  1. the bridge starts before the user session's PulseAudio, cannot read the
     sink, and seeded state["volume"] with a made-up 50;
  2. nexusq-mqtt connects a few seconds later, calls getState and gets 50;
  3. _boot_output switches to the speaker once PulseAudio is up, reads the
     real 30 into state -- and discarded the events, because its comment said
     "no clients yet";
  4. pa_watch_thread then compared every sink event against a state that
     already said 30, so it never broadcast either.

So a client that connected early kept the wrong number until the next real
volume change. Pinned here: the level is unknown (null) until it is read, the
first subscribe reconciles and broadcasts, _boot_output broadcasts what
_set_output returns, and the relative commands never act on a guess.
"""

import importlib.machinery
import importlib.util
import os
import threading
import time
import unittest

from pa_pipe import PipeStdout
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
DAEMON = os.path.join(HERE, "..", "nexusq-control")


def load_daemon():
    spec = importlib.util.spec_from_loader(
        "nexusq_control_volrec", importlib.machinery.SourceFileLoader("nexusq_control_volrec", DAEMON)
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


MOD = load_daemon()

SPEAKER = "alsa_output.platform-sound-tas5713.stereo-fallback"
SPDIF = "alsa_output.platform-sound-spdif.stereo-fallback"


class FakePulse:
    """PulseAudio that is either not up yet (no sinks, no default) or up."""

    def __init__(self, up=True, default=SPDIF):
        self.up = up
        self.default = default

    def sinks(self, max_age=0):
        return [SPDIF, SPEAKER] if self.up else []

    def default_sink(self):
        return self.default if self.up else None

    def set_default_sink(self, sink):
        self.default = sink

    def forget_sinks(self):
        pass

    def move_all_inputs(self, sink):
        pass

    def set_default_source(self, source):
        pass

    def bluetooth_volume_is_ours(self):
        return False

    def module_index(self, module, needle):
        return None

    def unload_module(self, index):
        pass


class FakeMixer:
    def __init__(self, pulse, level=30, muted=False):
        self.pulse = pulse
        self.level, self.muted = level, muted
        self.writes = []
        self.unmutes = 0
        self.gen = 0  # the real Mixer's write generation; writes here are instant

    def get(self, sink):
        if not self.pulse.up or not sink:
            return None, None
        return self.level, self.muted

    def set_volume(self, sink, pct, unmute=True):
        self.writes.append(("volume", pct))
        self.level = pct
        if unmute:  # pactl set-sink-mute 0, as the real Mixer does
            self.unmutes += 1
            self.muted = False

    def set_muted(self, sink, muted):
        self.writes.append(("muted", muted))
        self.muted = muted

    def busy(self):
        return False  # writes land at once here: nothing is ever queued

    def set_volume_soon(self, sink, pct, unmute=True):
        # the real Mixer queues this for its writer; here it lands at once
        self.set_volume(sink, pct, unmute=unmute)


class FakeFollow:
    def __init__(self):
        self.seen = []

    def volume_changed(self, vol, muted):
        self.seen.append((vol, muted))


class Bridge:
    """The volume half of the bridge, without a whole daemon."""

    def __init__(self, pulse, mixer, volume=None, muted=None, output="spdif"):
        self.lock = threading.Lock()
        self.pulse, self.mixer = pulse, mixer
        self.state = {"output": output, "volume": volume, "muted": muted}
        self.airplay_volume = FakeFollow()
        self.bt_volume = FakeFollow()
        self.sent = []
        # inert: persisting the volume has its own tests (test_settings_persist.py)
        self.volumes = mock.Mock(settled=lambda oid: True, note=lambda *a: False, get=lambda oid: None)
        self._boot_pending = True  # as Bridge.__init__ leaves it (TestStartupState)
        self._boot_lock = threading.Lock()

    _active_sink = MOD.Bridge._active_sink
    _sink_for_output = MOD.Bridge._sink_for_output
    _output_for_sink = MOD.Bridge._output_for_sink
    _hdmi_sink_down = MOD.Bridge._hdmi_sink_down
    _set_output = MOD.Bridge._set_output
    _boot_output = MOD.Bridge._boot_output
    _boot_output_late = MOD.Bridge._boot_output_late
    _boot_try = MOD.Bridge._boot_try
    _boot_cancel = MOD.Bridge._boot_cancel
    _reconcile_volume = MOD.Bridge._reconcile_volume
    _volume_cmd = MOD.Bridge._volume_cmd
    _restore_volume = MOD.Bridge._restore_volume
    _first_volume = MOD.Bridge._first_volume
    _boot_available = MOD.Bridge._boot_available

    def bt_volume_resync(self):
        pass  # its own tests: test_bt_volume.py

    def _reconcile_source(self):
        return False  # the tap's source: test_tap_source.py

    def broadcast(self, event, data):
        self.sent.append((event, data))


def quiet():
    """The side effects _set_output and _volume_cmd reach outside the bridge."""
    return [mock.patch.object(MOD, name) for name in ("hdmi_hold", "_sync_panel_applet", "_amixer", "nexusqd_send")] + [
        # no saved output: the host's /etc must never steer a test
        mock.patch.object(MOD, "OUTPUT_CONF_PATH", "/nonexistent/output.json")
    ]


class Patched(unittest.TestCase):
    def setUp(self):
        for p in quiet():
            p.start()
            self.addCleanup(p.stop)


class TestStartupState(unittest.TestCase):
    """The real Bridge.__init__, with PulseAudio not up yet."""

    def build(self, up):
        pulse = FakePulse(up=up)
        mixer = FakeMixer(pulse, level=30)
        started = []

        class NoThread:
            def __init__(self, target=None, daemon=None, args=()):
                started.append(target)

            def start(self):
                pass

        with (
            mock.patch.object(MOD, "Pulse", return_value=pulse),
            mock.patch.object(MOD, "Mixer", return_value=mixer),
            mock.patch.object(MOD.threading, "Thread", NoThread),
        ):
            return MOD.Bridge()

    def test_no_made_up_level_before_pulseaudio(self):
        b = self.build(up=False)
        st, _ = b.handle("getState", {})
        self.assertIsNone(st["volume"])
        self.assertIsNone(st["muted"])

    def test_a_boot_output_is_owed_from_the_start(self):
        # no window between the boot thread giving up and pa_watch_thread
        # looking: the debt exists before either thread runs (r81)
        self.assertTrue(self.build(up=False)._boot_pending)

    def test_the_real_level_when_pulseaudio_is_up(self):
        b = self.build(up=True)
        st, _ = b.handle("getState", {})
        self.assertEqual((st["volume"], st["muted"]), (30, False))


class TestReconcile(Patched):
    def test_first_read_is_broadcast(self):
        pulse = FakePulse(up=True)
        b = Bridge(pulse, FakeMixer(pulse, level=30))
        self.assertTrue(b._reconcile_volume())
        self.assertEqual(b.sent, [("volumeChanged", {"volume": 30, "muted": False})])
        self.assertEqual(b.airplay_volume.seen, [(30, False)])
        self.assertEqual(b.bt_volume.seen, [(30, False)])

    def test_nothing_while_pulseaudio_is_down(self):
        pulse = FakePulse(up=False)
        b = Bridge(pulse, FakeMixer(pulse))
        self.assertFalse(b._reconcile_volume())
        self.assertEqual(b.sent, [])
        self.assertIsNone(b.state["volume"])

    def test_no_event_when_nothing_moved(self):
        pulse = FakePulse(up=True)
        b = Bridge(pulse, FakeMixer(pulse, level=30), volume=30, muted=False)
        self.assertFalse(b._reconcile_volume())
        self.assertEqual(b.sent, [])


class TestWatchThreadReconcilesOnSubscribe(Patched):
    """The Prague failure itself: a client holds a stale level, and no sink
    event comes. Subscribing must be enough to correct it."""

    keep_boot = False  # the late boot output has its own tests

    def run_one_subscribe(self, b, lines=()):
        if not self.keep_boot:
            b._boot_pending = False  # this boot's output long done

        class Proc:
            stdout = PipeStdout(lines)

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
                MOD.pa_watch_thread(b)

    def test_stale_level_is_corrected_without_a_sink_event(self):
        pulse = FakePulse(up=True)
        b = Bridge(pulse, FakeMixer(pulse, level=30), volume=50, muted=False)
        self.run_one_subscribe(b)
        self.assertEqual(b.state["volume"], 30)
        self.assertIn(("volumeChanged", {"volume": 30, "muted": False}), b.sent)

    def test_sink_event_still_reconciles(self):
        pulse = FakePulse(up=True)
        mixer = FakeMixer(pulse, level=30)
        b = Bridge(pulse, mixer, volume=30, muted=False)

        def lines():
            mixer.level = 44  # the knob turns after the subscribe
            yield "Event 'change' on sink #1\n"

        self.run_one_subscribe(b, lines())
        self.assertEqual(b.sent, [("volumeChanged", {"volume": 44, "muted": False})])


class TestBootOutput(Patched):
    def test_the_switch_is_broadcast(self):
        pulse = FakePulse(up=True, default=SPDIF)
        b = Bridge(pulse, FakeMixer(pulse, level=30), volume=None, muted=None, output="spdif")
        with mock.patch.object(MOD, "BOOT_OUTPUT", "speaker"):
            b._boot_output(attempts=1, pause_s=0)
        self.assertEqual(b.state["output"], "speaker")
        self.assertIn(("outputChanged", {"output": "speaker"}), b.sent)
        self.assertIn(("volumeChanged", {"volume": 30, "muted": False}), b.sent)

    def test_unknown_level_is_not_announced(self):
        pulse = FakePulse(up=True, default=SPDIF)
        mixer = FakeMixer(pulse)
        mixer.get = lambda sink: (None, None)  # the sink will not answer yet
        b = Bridge(pulse, mixer, volume=None, muted=None, output="spdif")
        _, events = b._set_output({"output": "speaker"})
        self.assertEqual(events, [("outputChanged", {"output": "speaker"})])


class TestBootOutputAfterPulseAudio(Patched):
    """PulseAudio up only after _boot_output gave up (a slow first boot; the
    silent v2.3.0 candidate image): its sinks are at 100 %, so the saved output
    and level must follow when pa_watch_thread can subscribe or a sink appears
    -- and never over a choice the user made meanwhile (2026-12-14)."""

    def gave_up(self):
        pulse = FakePulse(up=False)
        mixer = FakeMixer(pulse, level=100)
        b = Bridge(pulse, mixer, volume=None, muted=None, output="spdif")
        b._boot_pending = True  # as Bridge.__init__ leaves it (TestStartupState)
        b._restore_volume = mock.Mock()
        b.volumes = mock.Mock(settled=lambda oid: False, note=lambda *a: False, get=lambda oid: None)
        with mock.patch.object(MOD, "BOOT_OUTPUT", "speaker"):
            b._boot_output(attempts=2, pause_s=0)
        self.assertEqual(b.state["output"], "spdif", "nothing to switch to yet")
        self.assertTrue(b._boot_pending, "still owed")
        return pulse, b

    def late(self, b):
        with mock.patch.object(MOD, "BOOT_OUTPUT", "speaker"):
            b._boot_output_late()

    def test_the_output_follows_when_pulseaudio_comes(self):
        pulse, b = self.gave_up()
        pulse.up = True
        with mock.patch.object(MOD, "BOOT_OUTPUT", "speaker"):
            self.run_one_subscribe(b)
        self.assertEqual(b.state["output"], "speaker")
        self.assertEqual(b._restore_volume.call_args[0][0], "speaker")
        self.assertFalse(b._boot_pending)

    def test_a_sink_that_appears_after_the_subscribe(self):
        # PulseAudio answers (auto_null only) when pa_watch_thread subscribes;
        # the speaker's sink comes with a later 'new' event
        pulse, b = self.gave_up()
        self.late(b)  # the subscribe: no sink yet
        pulse.up = True
        kinds = MOD.pa_batch_kinds(["Event 'new' on sink #3\n"])
        with mock.patch.object(MOD, "BOOT_OUTPUT", "speaker"):
            MOD.pa_handle_batch(b, kinds)
        self.assertEqual(b.state["output"], "speaker")

    def test_done_once(self):
        pulse, b = self.gave_up()
        pulse.up = True
        self.late(b)
        self.assertEqual(b.state["output"], "speaker")
        b.state["output"] = "spdif"  # the user's choice afterwards
        self.late(b)  # a PulseAudio restart later
        self.assertEqual(b.state["output"], "spdif", "a later subscribe never steers again")
        self.assertEqual(b._restore_volume.call_count, 1)

    def test_a_mute_meanwhile_cancels_it(self):
        pulse, b = self.gave_up()
        b._volume_cmd = mock.Mock(return_value=({}, []))
        MOD.Bridge.handle(b, "toggleMute", {})
        pulse.up = True
        self.late(b)
        self.assertEqual(b.state["output"], "spdif")
        b._restore_volume.assert_not_called()

    def test_an_output_chosen_meanwhile_cancels_it(self):
        pulse, b = self.gave_up()
        b._set_output = mock.Mock(return_value=({"output": "spdif"}, []))
        with mock.patch.object(MOD, "_output_save"):
            MOD.Bridge.handle(b, "setOutput", {"output": "spdif"})
        pulse.up = True
        self.late(b)
        b._restore_volume.assert_not_called()
        self.assertEqual(b._set_output.call_count, 1, "only the user's own switch")

    def test_pa_watch_first_does_the_job(self):
        # pa_watch_thread gets there before the boot thread's first try
        pulse = FakePulse(up=True)
        b = Bridge(pulse, FakeMixer(pulse, level=30), output="spdif")
        b._boot_pending = True
        b._set_output = mock.Mock(wraps=b._set_output)
        self.late(b)
        self.assertEqual(b.state["output"], "speaker")
        with mock.patch.object(MOD, "BOOT_OUTPUT", "speaker"):
            b._boot_output(attempts=1, pause_s=0)  # the boot thread, after it
        self.assertEqual(b._set_output.call_count, 1, "once, not twice")

    keep_boot = True
    run_one_subscribe = TestWatchThreadReconcilesOnSubscribe.run_one_subscribe


class TestAJumpIsNamed(Patched):
    """A sink that rises 20 points or more in one event, not by a bridge
    command, is logged with both levels (2026-12-14: an unexplained 15 -> 100 %
    was saved as the speaker's level); the knob's small steps are not."""

    def reconcile_to(self, level, start=15):
        pulse = FakePulse(up=True)
        mixer = FakeMixer(pulse, level=start)
        b = Bridge(pulse, mixer, volume=start, muted=False, output="speaker")
        mixer.level = level
        with mock.patch.object(MOD, "log") as log:
            b._reconcile_volume()
        return [" ".join(map(str, c.args)) for c in log.call_args_list]

    def test_a_jump_is_logged(self):
        lines = self.reconcile_to(100)
        self.assertTrue(any("15% -> 100%" in ln and "speaker" in ln for ln in lines), lines)

    def test_a_knob_step_is_not(self):
        self.assertEqual(self.reconcile_to(20), [])

    def test_going_down_is_not(self):
        self.assertEqual(self.reconcile_to(0, start=60), [])


class TestWatchBacksOff(unittest.TestCase):
    """No PulseAudio: each subscribe ends at once, and each pass costs pactl
    runs, so the watch waits longer, up to 30 s; a subscribe that lasts resets it."""

    def test_backoff(self):
        class Proc:
            stdout = PipeStdout([])

            def kill(self):
                pass

        class Stop(Exception):
            pass

        sleeps = []

        def sleep(s):
            sleeps.append(s)
            if len(sleeps) >= 8:
                raise Stop

        b = mock.Mock()
        with (
            mock.patch.object(MOD.subprocess, "Popen", return_value=Proc()),
            mock.patch.object(MOD.time, "sleep", sleep),
        ):
            with self.assertRaises(Stop):
                MOD.pa_watch_thread(b)
        self.assertEqual(sleeps, [1, 2, 4, 8, 16, 30, 30, 30])


class TestRelativeCommandsNeverGuess(Patched):
    def test_adjust_reads_the_sink_when_unknown(self):
        pulse = FakePulse(up=True, default=SPEAKER)
        mixer = FakeMixer(pulse, level=30)
        b = Bridge(pulse, mixer, output="speaker")
        res, _ = b._volume_cmd("adjustVolume", {"steps": 2})
        self.assertEqual(res["volume"], 32)
        self.assertEqual(mixer.writes, [("volume", 32)])

    def test_toggle_mute_reads_the_sink_when_unknown(self):
        pulse = FakePulse(up=True, default=SPEAKER)
        mixer = FakeMixer(pulse, level=30, muted=True)
        b = Bridge(pulse, mixer, output="speaker")
        res, _ = b._volume_cmd("toggleMute", {})
        self.assertFalse(res["muted"])

    def test_refused_while_pulseaudio_is_down(self):
        pulse = FakePulse(up=False)
        mixer = FakeMixer(pulse)
        b = Bridge(pulse, mixer, output="speaker")
        with self.assertRaises(MOD.Err) as cm:
            b._volume_cmd("adjustVolume", {"steps": 2})
        self.assertEqual(cm.exception.code, "unavailable")
        self.assertEqual(mixer.writes, [])


class TestMixerReadsTheQsPercent(unittest.TestCase):
    """The level is what nexusq-volume says, never pactl's percent."""

    def get(self, stdout, rc=0):
        run = mock.Mock(return_value=mock.Mock(returncode=rc, stdout=stdout, stderr=""))
        with mock.patch.object(MOD, "_nq_volume", run), mock.patch.object(MOD, "_pactl", side_effect=AssertionError):
            level = MOD.Mixer().get("sink")
        run.assert_called_once_with("get", "sink")
        return level

    def test_level_and_mute_come_from_one_call(self):
        self.assertEqual(self.get("25 unmuted\n"), (25, False))
        self.assertEqual(self.get("100 muted\n"), (100, True))

    def test_no_answer_is_unknown_not_a_number(self):
        self.assertEqual(self.get("", rc=1), (None, None))
        self.assertEqual(self.get("Connection refused\n"), (None, None))


class TestQueuedWrites(unittest.TestCase):
    """The real Mixer's writer: a slider drag must not cost a pactl per step."""

    def setUp(self):
        self.calls = []
        self.gate = threading.Event()  # holds the first write, as a slow pactl would
        self.gate.set()
        self.entered = threading.Event()  # a write has reached pactl
        self.delay = 0.0  # every pactl's own time, as on the Q's A9

        def pactl(*args, timeout=4):
            self.entered.set()
            self.gate.wait(5)
            time.sleep(self.delay)
            self.calls.append(args)
            return mock.Mock(returncode=0, stdout="", stderr="")

        for name in ("_pactl", "_nq_volume"):
            p = mock.patch.object(MOD, name, pactl)
            p.start()
            self.addCleanup(p.stop)
        self.mixer = MOD.Mixer()
        self.idle = threading.Event()
        self.mixer.on_idle = self.idle.set

    def volumes(self):
        return [a[1] for a in self.calls if a[0] == "set"]

    def test_a_drag_is_coalesced_to_the_newest_level(self):
        self.gate.clear()
        for v in range(10, 40):
            self.mixer.set_volume_soon("sink", v)
        self.assertTrue(self.mixer.busy())
        self.gate.set()
        self.assertTrue(self.idle.wait(5))
        written = self.volumes()
        self.assertLessEqual(len(written), 2)  # the first step, then the newest
        self.assertEqual(written[-1], "39")
        self.assertFalse(self.mixer.busy())

    def test_queued_writes_unmute(self):
        self.mixer.set_volume_soon("sink", 20)
        self.assertTrue(self.idle.wait(5))
        self.assertIn(("set-sink-mute", "sink", "0"), self.calls)

    def test_a_mute_is_not_undone_by_a_queued_level(self):
        self.gate.clear()
        self.mixer.set_volume_soon("sink", 20)
        self.assertTrue(self.entered.wait(5))  # the writer holds 20
        self.mixer.set_volume_soon("sink", 25)
        self.gate.set()
        self.mixer.set_muted("sink", True)
        self.assertTrue(self.idle.wait(5))
        mutes = [a[2] for a in self.calls if a[0] == "set-sink-mute"]
        self.assertEqual(mutes[-1], "1")
        self.assertEqual(self.volumes()[-1], "25")

    def test_idle_is_told_when_a_flush_drains_the_queue(self):
        # the writer writes 20 and sleeps its gap; a mute's _flush takes 25
        # meanwhile. Whoever empties the queue tells on_idle, or the sink is
        # never read back after the reconciles it held off.
        self.delay = 0.04
        self.gate.clear()
        self.mixer.set_volume_soon("sink", 20)
        self.assertTrue(self.entered.wait(5))
        self.mixer.set_volume_soon("sink", 25)
        self.gate.set()
        time.sleep(0.05)  # into the writer's WRITE_GAP_S sleep
        self.mixer.set_muted("sink", True)
        self.assertTrue(self.idle.wait(2))
        self.assertFalse(self.mixer.busy())

    def test_no_writer_thread_writes_at_once(self):
        with mock.patch.object(MOD.threading.Thread, "start", side_effect=RuntimeError("can't start new thread")):
            self.mixer.set_volume_soon("sink", 33)
        self.assertEqual(self.volumes(), ["33"])
        self.assertFalse(self.mixer.busy())  # the knob must still reconcile

    def test_a_known_unmuted_sink_is_not_unmuted_again(self):
        self.mixer.set_volume_soon("sink", 20, unmute=False)
        self.assertTrue(self.idle.wait(5))
        self.assertEqual(self.calls, [("set", "20", "sink")])

    def test_an_unmute_is_kept_when_its_level_is_replaced(self):
        self.gate.clear()
        self.mixer.set_volume_soon("sink", 10, unmute=False)
        self.assertTrue(self.entered.wait(5))  # the writer holds 10
        self.mixer.set_volume_soon("sink", 20, unmute=True)
        self.mixer.set_volume_soon("sink", 30, unmute=False)  # replaces 20 before it is written
        self.gate.set()
        self.assertTrue(self.idle.wait(5))
        self.assertEqual(self.volumes(), ["10", "30"])
        self.assertIn(("set-sink-mute", "sink", "0"), self.calls)

    def test_reconcile_waits_for_the_queue(self):
        pulse = FakePulse(up=True, default=SPEAKER)
        mixer = FakeMixer(pulse, level=30)
        b = Bridge(pulse, mixer, volume=50, muted=False, output="speaker")
        mixer.busy = lambda: True  # PA still shows 30; the app has asked for 50
        self.assertFalse(b._reconcile_volume())
        self.assertEqual(b.state["volume"], 50)
        self.assertEqual(b.sent, [])


class TestSetVolumeUnmutes(Patched):
    """Setting a level unmutes, but a sink known to be unmuted is not unmuted
    again on every step of a drag (one pactl less per write, GitHub #12)."""

    def test_a_known_unmuted_level_skips_the_unmute(self):
        pulse = FakePulse(up=True, default=SPEAKER)
        mixer = FakeMixer(pulse, level=30, muted=False)
        b = Bridge(pulse, mixer, volume=30, muted=False, output="speaker")
        b._volume_cmd("setVolume", {"volume": 35})
        self.assertEqual(mixer.level, 35)
        self.assertEqual(mixer.unmutes, 0)

    def test_a_muted_sink_is_unmuted(self):
        pulse = FakePulse(up=True, default=SPEAKER)
        mixer = FakeMixer(pulse, level=30, muted=True)
        b = Bridge(pulse, mixer, volume=30, muted=True, output="speaker")
        res, _ = b._volume_cmd("setVolume", {"volume": 35})
        self.assertEqual(mixer.unmutes, 1)
        self.assertFalse(mixer.muted)
        self.assertFalse(res["muted"])

    def test_an_unknown_mute_state_unmutes(self):
        pulse = FakePulse(up=True, default=SPEAKER)
        mixer = FakeMixer(pulse, level=30, muted=False)
        b = Bridge(pulse, mixer, volume=30, muted=None, output="speaker")
        b._volume_cmd("adjustVolume", {"steps": 2})
        self.assertEqual(mixer.unmutes, 1)


if __name__ == "__main__":
    unittest.main()
