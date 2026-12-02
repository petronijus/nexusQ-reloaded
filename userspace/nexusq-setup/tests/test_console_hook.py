"""The console wizard's systemd hooks: an instant marker check for the
start job, the flag that keeps the login prompt off tty1, and handing tty1
back without stopping the desktop. Also the getty drop-in itself: it must
never run a command (2026-12-02, the Prague Q: getty's ExecCondition hung
tty1 up and killed the wizard)."""

import configparser
import os
import re
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.join(HERE, "..")
HOOK = os.path.join(PKG, "nexusq-setup-console-hook")
UNIT = os.path.join(PKG, "nexusq-setup-console.service")
DROPIN = os.path.join(PKG, "getty-tty1-nexusq-setup.conf")


def run(arg, marker="/nonexistent/setup.json", tinydm="inactive", run_dir=None, held=False, jobs=""):
    with tempfile.TemporaryDirectory() as d:
        log = os.path.join(d, "calls")
        flag = os.path.join(run_dir or d, "tty1")
        if held:
            open(flag, "w").close()
        # every call records whether the tty1 flag existed at that moment
        with open(os.path.join(d, "systemctl"), "w") as f:
            f.write(
                f"#!/bin/sh\nif [ -e {flag} ]; then h=held; else h=free; fi\n"
                f'echo "$* [$h]" >> {log}\n[ "$1" = show ] && echo {tinydm}\n'
                f'[ "$1" = list-jobs ] && [ -n "{jobs}" ] && echo "{jobs}"\nexit 0\n'
            )
        os.chmod(os.path.join(d, "systemctl"), 0o755)
        env = dict(
            os.environ,
            PATH=d + os.pathsep + os.environ["PATH"],
            NEXUSQ_SETUP_CONF=marker,
            NQ_SETUP_RUN_DIR=run_dir or d,
        )
        r = subprocess.run(["/bin/sh", HOOK, arg], env=env, capture_output=True, text=True)
        calls = []
        if os.path.exists(log):
            with open(log) as f:
                calls = f.read().splitlines()
        return r.returncode, calls


class TestFresh(unittest.TestCase):
    def test_no_marker_is_fresh(self):
        self.assertEqual(run("fresh")[0], 0)

    def test_a_done_marker_is_not(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            f.write('{"done": true, "via": "app", "at": "x"}')
        self.addCleanup(os.unlink, f.name)
        rc, calls = run("fresh", marker=f.name)
        self.assertEqual(rc, 1)
        self.assertEqual(calls, [], "the condition asks nobody: it holds up the boot")

    def test_a_marker_that_is_not_done_is_fresh(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            f.write('{"done": false}')
        self.addCleanup(os.unlink, f.name)
        self.assertEqual(run("fresh", marker=f.name)[0], 0)


class TestHoldTty(unittest.TestCase):
    def test_creates_the_flag_and_asks_nobody(self):
        with tempfile.TemporaryDirectory() as d:
            rc, calls = run("hold-tty", run_dir=d)
            self.assertEqual(rc, 0)
            self.assertTrue(os.path.exists(os.path.join(d, "tty1")))
            self.assertEqual(calls, [])


class TestReleaseTty(unittest.TestCase):
    def test_the_login_prompt_comes_back(self):
        rc, calls = run("release-tty", tinydm="inactive", held=True)
        self.assertEqual(rc, 0)
        self.assertIn("--no-block start getty@tty1.service [free]", calls)

    def test_nothing_to_do_when_the_wizard_never_held_tty1(self):
        # a set-up Q: ExecCondition skipped the unit, systemd still runs
        # ExecStopPost, inside the start job getty and the boot wait for
        rc, calls = run("release-tty", held=False)
        self.assertEqual(rc, 0)
        self.assertEqual(calls, [])

    def test_never_cancels_a_queued_desktop_start(self):
        # tinydm still waiting for nexusq-sgx reads "inactive"; a getty start
        # would cancel it (Conflicts=)
        rc, calls = run("release-tty", held=True, jobs="1234 tinydm.service start waiting")
        self.assertEqual(rc, 0)
        self.assertFalse(any("start getty" in c for c in calls), calls)

    def test_the_flag_is_gone_before_the_getty_starts(self):
        # with the flag still there, getty's ConditionPathExists=! skips it and
        # tty1 is left with no login prompt at all
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "tty1"), "w").close()
            rc, calls = run("release-tty", run_dir=d)
            self.assertEqual(rc, 0)
            self.assertIn("--no-block start getty@tty1.service [free]", calls)
            self.assertFalse(os.path.exists(os.path.join(d, "tty1")))

    def test_the_flag_goes_even_while_the_desktop_has_tty1(self):
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "tty1"), "w").close()
            run("release-tty", tinydm="active", run_dir=d)
            self.assertFalse(os.path.exists(os.path.join(d, "tty1")))

    def test_never_while_the_desktop_has_tty1(self):
        # tinydm Conflicts= getty@tty1: starting it would stop the desktop
        for state in ("active", "activating", "reloading"):
            rc, calls = run("release-tty", tinydm=state, held=True)
            self.assertEqual(rc, 0)
            self.assertFalse(any("start getty" in c for c in calls), state)

    def test_usage(self):
        self.assertEqual(run("bogus")[0], 2)


def ini(path):
    c = configparser.ConfigParser(strict=False, interpolation=None)
    c.optionxform = str
    with open(path) as f:
        c.read_string(f.read())
    return c


class TestGettyDropIn(unittest.TestCase):
    def test_runs_no_command(self):
        # Every Exec* of getty@tty1 gets its TTYVHangup=: running one hangs tty1
        # up under the wizard. Only PID 1's own Condition* may decide.
        with open(DROPIN) as f:
            lines = [ln.strip() for ln in f if ln.strip() and not ln.lstrip().startswith("#")]
        self.assertFalse([ln for ln in lines if ln.startswith("Exec")], lines)
        self.assertNotIn("Service", ini(DROPIN).sections())

    def test_one_flag_path_across_unit_hook_and_dropin(self):
        cond = ini(DROPIN)["Unit"]["ConditionPathExists"]
        self.assertTrue(cond.startswith("!"), cond)
        flag = cond[1:]
        with open(HOOK) as f:
            m = re.search(r'HOLD="\$\{NQ_SETUP_RUN_DIR:-([^}]+)\}/(\w+)"', f.read())
        self.assertEqual(flag, f"{m.group(1)}/{m.group(2)}")
        svc = ini(UNIT)["Service"]
        self.assertEqual("/run/" + svc["RuntimeDirectory"], os.path.dirname(flag))
        self.assertIn("console-hook hold-tty", svc["ExecStartPre"])
        self.assertIn("console-hook release-tty", svc["ExecStopPost"])


class TestConsoleUnit(unittest.TestCase):
    def test_leaving_the_wizard_is_not_a_failed_unit(self):
        # seen on the Prague Q 2026-12-02: Quit left the unit "failed"
        with open(os.path.join(PKG, "nexusq-setup")) as f:
            m = re.search(r"EXIT_DONE, EXIT_LEFT, EXIT_USAGE, EXIT_UNREACHABLE = (\d+), (\d+), (\d+), (\d+)", f.read())
        done, left, usage, unreachable = m.groups()
        ok = ini(UNIT)["Service"].get("SuccessExitStatus", "").split()
        self.assertIn(left, ok)
        self.assertNotIn(unreachable, ok)
        self.assertNotIn(usage, ok)

    def test_a_crash_is_still_a_failed_unit(self):
        # an uncaught Python exception exits 1: it must not read as "left"
        ok = ini(UNIT)["Service"].get("SuccessExitStatus", "").split()
        self.assertNotIn("1", ok)

    def test_the_desktop_takes_tty1_only_after_the_wizard_let_go(self):
        # tinydm owns tty1 too; our ExecStopPost and exit revert tty1, so the
        # wizard must be stopped and gone before tinydm starts
        unit = ini(UNIT)["Unit"]
        self.assertIn("tinydm.service", unit["Conflicts"].split())
        self.assertIn("tinydm.service", unit["Before"].split())


if __name__ == "__main__":
    unittest.main()
