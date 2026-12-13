"""The bridge's _nexusq._tcp advertisement survives an avahi restart.

publish_mdns() runs one long-lived avahi-publish-service. Without --no-fail,
that process exits as soon as avahi-daemon goes away, and nothing starts it
again: the record is gone until nexusq-control itself restarts, and the app no
longer finds the Q by mDNS. Any avahi restart does it -- an avahi package
upgrade, and device r139's post-upgrade, which restarts avahi to widen its
interfaces to eth0 (found on the Prague Q, 2026-12-13: the publisher sat as a
zombie child of the bridge). With --no-fail avahi-publish reconnects and
re-registers by itself ("Disconnected, reconnecting ..."), measured on the Q.
"""

import importlib.machinery
import importlib.util
import os
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
DAEMON = os.path.join(HERE, "..", "nexusq-control")


def load_daemon():
    spec = importlib.util.spec_from_loader(
        "nexusq_control", importlib.machinery.SourceFileLoader("nexusq_control", DAEMON)
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class PublishMdns(unittest.TestCase):
    def setUp(self):
        self.mod = load_daemon()
        self.mod._MDNS = None

    def test_the_publisher_outlives_an_avahi_restart(self):
        with patch.object(self.mod.subprocess, "Popen") as popen:
            self.mod.publish_mdns()
        argv = popen.call_args.args[0]
        self.assertEqual(argv[0], "avahi-publish-service")
        self.assertIn("--no-fail", argv)
        # the options come before the positional name/type/port
        self.assertLess(argv.index("--no-fail"), argv.index("_nexusq._tcp"))
        self.assertEqual(argv[argv.index("_nexusq._tcp") + 1], str(self.mod.PORT))


if __name__ == "__main__":
    unittest.main()
