"""The console face of the wizard: curses, for the HDMI console (TERM=linux,
a USB OTG keyboard), an ssh session, the USB serial console or a terminal on
the desktop. Arrow keys and Enter; Esc goes back; Ctrl-C leaves."""

import curses
import os
import textwrap
import threading
import time

from .flow import Back, Quit


class FinishedElsewhere(Quit):
    """The setup was finished somewhere else while this wizard waited."""


SPINNER = "|/-\\"
KEY_ESC = 27
KEY_ENTER = (10, 13, curses.KEY_ENTER)
KEY_BACKSPACE = (8, 127, curses.KEY_BACKSPACE)


class CursesUI:
    # How often an idle wizard checks `stop_when` (a setup that finished
    # elsewhere: the app, the desktop, ssh -- the console must not keep
    # showing a first-run wizard nobody needs).
    STOP_CHECK_S = 3.0

    def __init__(self, scr, heading="Nexus Q setup", stop_when=None):
        self.scr = scr
        self.heading = heading
        self.stop_when = stop_when
        self._last_check = time.monotonic()
        curses.curs_set(0)
        self.scr.keypad(True)
        if curses.has_colors():
            curses.start_color()
            curses.use_default_colors()
            curses.init_pair(1, curses.COLOR_CYAN, -1)  # heading: the ring's blue
            curses.init_pair(2, curses.COLOR_BLACK, curses.COLOR_CYAN)  # selection
            curses.init_pair(3, curses.COLOR_YELLOW, -1)  # hints
        self.c_head = curses.color_pair(1) | curses.A_BOLD if curses.has_colors() else curses.A_BOLD
        self.c_sel = curses.color_pair(2) if curses.has_colors() else curses.A_REVERSE
        self.c_hint = curses.color_pair(3) if curses.has_colors() else curses.A_DIM

    # --- drawing ---------------------------------------------------------------
    def _frame(self, title, text, hint):
        """Clear, draw the heading, title, wrapped text; return the next row."""
        self.scr.erase()
        h, w = self.scr.getmaxyx()
        width = max(20, min(w - 4, 76))
        self._put(0, 2, self.heading, self.c_head)
        self._put(1, 2, title, curses.A_BOLD)
        row = 3
        for para in (text or "").split("\n"):
            for line in textwrap.wrap(para, width) or [""]:
                if row < h - 3:
                    self._put(row, 2, line)
                row += 1
        if hint:
            self._put(h - 1, 2, hint[: w - 4], self.c_hint)
        return min(row + 1, h - 3)

    def _put(self, y, x, s, attr=0):
        h, w = self.scr.getmaxyx()
        if 0 <= y < h and x < w:
            try:
                self.scr.addstr(y, x, s[: max(0, w - x - 1)], attr)
            except curses.error:
                pass

    def _key(self):
        self.scr.timeout(int(self.STOP_CHECK_S * 1000) if self.stop_when else -1)
        try:
            while True:
                try:
                    k = self.scr.get_wch()
                    break
                except curses.error:  # the timeout: nothing typed
                    if time.monotonic() - self._last_check >= self.STOP_CHECK_S:
                        self._last_check = time.monotonic()
                        if self.stop_when():
                            raise FinishedElsewhere() from None
        except KeyboardInterrupt:
            raise Quit() from None
        finally:
            self.scr.timeout(-1)
        if k == "\x03":
            raise Quit()
        return k

    @staticmethod
    def _code(k):
        return ord(k) if isinstance(k, str) and len(k) == 1 else k

    # --- the five questions ----------------------------------------------------
    def choose(self, title, text, options, default=0):
        sel = max(0, min(default, len(options) - 1))
        while True:
            top = self._frame(title, text, "Up/Down choose   Enter confirm   Esc back   Ctrl-C quit")
            h, _ = self.scr.getmaxyx()
            room = max(1, h - 2 - top)
            first = max(0, min(sel - room + 1, len(options) - room)) if len(options) > room else 0
            for n, opt in enumerate(options[first : first + room]):
                i = first + n
                self._put(top + n, 4, f" {opt} ", self.c_sel if i == sel else 0)
            self.scr.refresh()
            k = self._code(self._key())
            if k in (curses.KEY_UP, ord("k")):
                sel = (sel - 1) % len(options)
            elif k in (curses.KEY_DOWN, ord("j")):
                sel = (sel + 1) % len(options)
            elif k in KEY_ENTER:
                return sel
            elif k == KEY_ESC:
                raise Back()

    def ask(self, title, text, default="", secret=False):
        buf = list(default)
        curses.curs_set(1)
        try:
            while True:
                top = self._frame(title, text, "Type, Enter confirm   Esc back   Ctrl-C quit")
                shown = "*" * len(buf) if secret else "".join(buf)
                _, w = self.scr.getmaxyx()
                field = max(10, min(w - 8, 60))
                visible = shown[-(field - 1) :]
                self._put(top, 4, "> " + visible.ljust(field), curses.A_UNDERLINE)
                self.scr.move(top, min(4 + 2 + len(visible), w - 2))
                self.scr.refresh()
                k = self._key()
                c = self._code(k)
                if c in KEY_ENTER:
                    return "".join(buf)
                if c == KEY_ESC:
                    raise Back()
                if c in KEY_BACKSPACE:
                    if buf:
                        buf.pop()
                elif c == 21:  # Ctrl-U: clear
                    buf.clear()
                elif isinstance(k, str) and k.isprintable():
                    buf.append(k)
        finally:
            curses.curs_set(0)

    def level(self, title, text, value, lo, hi, step):
        value = max(lo, min(hi, value))
        while True:
            top = self._frame(title, text, "Left/Right change   Enter confirm   Esc back   Ctrl-C quit")
            _, w = self.scr.getmaxyx()
            bar = max(10, min(w - 16, 50))
            filled = round(bar * (value - lo) / (hi - lo))
            self._put(top, 4, "[" + "#" * filled + "-" * (bar - filled) + f"] {value:3d}%")
            self.scr.refresh()
            k = self._code(self._key())
            if k in (curses.KEY_LEFT, ord("h"), ord("-")):
                value = max(lo, value - step)
            elif k in (curses.KEY_RIGHT, ord("l"), ord("+")):
                value = min(hi, value + step)
            elif k in KEY_ENTER:
                return value
            elif k == KEY_ESC:
                raise Back()

    def info(self, title, text):
        self._frame(title, text, "Enter continue")
        self.scr.refresh()
        while self._code(self._key()) not in KEY_ENTER + (KEY_ESC,):
            pass

    def busy(self, text, fn):
        box = {}

        def work():
            try:
                box["result"] = fn()
            except BaseException as e:  # noqa: BLE001 -- re-raised on this thread
                box["error"] = e

        t = threading.Thread(target=work, daemon=True)
        t.start()
        n = 0
        self.scr.nodelay(True)
        try:
            while t.is_alive():
                self._frame("Please wait", f"{SPINNER[n % len(SPINNER)]}  {text}", "")
                self.scr.refresh()
                n += 1
                t.join(0.15)
                try:
                    if self.scr.get_wch() == "\x03":
                        raise Quit()
                except curses.error:
                    pass
        finally:
            self.scr.nodelay(False)
        if "error" in box:
            raise box["error"]
        return box.get("result")


def run(make_flow, stop_when=None):
    """Run the flow in curses; `make_flow(ui)` builds it. True when finished;
    "elsewhere" when `stop_when` ended it."""
    os.environ.setdefault("ESCDELAY", "25")

    def main(scr):
        ui = CursesUI(scr, stop_when=stop_when)
        try:
            return make_flow(ui).run()
        except FinishedElsewhere:
            return "elsewhere"

    try:
        return curses.wrapper(main)
    except curses.error as e:
        raise SystemExit(f"nexusq-setup: this terminal cannot show the wizard ({e}); try a larger window") from None
