"""Every boot starts with Wi-Fi on (device r139).

The app's Wi-Fi switch (nexusq-control r80) uses `nmcli radio wifi off`, which
NetworkManager keeps in its state file across reboots. The drop-in resets it
before NetworkManager starts, so a Q never boots with Wi-Fi off and no bridge
yet to bring it back. Pinned: the drop-in is installed under NetworkManager's
unit, its command (after systemd's `$$` unescape) turns WirelessEnabled=false
into true and leaves the other keys, and a missing state file does not fail
the unit.
"""

import os
import re
import shlex
import shutil
import subprocess
import tempfile
import unittest


def _gnu_sed():
    """A sed that takes the device's command line. The unit runs busybox sed,
    whose `-i` takes no suffix argument like GNU's; BSD sed (macOS) reads the
    next word as the suffix and fails. Prefer gsed (Homebrew), else a sed that
    answers --version (GNU or busybox), else none."""
    for name in ("gsed", "sed"):
        path = shutil.which(name)
        if path and subprocess.run([path, "--version"], capture_output=True).returncode == 0:
            return path
    return None


GNU_SED = _gnu_sed()

HERE = os.path.dirname(os.path.abspath(__file__))
APORT = os.path.dirname(HERE)
DROPIN = os.path.join(APORT, "10-nexusq-wifi-on-at-boot.conf")


def exec_start_pre():
    with open(DROPIN) as f:
        text = f.read()
    m = re.search(r"^ExecStartPre=(.*)$", text, re.M)
    return m.group(1)


class TestWifiOnAtBoot(unittest.TestCase):
    def test_installed_under_networkmanager(self):
        with open(os.path.join(APORT, "APKBUILD")) as f:
            apkbuild = f.read()
        self.assertIn("/usr/lib/systemd/system/NetworkManager.service.d/10-nexusq-wifi-on-at-boot.conf", apkbuild)
        self.assertIn("\t10-nexusq-wifi-on-at-boot.conf\n", apkbuild)

    def test_missing_state_file_is_not_fatal(self):
        self.assertTrue(exec_start_pre().startswith("-"))

    @unittest.skipUnless(GNU_SED, "needs a GNU-compatible sed (macOS: brew install gnu-sed)")
    def test_the_switch_is_reset_and_nothing_else(self):
        argv = shlex.split(exec_start_pre().lstrip("-").replace("$$", "$"))
        self.assertEqual(argv[0], "/bin/sed")
        with tempfile.TemporaryDirectory() as d:
            state = os.path.join(d, "NetworkManager.state")
            with open(state, "w") as f:
                f.write("[main]\nNetworkingEnabled=true\nWirelessEnabled=false\nWWANEnabled=false\n")
            subprocess.run([GNU_SED, *argv[1:-1], state], check=True)
            with open(state) as f:
                self.assertEqual(f.read(), "[main]\nNetworkingEnabled=true\nWirelessEnabled=true\nWWANEnabled=false\n")


if __name__ == "__main__":
    unittest.main()
