"""The wizard's dialogue, written once for both front ends.

The flow asks an abstract UI five kinds of question -- pick one, type a line,
set a level, read a message, wait for something slow -- and the console
(curses) and the desktop (GTK 3) each answer them their own way. So the two
wizards cannot drift apart, and the whole dialogue is tested with a scripted
UI on the host.

The UI interface (see tui.py / gui.py):
    choose(title, text, options, default=0) -> index      (options: str list)
    ask(title, text, default="", secret=False) -> str
    level(title, text, value, lo, hi, step) -> int
    info(title, text)
    busy(text, fn) -> fn()            (fn runs while the UI shows `text`)
Any of them raises Back to step back, Quit to leave.
"""

import os

from .core import THEMES, BridgeError, describe_network, network_online


class Back(Exception):
    pass


class Quit(Exception):
    pass


SSH_WARNING = (
    "You are connected over the network. Joining another Wi-Fi network can end "
    "this session; the Q keeps the new setting either way."
)


class Flow:
    def __init__(self, wizard, ui, env=None):
        self.w = wizard
        self.ui = ui
        self.env = os.environ if env is None else env
        self.steps = [
            ("network", self.step_network),
            ("name", self.step_name),
            ("theme", self.step_theme),
            ("output", self.step_output),
            ("volume", self.step_volume),
            ("mqtt", self.step_mqtt),
            ("finish", self.step_finish),
        ]

    def title(self, i):
        name = dict(self.w.STEPS)[self.steps[i][0]]
        return f"{name}  ({i + 1}/{len(self.steps)})"

    def run(self):
        """True when the setup was finished, False when the user left."""
        try:
            self.welcome()
            i = 0
            while i < len(self.steps):
                try:
                    self.steps[i][1](self.title(i))
                    i += 1
                except Back:
                    i = max(0, i - 1)
                except BridgeError as e:
                    self.ui.info("Something went wrong", f"The Nexus Q refused this step:\n\n{e}\n\nTry it again.")
            return True
        except Quit as e:
            if type(e) is not Quit:
                raise  # a front end's own ending (the console's FinishedElsewhere)
            return False

    # --- steps -------------------------------------------------------------
    def welcome(self):
        if self.w.fresh:
            title = "Welcome to your Nexus Q"
            text = (
                "This Nexus Q has not been set up yet. The next steps connect it to "
                "your network, name it and choose how it sounds and glows. You can "
                "also set it up with the companion app instead; whichever finishes "
                "first counts."
            )
        else:
            title = f"{self.w.name}: settings"
            text = "This Nexus Q is set up. Each step starts from its current setting; keep what you like."
        if self.ui.choose(title, text, ["Start", "Quit"]) == 1:
            raise Quit()

    def step_network(self, title):
        while True:
            net = self.ui.busy("Checking the network...", self.w.network)
            options = ["Join a Wi-Fi network"]
            if network_online(net):
                options.insert(0, "Keep the current connection")
            pick = options[self.ui.choose(title, describe_network(net), options)]
            if pick.startswith("Keep"):
                return
            if self.join_wifi(title):
                return

    def join_wifi(self, title):
        """True once a network is joined; False to go back to the network page."""
        while True:
            nets = self.ui.busy("Looking for Wi-Fi networks...", self.w.scan)
            labels = [
                f"{n['ssid']}  ({n.get('signal', '?')}%{'' if n.get('security') == 'open' else ', secured'})"
                for n in nets
            ]
            extra = ["Scan again", "A hidden network...", "Back"]
            text = "Pick your network." if nets else "No networks found."
            i = self.ui.choose(title, text, labels + extra)
            if i >= len(nets):
                choice = extra[i - len(nets)]
                if choice == "Scan again":
                    continue
                if choice == "Back":
                    return False
                ssid = self.ui.ask(title, "Network name (SSID)").strip()
                if not ssid:
                    continue
                net = {"ssid": ssid, "security": "wpa-psk", "hidden": True}
            else:
                net = nets[i]
            psk = ""
            if net.get("security") != "open":
                psk = self.ui.ask(title, f"Password for {net['ssid']}", secret=True)
            if self.env.get("SSH_CONNECTION"):
                self.ui.info(title, SSH_WARNING)
            try:
                r = self.ui.busy(
                    f"Joining {net['ssid']}... (this can take a minute)",
                    lambda net=net, psk=psk: self.w.join(
                        net["ssid"],
                        psk,
                        security=net.get("security") if net.get("security") == "open" else None,
                        hidden=bool(net.get("hidden")),
                    ),
                )
            except BridgeError as e:
                self.ui.info(title, f"Could not join {net['ssid']}:\n\n{explain_wifi_error(e)}")
                continue
            ip = (r or {}).get("ip") if isinstance(r, dict) else None
            self.ui.info(title, f"Connected to {net['ssid']}{(' at ' + ip) if ip else ''}.")
            return True

    def step_name(self, title):
        while True:
            name = self.ui.ask(
                title, "What should this Nexus Q be called? (Spotify, AirPlay and the app show this name)", self.w.name
            )
            if not name.strip():
                self.ui.info(title, "The name cannot be empty.")
                continue
            self.ui.busy("Renaming...", lambda name=name: self.w.set_name(name))
            return

    def step_theme(self, title):
        ids = [t for t, _ in THEMES]
        i = self.ui.choose(
            title,
            "The colour the LED ring breathes in when idle.",
            [label for _, label in THEMES],
            ids.index(self.w.theme),
        )
        self.ui.busy("Setting the ring...", lambda: self.w.set_theme(ids[i]))

    def step_output(self, title):
        choices = self.w.output_choices()
        if not choices:
            self.ui.info(title, "The Nexus Q did not list its outputs; skipping.")
            return
        labels = [label if avail else f"{label} (not connected)" for _, label, avail in choices]
        ids = [oid for oid, _, _ in choices]
        default = ids.index(self.w.active_output) if self.w.active_output in ids else 0
        while True:
            i = self.ui.choose(title, "Where should the sound go?", labels, default)
            if not choices[i][2]:
                self.ui.info(title, f"{choices[i][1]} is not connected right now.")
                continue
            self.ui.busy("Switching the output...", lambda oid=ids[i]: self.w.set_output(oid))
            return

    def step_volume(self, title):
        current = self.w.volume
        v = self.ui.level(
            title,
            "Volume of this output. The speaker amplifier is powerful: start low.",
            current if current is not None else 30,
            0,
            100,
            5,
        )
        self.ui.busy("Setting the volume...", lambda: self.w.set_volume(v))

    def step_mqtt(self, title):
        m = self.w.mqtt
        if m.get("configured"):
            who = f" as {m['username']}" if m.get("username") else " (anonymous)"
            text = f"Sending telemetry to {m['host']}:{m['port']}{who}."
            options = ["Keep it", "Change the broker"]
        else:
            text = "Optional: publish the Q's health and controls to Home Assistant over an MQTT broker."
            options = ["Skip", "Set up a broker"]
        if self.ui.choose(title, text, options) == 0:
            return
        while True:
            host = self.ui.ask(title, "Broker host (name or IP address)", m.get("host") or "")
            port_s = self.ui.ask(title, "Port", str(m.get("port") or 1883))
            user = self.ui.ask(title, "Username (leave empty for an anonymous broker)", m.get("username") or "")
            pw = ""
            if user.strip():
                # the Q never hands its password back: for the same user, an
                # empty answer keeps the stored one (setMqttConfig, §13.2)
                same = m.get("configured") and user.strip() == (m.get("username") or "")
                hint = "leave empty to keep the current one" if same else "leave empty if none"
                pw = self.ui.ask(title, f"Password ({hint})", secret=True)
            prefix = self.ui.ask(title, "Topic prefix", m.get("prefix") or "nexusq")
            try:
                port = int(port_s)
                if not 0 < port < 65536:
                    raise ValueError
            except ValueError:
                self.ui.info(title, "The port must be a number from 1 to 65535.")
                continue
            try:
                self.ui.busy("Saving the broker...", lambda a=(host, port, user, pw, prefix): self.w.set_mqtt(*a))
            except BridgeError as e:
                self.ui.info(title, f"Not saved:\n\n{e.message or e}")
                continue
            return

    def step_finish(self, title):
        lines = [
            f"Name: {self.w.name}",
            f"LED ring: {dict(THEMES).get(self.w.theme, self.w.theme)}",
        ]
        if self.w.active_output:
            labels = {o: label for o, label, _ in self.w.output_choices()}
            lines.append(f"Output: {labels.get(self.w.active_output, self.w.active_output)}")
        if self.w.volume is not None:
            lines.append(f"Volume: {self.w.volume}%")
        lines.append(f"MQTT: {self.w.mqtt['host'] if self.w.mqtt.get('configured') else 'not used'}")
        verb = "Finish setup" if self.w.fresh else "Done"
        if self.ui.choose(title, "\n".join(lines), [verb, "Back"]) == 1:
            raise Back()
        self.ui.busy("Finishing...", self.w.finish)
        self.ui.info(
            "All set",
            f"{self.w.name} is ready. Play to it from Spotify, AirPlay or Roon, or "
            "control it with the companion app. Run `nexusq-setup` any time to change these settings.",
        )


def explain_wifi_error(e):
    """setupd's error codes (PROTOCOL §8.3) in words."""
    return {
        "wrong_password": "The password is wrong.",
        "not_found": "The network was not found. Is it in range?",
        "timeout": "The network did not answer in time.",
        "bad_request": e.message or "The request was not valid.",
    }.get(e.code, e.message or e.code)
