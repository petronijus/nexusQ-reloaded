import importlib.util
import importlib.machinery
import json
import os
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
DAEMON = os.path.join(HERE, "..", "nexusq-nfc-send")


def load_daemon():
    spec = importlib.util.spec_from_loader("nq_nfc", importlib.machinery.SourceFileLoader("nq_nfc", DAEMON))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestReadBtMac(unittest.TestCase):
    def test_bluetoothctl_fallback_when_sysfs_absent(self):
        # mainline kernels have no /sys/class/bluetooth/hci0/address ->
        # parse `bluetoothctl show`, uppercased
        mod = load_daemon()
        out = "Controller f8:8f:ca:20:49:e5 (public)\n\tName: Google Nexus Q\n"
        with (
            mock.patch("builtins.open", side_effect=OSError),
            mock.patch.object(mod.subprocess, "run", return_value=mock.Mock(returncode=0, stdout=out)),
        ):
            self.assertEqual(mod._read_bt_mac(), "F8:8F:CA:20:49:E5")

    def test_no_sysfs_no_bluetoothctl_degrades_to_empty(self):
        mod = load_daemon()
        with (
            mock.patch("builtins.open", side_effect=OSError),
            mock.patch.object(mod.subprocess, "run", side_effect=OSError),
        ):
            self.assertEqual(mod._read_bt_mac(), "")


class TestPayload(unittest.TestCase):
    def test_provisioned_with_ip(self):
        mod = load_daemon()

        def run(args, **kw):
            if "IP4.ADDRESS" in args:
                return mock.Mock(returncode=0, stdout="192.168.20.195/24\n")
            return mock.Mock(returncode=0, stdout="802-11-wireless\n")

        raw = mod.build_payload(run=run, gethostname=lambda: "steelhead", read_bt_mac=lambda: "F8:8F:CA:20:49:E5")
        obj = json.loads(raw.decode())
        self.assertEqual(
            obj, {"v": 1, "bt": "F8:8F:CA:20:49:E5", "host": "steelhead", "ip": "192.168.20.195", "prov": True}
        )
        self.assertLessEqual(len(raw), 250)

    def test_unprovisioned_no_ip(self):
        mod = load_daemon()

        def run(args, **kw):
            return mock.Mock(returncode=0, stdout="")

        obj = json.loads(
            mod.build_payload(
                run=run, gethostname=lambda: "steelhead", read_bt_mac=lambda: "F8:8F:CA:20:49:E5"
            ).decode()
        )
        self.assertIsNone(obj["ip"])
        self.assertFalse(obj["prov"])

    def test_ethernet_only_after_setup(self):
        # GitHub #11: Wi-Fi off, on a cable. The tag must hand the app the eth0
        # address, and a Q whose setup finished is set up without a Wi-Fi profile.
        mod = load_daemon()

        def run(args, **kw):
            if "IP4.ADDRESS" in args:
                out = "192.168.1.50/24\n" if args[-1] == "eth0" else ""
                return mock.Mock(returncode=0, stdout=out)
            if args[:2] == ["ip", "-4"]:
                return mock.Mock(returncode=0, stdout="default via 192.168.1.1 dev eth0\n")
            return mock.Mock(returncode=0, stdout="802-3-ethernet\n")

        obj = json.loads(
            mod.build_payload(
                run=run, gethostname=lambda: "steelhead", read_bt_mac=lambda: "F8", setup_done=lambda: True
            ).decode()
        )
        self.assertEqual(obj["ip"], "192.168.1.50")
        self.assertTrue(obj["prov"])

    def test_eth_direct_is_not_the_lan(self):
        # eth-direct (10.42.0.2, a cable to one PC, never-default) is no address
        # for a phone, and a Q set up on Ethernet that is now only on that cable
        # has no home network: the tap must lead to the Bluetooth setup.
        mod = load_daemon()

        def run(args, **kw):
            if "IP4.ADDRESS" in args:
                return mock.Mock(returncode=0, stdout="10.42.0.2/24\n" if args[-1] == "eth0" else "")
            if args[:2] == ["ip", "-4"]:
                return mock.Mock(returncode=0, stdout="")
            return mock.Mock(returncode=0, stdout="802-3-ethernet\n")

        obj = json.loads(
            mod.build_payload(
                run=run, gethostname=lambda: "s", read_bt_mac=lambda: "", setup_done=lambda: True
            ).decode()
        )
        self.assertIsNone(obj["ip"])
        self.assertFalse(obj["prov"])

    def test_done_but_cable_pulled_goes_to_setup(self):
        # Set up on Ethernet, no Wi-Fi profile, cable gone: setupd opens the
        # Bluetooth window (nexusq-setup-needed), so the tap must send prov=false.
        mod = load_daemon()

        def run(args, **kw):
            if "IP4.ADDRESS" in args or args[:2] == ["ip", "-4"]:
                return mock.Mock(returncode=0, stdout="")
            return mock.Mock(returncode=0, stdout="802-3-ethernet\n")

        obj = json.loads(
            mod.build_payload(
                run=run, gethostname=lambda: "s", read_bt_mac=lambda: "", setup_done=lambda: True
            ).decode()
        )
        self.assertFalse(obj["prov"])

    def test_wifi_address_comes_first(self):
        mod = load_daemon()

        def run(args, **kw):
            if "IP4.ADDRESS" in args:
                return mock.Mock(returncode=0, stdout={"wlan0": "192.168.20.246/24\n"}.get(args[-1], "10.0.0.9/24\n"))
            return mock.Mock(returncode=0, stdout="802-11-wireless\n802-3-ethernet\n")

        obj = json.loads(mod.build_payload(run=run, gethostname=lambda: "s", read_bt_mac=lambda: "").decode())
        self.assertEqual(obj["ip"], "192.168.20.246")

    def test_fresh_on_a_cable_still_goes_to_setup(self):
        # No Wi-Fi profile and setup never finished: the app runs the setup
        # wizard over Bluetooth, address or not.
        mod = load_daemon()

        def run(args, **kw):
            if "IP4.ADDRESS" in args:
                return mock.Mock(returncode=0, stdout="192.168.1.50/24\n" if args[-1] == "eth0" else "")
            return mock.Mock(returncode=0, stdout="802-3-ethernet\n")

        obj = json.loads(
            mod.build_payload(
                run=run, gethostname=lambda: "s", read_bt_mac=lambda: "", setup_done=lambda: False
            ).decode()
        )
        self.assertFalse(obj["prov"])

    def test_resilient_to_failures(self):
        mod = load_daemon()

        def run(args, **kw):
            raise OSError("no nmcli")

        obj = json.loads(mod.build_payload(run=run, gethostname=lambda: "steelhead", read_bt_mac=lambda: "").decode())
        self.assertEqual(obj["v"], 1)  # still a valid payload


if __name__ == "__main__":
    unittest.main()
