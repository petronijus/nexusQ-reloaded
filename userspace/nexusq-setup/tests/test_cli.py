"""`nexusq-setup` as units and people call it: --needed for the first-run
conditions, and the messages when the Q's service cannot help."""

import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "nexusq-setup")


class Server:
    """A bridge on a free port answering getSetupState from `reply`."""

    def __init__(self, reply):
        self.reply = reply
        self.srv = socket.socket()
        self.srv.bind(("127.0.0.1", 0))
        self.srv.listen(4)
        self.port = self.srv.getsockname()[1]
        threading.Thread(target=self.loop, daemon=True).start()

    def loop(self):
        while True:
            try:
                conn, _ = self.srv.accept()
            except OSError:
                return
            with conn, conn.makefile("rwb") as f:
                for line in f:
                    req = json.loads(line)
                    f.write(json.dumps({"id": req["id"], **self.reply(req)}).encode() + b"\n")
                    f.flush()

    def close(self):
        self.srv.close()


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


class TestCli(unittest.TestCase):
    def run_cli(self, *args, port, marker="/nonexistent/setup.json"):
        env = dict(os.environ, NEXUSQ_BRIDGE_PORT=str(port), NEXUSQ_SETUP_CONF=marker)
        return subprocess.run([sys.executable, SCRIPT, *args], env=env, capture_output=True, text=True, timeout=30)

    def serve(self, reply):
        s = Server(reply)
        self.addCleanup(s.close)
        return s.port

    def test_needed_on_a_fresh_q(self):
        port = self.serve(lambda req: {"ok": True, "result": {"done": False}})
        self.assertEqual(self.run_cli("--needed", port=port).returncode, 0)

    def test_not_needed_once_set_up(self):
        port = self.serve(lambda req: {"ok": True, "result": {"done": True, "via": "app"}})
        self.assertEqual(self.run_cli("--needed", port=port).returncode, 1)

    def test_needed_falls_back_to_the_marker_without_the_service(self):
        port = free_port()
        self.assertEqual(self.run_cli("--needed", port=port).returncode, 0)
        with tempfile.TemporaryDirectory() as d:
            marker = os.path.join(d, "setup.json")
            with open(marker, "w") as f:
                json.dump({"done": True, "via": "console"}, f)
            self.assertEqual(self.run_cli("--needed", port=port, marker=marker).returncode, 1)

    def test_if_needed_on_a_set_up_q_starts_nothing(self):
        port = self.serve(lambda req: {"ok": True, "result": {"done": True}})
        r = self.run_cli("--gui", "--if-needed", port=port)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stderr, "")

    def test_unreachable_service_is_said_plainly(self):
        r = self.run_cli(port=free_port())
        self.assertEqual(r.returncode, 3)
        self.assertIn("nexusq-control", r.stderr)

    def test_an_old_bridge_asks_for_an_update(self):
        port = self.serve(lambda req: {"ok": False, "error": {"code": "unknown_method", "message": req["method"]}})
        r = self.run_cli(port=port)
        self.assertEqual(r.returncode, 3)
        self.assertIn("too old", r.stderr)

    def test_usage(self):
        r = self.run_cli("--via", "phone", port=free_port())
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
