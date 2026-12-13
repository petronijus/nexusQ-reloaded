"""Every service the Q offers on its home network answers on the same interfaces.

GitHub #11: on Ethernet with the Wi-Fi off, a Q vanished from the network,
because the firewall drop-ins, avahi and librespot all named wlan0 (or wlan*)
alone. The list now lives in nq-lan.sh (NQ_LAN_IFACES); this test holds the
firewall drop-ins and the avahi setting in the package scripts to that list,
and keeps the USB gadget (usb0) out of all of them.
"""

import re
import unittest
from pathlib import Path

AP = Path(__file__).resolve().parent.parent


def lan_ifaces():
    m = re.search(r'NQ_LAN_IFACES="\$\{NQ_LAN_IFACES:-([^}]*)\}"', (AP / "nq-lan.sh").read_text())
    return m.group(1).split()


class LanInterfaces(unittest.TestCase):
    def test_the_list_is_wifi_and_ethernet(self):
        self.assertEqual(lan_ifaces(), ["wlan0", "eth0"])

    def test_every_service_drop_in_accepts_exactly_the_lan_interfaces(self):
        want = "{ " + ", ".join(f'"{i}"' for i in lan_ifaces()) + " }"
        drop_ins = sorted(AP.glob("[0-9][0-9]_*.nft"))
        self.assertTrue(drop_ins, "no nftables drop-ins found")
        for f in drop_ins:
            rules = [ln.strip() for ln in f.read_text().splitlines() if ln.strip().startswith("iifname")]
            self.assertTrue(rules, f"{f.name}: no iifname rule")
            for r in rules:
                with self.subTest(drop_in=f.name, rule=r):
                    self.assertTrue(r.startswith(f"iifname {want} "), f"{f.name}: {r}")
                    self.assertNotIn("usb", r)

    def test_avahi_is_limited_to_the_lan_interfaces(self):
        want = "allow-interfaces=" + ",".join(lan_ifaces())
        for script in ("device-google-steelhead.post-install", "device-google-steelhead.post-upgrade"):
            with self.subTest(script=script):
                self.assertIn(want, (AP / script).read_text())

    def test_librespot_reads_the_addresses_right_before_it_starts(self):
        # On a cabled Q eth0 has an address long before wlan0 associates; the
        # PulseAudio wait (up to 30 s) sits between the first read and the
        # exec, and the rebind dispatcher cannot see the wrapper. The list the
        # exec uses must be read after that wait (fleet review of r139).
        lines = (AP / "librespot-nexusq").read_text().splitlines()
        reads = [i for i, ln in enumerate(lines) if ln.strip() == "WIP=$(lan_ipv4s)"]
        wait = next(i for i, ln in enumerate(lines) if ln.startswith("wait_for_pulse"))
        exec_ = next(i for i, ln in enumerate(lines) if ln.startswith("exec /usr/bin/librespot"))
        self.assertTrue(reads, "the wrapper no longer reads lan_ipv4s")
        self.assertTrue(wait < reads[-1] < exec_, (wait, reads, exec_))


if __name__ == "__main__":
    unittest.main()
