"""One volume with a Bluetooth sender (device r144, control r84).

Cottage Q, 2026-12-26: the XGIMI projector's remote changed the volume of the
Bluetooth input inside PulseAudio, in series with the Q's own -- 94 % x 11 % --
so the app, the knob and Home Assistant never saw it, and turning the knob left
the projector showing a number that was not true.

Pinned here: the level maps both ways without drifting, a key press sets the
Q's one volume, the knob reaches the sender, neither answers its own echo, and
the level a sender remembers from last time never becomes the Q's on connect
(94 % out of a 25 W amplifier). And that nothing of this runs while PulseAudio
still applies the level itself: opening the input would then send 100 %.
"""

import importlib.machinery
import importlib.util
import os
import subprocess
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
DAEMON = os.path.join(HERE, "..", "nexusq-control")


def load_daemon():
    spec = importlib.util.spec_from_loader(
        "nexusq_control_btvol", importlib.machinery.SourceFileLoader("nexusq_control_btvol", DAEMON)
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


MOD = load_daemon()

SOURCE = "bluez_source.AA_BB_CC_DD_EE_FF.a2dp_source"
OURS = (
    "9\tmodule-bluetooth-discover\tavrcp_absolute_volume=0\t\n10\tmodule-bluez5-discover\tavrcp_absolute_volume=0\t\n"
)
THEIRS = "9\tmodule-bluetooth-discover\t\t\n10\tmodule-bluez5-discover\t\t\n"


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


class Rig:
    """The follower between a fake Q and a fake sender. The settle timer is
    never let run; `settle()` stands for it."""

    def __init__(self, q=11, ready=True):
        self.q, self.pushed, self.applied, self.clock = q, [], [], Clock()
        self.f = MOD.BluetoothVolumeFollow(
            ready=lambda: ready,
            percent=lambda: self.q,
            apply=self.apply,
            push=self.pushed.append,
            settle_s=3600,
            hold_s=3.0,
            clock=self.clock,
        )

    def apply(self, percent):
        self.applied.append(percent)
        self.q = percent
        self.f.volume_changed(percent)  # what Bridge._volume_cmd does

    def pending(self):
        return self.f._timer is not None

    def settle(self):
        if self.f._timer is not None:
            self.f._timer.cancel()
            return self.f.settled()
        return None

    def in_use(self):
        """A connection past its first seconds, both sides agreeing."""
        self.f.connected(MOD.bt_level_for_percent(self.q))
        self.settle()
        self.pushed.clear()
        self.clock.t += 10
        return self


class TestScale(unittest.TestCase):
    def test_every_percent_survives_the_round_trip(self):
        for p in range(101):
            self.assertEqual(MOD.percent_for_bt_level(MOD.bt_level_for_percent(p)), p)

    def test_matches_what_android_sent(self):
        # AvrcpVolumeManager on the projector, 2026-12-25: device volume -> AVRCP
        for percent, level in ((95, 121), (93, 118), (92, 117), (91, 116), (90, 114), (89, 113), (88, 112), (87, 110)):
            self.assertEqual(MOD.bt_level_for_percent(percent), level)
            self.assertEqual(MOD.percent_for_bt_level(level), percent)

    def test_out_of_range_is_clamped(self):
        self.assertEqual(MOD.bt_level_for_percent(140), 127)
        self.assertEqual(MOD.percent_for_bt_level(200), 100)
        self.assertEqual(MOD.percent_for_bt_level(-1), 0)


class TestFollow(unittest.TestCase):
    def test_the_remote_sets_the_q(self):
        r = Rig(q=11).in_use()
        self.assertTrue(r.f.sender_level(15))  # 12 %
        self.assertEqual(r.applied, [12])

    def test_a_key_press_is_not_sent_back(self):
        r = Rig(q=11).in_use()
        for level in (15, 17, 18):
            r.f.sender_level(level)
        r.settle()
        self.assertEqual(r.applied, [12, 13, 14])
        self.assertEqual(r.pushed, [])

    def test_the_knob_reaches_the_sender(self):
        r = Rig(q=11).in_use()
        r.q = 20
        r.f.volume_changed(20)
        r.settle()
        self.assertEqual(r.pushed, [25])

    def test_a_knob_turn_after_a_key_press_reaches_the_sender(self):
        r = Rig(q=11).in_use()
        r.f.sender_level(15)
        r.settle()
        r.q = 11
        r.f.volume_changed(11)
        r.settle()
        self.assertEqual(r.pushed, [14])

    def test_a_remembered_level_on_connect_is_answered_not_taken(self):
        r = Rig(q=11)
        r.f.connected(119)  # 94 %, from last night
        r.settle()
        self.assertEqual((r.applied, r.pushed), ([], [14]))
        r.clock.t += 1
        self.assertFalse(r.f.sender_level(119))  # insists
        r.settle()
        self.assertEqual((r.applied, r.pushed), ([], [14, 14]))

    def test_the_hold_starts_with_the_first_level_not_with_the_connection(self):
        # a sender whose AVRCP comes up late names its remembered level late
        r = Rig(q=11)
        r.f.connected(None)
        self.assertFalse(r.pending(), "AVRCP is not up: BlueZ would refuse the write")
        r.clock.t += 60
        self.assertFalse(r.f.sender_level(119))
        r.settle()
        self.assertEqual((r.applied, r.pushed), ([], [14]))
        r.clock.t += 5
        self.assertTrue(r.f.sender_level(15))
        self.assertEqual(r.applied, [12])

    def test_mute_leaves_the_sender_alone(self):
        r = Rig(q=11).in_use()
        r.f.volume_changed(11, muted=True)
        self.assertFalse(r.pending())

    def test_nothing_is_followed_while_pulseaudio_applies_the_level(self):
        r = Rig(q=11, ready=False)
        r.f.connected(119)
        r.clock.t += 10
        self.assertFalse(r.f.sender_level(127))
        r.f.volume_changed(20)
        self.assertFalse(r.pending())
        self.assertEqual((r.applied, r.pushed), ([], []))

    def test_nothing_is_sent_after_the_sender_left(self):
        r = Rig(q=11).in_use()
        r.f.volume_changed(20)
        r.f.disconnected()
        self.assertFalse(r.pending())
        self.assertFalse(r.f.sender_level(60))
        self.assertEqual(r.applied, [])

    def test_an_unknown_q_volume_is_not_pushed(self):
        r = Rig(q=None)
        r.f.connected(119)
        self.assertIsNone(r.settle())
        self.assertEqual(r.pushed, [])

    def test_a_failed_push_is_tried_again_on_the_next_change(self):
        r = Rig(q=11).in_use()
        r.q = 20
        r.f.push = mock.Mock(side_effect=MOD.Err("unavailable", "gone"))
        r.f.volume_changed(20)
        self.assertIsNone(r.settle())
        r.f.push = r.pushed.append
        r.f.volume_changed(20)
        r.settle()
        self.assertEqual(r.pushed, [25])


class FakePactl:
    def __init__(self, modules, sources=""):
        self.modules, self.sources, self.sets = modules, sources, []

    def __call__(self, *args, timeout=4):
        out = ""
        if args == ("list", "short", "modules"):
            out = self.modules
        elif args == ("list", "short", "sources"):
            out = self.sources
        else:
            self.sets.append(args)
        return subprocess.CompletedProcess(args, 0, out, "")


class TestPulse(unittest.TestCase):
    SOURCES = (
        "1\talsa_output.platform-sound-tas5713.stereo-fallback.monitor\tm\ts16le\tIDLE\n"
        f"7\t{SOURCE}\tmodule-bluez5-device.c\ts16le 2ch 44100Hz\tSUSPENDED\n"
    )

    def test_whose_volume_it_is_comes_from_the_running_module(self):
        for modules, ours in ((OURS, True), (THEIRS, False), ("", False)):
            with mock.patch.object(MOD, "_pactl", FakePactl(modules)):
                self.assertIs(MOD.Pulse().bluetooth_volume_is_ours(), ours)

    def test_the_input_is_opened(self):
        with mock.patch.object(MOD, "_pactl", FakePactl(OURS, self.SOURCES)) as p:
            MOD.Pulse().open_bluetooth_inputs()
        self.assertEqual(p.sets, [("set-source-volume", SOURCE, "100%")])

    def test_the_input_is_left_alone_when_pulseaudio_would_tell_the_sender(self):
        with mock.patch.object(MOD, "_pactl", FakePactl(THEIRS, self.SOURCES)) as p:
            MOD.Pulse().open_bluetooth_inputs()
        self.assertEqual(p.sets, [])

    def test_only_a_new_source_asks_for_it(self):
        self.assertTrue(MOD.pa_batch_kinds(["Event 'new' on source #7"])["source_new"])
        for line in ("Event 'change' on source #7", "Event 'new' on source-output #7", "Event 'new' on sink #7"):
            self.assertFalse(MOD.pa_batch_kinds([line])["source_new"], line)


class TestBridge(unittest.TestCase):
    def bridge(self):
        b = MOD.Bridge.__new__(MOD.Bridge)
        b.bt_volume = mock.Mock()
        b.pulse = mock.Mock()
        return b

    def test_btagent_events(self):
        b = self.bridge()
        b.on_hook({"kind": "bt_volume", "event": "connected", "level": 119})
        b.bt_volume.connected.assert_called_once_with(119)
        b.on_hook({"kind": "bt_volume", "event": "changed", "level": 15})
        b.bt_volume.sender_level.assert_called_once_with(15)
        b.on_hook({"kind": "bt_volume", "event": "disconnected", "level": None})
        b.bt_volume.disconnected.assert_called_once_with()

    def test_a_bridge_restart_finds_the_connected_sender(self):
        b = self.bridge()
        with mock.patch.object(MOD, "btagent_call", return_value={"connected": True, "level": 14}):
            b.bt_volume_resync()
        b.bt_volume.connected.assert_called_once_with(14)
        b.pulse.open_bluetooth_inputs.assert_called_once_with()

    def test_a_key_press_reaches_the_app_like_its_own_slider(self):
        b = self.bridge()
        b._volume_cmd = mock.Mock(return_value=({}, [("volumeChanged", {"volume": 12, "muted": False})]))
        b.broadcast = mock.Mock()
        b._bt_apply_volume(12)
        b._volume_cmd.assert_called_once_with("setVolume", {"volume": 12})
        b.broadcast.assert_called_once_with("volumeChanged", {"volume": 12, "muted": False})

    def test_a_missing_btagent_is_not_an_error(self):
        b = self.bridge()
        with mock.patch.object(MOD, "btagent_call", side_effect=MOD.Err("unavailable", "x")):
            b.bt_volume_resync()
        b.bt_volume.connected.assert_not_called()


if __name__ == "__main__":
    unittest.main()
