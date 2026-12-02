"""The local setup wizard (GitHub issue #10): its bridge client, the step
model and the dialogue, driven by a scripted UI against a fake bridge."""

import json
import os
import socket
import sys
import tempfile
import threading
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from nexusq_setup import core, flow  # noqa: E402
from nexusq_setup.core import BridgeClient, BridgeError, Unreachable, Wizard  # noqa: E402
from nexusq_setup.flow import Back, Flow, Quit  # noqa: E402

CONTROL = os.path.join(HERE, "..", "..", "nexusq-control", "nexusq-control")


class FakeBridge:
    """The bridge as the wizard sees it: call(method, params) -> result."""

    def __init__(self, done=False, net=None, nets=None, fail=None):
        self.calls = []
        self.done = done
        self.net = net or {"state": "idle", "ethernet": True}
        self.nets = nets if nets is not None else [{"ssid": "Home", "signal": 70, "security": "wpa-psk"}]
        self.fail = fail or {}
        self.state = {"name": "Nexus Q", "theme": "blue", "volume": 30, "muted": False}
        self.mqtt = {"configured": False, "host": "", "port": 1883, "username": "", "prefix": "nexusq"}

    def close(self):
        pass

    def call(self, method, params=None, timeout=None):
        self.calls.append((method, params))
        if method in self.fail:
            err = self.fail[method]
            if isinstance(err, list):
                err = err.pop(0) if err else None
            if err is not None:
                raise err
        if method == "getSetupState":
            return {"done": self.done, "via": "app" if self.done else None, "network": self.net}
        if method == "getState":
            return dict(self.state)
        if method == "listOutputs":
            return {
                "outputs": [
                    {"id": "speaker", "label": "Speaker", "available": True},
                    {"id": "spdif", "label": "Optical", "available": True},
                    {"id": "hdmi", "label": "HDMI", "available": False},
                ],
                "active": "speaker",
            }
        if method == "getMqttStatus":
            return dict(self.mqtt)
        if method == "getNetworkState":
            return dict(self.net)
        if method == "scanNetworks":
            return {"networks": list(self.nets)}
        if method == "setWifi":
            self.net = {"state": "online", "ip": "192.168.20.40", "ethernet": self.net.get("ethernet", False)}
            return {"state": "online", "ip": "192.168.20.40"}
        if method == "setName":
            self.state["name"] = params["name"]
            return {"name": params["name"]}
        if method == "setTheme":
            self.state["theme"] = params["theme"]
            return {"theme": params["theme"]}
        if method == "setOutput":
            return {"output": params["output"]}
        if method == "setVolume":
            self.state["volume"] = params["volume"]
            return {"volume": params["volume"], "muted": False}
        if method == "setMqttConfig":
            self.mqtt = {
                "configured": True,
                "host": params["host"],
                "port": params["port"],
                "username": params.get("username", ""),
                "prefix": params["prefix"],
            }
            return dict(self.mqtt)
        if method == "finishSetup":
            self.done = True
            return {"done": True, "via": params["via"], "at": "2026-12-01T21:00:00+0100"}
        raise BridgeError("unknown_method", method)

    def sent(self, method):
        return [p for m, p in self.calls if m == method]


class ScriptedUI:
    """Answers the flow's questions from a script of (kind, answer) pairs.
    An answer that is Back/Quit (the class) is raised."""

    def __init__(self, script):
        self.script = list(script)
        self.seen = []

    def _next(self, kind, title, text):
        self.seen.append((kind, title, text))
        if not self.script:
            raise AssertionError(f"unexpected {kind}: {title!r} {text!r}")
        want, answer = self.script.pop(0)
        if want != kind:
            raise AssertionError(f"expected {want}, the flow asked {kind}: {title!r} {text!r}")
        if answer in (Back, Quit):
            raise answer()
        return answer

    def choose(self, title, text, options, default=0):
        a = self._next("choose", title, text)
        if isinstance(a, str):
            return options.index(a)
        return default if a is None else a

    def ask(self, title, text, default="", secret=False):
        a = self._next("ask", title, text)
        return default if a is None else a

    def level(self, title, text, value, lo, hi, step):
        a = self._next("level", title, text)
        return value if a is None else a

    def info(self, title, text):
        self._next("info", title, text)

    def busy(self, text, fn):
        return fn()


KEEP_ALL = [
    ("choose", "Keep the current connection"),
    ("ask", None),  # name
    ("choose", None),  # theme
    ("choose", None),  # output
    ("level", None),  # volume
    ("choose", 0),  # mqtt: skip / keep
]


class TestFreshSetup(unittest.TestCase):
    def test_fresh_on_ethernet_keeps_the_cable_and_finishes(self):
        b = FakeBridge()
        w = Wizard(b, "console").load()
        self.assertTrue(w.fresh)
        ui = ScriptedUI([("choose", "Start")] + KEEP_ALL + [("choose", "Finish setup"), ("info", None)])
        self.assertTrue(Flow(w, ui, env={}).run())
        self.assertEqual(b.sent("finishSetup"), [{"via": "console"}])
        self.assertEqual(b.sent("setWifi"), [])
        self.assertEqual(b.sent("setName"), [], "an unchanged name restarts nothing")
        self.assertEqual(b.sent("setOutput"), [])
        self.assertEqual(b.sent("setVolume"), [])
        self.assertEqual(b.sent("setMqttConfig"), [])

    def test_joining_wifi_and_changing_everything(self):
        b = FakeBridge(net={"state": "idle", "ethernet": False})
        w = Wizard(b, "desktop").load()
        ui = ScriptedUI(
            [
                ("choose", "Start"),
                ("choose", "Join a Wi-Fi network"),
                ("choose", 0),  # Home
                ("ask", "hunter22"),
                ("info", None),  # connected
                ("ask", "Living room"),
                ("choose", 1),  # warm
                ("choose", 1),  # optical
                ("level", 20),
                ("choose", "Set up a broker"),
                ("ask", "mqtt.home.arpa"),
                ("ask", "1883"),
                ("ask", ""),  # anonymous: no password question follows
                ("ask", "nexusq"),
                ("choose", "Finish setup"),
                ("info", None),
            ]
        )
        self.assertTrue(Flow(w, ui, env={}).run())
        self.assertEqual(b.sent("setWifi"), [{"ssid": "Home", "psk": "hunter22"}])
        self.assertEqual(b.sent("setName"), [{"name": "Living room"}])
        self.assertEqual(b.sent("setTheme")[-1], {"theme": "warm"})
        self.assertEqual(b.sent("setOutput"), [{"output": "spdif"}])
        self.assertEqual(b.sent("setVolume"), [{"volume": 20}])
        self.assertEqual(
            b.sent("setMqttConfig"), [{"host": "mqtt.home.arpa", "port": 1883, "prefix": "nexusq"}], "anonymous MQTT"
        )
        self.assertEqual(b.sent("finishSetup"), [{"via": "desktop"}])

    def test_offline_q_is_not_offered_to_keep_its_connection(self):
        b = FakeBridge(net={"state": "idle", "ethernet": False})
        w = Wizard(b, "console").load()
        ui = ScriptedUI([("choose", "Start"), ("choose", "Keep the current connection")])
        with self.assertRaises(ValueError):  # not among the options
            Flow(w, ui, env={}).run()

    def test_wrong_password_is_explained_and_asked_again(self):
        b = FakeBridge(fail={"setWifi": [BridgeError("wrong_password", "")]})
        w = Wizard(b, "console").load()
        ui = ScriptedUI(
            [
                ("choose", "Start"),
                ("choose", "Join a Wi-Fi network"),
                ("choose", 0),
                ("ask", "wrong"),
                ("info", None),  # could not join
                ("choose", 0),
                ("ask", "right"),
                ("info", None),  # connected
            ]
            + KEEP_ALL[1:]
            + [("choose", "Finish setup"), ("info", None)]
        )
        self.assertTrue(Flow(w, ui, env={}).run())
        self.assertIn("password is wrong", ui.seen[4][2])
        self.assertEqual([p["psk"] for p in b.sent("setWifi")], ["wrong", "right"])

    def test_over_ssh_the_user_is_warned_before_wifi_changes(self):
        b = FakeBridge()
        w = Wizard(b, "terminal").load()
        ui = ScriptedUI(
            [
                ("choose", "Start"),
                ("choose", "Join a Wi-Fi network"),
                ("choose", 0),
                ("ask", "pw"),
                ("info", None),  # the ssh warning
                ("info", None),  # connected
                ("ask", Quit),
            ]
        )
        self.assertFalse(Flow(w, ui, env={"SSH_CONNECTION": "1 2 3 4"}).run())
        self.assertIn("end this session", ui.seen[4][2])

    def test_back_returns_to_the_previous_step(self):
        b = FakeBridge()
        w = Wizard(b, "console").load()
        ui = ScriptedUI(
            [
                ("choose", "Start"),
                ("choose", "Keep the current connection"),
                ("ask", Back),  # name -> back to the network
                ("choose", "Keep the current connection"),
                ("ask", Quit),
            ]
        )
        self.assertFalse(Flow(w, ui, env={}).run())
        self.assertEqual(b.sent("finishSetup"), [])

    def test_quit_on_welcome_changes_nothing(self):
        b = FakeBridge()
        w = Wizard(b, "console").load()
        self.assertFalse(Flow(w, ScriptedUI([("choose", "Quit")]), env={}).run())
        self.assertEqual([m for m, _ in b.calls if m.startswith("set") or m == "finishSetup"], [])

    def test_unavailable_output_cannot_be_chosen(self):
        b = FakeBridge()
        w = Wizard(b, "console").load()
        ui = ScriptedUI(
            [("choose", "Start")]
            + KEEP_ALL[:3]
            + [("choose", 2), ("info", None), ("choose", 0)]  # HDMI is not connected
            + KEEP_ALL[4:]
            + [("choose", "Finish setup"), ("info", None)]
        )
        self.assertTrue(Flow(w, ui, env={}).run())
        self.assertEqual(b.sent("setOutput"), [])

    def test_a_refused_step_is_explained_and_repeated(self):
        b = FakeBridge(fail={"setTheme": [BridgeError("unavailable", "nexusqd rejected theme")]})
        w = Wizard(b, "console").load()
        ui = ScriptedUI(
            [("choose", "Start")]
            + KEEP_ALL[:2]
            + [("choose", None), ("info", None)]  # theme refused
            + KEEP_ALL[2:]
            + [("choose", "Finish setup"), ("info", None)]
        )
        self.assertTrue(Flow(w, ui, env={}).run())
        self.assertIn("nexusqd rejected theme", ui.seen[4][2])


class TestSetUpQ(unittest.TestCase):
    def test_a_set_up_q_opens_as_settings_and_keeps_mqtt(self):
        b = FakeBridge(done=True)
        b.mqtt = {"configured": True, "host": "broker", "port": 1883, "username": "", "prefix": "nexusq"}
        w = Wizard(b, "terminal").load()
        self.assertFalse(w.fresh)
        ui = ScriptedUI([("choose", "Start")] + KEEP_ALL + [("choose", "Done"), ("info", None)])
        self.assertTrue(Flow(w, ui, env={}).run())
        self.assertIn("settings", ui.seen[0][1])
        self.assertIn("(anonymous)", ui.seen[6][2])


class TestMqttEdit(unittest.TestCase):
    def test_changing_the_host_keeps_the_password_unsent(self):
        b = FakeBridge(done=True)
        b.mqtt = {"configured": True, "host": "old", "port": 1883, "username": "u", "prefix": "nexusq"}
        w = Wizard(b, "terminal").load()
        ui = ScriptedUI(
            [("choose", "Start")]
            + KEEP_ALL[:5]
            + [
                ("choose", "Change the broker"),
                ("ask", "new-broker"),
                ("ask", None),  # port
                ("ask", None),  # same user
                ("ask", ""),  # password: keep
                ("ask", None),  # prefix
                ("choose", "Done"),
                ("info", None),
            ]
        )
        self.assertTrue(Flow(w, ui, env={}).run())
        self.assertIn("keep the current one", ui.seen[10][2])
        sent = b.sent("setMqttConfig")[0]
        self.assertEqual(sent["host"], "new-broker")
        self.assertNotIn("password", sent, "no password key: the Q keeps its stored one")


class TestWizardModel(unittest.TestCase):
    def test_mqtt_password_needs_a_user(self):
        w = Wizard(FakeBridge(), "console").load()
        with self.assertRaises(BridgeError):
            w.set_mqtt("h", 1883, "", "pw")
        with self.assertRaises(BridgeError):
            w.set_mqtt(" ", 1883)

    def test_mqtt_with_credentials(self):
        b = FakeBridge()
        Wizard(b, "console").load().set_mqtt("h", 1884, " u ", "p w ", "")
        self.assertEqual(
            b.sent("setMqttConfig"),
            [{"host": "h", "port": 1884, "prefix": "nexusq", "username": "u", "password": "p w "}],
        )

    def test_volume_is_clamped(self):
        b = FakeBridge()
        w = Wizard(b, "console").load()
        w.set_volume(140)
        self.assertEqual(b.sent("setVolume"), [{"volume": 100}])

    def test_an_old_bridge_still_loads_the_rest(self):
        b = FakeBridge(fail={"getMqttStatus": BridgeError("unknown_method", "getMqttStatus")})
        w = Wizard(b, "console").load()
        self.assertFalse(w.mqtt["configured"])

    def test_themes_match_the_bridge(self):
        with open(CONTROL) as f:
            src = f.read()
        start = src.index("THEME_CMDS = {")
        block = src[start : src.index("}", start)]
        bridge = [ln.split('"')[1] for ln in block.splitlines()[1:] if '"' in ln]
        self.assertEqual([t for t, _ in core.THEMES], bridge)


class TestNeeded(unittest.TestCase):
    def test_asks_the_bridge(self):
        self.assertTrue(core.setup_needed(FakeBridge(done=False)))
        self.assertFalse(core.setup_needed(FakeBridge(done=True)))

    def test_falls_back_to_the_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "setup.json")
            dead = FakeBridge(fail={"getSetupState": Unreachable("down")})
            old = core.SETUP_CONF_PATH
            core.SETUP_CONF_PATH = path
            try:
                self.assertTrue(core.setup_needed(dead))
                with open(path, "w") as f:
                    json.dump({"done": True, "via": "app"}, f)
                self.assertFalse(core.setup_needed(dead))
            finally:
                core.SETUP_CONF_PATH = old

    def test_a_bridge_that_cannot_serve_the_wizard_means_not_needed(self):
        # an old bridge (no §17) or one next to an old setupd: no marker on
        # disk, and still no first-run wizard it could not complete
        with tempfile.TemporaryDirectory() as d:
            old = core.SETUP_CONF_PATH
            core.SETUP_CONF_PATH = os.path.join(d, "setup.json")
            try:
                for err in (BridgeError("unknown_method", ""), BridgeError("unavailable", "setupd too old")):
                    self.assertFalse(core.setup_needed(FakeBridge(fail={"getSetupState": err})))
            finally:
                core.SETUP_CONF_PATH = old

    def test_waits_for_a_bridge_that_is_starting(self):
        b = FakeBridge(fail={"getSetupState": [Unreachable("starting"), Unreachable("starting"), None]})
        slept = []
        self.assertTrue(core.setup_needed(b, wait_s=30, sleep=slept.append))
        self.assertEqual(len(slept), 2)


class TestClient(unittest.TestCase):
    """BridgeClient against a real socket speaking the line protocol."""

    def serve(self, handler):
        srv = socket.socket()
        srv.bind(("127.0.0.1", 0))
        srv.listen(4)
        self.addCleanup(srv.close)

        def loop():
            while True:
                try:
                    conn, _ = srv.accept()
                except OSError:
                    return
                with conn:
                    f = conn.makefile("rwb")
                    for line in f:
                        out = handler(json.loads(line))
                        if out is None:
                            # a makefile() keeps the fd open past close()
                            conn.shutdown(socket.SHUT_RDWR)
                            break
                        for msg in out:
                            f.write(json.dumps(msg).encode() + b"\n")
                        f.flush()

        threading.Thread(target=loop, daemon=True).start()
        return srv.getsockname()[1]

    def test_result_after_skipping_events(self):
        port = self.serve(
            lambda req: [
                {"event": "volumeChanged", "data": {}},
                {"id": 999, "ok": True},
                {"id": req["id"], "ok": True, "result": {"x": 1}},
            ]
        )
        c = BridgeClient("127.0.0.1", port)
        self.assertEqual(c.call("getState"), {"x": 1})
        c.close()

    def test_errors_carry_the_code(self):
        port = self.serve(lambda req: [{"id": req["id"], "ok": False, "error": {"code": "forbidden", "message": "no"}}])
        c = BridgeClient("127.0.0.1", port)
        with self.assertRaises(BridgeError) as cm:
            c.call("setWifi", {"ssid": "x"})
        self.assertEqual(cm.exception.code, "forbidden")
        c.close()

    def test_a_restarted_bridge_is_reconnected_once(self):
        seen = []

        def handler(req):
            seen.append(req["method"])
            if len(seen) == 2:
                return None  # drop the connection, as a restarting bridge does
            return [{"id": req["id"], "ok": True, "result": len(seen)}]

        port = self.serve(handler)
        c = BridgeClient("127.0.0.1", port)
        self.assertEqual(c.call("a"), 1)
        self.assertEqual(c.call("b"), 3)
        c.close()

    def test_nothing_listening_is_unreachable(self):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        with self.assertRaises(Unreachable):
            BridgeClient("127.0.0.1", port).call("getState")


class TestFlowHelpers(unittest.TestCase):
    def test_wifi_errors_in_words(self):
        self.assertIn("password", flow.explain_wifi_error(BridgeError("wrong_password", "")))
        self.assertEqual(flow.explain_wifi_error(BridgeError("weird", "detail")), "detail")

    def test_network_lines(self):
        self.assertIn("Ethernet", core.describe_network({"state": "idle", "ethernet": True}))
        self.assertIn("192.168.1.2", core.describe_network({"state": "online", "ip": "192.168.1.2"}))
        self.assertIn("Not connected", core.describe_network({"state": "idle"}))


if __name__ == "__main__":
    unittest.main()
