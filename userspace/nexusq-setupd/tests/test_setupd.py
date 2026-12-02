import importlib.util
import importlib.machinery
import json
import os
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
DAEMON = os.path.join(HERE, "..", "nexusq-setupd")
VECTORS = os.path.join(HERE, "..", "..", "..", "companion", "pairing-color-vectors.json")


def load_daemon():
    spec = importlib.util.spec_from_loader(
        "nexusq_setupd", importlib.machinery.SourceFileLoader("nexusq_setupd", DAEMON)
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestPairingColor(unittest.TestCase):
    def test_shared_vectors(self):
        mod = load_daemon()
        with open(VECTORS) as f:
            vectors = json.load(f)["vectors"]
        for v in vectors:
            self.assertEqual(list(mod.pairing_color(v["mac"])), v["rgb"], v["mac"])


class TestSanitizeHostname(unittest.TestCase):
    def test_diacritics_and_spaces(self):
        mod = load_daemon()
        self.assertEqual(mod.sanitize_hostname("Obývák Q"), "obyvak-q")

    def test_empty_falls_back(self):
        mod = load_daemon()
        self.assertEqual(mod.sanitize_hostname("---"), "nexusq")

    def test_length_cap(self):
        mod = load_daemon()
        self.assertLessEqual(len(mod.sanitize_hostname("x" * 100)), 63)


class TestNmErrorClassification(unittest.TestCase):
    def test_wrong_password(self):
        mod = load_daemon()
        self.assertEqual(
            mod.classify_nm_error("Error: Connection activation failed: Secrets were required, but not provided."),
            "wrong_password",
        )

    def test_not_found(self):
        mod = load_daemon()
        self.assertEqual(mod.classify_nm_error("Error: No network with SSID 'foo' found."), "not_found")

    def test_timeout(self):
        mod = load_daemon()
        self.assertEqual(mod.classify_nm_error("Error: Timeout expired (90) seconds"), "timeout")

    def test_unknown_is_internal(self):
        mod = load_daemon()
        self.assertEqual(mod.classify_nm_error("something odd"), "internal")


class TestScanParsing(unittest.TestCase):
    def test_parse_dedupe_and_security(self):
        mod = load_daemon()
        out = "MyNet:72:WPA2\nMyNet:55:WPA2\nOpenNet:40:\n:30:WPA2\n"
        nets = mod.parse_wifi_list(out)
        self.assertEqual(
            nets,
            [
                {"ssid": "MyNet", "signal": 72, "security": "wpa-psk"},
                {"ssid": "OpenNet", "signal": 40, "security": "open"},
            ],
        )


class TestSetupMarker(unittest.TestCase):
    """The setup-done marker that decides whether a Q is fresh."""

    def setUp(self):
        self.mod = load_daemon()
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = os.path.join(self.dir.name, "setup.json")

    def _write(self, raw):
        with open(self.path, "w") as f:
            f.write(raw)

    def test_missing_is_fresh(self):
        self.assertEqual(self.mod.setup_state(self.path), {"done": False, "via": None, "at": None})

    def test_garbage_is_fresh(self):
        for raw in ("{nope", "[]", '{"done": "yes"}', '{"done": 1}', '{"via": "app"}'):
            self._write(raw)
            self.assertFalse(self.mod.setup_state(self.path)["done"], raw)

    def test_round_trip_through_the_persist_link(self):
        store = os.path.join(self.dir.name, "persist", "settings", "setup.json")
        os.symlink(store, self.path)  # dangling, as on a brand-new store
        self.assertFalse(self.mod.setup_state(self.path)["done"])
        self.mod.mark_setup_done("console", self.path, now=0)
        self.assertTrue(os.path.islink(self.path), "written through the link, never over it")
        st = self.mod.setup_state(self.path)
        self.assertEqual((st["done"], st["via"]), (True, "console"))

    def test_unknown_via_is_refused_and_unknown_read_is_none(self):
        with self.assertRaises(ValueError):
            self.mod.mark_setup_done("phone", self.path)
        self._write('{"done": true, "via": "phone", "at": 5}')
        self.assertEqual(self.mod.setup_state(self.path), {"done": True, "via": None, "at": None})


class TestFinishedElsewhere(unittest.TestCase):
    def setUp(self):
        self.mod = load_daemon()
        self.core = self.mod.SetupCore(run=mock.Mock(), led=mock.Mock(), bt_mac="")

    def test_a_local_setup_during_the_session_ends_it(self):
        states = iter([{"done": False}, {"done": False}, {"done": True}])
        st = lambda: next(states)  # noqa: E731
        self.assertFalse(self.core.finished_elsewhere(st))  # session start
        self.assertFalse(self.core.finished_elsewhere(st))
        self.assertTrue(self.core.finished_elsewhere(st))

    def test_a_migrated_marker_does_not_end_the_apps_session(self):
        # nexusq-control records "migrated" as soon as it sees the profile the
        # app's setWifi just made; the app still has name, theme and finish
        states = iter([{"done": False}, {"done": True, "via": "migrated"}])
        st = lambda: next(states)  # noqa: E731
        self.assertFalse(self.core.finished_elsewhere(st))
        self.assertFalse(self.core.finished_elsewhere(st))

    def test_a_reprovision_of_a_set_up_q_is_not_ended(self):
        # startSetupMode on a Q that was set up long ago: the marker says done
        # from the start, and that must not close the window at once
        st = lambda: {"done": True}  # noqa: E731
        self.assertFalse(self.core.finished_elsewhere(st))
        self.assertFalse(self.core.finished_elsewhere(st))


class TestWiredUplink(unittest.TestCase):
    def _net(self, d, name, type_="1", carrier="1", devtype=None):
        p = os.path.join(d, name)
        os.makedirs(p)
        uevent = f"DEVTYPE={devtype}" if devtype else "INTERFACE=x"
        for f, v in (("type", type_), ("carrier", carrier), ("uevent", uevent)):
            with open(os.path.join(p, f), "w") as fh:
                fh.write(v + "\n")

    def test_only_an_ethernet_port_with_carrier_counts(self):
        mod = load_daemon()
        with tempfile.TemporaryDirectory() as d:
            self._net(d, "lo", type_="772")
            self._net(d, "wlan0", devtype="wlan")
            self._net(d, "usb0", devtype="gadget")
            self._net(d, "eth0", carrier="0")
            self.assertFalse(mod.wired_uplink(d))
            with open(os.path.join(d, "eth0", "carrier"), "w") as fh:
                fh.write("1\n")
            self.assertTrue(mod.wired_uplink(d))


class TestSetupCore(unittest.TestCase):
    def _core(self, mod):
        return mod.SetupCore(run=mock.Mock(), led=mock.Mock(), bt_mac="F8:8F:CA:20:49:E5")

    def test_get_device_info(self):
        mod = load_daemon()
        core = self._core(mod)
        info = core.handle("getDeviceInfo", {})
        self.assertEqual(info["model"], "steelhead")
        self.assertEqual(info["btMac"], "F8:8F:CA:20:49:E5")
        self.assertIn("provisioned", info)

    def test_confirm_color_drives_led_and_returns_rgb(self):
        mod = load_daemon()
        core = self._core(mod)
        r = core.handle("confirmColor", {})
        self.assertEqual(r["rgb"], [0, 183, 255])
        core.led.send.assert_called_with("set 0 183 255")

    def test_session_lifts_a_dark_ring_before_it_spins(self):
        # The ring may be switched off in the app; setup confirms the pairing
        # by the ring's colour, so the session must lift the gate FIRST.
        mod = load_daemon()
        core = self._core(mod)
        core.begin_led()
        sent = [c.args[0] for c in core.led.send.call_args_list]
        self.assertEqual(sent, ["attend 1", mod.SPIN_CMD])

    def test_session_end_hands_the_ring_back_last(self):
        # attend 0 goes LAST: releasing it before `auto` would let the dark
        # gate cut in while the ring is still showing setup's own colours.
        mod = load_daemon()
        core = self._core(mod)
        core.end_led()
        sent = [c.args[0] for c in core.led.send.call_args_list]
        self.assertEqual(sent, ["auto", "attend 0"])

    def test_finished_session_keeps_the_theme_and_still_releases(self):
        mod = load_daemon()
        core = self._core(mod)
        core.finished = True  # finishSetup already applied the chosen theme
        core.end_led()
        sent = [c.args[0] for c in core.led.send.call_args_list]
        self.assertEqual(sent, ["attend 0"])

    def test_wizard_theme_is_persisted_through_the_store_link(self):
        # Before device r116 / setupd r6 the wizard's theme lived only in
        # nexusqd's memory and was gone after the first reboot.
        mod = load_daemon()
        with tempfile.TemporaryDirectory() as d:
            target = os.path.join(d, "persist", "settings", "theme.json")
            link = os.path.join(d, "theme.json")
            os.symlink(target, link)
            with mock.patch.object(mod, "THEME_CONF_PATH", link):
                core = self._core(mod)
                core.led.send.return_value = True
                self.assertEqual(core.handle("setTheme", {"theme": "warm"}), {"theme": "warm"})
            self.assertTrue(os.path.islink(link), "the link was replaced")
            with open(target) as f:
                self.assertEqual(json.load(f), {"theme": "warm"})

    def test_a_theme_nexusqd_refused_is_not_persisted(self):
        mod = load_daemon()
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "theme.json")
            with mock.patch.object(mod, "THEME_CONF_PATH", path):
                core = self._core(mod)
                core.led.send.return_value = False
                with self.assertRaises(mod.Err):
                    core.handle("setTheme", {"theme": "warm"})
            self.assertFalse(os.path.exists(path))

    def test_confirm_color_unknown_mac_is_unavailable_not_crash(self):
        # mainline kernels have no sysfs BT address; an empty/garbage MAC must
        # surface as the protocol error, never a ValueError from pairing_color
        mod = load_daemon()
        for bad in ("", "not-a-mac", "F8:8F:CA:20:49"):
            core = mod.SetupCore(run=mock.Mock(), led=mock.Mock(), bt_mac=bad)
            with self.assertRaises(mod.Err) as cm:
                core.handle("confirmColor", {})
            self.assertEqual(cm.exception.code, "unavailable")

    def test_set_wifi_success(self):
        mod = load_daemon()
        core = self._core(mod)

        # run() mock: every nmcli call succeeds; IP lookup returns an address
        def fake_run(args, **kw):
            m = mock.Mock(returncode=0, stderr="")
            m.stdout = "192.168.20.195/24\n" if "IP4.ADDRESS" in args else ""
            return m

        core.run = fake_run
        r = core.handle("setWifi", {"ssid": "MyNet", "psk": "secret", "security": "wpa-psk"})
        self.assertTrue(r["ok"])
        self.assertEqual(r["ip"], "192.168.20.195")
        self.assertTrue(r["mdns"].endswith(".local"))

    def test_set_wifi_wrong_password_cleans_up(self):
        mod = load_daemon()
        core = self._core(mod)
        calls = []

        def fake_run(args, **kw):
            calls.append(args)
            if args[:3] == ["nmcli", "connection", "up"]:
                return mock.Mock(
                    returncode=4, stderr="Error: Connection activation failed: Secrets were required, but not provided."
                )
            return mock.Mock(returncode=0, stdout="", stderr="")

        core.run = fake_run
        with self.assertRaises(mod.Err) as cm:
            core.handle("setWifi", {"ssid": "MyNet", "psk": "wrong", "security": "wpa-psk"})
        self.assertEqual(cm.exception.code, "wrong_password")
        # the failed attempt is deleted -- and ONLY the attempt: the profile the
        # Q already had survives a wrong password (r9), and NM is asked to go
        # back to it without waiting
        self.assertIn(["nmcli", "connection", "delete", "wifi-new"], calls)
        self.assertNotIn(["nmcli", "connection", "delete", "wifi"], calls)
        self.assertIn(["nmcli", "-w", "0", "connection", "up", "wifi"], calls)

    def test_set_wifi_replaces_the_profile_only_once_joined(self):
        mod = load_daemon()
        core = self._core(mod)
        calls = []

        def fake_run(args, **kw):
            calls.append(args)
            return mock.Mock(returncode=0, stdout="", stderr="")

        core.run = fake_run
        core.handle("setWifi", {"ssid": "MyNet", "psk": "secret", "security": "wpa-psk"})
        up = calls.index(["nmcli", "connection", "up", "wifi-new"])
        delete_old = calls.index(["nmcli", "connection", "delete", "wifi"])
        rename = calls.index(["nmcli", "connection", "modify", "wifi-new", "connection.id", "wifi"])
        self.assertLess(up, delete_old)
        self.assertLess(delete_old, rename)
        add = [c for c in calls if c[:3] == ["nmcli", "connection", "add"]][0]
        self.assertEqual(add[add.index("con-name") + 1], "wifi-new")

    def test_set_wifi_missing_ssid(self):
        mod = load_daemon()
        core = self._core(mod)
        with self.assertRaises(mod.Err) as cm:
            core.handle("setWifi", {"psk": "x"})
        self.assertEqual(cm.exception.code, "bad_request")

    def test_set_wifi_missing_psk_has_no_side_effects(self):
        mod = load_daemon()
        core = self._core(mod)
        calls = []

        def fake_run(args, **kw):
            calls.append(args)
            return mock.Mock(returncode=0, stdout="", stderr="")

        core.run = fake_run
        with self.assertRaises(mod.Err) as cm:
            core.handle("setWifi", {"ssid": "X", "security": "wpa-psk"})
        self.assertEqual(cm.exception.code, "bad_request")
        self.assertEqual(calls, [])
        core.led.send.assert_not_called()

    def test_set_wifi_timeout_never_embeds_psk(self):
        mod = load_daemon()
        core = self._core(mod)
        calls = []

        def fake_run(args, **kw):
            calls.append(args)
            if args[:3] == ["nmcli", "connection", "add"]:
                raise mod.subprocess.TimeoutExpired(
                    cmd=["nmcli", "connection", "add", "wifi-sec.psk", "SECRETPSK"], timeout=20
                )
            return mock.Mock(returncode=0, stdout="", stderr="")

        core.run = fake_run
        with self.assertRaises(mod.Err) as cm:
            core.handle("setWifi", {"ssid": "MyNet", "psk": "SECRETPSK", "security": "wpa-psk"})
        self.assertNotIn("SECRETPSK", cm.exception.message)
        self.assertIn(cm.exception.code, ("internal", "timeout"))
        # cleanup happens after the failing add call, and only of the attempt
        add_at = max(i for i, c in enumerate(calls) if c[:3] == ["nmcli", "connection", "add"])
        self.assertIn(["nmcli", "connection", "delete", "wifi-new"], calls[add_at:])
        self.assertNotIn(["nmcli", "connection", "delete", "wifi"], calls)

    def test_finish_setup_sets_finished(self):
        mod = load_daemon()
        core = self._core(mod)
        # provisioned: `nmcli -t -f TYPE connection show` lists a wifi profile
        core.run = lambda *a, **k: mock.Mock(returncode=0, stdout="802-11-wireless\n", stderr="")
        with tempfile.TemporaryDirectory() as d:
            marker = os.path.join(d, "setup.json")
            with mock.patch.object(mod, "SETUP_CONF_PATH", marker):
                self.assertFalse(mod.setup_state()["done"], "a fresh Q")
                r = core.handle("finishSetup", {})
                # the app's setup ends the Q's freshness: no local wizard
                st = mod.setup_state()
        self.assertTrue(r["done"])
        self.assertTrue(core.finished)
        self.assertEqual((st["done"], st["via"]), (True, "app"))
        self.assertTrue(st["at"])

    def test_finish_setup_survives_an_unwritable_marker(self):
        mod = load_daemon()
        core = self._core(mod)
        core.run = lambda *a, **k: mock.Mock(returncode=0, stdout="802-11-wireless\n", stderr="")
        with mock.patch.object(mod, "mark_setup_done", side_effect=OSError("read-only")):
            self.assertTrue(core.handle("finishSetup", {})["done"])
        self.assertTrue(core.finished)

    def test_finish_setup_refused_before_wifi_joined(self):
        # REGRESSION (live 2026-07-15): the app reached finishSetup with no wifi
        # profile. `finished` makes us exit 0, so Restart=on-failure does NOT
        # restart us and nothing re-arms setup mode until a reboot -> the device
        # is stranded off-network with the wizard gone.
        mod = load_daemon()
        core = self._core(mod)
        core.run = lambda *a, **k: mock.Mock(returncode=0, stdout="", stderr="")
        with self.assertRaises(mod.Err) as cm:
            core.handle("finishSetup", {})
        self.assertEqual(cm.exception.code, "bad_request")
        self.assertFalse(core.finished)

    def test_unknown_method(self):
        mod = load_daemon()
        core = self._core(mod)
        with self.assertRaises(mod.Err) as cm:
            core.handle("nonsense", {})
        self.assertEqual(cm.exception.code, "unknown_method")


class TestFraming(unittest.TestCase):
    def _core(self, mod):
        core = mod.SetupCore(run=mock.Mock(), led=mock.Mock(), bt_mac="F8:8F:CA:20:49:E5")
        return core

    def test_ok_response(self):
        mod = load_daemon()
        core = self._core(mod)
        resp = mod.handle_line(core, '{"id": 3, "method": "confirmColor"}')
        obj = json.loads(resp)
        self.assertEqual(obj, {"id": 3, "ok": True, "result": {"rgb": [0, 183, 255]}})

    def test_error_response(self):
        mod = load_daemon()
        core = self._core(mod)
        resp = mod.handle_line(core, '{"id": 4, "method": "nonsense"}')
        obj = json.loads(resp)
        self.assertFalse(obj["ok"])
        self.assertEqual(obj["error"]["code"], "unknown_method")

    def test_fire_and_forget_no_response(self):
        mod = load_daemon()
        core = self._core(mod)
        self.assertIsNone(mod.handle_line(core, '{"method": "confirmColor"}'))

    def test_garbage_line_ignored(self):
        mod = load_daemon()
        core = self._core(mod)
        self.assertIsNone(mod.handle_line(core, "{not json"))

    def test_valid_json_non_object_ignored(self):
        mod = load_daemon()
        core = self._core(mod)
        # Valid JSON but not an object should be ignored, not raise AttributeError
        self.assertIsNone(mod.handle_line(core, "42"))
        self.assertIsNone(mod.handle_line(core, "null"))
        self.assertIsNone(mod.handle_line(core, '"x"'))
        self.assertIsNone(mod.handle_line(core, "[1, 2]"))


if __name__ == "__main__":
    unittest.main()


class TestBtAdapterMac(unittest.TestCase):
    def _fake_dbus(self, address):
        fake = mock.MagicMock()
        fake.Interface.return_value.Get.return_value = address
        return fake

    def test_dbus_fallback_when_sysfs_absent(self):
        # mainline kernels have no /sys/class/bluetooth/hci0/address ->
        # the BlueZ Adapter1.Address D-Bus fallback must kick in, uppercased
        mod = load_daemon()
        with (
            mock.patch("builtins.open", side_effect=OSError),
            mock.patch.dict("sys.modules", {"dbus": self._fake_dbus("f8:8f:ca:20:49:e5")}),
        ):
            self.assertEqual(mod.bt_adapter_mac(), "F8:8F:CA:20:49:E5")

    def test_no_sysfs_no_dbus_degrades_to_empty(self):
        mod = load_daemon()
        broken = mock.MagicMock()
        broken.SystemBus.side_effect = RuntimeError("no bus")
        with mock.patch("builtins.open", side_effect=OSError), mock.patch.dict("sys.modules", {"dbus": broken}):
            self.assertEqual(mod.bt_adapter_mac(), "")


class TestSetNameThroughSymlink(unittest.TestCase):
    """Device r103 makes /etc/nexusq/device.json a symlink into the persist
    store. setName must write THROUGH it: replacing the link with a regular
    file "works" until the next flash, which then loses the name again."""

    def setUp(self):
        self.mod = load_daemon()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.target = os.path.join(self.tmp.name, "persist", "identity", "device.json")
        self.link = os.path.join(self.tmp.name, "etc-nexusq", "device.json")
        os.makedirs(os.path.dirname(self.link))
        os.symlink(self.target, self.link)
        self.mod.IDENTITY_PATH = self.link

    def _core(self):
        run = mock.Mock(return_value=mock.Mock(returncode=0, stdout="", stderr=""))
        return self.mod.SetupCore(run=run, led=mock.Mock(), bt_mac="F8:8F:CA:20:49:E5")

    def test_dangling_link_gets_target_and_survives(self):
        core = self._core()
        core.handle("setName", {"name": "Šumperák", "room": "cottage"})
        self.assertTrue(os.path.islink(self.link), "the link was replaced")
        with open(self.target) as f:
            self.assertEqual(json.load(f), {"name": "Šumperák", "room": "cottage"})
        self.assertEqual(sorted(os.listdir(os.path.dirname(self.target))), ["device.json"])

    def test_plain_file_still_works(self):
        plain = os.path.join(self.tmp.name, "plain.json")
        self.mod.IDENTITY_PATH = plain
        self._core().handle("setName", {"name": "Q"})
        self.assertFalse(os.path.islink(plain))
        with open(plain) as f:
            self.assertEqual(json.load(f)["name"], "Q")
