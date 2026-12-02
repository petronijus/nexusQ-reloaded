"""The local wizard's privileged half (PROTOCOL §17, GitHub issue #10).

`nexusq-setup` runs as whoever sits at the Q's keyboard and asks this bridge,
on loopback, to join Wi-Fi and to record that the setup is done. Pinned here:
LAN clients are refused, the Wi-Fi work is nexusq-setupd's own SetupCore (the
real file, loaded the way the device loads it), the marker is written for
console/desktop/terminal only, and a Q set up by the app before the marker
existed is recorded as set up instead of greeting its owner with a first-run
wizard.
"""

import importlib.machinery
import importlib.util
import json
import os
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
DAEMON = os.path.join(HERE, "..", "nexusq-control")
SETUPD = os.path.join(HERE, "..", "..", "nexusq-setupd", "nexusq-setupd")


def load_daemon():
    spec = importlib.util.spec_from_loader(
        "nexusq_control_localsetup", importlib.machinery.SourceFileLoader("nexusq_control_localsetup", DAEMON)
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


MOD = load_daemon()


def nm(stdout="", rc=0):
    return mock.Mock(returncode=rc, stdout=stdout, stderr="")


class TestLoopbackGate(unittest.TestCase):
    def test_lan_clients_are_refused(self):
        for m in MOD.LOCAL_SETUP_METHODS:
            with self.assertRaises(MOD.Err) as cm:
                MOD.gate_local_method(m, ("192.168.20.31", 50000))
            self.assertEqual(cm.exception.code, "forbidden")

    def test_loopback_is_served(self):
        for addr in (("127.0.0.1", 50000), ("::1", 50000, 0, 0)):
            MOD.gate_local_method("setWifi", addr)

    def test_other_methods_are_not_gated(self):
        MOD.gate_local_method("setVolume", ("192.168.20.31", 50000))


class _Local(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.marker = os.path.join(self.dir.name, "setup.json")
        self.sent = []
        self.ls = MOD.LocalSetup(path=SETUPD, send=self.sent.append, sleep=lambda s: None)
        m = self.ls.mod()
        p = mock.patch.object(m, "SETUP_CONF_PATH", self.marker)
        p.start()
        self.addCleanup(p.stop)
        self.core = m.SetupCore(run=mock.Mock(return_value=nm()), led=mock.Mock(), bt_mac="")
        self.ls._core = self.core
        p = mock.patch.object(MOD, "THEME_CONF_PATH", os.path.join(self.dir.name, "theme.json"))
        p.start()
        self.addCleanup(p.stop)

    def nmcli(self, wifi_profile, state="wlan0:disconnected\neth0:connected\n"):
        def run(args, timeout=60):
            if args[:5] == ["nmcli", "-t", "-f", "TYPE", "connection"]:
                return nm("802-11-wireless\n" if wifi_profile else "802-3-ethernet\n")
            if args[:4] == ["nmcli", "-t", "-f", "DEVICE,STATE"]:
                return nm(state)
            if args[:4] == ["nmcli", "-t", "-f", "TYPE,STATE"]:
                return nm("wifi:disconnected\nethernet:connected\nloopback:connected (externally)\n")
            return nm()

        self.core.run = run
        return run


class TestState(_Local):
    def test_a_fresh_q(self):
        self.nmcli(wifi_profile=False)
        st, ev = self.ls.handle("getSetupState", {})
        self.assertFalse(st["done"])
        self.assertFalse(st["wifiProvisioned"])
        self.assertIn("state", st["network"])
        self.assertTrue(st["network"]["ethernet"], "a Q on a cable is offered to keep it")
        self.assertFalse(os.path.exists(self.marker))

    def test_a_q_set_up_by_the_app_before_the_marker_is_migrated(self):
        self.nmcli(wifi_profile=True)
        st, _ = self.ls.handle("getSetupState", {})
        self.assertEqual((st["done"], st["via"]), (True, "migrated"))
        self.assertTrue(json.load(open(self.marker))["done"])

    def test_a_done_marker_is_kept(self):
        self.ls.mod().mark_setup_done("desktop")
        self.nmcli(wifi_profile=True)
        st, _ = self.ls.handle("getSetupState", {})
        self.assertEqual(st["via"], "desktop")


class TestFinish(_Local):
    def test_finish_records_the_path_and_greets_with_the_ring(self):
        st, ev = self.ls.handle("finishSetup", {"via": "console"})
        self.assertEqual((st["done"], st["via"]), (True, "console"))
        self.assertEqual(ev, [("setupStateChanged", st)])
        # the ring thread: green breathe, then back to auto (never themed)
        for _ in range(100):
            if len(self.sent) >= 2:
                break
            import time

            time.sleep(0.01)
        self.assertEqual(self.sent, [self.ls.mod().SUCCESS_CMD, "auto"])

    def test_finish_needs_no_wifi(self):
        # an Ethernet-only Q set up on the console: the Bluetooth rule (no
        # finish before Wi-Fi joined) does not apply to a local wizard
        self.nmcli(wifi_profile=False)
        st, _ = self.ls.handle("finishSetup", {"via": "terminal"})
        self.assertTrue(st["done"])

    def test_finish_refuses_a_made_up_path(self):
        for via in (None, "app", "migrated", "phone"):
            with self.assertRaises(MOD.Err) as cm:
                self.ls.handle("finishSetup", {"via": via})
            self.assertEqual(cm.exception.code, "bad_request")
        self.assertFalse(os.path.exists(self.marker))


class TestWifi(_Local):
    def test_set_wifi_goes_through_setupd_core_and_keeps_its_errors(self):
        with self.assertRaises(MOD.Err) as cm:
            self.ls.handle("setWifi", {"ssid": "Home", "security": "wpa-psk"})
        self.assertEqual(cm.exception.code, "bad_request")

    def test_set_wifi_joins(self):
        calls = []

        def run(args, timeout=60):
            calls.append(args)
            if args[:3] == ["nmcli", "-g", "IP4.ADDRESS"]:
                return nm("192.168.20.40/24\n")
            return nm()

        self.core.run = run
        r, _ = self.ls.handle("setWifi", {"ssid": "Home", "psk": "secret123", "extra": "dropped"})
        self.assertTrue(any(a[:3] == ["nmcli", "connection", "add"] for a in calls))
        self.assertTrue(any(a[:3] == ["nmcli", "connection", "up"] for a in calls))
        self.assertIsInstance(r, dict)

    def test_scan(self):
        self.core.run = lambda args, timeout=60: nm("Home:70:WPA2\n")
        r, _ = self.ls.handle("scanNetworks", {})
        self.assertEqual(r["networks"][0]["ssid"], "Home")


class TestMissingCore(unittest.TestCase):
    def test_no_setupd_is_unavailable_not_a_crash(self):
        ls = MOD.LocalSetup(path="/nonexistent/nexusq-setupd")
        with self.assertRaises(MOD.Err) as cm:
            ls.handle("getSetupState", {})
        self.assertEqual(cm.exception.code, "unavailable")


class TestOldSetupd(unittest.TestCase):
    def test_a_setupd_without_the_marker_api_is_unavailable(self):
        with tempfile.TemporaryDirectory() as d:
            old = os.path.join(d, "nexusq-setupd")
            with open(old, "w") as f:
                f.write("class SetupCore:\n    pass\n")  # an r8-era module: no marker helpers
            with self.assertRaises(MOD.Err) as cm:
                MOD.LocalSetup(path=old).handle("getSetupState", {})
        self.assertEqual(cm.exception.code, "unavailable")
        self.assertIn("too old", cm.exception.message)


class TestBridgeRoutesThem(unittest.TestCase):
    def test_handle_dispatches_to_local_setup(self):
        b = mock.Mock()
        b.local_setup.handle.return_value = ({"done": False}, [])
        r = MOD.Bridge.handle(b, "getSetupState", None)
        self.assertEqual(r, ({"done": False}, []))
        b.local_setup.handle.assert_called_once_with("getSetupState", {})


if __name__ == "__main__":
    unittest.main()
