"""Run the desktop wizard against a FakeBridge and answer every page by
pressing its own widgets. Started by test_gui.py on a private X server;
prints the bridge calls as JSON on the last line."""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), HERE]

from nexusq_setup import gui  # noqa: E402  (pins Gtk 3.0 before anything loads Gtk)
from gi.repository import GLib, Gtk  # noqa: E402
from nexusq_setup.core import Wizard  # noqa: E402
from nexusq_setup.flow import Flow  # noqa: E402
from test_wizard import FakeBridge  # noqa: E402

ANSWERS = [
    0,  # Start
    0,  # Join a Wi-Fi network (offline: the only option)
    0,  # Home
    "hunter22",
    None,  # connected
    "Kuchyň",
    2,  # cool
    1,  # optical
    ("level", 25),
    0,  # MQTT: skip
    0,  # Finish setup
    None,  # all set
]


def walk(w):
    yield w
    if isinstance(w, Gtk.Container):
        for c in w.get_children():
            yield from walk(c)


def main():
    b = FakeBridge(net={"state": "idle", "ethernet": False})
    w = Wizard(b, "desktop").load()
    ui = gui.GtkUI()
    answers = list(ANSWERS)

    def step():
        page = ui.win.get_child()
        # marked on the widget itself: an id() is reused once a page is freed
        if page is None or getattr(page, "nq_answered", False) or not ui.waiting:
            return True
        widgets = list(walk(page))
        ok = [x for x in widgets if isinstance(x, Gtk.Button) and x.get_style_context().has_class("suggested-action")]
        if not ok:
            return True  # a busy page
        page.nq_answered = True
        a = answers.pop(0)
        for x in widgets:
            if isinstance(a, int) and isinstance(x, Gtk.ListBox):
                x.select_row(x.get_row_at_index(a))
            elif isinstance(a, str) and isinstance(x, Gtk.Entry):
                x.set_text(a)
            elif isinstance(a, tuple) and isinstance(x, Gtk.Scale):
                x.set_value(a[1])
        ok[0].clicked()
        return True

    GLib.timeout_add(20, step)
    finished = Flow(w, ui, env={}).run()
    print(json.dumps({"finished": finished, "left": answers, "calls": b.calls}))


if __name__ == "__main__":
    main()
