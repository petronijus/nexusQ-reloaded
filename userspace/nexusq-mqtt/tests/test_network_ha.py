"""The Wi-Fi and Bluetooth switches in Home Assistant (nexusq-mqtt r20).

HA gets two config switches that call the app's own bridge methods
(setWifiEnabled / setBluetoothEnabled), so the bridge's rules hold there too:
Wi-Fi off without the cable is refused, and HA then shows the truth, not the
wish. The picture comes from getNetwork once per bridge connection (it is not
in getState) and then from the networkChanged broadcasts.
"""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_ring_ha import MOD, NODE, PREFIX, DISC  # noqa: E402


def snap(wifi=True, bt=True, lan=True, fallback=False):
    return {
        "wifi": {"enabled": wifi, "wanted": wifi, "fallback": fallback, "ssid": "Home" if wifi else None},
        "ethernet": {"link": lan, "ip": "192.168.20.227" if lan else None, "lan": lan},
        "bluetooth": {"enabled": bt, "wanted": bt, "available": True},
    }


class Bridge:
    def __init__(self):
        self.state = snap()
        self.calls = []

    def call(self, method, params, timeout=5):
        self.calls.append((method, params))
        if method == "getNetwork":
            return self.state
        if method == "setWifiEnabled":
            if not params["enabled"] and not self.state["ethernet"]["lan"]:
                raise MOD.ControlError("conflict", "connect the cable first")
            self.state["wifi"]["enabled"] = params["enabled"]
            return self.state
        if method == "setBluetoothEnabled":
            self.state["bluetooth"]["enabled"] = params["enabled"]
            return self.state
        raise AssertionError(method)


class Base(unittest.TestCase):
    def setUp(self):
        self.bridge = Bridge()
        self.out = []
        self.link = MOD.NetworkLink(
            NODE, "Obývák", PREFIX, DISC, lambda t, p, r: self.out.append((t, p, r)), call=self.bridge.call
        )
        self.topics = MOD.network_topics(PREFIX, NODE)

    def run_queue(self):
        while self.link._queue:
            kind, payload = self.link._queue.pop(0)
            self.link.execute(kind, payload)

    def last_state(self):
        states = [json.loads(p) for t, p, _ in self.out if t == self.topics["state"]]
        return states[-1] if states else None


class TestCommands(unittest.TestCase):
    def test_switches(self):
        self.assertEqual(MOD.network_commands("wifi", b"OFF"), [("setWifiEnabled", {"enabled": False})])
        self.assertEqual(MOD.network_commands("bluetooth", "ON"), [("setBluetoothEnabled", {"enabled": True})])
        for bad in (b"", b"on", b"1", b"\xff"):
            self.assertEqual(MOD.network_commands("wifi", bad), [])
        self.assertEqual(MOD.network_commands("ethernet", b"OFF"), [])


class TestDiscovery(unittest.TestCase):
    def test_two_config_switches(self):
        cfgs = dict(MOD.network_discovery_configs(NODE, "Obývák", PREFIX))
        wifi = cfgs[f"switch/{NODE}/wifi/config"]
        bt = cfgs[f"switch/{NODE}/bluetooth/config"]
        self.assertEqual(wifi["command_topic"], MOD.network_topics(PREFIX, NODE)["wifi"])
        self.assertEqual(bt["unique_id"], f"{NODE}_bluetooth")
        self.assertEqual(wifi["entity_category"], "config")
        self.assertEqual(len(cfgs), 2)


class TestLink(Base):
    def test_a_bridge_connection_fetches_the_picture_off_the_feed_thread(self):
        self.link.set_state({"volume": 10})
        self.assertEqual(self.bridge.calls, [])  # not on the feed thread
        self.run_queue()
        self.assertEqual(self.bridge.calls, [("getNetwork", {})])
        self.assertEqual(self.last_state()["wifi"], True)
        self.assertIn((self.topics["available"], "online", True), self.out)

    def test_events_follow(self):
        self.assertTrue(self.link.apply_event("networkChanged", snap(wifi=True, fallback=True)))
        self.assertTrue(self.last_state()["wifi_fallback"])
        self.assertFalse(self.link.apply_event("networkChanged", snap(wifi=True, fallback=True)))
        self.assertFalse(self.link.apply_event("volumeChanged", {"volume": 3}))

    def test_wifi_off_from_ha(self):
        self.link.set_state({})
        self.assertTrue(self.link.submit(self.topics["wifi"], b"OFF"))
        self.run_queue()
        self.assertIn(("setWifiEnabled", {"enabled": False}), self.bridge.calls)
        self.assertFalse(self.last_state()["wifi"])

    def test_a_refused_off_shows_the_truth(self):
        self.bridge.state = snap(lan=False)
        self.link.set_state({})
        self.run_queue()
        self.out.clear()
        self.link.submit(self.topics["wifi"], b"OFF")
        self.run_queue()
        self.assertTrue(self.last_state()["wifi"])  # republished: still on

    def test_bridge_down_and_reconnect(self):
        self.link.set_state({})
        self.run_queue()
        self.link.bridge_down()
        self.assertEqual(self.out[-1], (self.topics["available"], "offline", True))
        self.out.clear()
        self.link.on_mqtt_connect()
        self.assertEqual(self.out[-1], (self.topics["available"], "offline", True))
        self.assertEqual(sum(1 for t, *_ in self.out if t.endswith("/config")), 2)

    def test_foreign_topics_are_not_taken(self):
        self.assertFalse(self.link.submit(f"{PREFIX}/{NODE}/volume/set", b"5"))

    def test_routed_by_the_main_router(self):
        self.assertIn(self.topics["bluetooth"], self.link.command_topics())


if __name__ == "__main__":
    unittest.main()
