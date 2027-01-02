"""Unit tests for nexusq-btagent's pure logic.

The D-Bus plumbing needs a live BlueZ and is covered by on-device acceptance;
what is tested here is the part that is easy to get subtly wrong — the LED
ownership rules and the fail-open behaviour of the setupd check.
"""

import importlib.machinery
import importlib.util
import os
import shutil
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
DAEMON = os.path.join(HERE, "..", "nexusq-btagent")


BRIDGE = os.path.join(HERE, "..", "..", "nexusq-control", "nexusq-control")


def load_daemon(name="nexusq_btagent", path=DAEMON):
    spec = importlib.util.spec_from_loader(name, importlib.machinery.SourceFileLoader(name, path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestLedPlan(unittest.TestCase):
    """The ring keys off PAIRABLE — the only property that gates pairing.

    It used to key off Discoverable (with Pairable mirrored onto it). That was
    the wrong property and it silently broke outbound bonding: Pairable off at
    rest means no SMP bonding bit (HCI_BONDABLE), so the kernel marks the key
    non-persistent and bluez discards it — "successful" pairings that vanish on
    restart. Measured on a real MX Master 4, 2026-07-15.
    """

    def setUp(self):
        self.mod = load_daemon()

    def test_takes_ring_when_pairable_outside_setup(self):
        cmd, owns = self.mod.led_plan(pairable=True, owns_led=False, setup_running=False)
        self.assertEqual(cmd, self.mod.DISCOVERABLE_CMD)
        self.assertTrue(owns)

    def test_does_not_take_ring_while_setupd_owns_it(self):
        # setupd already spins its own blue and, on success, leaves the chosen
        # theme up — stomping on that is the bug this guard exists to prevent.
        cmd, owns = self.mod.led_plan(pairable=True, owns_led=False, setup_running=True)
        self.assertIsNone(cmd)
        self.assertFalse(owns)

    def test_releases_ring_when_no_longer_pairable(self):
        cmd, owns = self.mod.led_plan(pairable=False, owns_led=True, setup_running=False)
        self.assertEqual(cmd, self.mod.RELEASE_CMD)
        self.assertFalse(owns)

    def test_never_releases_a_ring_it_does_not_own(self):
        # The setup-success path: setupd applied a theme and exited, then turned
        # Discoverable off. We must not send "auto" and wipe that theme.
        cmd, owns = self.mod.led_plan(pairable=False, owns_led=False, setup_running=False)
        self.assertIsNone(cmd)
        self.assertFalse(owns)

    def test_idempotent_while_already_showing(self):
        cmd, owns = self.mod.led_plan(pairable=True, owns_led=True, setup_running=False)
        self.assertIsNone(cmd)
        self.assertTrue(owns)

    def test_yields_ownership_silently_when_setupd_starts(self):
        # REGRESSION (live 2026-07-15): we grabbed the ring in the gap while
        # setupd was still "activating" (it flips the adapter discoverable before
        # systemd reports it active). Holding ownership through setup meant that
        # when setup finished — applying a theme and turning discovery off — we
        # would then "release" and send "auto", wiping that theme.
        # Yield to setupd, and yield SILENTLY: no command, no ownership.
        cmd, owns = self.mod.led_plan(pairable=True, owns_led=True, setup_running=True)
        self.assertIsNone(cmd)
        self.assertFalse(owns)

    def test_setup_end_does_not_wipe_the_applied_theme(self):
        # The tail of that same scenario: setup finished, left its theme up, and
        # turned discovery off. Having yielded, we own nothing -> send nothing.
        cmd, owns = self.mod.led_plan(pairable=False, owns_led=False, setup_running=False)
        self.assertIsNone(cmd)
        self.assertFalse(owns)


class TestSetupdActive(unittest.TestCase):
    """setupd ownership is read from the unit's cgroup directory (2026-08-16).

    It used to fork `systemctl is-active` on every 10 s reconcile tick — measured
    at 12 executions/min, and pid 1's service slices (up to 59 ms) were the
    largest single source of cpufreq ramps on an idle device. systemd creates the
    cgroup when the start job begins and removes it when the unit is gone, so the
    directory covers active/activating/deactivating in one stat().
    """

    def setUp(self):
        self.mod = load_daemon()
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.cg = os.path.join(self.tmp, "nexusq-setupd.service")

    def _running(self):
        os.makedirs(self.cg, exist_ok=True)

    def test_active(self):
        self._running()
        self.assertTrue(self.mod.setupd_active(cgroup=self.cg))

    def test_inactive(self):
        # unit stopped -> systemd removed the cgroup
        self.assertFalse(self.mod.setupd_active(cgroup=self.cg))

    def test_activating_counts_as_active(self):
        # REGRESSION (live 2026-07-15): setupd makes the adapter discoverable
        # while still "activating", so treating only fully-started as active let
        # us steal the ring from it. The cgroup exists from the moment the start
        # job begins — BEFORE the main process is forked — which is why this
        # checks the directory and not cgroup.procs (an empty cgroup is still an
        # activating unit).
        self._running()  # dir present, no procs file at all
        self.assertTrue(self.mod.setupd_active(cgroup=self.cg))

    def test_failed_is_not_active(self):
        # a failed unit has no processes left and systemd drops its cgroup
        self.assertFalse(self.mod.setupd_active(cgroup=self.cg))

    def test_a_file_where_the_cgroup_should_be_is_not_active(self):
        # defensive: only a DIRECTORY means "unit exists"
        with open(self.cg, "w") as fh:
            fh.write("")
        self.assertFalse(self.mod.setupd_active(cgroup=self.cg))

    def test_unreadable_cgroup_means_the_ring_is_ours(self):
        # The ring is a SAFETY indicator: "dark == nobody can pair" must never
        # be a lie. If we cannot tell whether setupd is running, claim the ring
        # (worst case: we re-send the same blue setupd already shows). Skipping
        # it on a pairable adapter would be the lie this daemon prevents.
        self.assertFalse(self.mod.setupd_active(cgroup="/proc/self/mem/nope"))

    def test_default_cgroup_path_is_the_system_slice(self):
        self.assertEqual(self.mod.SETUPD_CGROUP, "/sys/fs/cgroup/system.slice/nexusq-setupd.service")


class TestLedSend(unittest.TestCase):
    def setUp(self):
        self.mod = load_daemon()

    def test_missing_socket_is_not_fatal(self):
        # nexusqd being down must never take the BT agent with it.
        self.assertFalse(self.mod.led_send("spin 0 0 0", sock_path="/nonexistent/nexusqd.sock"))


class TestConstants(unittest.TestCase):
    def setUp(self):
        self.mod = load_daemon()

    def test_capability_is_no_input_no_output(self):
        # The whole root cause: anything else (notably blueman's DisplayYesNo)
        # forces SSP into a model needing a prompt no attached device can answer.
        self.assertEqual(self.mod.AGENT_CAPABILITY, "NoInputNoOutput")

    def test_window_timeout_is_stock_parity(self):
        # 120 s = stock steelhead's own DiscoverableTimeout. Enforced by bluez's
        # timer, not ours, so a killed daemon cannot leave the Q pairable.
        self.assertEqual(self.mod.WINDOW_TIMEOUT, 120)

    def test_discoverable_cmd_matches_setupd_idle_spin(self):
        # "Open for pairing" must look the same whoever is driving the ring.
        self.assertEqual(self.mod.DISCOVERABLE_CMD, "spin 0 153 204")


class TestPairableIsTheGate(unittest.TestCase):
    """Regression guards for the rule that replaced `Pairable == Discoverable`.

    The old mirror held Pairable off at rest, which made every OUTBOUND bond
    temporary — no keys on disk, gone after a bluetoothd restart, so a mouse or
    keyboard would need re-pairing every boot. Measured chain (see the daemon
    header): Pairable -> HCI_BONDABLE -> SMP bonding bit -> kernel store_hint ->
    bluez persists the key.
    """

    def setUp(self):
        self.mod = load_daemon()

    def test_ring_follows_pairable_even_when_not_discoverable(self):
        # The exact case the old rule got wrong. An outbound pair needs Pairable
        # WITHOUT announcing us to the room — someone CAN pair us, so the ring
        # must be on, and nothing may force Pairable back off under whoever
        # opened the window.
        cmd, owns = self.mod.led_plan(pairable=True, owns_led=False, setup_running=False)
        self.assertEqual(cmd, self.mod.DISCOVERABLE_CMD)
        self.assertTrue(owns)

    def test_ring_dark_means_nobody_can_pair(self):
        # The one safety property this daemon exists for.
        cmd, owns = self.mod.led_plan(pairable=False, owns_led=True, setup_running=False)
        self.assertEqual(cmd, self.mod.RELEASE_CMD)
        self.assertFalse(owns)


class TestDeviceKind(unittest.TestCase):
    """Device typing must work for BLE, which has NO Class of Device.

    Measured on Petr's gear 2026-07-15: MX Keys and MX Master report class=None
    and identify only via Icon/Appearance. A CoD-only rule — this spec's first
    draft — would have hidden his keyboard and mouse from the app entirely.
    """

    def setUp(self):
        self.mod = load_daemon()

    def test_ble_keyboard_by_icon(self):
        # MX Keys as BlueZ actually reports it.
        self.assertEqual(self.mod.device_kind("input-keyboard", 0x03C1, None), "keyboard")

    def test_ble_mouse_by_icon(self):
        # MX Master 4 as BlueZ actually reports it.
        self.assertEqual(self.mod.device_kind("input-mouse", 0x03C2, None), "mouse")

    def test_ble_falls_back_to_appearance_without_icon(self):
        self.assertEqual(self.mod.device_kind("", 0x03C1, None), "keyboard")
        self.assertEqual(self.mod.device_kind("", 0x03C2, None), "mouse")

    def test_classic_phone_by_icon(self):
        # Pixel 9 Pro Fold: class=0x005a420c, icon=phone.
        self.assertEqual(self.mod.device_kind("phone", None, 0x005A420C), "phone")

    def test_class_major_fallback(self):
        self.assertEqual(self.mod.device_kind("", None, 0x005A420C), "phone")

    def test_anonymous_is_other(self):
        self.assertEqual(self.mod.device_kind("", None, None), "other")


class TestBluezProxiesSkipIntrospection(unittest.TestCase):
    """Source-level guards for the 2026-09-26 idle-cost fix.

    The D-Bus plumbing lives inside _run() and needs a live BlueZ, so these pin
    the two halves of the fix in the source instead:

    * every proxy is built by _bluez() with introspect=False — an introspecting
      get_object() costs an Introspect round trip + XML parse per property read
      (3.6 ms vs 0.55 ms of CPU on the Q; 0.62 % of a core on the 10 s tick);
    * every method that takes arguments names its signature — without
      introspection dbus-python guesses it from the Python types, and bluetoothd
      rejects the guess (Properties.Set with a dbus.Boolean went out as "ssb":
      UnknownMethod, measured on the Q; a str agent path would go out as "s").
    """

    def setUp(self):
        with open(DAEMON, encoding="utf-8") as f:
            self.src = f.read()

    def test_the_only_get_object_is_the_non_introspecting_helper(self):
        calls = [
            ln.strip()
            for ln in self.src.splitlines()
            if "get_object(" in ln and not ln.strip().startswith(("#", "dbus-python"))
        ]
        self.assertEqual(calls, ["return self.bus.get_object(BLUEZ, path, introspect=False)"])

    def test_argumented_methods_carry_their_signature(self):
        for needle in (
            '.Set(iface, name, value, signature="ssv")',
            'am.UnregisterAgent(AGENT_PATH, signature="o")',
            'am.RegisterAgent(AGENT_PATH, AGENT_CAPABILITY, signature="os")',
            'am.RequestDefaultAgent(AGENT_PATH, signature="o")',
            'signature="o")',
            'uuid, signature="s", reply_handler=done',
        ):
            self.assertIn(needle, self.src)
        # RemoveDevice is split over two lines; check the call and its signature
        # arrive together.
        i = self.src.index(".RemoveDevice(")
        self.assertIn('signature="o"', self.src[i : i + 200])


class TestPeerVolume(unittest.TestCase):
    """The sender's level and our own writes come back as the same signal
    (MediaTransport1.Volume); only the first may reach the bridge."""

    DEV = "/org/bluez/hci0/dev_AA_BB_CC_DD_EE_FF"
    PATH = DEV + "/sep1/fd0"

    def setUp(self):
        self.mod = load_daemon()
        self.mod.log = lambda *a: None
        self.events, self.puts, self.t = [], [], 100.0
        self.v = self.mod.PeerVolume(lambda e, lv: self.events.append((e, lv)), clock=lambda: self.t)

    def connect(self, level=119):
        self.v.added(self.PATH, self.mod.A2DP_SINK_UUID, level)
        self.events.clear()

    def write(self, level):
        return self.v.write(level, lambda path, lv: self.puts.append((path, lv)), lambda path: None)

    def test_a_stream_into_the_q_is_reported(self):
        self.v.added(self.PATH, self.mod.A2DP_SINK_UUID.upper(), None)
        self.v.changed(self.PATH, 119)
        self.v.removed(self.PATH)
        self.assertEqual(self.events, [("connected", None), ("changed", 119), ("disconnected", None)])

    def test_a_stream_out_of_the_q_is_not(self):
        self.v.added(self.PATH, "0000110a-0000-1000-8000-00805f9b34fb", 119)
        self.v.changed(self.PATH, 50)
        self.assertEqual(self.events, [])
        self.assertFalse(self.write(14))

    def test_the_echo_of_our_write_is_swallowed(self):
        self.connect()
        self.assertTrue(self.write(14))
        self.v.changed(self.PATH, 14)
        self.assertEqual((self.puts, self.events), ([(self.PATH, 14)], []))

    def test_two_quick_writes_have_two_echoes(self):
        self.connect()
        self.write(14)
        self.write(20)
        self.v.changed(self.PATH, 14)
        self.v.changed(self.PATH, 20)
        self.assertEqual(self.events, [])

    def test_a_key_press_after_the_echo_is_reported(self):
        self.connect()
        self.write(14)
        self.v.changed(self.PATH, 14)
        self.v.changed(self.PATH, 15)
        self.v.changed(self.PATH, 14)
        self.assertEqual(self.events, [("changed", 15), ("changed", 14)])

    def test_a_write_without_an_echo_does_not_swallow_a_key_press_for_ever(self):
        self.connect()
        self.write(14)
        self.v.changed(self.PATH, 15)
        self.t += self.mod.PeerVolume.ECHO_S
        self.v.changed(self.PATH, 14)
        self.assertEqual(self.events, [("changed", 15), ("changed", 14)])

    def test_the_level_it_has_is_not_written(self):
        self.connect(14)
        self.assertFalse(self.write(14))
        self.assertEqual(self.puts, [])

    def test_a_failed_write_is_not_remembered(self):
        self.connect()

        def fail(path, level):
            raise RuntimeError("bluez said no")

        with self.assertRaises(RuntimeError):
            self.v.write(14, fail, lambda path: 119)
        self.assertTrue(self.write(14))

    def test_a_refused_write_that_bluez_kept_is_made(self):
        self.connect()

        def refuse(path, level):
            raise RuntimeError("Internal error No such file or directory (-2)")

        self.assertTrue(self.v.write(14, refuse, lambda path: 14))
        self.v.changed(self.PATH, 14)  # it is signalled all the same
        self.assertEqual(self.events, [], "our own level must not come back as a key press")
        self.assertFalse(self.write(14), "BlueZ would do nothing with it")

    def test_two_quick_refused_writes_have_two_echoes(self):
        self.connect()
        kept = []

        def refuse(path, level):
            kept.append(level)
            raise RuntimeError("Internal error No such file or directory (-2)")

        for level in (14, 20):
            self.v.write(level, refuse, lambda path: kept[-1])
        for level in kept:
            self.v.changed(self.PATH, level)
        self.assertEqual(self.events, [])

    def test_a_sender_is_connected_once_its_volume_channel_is_open(self):
        self.v.added(self.PATH, self.mod.A2DP_SINK_UUID, 127, self.DEV, False)
        self.v.changed(self.PATH, 119)  # BlueZ's guess, not a key
        self.assertFalse(self.write(14))
        self.assertEqual((self.events, self.puts, self.v.up), ([], [], False))
        self.v.channel("/another", True)
        self.assertEqual(self.events, [])
        self.v.channel(self.DEV, True)
        self.assertEqual((self.events, self.v.up), ([("connected", 119)], True))

    def test_a_channel_that_was_open_before_the_stream(self):
        self.v.channel(self.DEV, True)
        self.assertEqual(self.events, [])
        self.v.added(self.PATH, self.mod.A2DP_SINK_UUID, 119, self.DEV, True)
        self.assertEqual(self.events, [("connected", 119)])

    def test_a_channel_that_closes_and_opens_again_under_the_stream(self):
        self.v.added(self.PATH, self.mod.A2DP_SINK_UUID, 119, self.DEV, True)
        self.v.channel(self.DEV, False)
        self.v.channel(self.DEV, False)
        self.assertFalse(self.write(14))
        self.v.channel(self.DEV, True)
        self.v.removed(self.PATH)
        self.v.channel(self.DEV, True)
        self.assertEqual(
            self.events, [("connected", 119), ("disconnected", None), ("connected", 119), ("disconnected", None)]
        )

    def test_a_stream_that_never_had_the_channel_leaves_in_silence(self):
        self.v.added(self.PATH, self.mod.A2DP_SINK_UUID, 127, self.DEV, False)
        self.v.removed(self.PATH)
        self.assertEqual(self.events, [])

    def test_the_next_stream_waits_for_its_own_channel(self):
        self.v.added(self.PATH, self.mod.A2DP_SINK_UUID, 119, self.DEV, True)
        self.v.added("/other/fd1", self.mod.A2DP_SINK_UUID, 127, "/other", False)
        self.v.channel(self.DEV, True)
        self.assertEqual(self.events, [("connected", 119), ("disconnected", None)])

    def test_another_transport_does_not_count(self):
        self.connect()
        self.v.changed("/other", 3)
        self.v.removed("/other")
        self.assertEqual(self.events, [])
        self.assertEqual(self.v.path, self.PATH)

    def test_a_missing_bridge_is_not_fatal(self):
        self.assertFalse(self.mod.hook_send({"kind": "bt_volume"}, "/nonexistent/x.sock"))


class FakeBluez:
    """The volume of one A2DP stream as BlueZ 5.88 keeps it (transport.c,
    avrcp.c): a write is stored and signalled before it is found that nobody
    listens, one of the level in place does nothing, and a sender that starts to
    listen is answered with the level there is."""

    def __init__(self, level=127):
        self.level, self.signals, self.told = level, [], []
        self.session = self.listening = False

    def _set(self, level):
        if level != self.level:
            self.level = level
            self.signals.append(level)

    def put(self, _path, level):
        if level == self.level:
            return
        self._set(level)
        if not self.session:
            raise RuntimeError("Internal error Socket not connected (-107)")
        if not self.listening:
            raise RuntimeError("Internal error No such file or directory (-2)")
        self.told.append(level)

    def get(self, _path):
        return self.level

    def listen(self):
        self.listening = True
        self.told.append(self.level)

    def sender_sets(self, level):
        self._set(level)


class TestConnecting(unittest.TestCase):
    """The agent and the bridge's BluetoothVolumeFollow together, against a BlueZ
    whose volume channel opens 3 s after the stream (cottage projector,
    2026-12-29 19:16:49)."""

    DEV, PATH = TestPeerVolume.DEV, TestPeerVolume.PATH

    def setUp(self):
        self.mod = load_daemon()
        self.bridge = load_daemon("nexusq_control", BRIDGE)
        self.logged = []
        self.mod.log = self.bridge.log = lambda *a: self.logged.append(a)
        self.t, self.q, self.bluez = 100.0, 9, FakeBluez()
        self.peer = self.mod.PeerVolume(self.event, clock=lambda: self.t)
        self.follow = self.bridge.BluetoothVolumeFollow(
            ready=lambda: True,
            percent=lambda: self.q,
            apply=self.apply,
            push=self.push,
            settle_s=3600,  # wait() stands for the timer
            clock=lambda: self.t,
        )
        self.addCleanup(self.follow.disconnected)

    def event(self, event, level):
        if event == "connected":
            self.follow.connected(level)
        elif event == "disconnected":
            self.follow.disconnected()
        else:
            self.follow.sender_level(level)

    def push(self, level):
        try:
            self.peer.write(level, self.bluez.put, self.bluez.get)
        except RuntimeError as e:
            raise self.bridge.Err("unavailable", str(e)) from e

    def apply(self, percent):
        self.q = percent
        self.follow.volume_changed(percent)

    def wait(self, seconds):
        """Time passes: the settle timer fires and BlueZ's signals arrive."""
        self.t += seconds
        for _ in range(4):
            while self.bluez.signals:
                self.peer.changed(self.PATH, self.bluez.signals.pop(0))
            if self.follow._timer is not None:
                self.follow._timer.cancel()
                self.follow.settled()

    def stream_then_channel(self, gap):
        self.peer.added(self.PATH, self.mod.A2DP_SINK_UUID, self.bluez.level, self.DEV, False)
        self.wait(gap)
        self.bluez.session = True
        self.peer.channel(self.DEV, True)

    def test_a_remembered_level_that_comes_late_does_not_move_the_q(self):
        # Android answers the first registration with the level it remembers.
        for gap in (0.1, 3, 20):
            with self.subTest(gap=gap):
                self.setUp()
                self.stream_then_channel(gap)
                self.bluez.listen()
                self.wait(0.5)
                self.bluez.sender_sets(119)
                self.wait(0.5)
                self.assertEqual((self.q, self.bluez.told[-1]), (9, 11))
                self.assertEqual(self.logged, [])
                self.wait(5)
                self.bluez.sender_sets(13)  # and then its keys count
                self.wait(0.5)
                self.assertEqual(self.q, 10)

    def test_a_sender_that_only_listens_is_told_too(self):
        for listens_first in (True, False):
            with self.subTest(listens_first=listens_first):
                self.setUp()
                self.stream_then_channel(3)
                if listens_first:
                    self.bluez.listen()
                self.wait(0.5)
                if not listens_first:
                    self.bluez.listen()
                self.assertEqual((self.q, self.bluez.told[-1]), (9, 11))
                self.wait(5)
                self.bluez.sender_sets(13)  # the first key, not a memory
                self.wait(0.5)
                self.assertEqual(self.q, 10)

    def test_the_dome_turned_before_the_channel_opens(self):
        self.peer.added(self.PATH, self.mod.A2DP_SINK_UUID, 127, self.DEV, False)
        self.apply(20)
        self.wait(3)
        self.assertEqual((self.bluez.level, self.logged), (127, []))
        self.bluez.session = True
        self.peer.channel(self.DEV, True)
        self.bluez.listen()
        self.wait(0.5)
        self.assertEqual((self.q, self.bluez.told[-1]), (20, 25))

    def test_a_dome_turned_while_the_sender_does_not_listen_stays_turned(self):
        self.stream_then_channel(3)
        self.bluez.listen()
        self.wait(10)
        self.bluez.listening = False  # after each change, until it registers again
        self.apply(20)
        self.follow._timer.cancel()
        self.follow.settled()  # refused, kept
        self.q = 22  # the dome is still being turned as the signal arrives
        self.wait(0.1)
        self.assertEqual(self.q, 22)


class TestStreamDirection(unittest.TestCase):
    """A projector is an A2DP source and a sink. On 2026-12-28 BlueZ connected
    the cottage one as the Q's speaker: a healthy link, and silence."""

    DEV = "/org/bluez/hci0/dev_AA_BB_CC_DD_EE_FF"
    OUT, IN = DEV + "/sep2/fd0", DEV + "/sep1/fd0"

    def setUp(self):
        self.mod = load_daemon()
        self.mod.log = lambda *a: None
        self.SRC, self.SNK = self.mod.A2DP_SOURCE_UUID, self.mod.A2DP_SINK_UUID
        self.now, self.timers, self.calls = 0.0, [], []
        self.connected, self.uuids = True, [self.SRC, self.SNK]
        self.errors = []  # what the next calls fail with; empty = they succeed
        self.d = self.mod.StreamDirection(
            self.device, self.disconnect, self.connect, self.later, clock=lambda: self.now
        )

    # A BlueZ that does what it is told: the calls add and remove the streams.
    def device(self, dev):
        if self.uuids is None:
            raise RuntimeError("UnknownObject")
        return self.connected, self.uuids

    def disconnect(self, dev, uuid, done, failed):
        self.calls.append(("disconnect", uuid))
        if self.errors:
            return failed(self.errors.pop(0))
        self.d.removed(self.OUT)
        done()

    def connect(self, dev, uuid, done, failed):
        self.calls.append(("connect", uuid))
        if self.errors:
            return failed(self.errors.pop(0))
        self.d.added(self.IN, self.DEV, self.SNK)
        done()

    def later(self, seconds, fn):
        self.timers.append((self.now + seconds, fn))

    def run_timers(self, limit=50):
        while self.timers:
            limit -= 1
            self.assertGreater(limit, 0, "it never stops")
            self.timers.sort(key=lambda t: t[0])
            self.now, fn = self.timers.pop(0)
            fn()

    def reversed_link(self):
        self.d.added(self.OUT, self.DEV, self.SRC)

    def test_a_reversed_link_is_turned_round(self):
        self.reversed_link()
        self.run_timers()
        # Device1 names the peer's end: drop it as a sink, call it as a source.
        self.assertEqual(self.calls, [("disconnect", self.SNK), ("connect", self.SRC)])
        self.assertEqual(self.d.streams, {self.IN: (self.DEV, self.SNK)})

    def test_a_stream_into_the_q_is_left_alone(self):
        self.d.added(self.IN, self.DEV, self.SNK)
        self.run_timers()
        self.assertEqual(self.calls, [])

    def test_a_speaker_is_left_alone(self):
        self.uuids = [self.SNK]
        self.reversed_link()
        self.run_timers()
        self.assertEqual(self.calls, [])

    def test_a_link_that_came_right_by_itself_is_left_alone(self):
        self.reversed_link()
        self.d.removed(self.OUT)
        self.d.added(self.IN, self.DEV, self.SNK)
        self.run_timers()
        self.assertEqual(self.calls, [])

    def test_with_both_directions_up_only_the_outward_one_goes(self):
        self.d.added(self.IN, self.DEV, self.SNK)
        self.reversed_link()
        self.run_timers()
        self.assertEqual(self.calls, [("disconnect", self.SNK)])

    def test_a_device_that_left_is_not_called_back(self):
        self.reversed_link()
        self.connected = False
        self.run_timers()
        self.assertEqual(self.calls, [])

    def test_a_device_that_leaves_between_the_two_calls_is_not_called_back(self):
        self.reversed_link()
        disconnect = self.d.disconnect

        def and_leave(*a):
            disconnect(*a)
            self.connected = False

        self.d.disconnect = and_leave
        self.run_timers()
        self.assertEqual(self.calls, [("disconnect", self.SNK)])

    def test_a_busy_bluez_is_asked_again(self):
        self.errors = ["InProgress"]
        self.reversed_link()
        self.run_timers()
        self.assertEqual(self.calls, [("disconnect", self.SNK), ("disconnect", self.SNK), ("connect", self.SRC)])

    def test_a_failed_call_in_is_repeated_without_a_second_disconnect(self):
        self.reversed_link()
        connect = self.d.connect

        def busy_once(*a):
            self.errors = ["busy"] if len(self.calls) == 1 else []
            connect(*a)

        self.d.connect = busy_once
        self.run_timers()
        self.assertEqual(self.calls, [("disconnect", self.SNK), ("connect", self.SRC), ("connect", self.SRC)])

    def test_it_gives_up_and_the_next_connection_later_gets_a_fresh_start(self):
        self.errors = ["no"] * 99
        self.reversed_link()
        self.run_timers()
        self.assertEqual(len(self.calls), self.mod.StreamDirection.TRIES)
        self.reversed_link()  # at once: still spent
        self.run_timers()
        self.assertEqual(len(self.calls), self.mod.StreamDirection.TRIES)
        self.now += self.mod.StreamDirection.WINDOW_S
        self.errors, self.calls = [], []
        self.reversed_link()
        self.run_timers()
        self.assertEqual(self.calls, [("disconnect", self.SNK), ("connect", self.SRC)])

    def test_a_peer_that_keeps_turning_it_back_is_not_fought_for_ever(self):
        connect = self.d.connect

        def and_turn_back(*a):
            connect(*a)
            self.d.removed(self.IN)
            self.reversed_link()

        self.d.connect = and_turn_back
        self.reversed_link()
        self.run_timers()
        self.assertEqual(self.calls.count(("disconnect", self.SNK)), self.mod.StreamDirection.TRIES)

    def test_a_second_signal_does_not_start_a_second_attempt(self):
        self.reversed_link()
        self.reversed_link()
        self.run_timers()
        self.assertEqual(self.calls, [("disconnect", self.SNK), ("connect", self.SRC)])

    def test_bluetoothd_going_away_ends_it(self):
        self.reversed_link()
        self.d.reset()
        self.uuids = None
        self.run_timers()
        self.assertEqual((self.calls, self.d.streams), ([], {}))


if __name__ == "__main__":
    unittest.main()
