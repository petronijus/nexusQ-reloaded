"""The setup wizard's logic, shared by the console and the desktop front ends.

Everything privileged happens in nexusq-control, on loopback (PROTOCOL §4 for
the settings the app already sets, §17 for the local setup methods). This
module is the client and the step model; it never touches the system itself,
so it runs as whoever sits at the keyboard. Python stdlib only.
"""

import json
import os
import socket
import time

BRIDGE_HOST = os.environ.get("NEXUSQ_BRIDGE_HOST", "127.0.0.1")
BRIDGE_PORT = int(os.environ.get("NEXUSQ_BRIDGE_PORT", "45015"))
SETUP_CONF_PATH = os.environ.get("NEXUSQ_SETUP_CONF", "/etc/nexusq/setup.json")

# The bridge's THEME_CMDS, in the order the app shows them (a tripwire test
# keeps the ids equal to the bridge's).
THEMES = (
    ("blue", "Blue"),
    ("warm", "Warm"),
    ("cool", "Cool"),
    ("rose", "Rose"),
    ("smoke", "Smoke"),
    ("off", "Off (ring dark when idle)"),
)
OUTPUT_LABELS = {"speaker": "Speaker", "spdif": "Optical (S/PDIF)", "hdmi": "HDMI"}

# Joining a network is nmcli's 90 s `connection up` plus the scan before it.
SLOW_METHODS = {"setWifi": 150.0, "scanNetworks": 45.0, "setName": 45.0, "setMqttConfig": 40.0}
DEFAULT_TIMEOUT = 20.0


class BridgeError(Exception):
    def __init__(self, code, message):
        super().__init__(f"{code}: {message}" if message else code)
        self.code = code
        self.message = message


class Unreachable(BridgeError):
    def __init__(self, message):
        super().__init__("unreachable", message)


def setup_done_on_disk(path=None):
    """The marker as the file says, for when the bridge cannot be asked.
    Same reading as nexusq-setupd's setup_state(): only a marker that says
    done is done."""
    try:
        with open(path or SETUP_CONF_PATH) as f:
            raw = json.load(f)
    except (OSError, ValueError):
        return False
    return isinstance(raw, dict) and raw.get("done") is True


class BridgeClient:
    """Line-delimited JSON request/response over TCP (PROTOCOL §1, §3).
    Events the bridge pushes are skipped; one request at a time."""

    def __init__(self, host=None, port=None, connect=socket.create_connection):
        self.host = host or BRIDGE_HOST
        self.port = port or BRIDGE_PORT
        self._connect = connect
        self.sock = None
        self.buf = b""
        self.next_id = 1

    def close(self):
        if self.sock is not None:
            try:
                self.sock.close()
            except OSError:
                pass
        self.sock = None
        self.buf = b""

    def _open(self):
        try:
            self.sock = self._connect((self.host, self.port), 5)
        except OSError as e:
            raise Unreachable(f"the Nexus Q service is not answering on {self.host}:{self.port} ({e})") from None

    def call(self, method, params=None, timeout=None):
        """The result of one request; BridgeError when the bridge refuses it.
        A connection that died since the last call is reopened once: setName
        and updates restart the bridge under a running wizard."""
        timeout = timeout or SLOW_METHODS.get(method, DEFAULT_TIMEOUT)
        for attempt in (1, 2):
            if self.sock is None:
                self._open()
            rid = self.next_id
            self.next_id += 1
            req = {"id": rid, "method": method}
            if params is not None:
                req["params"] = params
            try:
                self.sock.sendall(json.dumps(req, separators=(",", ":")).encode() + b"\n")
                return self._await(rid, timeout)
            except Unreachable:
                self.close()
                if attempt == 2:
                    raise
            except OSError:
                self.close()
                if attempt == 2:
                    raise Unreachable("the connection to the Nexus Q service was lost") from None
        raise Unreachable("no answer")  # pragma: no cover

    def _await(self, rid, timeout):
        deadline = time.monotonic() + timeout
        while True:
            while b"\n" in self.buf:
                line, self.buf = self.buf.split(b"\n", 1)
                try:
                    msg = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(msg, dict) or msg.get("id") != rid:
                    continue  # an event, or an answer nobody waits for
                if msg.get("ok"):
                    return msg.get("result")
                err = msg.get("error") or {}
                raise BridgeError(str(err.get("code", "error")), str(err.get("message", "")))
            left = deadline - time.monotonic()
            if left <= 0:
                raise Unreachable(f"no answer within {timeout:g} s")
            self.sock.settimeout(left)
            try:
                chunk = self.sock.recv(65536)
            except socket.timeout:
                continue
            if not chunk:
                raise Unreachable("the Nexus Q service closed the connection")
            self.buf += chunk


def setup_needed(client=None, wait_s=0.0, sleep=time.sleep):
    """Is this Q fresh? Asks the bridge (which also records a Q the app set
    up before the marker existed), waiting up to `wait_s` for it to come up
    at boot; falls back to the file when it never answers.

    A bridge that answers but cannot serve the wizard (too old: no §17, or
    a setupd too old for it) means "not needed": starting a first-run
    wizard on a Q that cannot complete it is never right, and reading the
    file instead would greet an un-migrated Q with one after an update."""
    client = client or BridgeClient()
    deadline = time.monotonic() + wait_s
    while True:
        try:
            return not client.call("getSetupState")["done"]
        except Unreachable:
            if time.monotonic() >= deadline:
                return not setup_done_on_disk()
            sleep(1.0)
        except BridgeError:
            return False
        finally:
            client.close()


def wait_for_bridge(client, seconds, sleep=time.sleep):
    """At boot the bridge may still be starting: wait up to `seconds`."""
    deadline = time.monotonic() + seconds
    while True:
        try:
            client.call("getSetupState")
            return True
        except Unreachable:
            if time.monotonic() >= deadline:
                return False
            sleep(1.0)


def describe_network(net):
    """One line for the network page: what the Q is connected through."""
    if not isinstance(net, dict):
        return "Network state unknown"
    state = net.get("state")
    ip = net.get("ip") or ""
    cable = " (Ethernet connected too)" if net.get("ethernet") else ""
    if state == "online":
        return f"Wi-Fi online{(' at ' + ip) if ip else ''}{cable}"
    if state == "associating":
        return f"Joining a Wi-Fi network...{cable}"
    if net.get("ethernet"):
        return "Online over Ethernet; no Wi-Fi"
    return "Not connected: no Wi-Fi and no Ethernet"


def network_online(net):
    return isinstance(net, dict) and (net.get("state") == "online" or bool(net.get("ethernet")))


class Wizard:
    """The steps, the values they start from, and what each one sends.

    Every step is optional to change: on a Q that is already set up the
    wizard opens with its current values and works as local settings."""

    STEPS = (
        ("network", "Network"),
        ("name", "Name"),
        ("theme", "LED ring"),
        ("output", "Audio output"),
        ("volume", "Volume"),
        ("mqtt", "Home Assistant / MQTT"),
        ("finish", "Finish"),
    )

    def __init__(self, client, via):
        self.client = client
        self.via = via
        self.setup = {"done": False}
        self.state = {}
        self.outputs = []
        self.active_output = None
        self.mqtt = {"configured": False, "host": "", "port": 1883, "username": "", "prefix": "nexusq"}
        self.done_steps = []

    # --- reading -------------------------------------------------------------
    def load(self):
        """Everything the pages start from. getSetupState is required (it
        proves the bridge serves this wizard); the rest degrades to defaults."""
        self.setup = self.client.call("getSetupState")
        for method, apply in (
            ("getState", self._load_state),
            ("listOutputs", self._load_outputs),
            ("getMqttStatus", self._load_mqtt),
        ):
            try:
                apply(self.client.call(method))
            except BridgeError:
                pass
        return self

    def _load_state(self, st):
        if isinstance(st, dict):
            self.state = st

    def _load_outputs(self, r):
        if isinstance(r, dict):
            self.outputs = [o for o in r.get("outputs") or [] if isinstance(o, dict) and o.get("id")]
            self.active_output = r.get("active")

    def _load_mqtt(self, r):
        if isinstance(r, dict):
            self.mqtt.update({k: r[k] for k in ("configured", "host", "port", "username", "prefix") if k in r})

    @property
    def fresh(self):
        return not self.setup.get("done")

    @property
    def name(self):
        return str(self.state.get("name") or "Nexus Q")

    @property
    def theme(self):
        t = self.state.get("theme")
        return t if t in dict(THEMES) else "blue"

    @property
    def volume(self):
        v = self.state.get("volume")
        return v if isinstance(v, int) and not isinstance(v, bool) else None

    def output_choices(self):
        """(id, label, available) for the output page."""
        out = []
        for o in self.outputs:
            oid = o["id"]
            out.append((oid, OUTPUT_LABELS.get(oid, str(o.get("label") or oid)), bool(o.get("available", True))))
        return out

    def network(self):
        return self.client.call("getNetworkState")

    def scan(self):
        nets = self.client.call("scanNetworks").get("networks") or []
        return [n for n in nets if isinstance(n, dict) and n.get("ssid")]

    # --- changing --------------------------------------------------------------
    def join(self, ssid, psk="", security=None, hidden=False):
        p = {"ssid": ssid}
        if psk:
            p["psk"] = psk
        if security:
            p["security"] = security
        if hidden:
            p["hidden"] = True
        r = self.client.call("setWifi", p)
        self.done_steps.append("network")
        return r

    def set_name(self, name):
        name = name.strip()
        if not name:
            raise BridgeError("bad_request", "the name cannot be empty")
        if name == self.name:
            return False  # setName restarts librespot: only when it changes
        r = self.client.call("setName", {"name": name})
        self.state["name"] = (r or {}).get("name", name)
        return True

    def set_theme(self, theme):
        if theme not in dict(THEMES):
            raise BridgeError("bad_request", f"unknown theme {theme}")
        self.client.call("setTheme", {"theme": theme})
        self.state["theme"] = theme

    def set_output(self, oid):
        if oid == self.active_output:
            return False
        self.client.call("setOutput", {"output": oid})
        self.active_output = oid
        # the new output has its own level
        try:
            self._load_state(self.client.call("getState"))
        except BridgeError:
            pass
        return True

    def set_volume(self, volume):
        volume = max(0, min(100, int(volume)))
        if volume == self.volume:
            return False
        r = self.client.call("setVolume", {"volume": volume})
        self.state["volume"] = (r or {}).get("volume", volume)
        return True

    def set_mqtt(self, host, port=1883, username="", password="", prefix="nexusq"):
        """Anonymous when username and password are empty (issue #7)."""
        host = host.strip()
        if not host:
            raise BridgeError("bad_request", "a broker host is required")
        if password and not username.strip():
            raise BridgeError("bad_request", "a password needs a username")
        p = {"host": host, "port": int(port), "prefix": prefix.strip() or "nexusq"}
        if username.strip():
            p["username"] = username.strip()
        if password:
            p["password"] = password
        self._load_mqtt(self.client.call("setMqttConfig", p))
        return self.mqtt

    def finish(self):
        self.setup = self.client.call("finishSetup", {"via": self.via})
        return self.setup
