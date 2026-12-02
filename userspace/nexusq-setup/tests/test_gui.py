"""The desktop wizard (GTK 3), driven on a private X server: the same
dialogue as the console, answered by pressing the page's own widgets.

The wizard runs in a child process with DISPLAY pointed at an Xvfb of its
own and WAYLAND_DISPLAY removed, so a test can never open a window on the
developer's desktop. Skipped where Xvfb or GTK 3's bindings are missing."""

import json
import os
import shutil
import subprocess
import sys
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))


def gtk_available():
    r = subprocess.run(
        [sys.executable, "-c", "import gi; gi.require_version('Gtk', '3.0'); from gi.repository import GLib"],
        capture_output=True,
    )
    return r.returncode == 0


@unittest.skipUnless(shutil.which("Xvfb") and gtk_available(), "Xvfb or GTK 3 bindings not installed")
class TestDesktopWizard(unittest.TestCase):
    def setUp(self):
        # a display number nobody uses: try a few
        for n in range(87, 99):
            if not os.path.exists(f"/tmp/.X11-unix/X{n}") and not os.path.exists(f"/tmp/.X{n}-lock"):
                break
        self.display = f":{n}"
        self.xvfb = subprocess.Popen(
            ["Xvfb", self.display, "-screen", "0", "1280x720x24", "-nolisten", "tcp"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        self.addCleanup(self.xvfb.wait, 5)
        self.addCleanup(self.xvfb.terminate)
        for _ in range(100):
            if os.path.exists(f"/tmp/.X11-unix/X{n}"):
                break
            time.sleep(0.05)

    def test_fresh_q_on_the_desktop(self):
        env = {k: v for k, v in os.environ.items() if k not in ("WAYLAND_DISPLAY", "GDK_BACKEND")}
        env.update(DISPLAY=self.display, GDK_BACKEND="x11", NO_AT_BRIDGE="1")
        r = subprocess.run(
            [sys.executable, os.path.join(HERE, "gui_driver.py")], env=env, capture_output=True, text=True, timeout=60
        )
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        out = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertTrue(out["finished"])
        self.assertEqual(out["left"], [], "every page was answered")
        calls = {m: p for m, p in out["calls"]}
        self.assertEqual(calls["setWifi"], {"ssid": "Home", "psk": "hunter22"})
        self.assertEqual(calls["setName"], {"name": "Kuchyň"})
        self.assertEqual(calls["setTheme"], {"theme": "cool"})
        self.assertEqual(calls["setOutput"], {"output": "spdif"})
        self.assertEqual(calls["setVolume"], {"volume": 25})
        self.assertEqual(calls["finishSetup"], {"via": "desktop"})


if __name__ == "__main__":
    unittest.main()
