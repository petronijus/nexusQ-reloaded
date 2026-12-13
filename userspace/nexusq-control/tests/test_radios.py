"""Settings > Network: the Wi-Fi and Bluetooth switches (control r80).

Pinned: the wish survives in radios.json, and a failed write leaves it as it
was; Wi-Fi off is refused unless the cable carries the home network
(otherwise the Q would be cut off); it goes off only after the reply has left,
and not at all when the wish turned back on meanwhile; the guard holds Wi-Fi
to the wish both ways, brings it back when the cable has not carried the home
network for RADIO_FALLBACK_S, and takes it off again once the cable has been
back for RADIO_ETH_BACK_S; a new bluetoothd powering the adapter (it does at
every start) is undone, an open Bluetooth setup is not; a tick reads files
only (fleet review 2026-12-13).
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


def load_daemon():
    spec = importlib.util.spec_from_loader(
        "nexusq_control_radios", importlib.machinery.SourceFileLoader("nexusq_control_radios", DAEMON)
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


MOD = load_daemon()

ROUTE_HEAD = "Iface\tDestination\tGateway \tFlags\tRefCnt\tUse\tMetric\tMask\t\tMTU\tWindow\tIRTT\n"


class Q:
    """The Q's radios and cable, as the commands and files see them."""

    def __init__(self):
        self.radio = True
        self.bt = True
        self.adapter = True
        self.bt_pid = "492"
        self.setup = False
        self.wlan = True  # the interface exists
        self.wlan_reset = False  # wlan0 down while the radio stays on
        self.hci_ino = 4711
        self.link = True
        self.eth_default = True
        self.wifi_default = False
        self.calls = []
        self.t = 0.0

    def cmd(self, *args, timeout=10):
        self.calls.append(args)
        if args[:4] == ("nmcli", "-t", "-f", "WIFI"):
            return 0, "enabled\n" if self.radio else "disabled\n"
        if args[:3] == ("nmcli", "radio", "wifi"):
            self.radio = args[3] == "on"
            return 0, ""
        if args[:4] == ("nmcli", "-t", "-f", "IN-USE,SIGNAL,SSID"):
            return 0, "*:71:Home\\:Net\n :40:Other\n" if self.radio else ""
        if args[:5] == ("ip", "-4", "-o", "addr", "show"):
            if args[5] == "wlan0" and self.radio:
                return 0, "3: wlan0    inet 192.168.20.246/24 brd ...\n"
            if args[5] == "eth0" and self.link:
                return 0, "2: eth0    inet 192.168.20.227/24 brd ...\n"
            return 0, ""
        if args[0] == "busctl":
            if not self.adapter:
                return 1, ""
            if args[1] == "get-property":
                return 0, "b true\n" if self.bt else "b false\n"
            if args[1] == "set-property":
                self.bt = args[-1] == "true"
                return 0, ""
        raise AssertionError(f"unexpected command {args}")

    def read(self, path):
        if path == MOD.WLAN_FLAGS:
            if not self.wlan:
                return None
            return "0x1003\n" if self.radio and not self.wlan_reset else "0x1002\n"
        if path == MOD.BLUETOOTHD_PROCS:
            return self.bt_pid + "\n" if self.bt_pid else ""
        if path == MOD.SETUPD_PROCS:
            return "777\n" if self.setup else None
        if path == MOD.SETUP_FORCE_FLAG:
            return None
        if path == "/sys/class/net/eth0/carrier":
            return "1\n" if self.link else "0\n"
        if path == "/proc/net/route":
            rows = ROUTE_HEAD
            if self.link and self.eth_default:
                rows += "eth0\t00000000\t0114A8C0\t0003\t0\t0\t100\t00000000\t0\t0\t0\n"
            if self.wifi_default and self.radio:
                rows += "wlan0\t00000000\t0114A8C0\t0003\t0\t0\t600\t00000000\t0\t0\t0\n"
            rows += "wlan0\t0014A8C0\t00000000\t0001\t0\t0\t600\t00FFFFFF\t0\t0\t0\n"
            return rows
        return None


class NowTimer:
    def __init__(self, delay, fn, args=()):
        self.fn, self.args, self.daemon = fn, args, False
        self.cancelled = False

    def start(self):
        self.fn(*self.args)

    def cancel(self):
        self.cancelled = True


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = os.path.join(self.tmp.name, "radios.json")
        self.q = Q()
        self.changes = []
        p = mock.patch.object(MOD, "log")
        p.start()
        self.addCleanup(p.stop)

    def radios(self):
        return MOD.Radios(
            path=self.path,
            cmd=self.q.cmd,
            read=self.q.read,
            clock=lambda: self.q.t,
            on_change=self.changes.append,
            timer=NowTimer,
            ino=lambda path: self.q.hci_ino,
        )


class TestWish(Base):
    def test_both_on_without_a_file(self):
        self.assertEqual(self.radios().wish, {"wifi": True, "bluetooth": True})

    def test_the_wish_is_kept(self):
        r = self.radios()
        r.set_wifi(False)
        r.set_bluetooth(False)
        with open(self.path) as f:
            self.assertEqual(json.load(f), {"wifi": False, "bluetooth": False})
        self.assertEqual(self.radios().wish, {"wifi": False, "bluetooth": False})

    def test_a_bad_value_is_refused(self):
        r = self.radios()
        for bad in (None, 0, "off"):
            with self.assertRaises(MOD.Err) as cm:
                r.set_wifi(bad)
            self.assertEqual(cm.exception.code, "bad_request")
            with self.assertRaises(MOD.Err):
                r.set_bluetooth(bad)


class TestWifiSwitch(Base):
    def test_off_is_refused_without_the_cable(self):
        self.q.link = False
        r = self.radios()
        with self.assertRaises(MOD.Err) as cm:
            r.set_wifi(False)
        self.assertEqual(cm.exception.code, "conflict")
        self.assertTrue(self.q.radio)
        self.assertTrue(r.wish["wifi"])

    def test_off_is_refused_on_eth_direct(self):
        self.q.eth_default = False  # a cable to one PC: no default route
        with self.assertRaises(MOD.Err):
            self.radios().set_wifi(False)
        self.assertTrue(self.q.radio)

    def test_off_with_the_cable(self):
        r = self.radios()
        snap = r.set_wifi(False)
        self.assertFalse(self.q.radio)
        self.assertFalse(snap["wifi"]["enabled"])
        self.assertFalse(snap["wifi"]["wanted"])

    def test_off_waits_for_the_reply(self):
        started = []

        class LaterTimer(NowTimer):
            def start(self):
                started.append(self)

        r = MOD.Radios(path=self.path, cmd=self.q.cmd, read=self.q.read, timer=LaterTimer)
        snap = r.set_wifi(False)
        self.assertTrue(self.q.radio)  # still on while the reply is sent
        self.assertFalse(snap["wifi"]["enabled"])
        started[0].fn(*started[0].args)
        self.assertFalse(self.q.radio)

    def test_on(self):
        r = self.radios()
        r.set_wifi(False)
        snap = r.set_wifi(True)
        self.assertTrue(self.q.radio)
        self.assertEqual(snap["wifi"]["ssid"], "Home:Net")
        self.assertEqual(snap["wifi"]["signal"], 71)
        self.assertEqual(snap["ethernet"], {"link": True, "ip": "192.168.20.227", "lan": True})


class TestGuard(Base):
    def test_wifi_comes_back_when_the_cable_stops(self):
        r = self.radios()
        r.set_wifi(False)
        self.q.link = False  # switch port dead
        self.assertFalse(r.check())
        self.q.t = MOD.RADIO_FALLBACK_S - 1
        self.assertFalse(r.check())
        self.assertFalse(self.q.radio)
        self.q.t = MOD.RADIO_FALLBACK_S
        self.assertTrue(r.check())
        self.assertTrue(self.q.radio)
        self.assertTrue(r.snapshot()["wifi"]["fallback"])
        self.assertFalse(r.wish["wifi"])  # the wish stays

    def test_off_again_once_the_cable_is_back(self):
        r = self.radios()
        r.set_wifi(False)
        self.q.link = False
        r.check()
        self.q.t = MOD.RADIO_FALLBACK_S
        r.check()
        self.q.link = True
        self.q.t += 1
        self.assertFalse(r.check())
        self.assertTrue(self.q.radio)  # not on a cable that may flap
        self.q.t += MOD.RADIO_ETH_BACK_S
        self.assertTrue(r.check())
        self.assertFalse(self.q.radio)
        self.assertFalse(r.snapshot()["wifi"]["fallback"])

    def test_a_short_cable_drop_changes_nothing(self):
        r = self.radios()
        r.set_wifi(False)
        self.q.link = False
        r.check()
        self.q.t = 60
        self.q.link = True
        r.check()
        self.q.link = False
        self.q.t = 60 + MOD.RADIO_FALLBACK_S - 1  # down again, the clock restarted
        r.check()
        self.assertFalse(self.q.radio)

    def test_the_wish_is_applied_at_start(self):
        with open(self.path, "w") as f:
            json.dump({"wifi": False, "bluetooth": False}, f)
        r = self.radios()  # Wi-Fi and the adapter came up on, as after a boot
        self.assertTrue(r.check())
        self.assertFalse(self.q.radio)
        self.assertFalse(self.q.bt)

    def test_bluetoothd_powering_the_adapter_is_undone(self):
        r = self.radios()
        r.set_bluetooth(False)
        self.q.bt = True  # bluetoothd restarted (an upgrade)
        self.assertTrue(r.check())
        self.assertFalse(self.q.bt)

    def test_nothing_is_polled_while_both_are_on(self):
        r = self.radios()
        self.q.calls.clear()
        self.assertFalse(r.check())
        self.assertEqual(self.q.calls, [])

    def test_the_loop_ticks_slowly_while_both_are_on(self):
        r = self.radios()
        waits = []

        class Stop(Exception):
            pass

        def wait(timeout):
            waits.append(timeout)
            raise Stop

        r._wake = mock.Mock(wait=wait)
        with self.assertRaises(Stop):
            r.run()
        self.assertEqual(waits, [MOD.RADIO_IDLE_CHECK_S])
        r.wish["bluetooth"] = False
        waits.clear()
        with self.assertRaises(Stop):
            r.run()
        self.assertEqual(waits, [MOD.RADIO_CHECK_S])

    def test_wifi_switched_off_behind_the_wish_comes_back(self):
        r = self.radios()
        self.q.radio = False  # `nmcli radio wifi off` over ssh, or an old bridge
        self.assertTrue(r.check())
        self.assertTrue(self.q.radio)

    def test_a_driver_reset_is_not_mistaken_for_off(self):
        r = self.radios()
        for state in ("wlan", "wlan_reset"):
            with self.subTest(state=state):
                # the watchdog: wlan0 taken down, then brcmfmac reloaded
                setattr(self.q, state, state == "wlan_reset")
                self.q.calls.clear()
                self.assertFalse(r.check())
                self.assertNotIn(("nmcli", "radio", "wifi", "on"), self.q.calls)
                self.q.wlan, self.q.wlan_reset = True, False

    def test_a_tick_spawns_nothing(self):
        r = self.radios()
        r.set_wifi(False)
        r.set_bluetooth(False)
        r.check()
        self.q.calls.clear()
        for _ in range(3):
            self.q.t += MOD.RADIO_CHECK_S
            r.check()
        self.assertEqual(self.q.calls, [])

    def test_bluetoothd_restart_is_undone_only_then(self):
        r = self.radios()
        r.set_bluetooth(False)
        r.check()
        self.q.bt = True
        self.q.calls.clear()
        self.assertFalse(r.check())  # same bluetoothd: not asked
        self.assertEqual(self.q.calls, [])
        self.q.bt_pid = "981"  # restarted, and powered the adapter
        self.assertTrue(r.check())
        self.assertFalse(self.q.bt)

    def test_a_chip_reset_powering_hci0_is_undone(self):
        r = self.radios()
        r.set_bluetooth(False)
        r.check()
        self.q.bt = True
        self.q.hci_ino = 4712  # hci0 re-added, same bluetoothd
        self.assertTrue(r.check())
        self.assertFalse(self.q.bt)

    def test_fallback_does_not_repeat_while_wlan0_is_away(self):
        r = self.radios()
        r.set_wifi(False)
        self.q.link = False
        r.check()
        self.q.t = MOD.RADIO_FALLBACK_S
        self.assertTrue(r.check())
        self.q.wlan = False  # the watchdog resetting the chip
        self.q.calls.clear()
        for _ in range(6):
            self.q.t += MOD.RADIO_CHECK_S
            self.assertFalse(r.check())
        self.assertNotIn(("nmcli", "radio", "wifi", "on"), self.q.calls)

    def test_an_open_bluetooth_setup_keeps_the_adapter(self):
        r = self.radios()
        r.set_bluetooth(False)
        self.q.setup = True  # startSetupMode: nexusq-setupd powers the adapter
        self.q.bt = True
        self.assertFalse(r.check())
        self.assertTrue(self.q.bt)
        self.q.setup = False  # the setup is over
        self.assertTrue(r.check())
        self.assertFalse(self.q.bt)

    def test_bluetooth_off_during_a_setup_waits_for_it(self):
        self.q.setup = True
        r = self.radios()
        r.set_bluetooth(False)
        self.assertTrue(self.q.bt)
        self.assertFalse(r.wish["bluetooth"])


class TestRaces(Base):
    def later(self):
        started = []

        class LaterTimer(NowTimer):
            def start(self):
                started.append(self)

        r = MOD.Radios(
            path=self.path,
            cmd=self.q.cmd,
            read=self.q.read,
            clock=lambda: self.q.t,
            timer=LaterTimer,
            ino=lambda path: self.q.hci_ino,
        )
        return r, started

    def test_off_then_on_before_the_delay_keeps_wifi(self):
        r, started = self.later()
        r.set_wifi(False)
        r.set_wifi(True)
        self.assertTrue(started[0].cancelled)
        started[0].fn(*started[0].args)  # a timer already past cancel() still runs
        self.assertTrue(self.q.radio)
        self.assertTrue(r.wish["wifi"])

    def test_the_guard_leaves_a_pending_off_to_the_timer(self):
        r, started = self.later()
        r.set_wifi(False)
        r.check()  # the wake right after the request
        self.assertTrue(self.q.radio)  # the reply can still leave
        started[0].fn(*started[0].args)
        self.assertFalse(self.q.radio)

    def test_the_delayed_off_stays_when_the_cable_went(self):
        r, started = self.later()
        r.set_wifi(False)
        self.q.link = False
        started[0].fn(*started[0].args)
        self.assertTrue(self.q.radio)

    def test_an_older_delayed_off_does_not_clear_the_newer(self):
        r, started = self.later()
        r.set_wifi(False)
        r.set_wifi(True)
        r.set_wifi(False)  # the second off arms a new timer
        started[0].fn(*started[0].args)  # the first, late, gets the lock now
        r.check()  # the guard must still leave Wi-Fi to the second timer
        self.assertTrue(self.q.radio)
        started[1].fn(*started[1].args)
        self.assertFalse(self.q.radio)

    def test_a_failed_write_keeps_the_wish(self):
        r = self.radios()
        with mock.patch.object(MOD, "write_json_through", side_effect=OSError("read-only")):
            with self.assertRaises(MOD.Err):
                r.set_wifi(False)
            with self.assertRaises(MOD.Err):
                r.set_bluetooth(False)
        self.assertEqual(r.wish, {"wifi": True, "bluetooth": True})
        self.assertTrue(self.q.radio)
        self.assertTrue(self.q.bt)


class TestBluetoothSwitch(Base):
    def test_off_and_on(self):
        r = self.radios()
        self.assertFalse(r.set_bluetooth(False)["bluetooth"]["enabled"])
        self.assertFalse(self.q.bt)
        self.assertTrue(r.set_bluetooth(True)["bluetooth"]["enabled"])

    def test_no_adapter(self):
        self.q.adapter = False
        r = self.radios()
        with self.assertRaises(MOD.Err) as cm:
            r.set_bluetooth(False)
        self.assertEqual(cm.exception.code, "unavailable")
        self.assertFalse(r.snapshot()["bluetooth"]["available"])


class TestBridgeMethods(Base):
    def test_methods_and_events(self):
        b = mock.Mock()
        b.radios = self.radios()
        handle = MOD.Bridge.handle.__get__(b)
        snap, events = handle("getNetwork", None)
        self.assertTrue(snap["wifi"]["enabled"])
        self.assertEqual(events, [])
        snap, events = handle("setWifiEnabled", {"enabled": False})
        self.assertEqual(events, [("networkChanged", snap)])
        snap, events = handle("setBluetoothEnabled", {"enabled": False})
        self.assertFalse(snap["bluetooth"]["enabled"])
        self.assertEqual(events[0][0], "networkChanged")


if __name__ == "__main__":
    unittest.main()
