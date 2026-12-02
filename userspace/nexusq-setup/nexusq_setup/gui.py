"""The desktop face of the wizard: GTK 3 through PyGObject on the HDMI desktop.

Both are already on the image (blueman, setupd), so the desktop wizard adds
nothing to the rootfs; PyQt6 has no armv7 build in Alpine and PySide6 would
have pulled ~300 MB of Qt modules. Same dialogue as the console (flow.py):
each question is a page in one window, answered in a nested main loop, so the
flow stays a plain sequential program. Sized for a TV across the room: large
type, keyboard first (Enter, Esc, arrows); the mouse works too."""

import threading

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

from .flow import Back, Quit  # noqa: E402

CSS = b"""
window, .page { background: #1a1a1a; color: #e8e8e8; font-size: 20px; }
.heading { color: #0099cc; font-size: 18px; font-weight: bold; }
.title { font-size: 30px; font-weight: bold; }
list { background: #242424; }
list row { padding: 10px; }
list row:selected { background: #0099cc; color: #000000; }
list row label { color: #e8e8e8; }
list row:selected label { color: #000000; }
scale value { color: #e8e8e8; }
entry { background: #242424; color: #e8e8e8; padding: 10px; border: 1px solid #555555; }
button { padding: 10px 24px; background: #2c2c2c; color: #e8e8e8; border: 1px solid #555555; }
button.suggested-action { background: #0099cc; color: #000000; border: none; }
scale trough { min-height: 8px; background: #333333; }
scale highlight { background: #0099cc; }
scale slider { min-width: 26px; min-height: 26px; background: #e8e8e8; }
progressbar trough { min-height: 6px; background: #242424; }
progressbar progress { min-height: 6px; background: #0099cc; }
"""


class GtkUI:
    def __init__(self, fullscreen=False, heading="Nexus Q setup"):
        self.heading = heading
        self.answer = None
        self.waiting = False
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
        self.win = Gtk.Window(title=heading)
        self.win.set_default_size(1000, 700)
        self.win.set_icon_name("preferences-system")
        self.win.connect("delete-event", self._closed)
        self.win.connect("key-press-event", self._key)
        self.on_escape = None
        if fullscreen:
            self.win.fullscreen()
        self.win.show_all()

    # --- plumbing --------------------------------------------------------------
    def _closed(self, *_):
        self._done(Quit())
        return False

    def _key(self, _w, event):
        if event.keyval == Gdk.KEY_Escape and self.on_escape is not None:
            self.on_escape()
            return True
        return False

    def _page(self, title, text):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        box.get_style_context().add_class("page")
        box.set_margin_start(80)
        box.set_margin_end(80)
        box.set_margin_top(50)
        box.set_margin_bottom(50)
        for s, cls in ((self.heading, "heading"), (title, "title")):
            lbl = Gtk.Label(label=s, xalign=0)
            lbl.get_style_context().add_class(cls)
            box.pack_start(lbl, False, False, 0)
        if text:
            body = Gtk.Label(label=text, xalign=0)
            body.set_line_wrap(True)
            box.pack_start(body, False, False, 0)
        return box

    def _buttons(self, box, ok_text="Continue", back=True):
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        row.pack_start(Gtk.Box(), True, True, 0)
        if back:
            b = Gtk.Button(label="Back")
            b.connect("clicked", lambda _b: self._done(Back()))
            row.pack_start(b, False, False, 0)
        ok = Gtk.Button(label=ok_text)
        ok.get_style_context().add_class("suggested-action")
        ok.set_can_default(True)
        row.pack_start(ok, False, False, 0)
        box.pack_end(row, False, False, 0)
        return ok

    def _show(self, box, focus=None, back=True):
        child = self.win.get_child()
        if child is not None:
            self.win.remove(child)
        self.win.add(box)
        self.win.show_all()
        self.on_escape = (lambda: self._done(Back())) if back else None
        if focus is not None:
            focus.grab_focus()
        self.answer = None
        self.waiting = True
        Gtk.main()
        self.waiting = False
        if isinstance(self.answer, (Back, Quit)):
            raise self.answer
        return self.answer

    def _done(self, value):
        self.answer = value
        if self.waiting:
            self.waiting = False
            Gtk.main_quit()

    # --- the five questions ----------------------------------------------------
    def choose(self, title, text, options, default=0):
        box = self._page(title, text)
        lst = Gtk.ListBox()
        lst.set_selection_mode(Gtk.SelectionMode.SINGLE)
        lst.set_activate_on_single_click(False)
        for opt in options:
            lst.add(Gtk.Label(label=opt, xalign=0))
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.add(lst)
        box.pack_start(scroll, True, True, 0)
        row = lst.get_row_at_index(max(0, min(default, len(options) - 1)))
        lst.select_row(row)
        ok = self._buttons(box, "Select")

        def picked(*_):
            r = lst.get_selected_row()
            self._done(r.get_index() if r is not None else default)

        ok.connect("clicked", picked)
        lst.connect("row-activated", picked)
        return self._show(box, row)

    def ask(self, title, text, default="", secret=False):
        box = self._page(title, "")
        box.pack_start(Gtk.Label(label=text, xalign=0, wrap=True), False, False, 0)
        entry = Gtk.Entry()
        entry.set_text(default)
        entry.set_visibility(not secret)
        box.pack_start(entry, False, False, 0)
        ok = self._buttons(box)
        ok.connect("clicked", lambda _b: self._done(entry.get_text()))
        entry.connect("activate", lambda _e: self._done(entry.get_text()))
        return self._show(box, entry)

    def level(self, title, text, value, lo, hi, step):
        box = self._page(title, text)
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, lo, hi, step)
        scale.set_value(value)
        scale.set_digits(0)
        scale.set_value_pos(Gtk.PositionType.RIGHT)
        scale.connect("format-value", lambda _s, v: f"{int(v)}%")
        box.pack_start(scale, False, False, 0)
        ok = self._buttons(box)
        ok.connect("clicked", lambda _b: self._done(int(scale.get_value())))

        def enter(_w, event):
            if event.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
                self._done(int(scale.get_value()))
                return True
            return False

        scale.connect("key-press-event", enter)
        return self._show(box, scale)

    def info(self, title, text):
        box = self._page(title, text)
        ok = self._buttons(box, "Continue", back=False)
        ok.connect("clicked", lambda _b: self._done(None))
        self._show(box, ok, back=False)

    def busy(self, text, fn):
        box = self._page("Please wait", text)
        bar = Gtk.ProgressBar()
        box.pack_start(bar, False, False, 0)
        child = self.win.get_child()
        if child is not None:
            self.win.remove(child)
        self.win.add(box)
        self.win.show_all()
        self.on_escape = None
        result = {}

        def work():
            try:
                result["value"] = fn()
            except BaseException as e:  # noqa: BLE001 -- re-raised on the UI thread
                result["error"] = e
            GLib.idle_add(lambda: self._done(None) or False)

        def pulse():
            bar.pulse()
            return self.waiting

        self.answer = None
        self.waiting = True
        GLib.timeout_add(120, pulse)
        threading.Thread(target=work, daemon=True).start()
        Gtk.main()
        self.waiting = False
        if isinstance(self.answer, Quit):
            raise self.answer
        if "error" in result:
            raise result["error"]
        return result.get("value")


def run(make_flow, fullscreen=False):
    ui = GtkUI(fullscreen=fullscreen)
    try:
        return make_flow(ui).run()
    finally:
        ui.win.destroy()
        while Gtk.events_pending():
            Gtk.main_iteration()


def fatal(message):
    """An error before the wizard can start, shown where the user is looking."""
    dlg = Gtk.MessageDialog(
        message_type=Gtk.MessageType.ERROR, buttons=Gtk.ButtonsType.CLOSE, text="Nexus Q setup", secondary_text=message
    )
    dlg.run()
    dlg.destroy()
