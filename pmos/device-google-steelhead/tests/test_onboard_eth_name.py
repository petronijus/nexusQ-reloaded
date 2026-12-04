"""The on-board NIC keeps the name the Q's network profiles use (device r138).

systemd 263 renamed the smsc95xx behind EHCI port 1 to enu1; the baked
NetworkManager profiles and eth-no-auto-default.conf name eth0, so the .link
file must pin exactly that name, match only that device, and sort before
99-default.link (the first matching .link file wins).
"""

import configparser
import fnmatch
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
APORT = os.path.join(HERE, "..")
LINK = "10-nexusq-onboard-eth.link"


def ini(name):
    c = configparser.ConfigParser(interpolation=None, strict=False)
    c.optionxform = str
    with open(os.path.join(APORT, name), encoding="utf-8") as f:
        c.read_string(f.read())
    return c


class OnboardEthNameTest(unittest.TestCase):
    def test_sorts_before_99_default(self):
        self.assertLess(LINK, "99-default.link")

    def test_matches_only_the_onboard_nic(self):
        m = ini(LINK)["Match"]
        self.assertEqual(m["Driver"], "smsc95xx")
        pat = m["Path"]
        # 6.18 and 6.12 name the EHCI platform device differently; apk never
        # updates a unit's kernel, so both must match.
        for path in ("platform-4a064c00.usb-usb-0:1:1.0", "platform-4a064c00.ehci-usb-0:1:1.0"):
            self.assertTrue(fnmatch.fnmatchcase(path, pat), path)
        for path in (
            "platform-4a0ab000.usb_otg_hs-usb-0:1:1.0",  # the OTG port: a dongle
            "platform-4a064c00.usb-usb-0:1.2:1.0",  # behind a hub
            "platform-4a064c00.usb-usb-0:2:1.0",  # another port
        ):
            self.assertFalse(fnmatch.fnmatchcase(path, pat), path)

    def test_name_is_what_the_profiles_use(self):
        link = ini(LINK)["Link"]
        self.assertEqual(link.get("NamePolicy", ""), "", "a policy would win over Name=")
        for prof in ("eth-lan.nmconnection", "eth-direct.nmconnection"):
            self.assertEqual(ini(prof)["connection"]["interface-name"], link["Name"], prof)
        with open(os.path.join(APORT, "eth-no-auto-default.conf"), encoding="utf-8") as f:
            self.assertIn(link["Name"], re.findall(r"^no-auto-default=(\S+)", f.read(), re.M))

    def test_installed_by_the_package(self):
        with open(os.path.join(APORT, "APKBUILD"), encoding="utf-8") as f:
            ab = f.read()
        self.assertIn(f"\t{LINK}\n", ab)
        self.assertIn(f'"$pkgdir"/usr/lib/systemd/network/{LINK}', ab)


if __name__ == "__main__":
    unittest.main()
