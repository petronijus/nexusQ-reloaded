"""brcmfmac module options of the BCM4330 (device r137).

feature_disable is one value for all the firmware features brcmfmac must not
use: a second `options brcmfmac feature_disable=` line would replace the first,
so both bits must be in the one line. Bit indexes are BRCMF_FEAT_LIST in
drivers/net/wireless/broadcom/brcm80211/brcmfmac/feature.h (6.18).
Scope: the aport's own *.conf files, which are the only place the image sets
brcmfmac options (no kernel command line, nothing in docker-build.sh).
"""

import glob
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
APORT = os.path.join(HERE, "..")
P2P = 1 << 4
FWSUP = 1 << 13  # in-firmware supplicant: never completes the 4-way handshake


def feature_disable_values():
    vals = []
    for conf in sorted(glob.glob(os.path.join(APORT, "*.conf"))):
        with open(conf, encoding="utf-8") as f:
            for line in f:
                line = line.split("#", 1)[0]
                if re.match(r"\s*options\s+brcmfmac\b", line):
                    vals += [int(v, 0) for v in re.findall(r"\bfeature_disable=(\S+)", line)]
    return vals


class FeatureDisableTest(unittest.TestCase):
    def test_one_value_only(self):
        self.assertEqual(len(feature_disable_values()), 1, "feature_disable must be set exactly once")

    def test_p2p_disabled(self):
        self.assertTrue(feature_disable_values()[0] & P2P)

    def test_firmware_supplicant_disabled(self):
        self.assertTrue(feature_disable_values()[0] & FWSUP)


if __name__ == "__main__":
    unittest.main()
