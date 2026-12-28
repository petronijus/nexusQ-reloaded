"""nq-apk-restore: put back files an apk transaction deleted (device r136).

The case it exists for (2026-12-02): systemd-udevd 262 -> 263 on a unit whose
/bin links to usr/bin deletes /usr/bin/udevadm; the trigger restores it from
the package the transaction installed, still in the OTA job's cache. These
tests build a fake root (apk database, cache of v2 .apk files with apk's
per-file SHA1 in the PAX headers) and check what is restored and what never is.
"""

import hashlib
import importlib.machinery
import importlib.util
import io
import os
import stat
import tarfile
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "..", "nq-apk-restore")


def load():
    loader = importlib.machinery.SourceFileLoader("nq_apk_restore", TOOL)
    spec = importlib.util.spec_from_loader("nq_apk_restore", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


def make_apk(path, files, corrupt=()):
    """A v2-style package: one gzip'd tar, each member with apk's SHA1 header.
    files: {name: bytes (a file) or ("->", target) (a symlink)}."""
    with tarfile.open(path, "w:gz", format=tarfile.PAX_FORMAT) as t:
        info = tarfile.TarInfo(".PKGINFO")
        data = b"pkgname = x\n"
        info.size = len(data)
        t.addfile(info, io.BytesIO(data))
        for name, content in files.items():
            info = tarfile.TarInfo(name)
            if isinstance(content, tuple):
                info.type = tarfile.SYMTYPE
                info.linkname = content[1]
                info.mode = 0o777
                digest = hashlib.sha1(content[1].encode()).hexdigest()
                info.pax_headers = {"APK-TOOLS.checksum.SHA1": digest}
                t.addfile(info)
            else:
                info.mode = 0o755
                info.uid = os.getuid()
                info.gid = os.getgid()
                digest = hashlib.sha1(content).hexdigest()
                if name in corrupt:
                    digest = "0" * 40
                info.pax_headers = {"APK-TOOLS.checksum.SHA1": digest}
                info.size = len(content)
                t.addfile(info, io.BytesIO(content))


class Root:
    """A fake root: files on disk, an apk database, a cache directory."""

    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        self.cache = os.path.join(self.root, "var/cache/nexusq-ota")
        os.makedirs(self.cache)
        os.makedirs(os.path.join(self.root, "lib/apk/db"))
        self.db = []

    def put(self, path, content):
        p = os.path.join(self.root, path)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if isinstance(content, tuple):
            os.symlink(content[1], p)
        else:
            with open(p, "wb") as f:
                f.write(content)

    def package(self, name, version, files):
        """Database entry: P, V, then F/R per directory."""
        self.db.append(f"P:{name}\nV:{version}\n")
        dirs = {}
        for path in files:
            d, base = path.rsplit("/", 1)
            dirs.setdefault(d, []).append(base)
        for d, names in dirs.items():
            self.db[-1] += f"F:{d}\n" + "".join(f"R:{n}\nZ:Q1x=\n" for n in names)

    def write_db(self):
        with open(os.path.join(self.root, "lib/apk/db/installed"), "w") as f:
            f.write("\n".join(self.db) + "\n")

    def cached(self, name, version, files, corrupt=()):
        make_apk(os.path.join(self.cache, f"{name}-{version}.0123abcd.apk"), files, corrupt)

    def path(self, p):
        return os.path.join(self.root, p)

    def merge_lib(self):
        """/lib -> usr/lib, as on a unit (the database moves with it)."""
        os.makedirs(self.path("usr"), exist_ok=True)
        os.rename(self.path("lib"), self.path("usr/lib"))
        os.symlink("usr/lib", self.path("lib"))


UDEVADM_263 = b"\x7fELF udevadm 263"
UDEVADM_262 = b"\x7fELF udevadm 262"
HWDB_263 = b"hwdb 263"
HWDB_262 = b"hwdb 262"


class RestoreTest(unittest.TestCase):
    def setUp(self):
        self.r = Root()
        self.addCleanup(self.r.tmp.cleanup)
        self.mod = load()
        self.mod.ROOT = self.r.root
        self.mod.CACHES = ["/var/cache/nexusq-ota", "/etc/apk/cache"]

    def run_tool(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = self.mod.main(list(argv))
        return rc, out.getvalue(), err.getvalue()

    def udevd_after_the_bad_upgrade(self):
        """systemd-udevd 263 is on disk except udevadm, which the removal of
        262's bin/udevadm took; the database still lists it."""
        r = self.r
        os.makedirs(r.path("usr/bin"))
        r.put("usr/lib/udev/hwdb.bin", HWDB_263)
        r.put("usr/lib/systemd/systemd-udevd", ("->", "../../bin/udevadm"))
        r.package(
            "systemd-udevd",
            "263_rc1-r0",
            ["usr/bin/udevadm", "usr/lib/udev/hwdb.bin", "usr/lib/systemd/systemd-udevd"],
        )
        r.write_db()
        files = {
            "usr/bin/udevadm": UDEVADM_263,
            "usr/lib/udev/hwdb.bin": HWDB_263,
            "usr/lib/systemd/systemd-udevd": ("->", "../../bin/udevadm"),
        }
        return files

    def udevd_inside_the_transaction(self, listed=("bin/udevadm", "usr/bin/udevadm")):
        """The same loss as the trigger meets it: /bin links to usr/bin, and
        the database still describes 262, which listed udevadm under both."""
        r = self.r
        os.makedirs(r.path("usr/bin"))
        os.symlink("usr/bin", r.path("bin"))
        r.put("usr/lib/udev/hwdb.bin", HWDB_263)
        r.package("systemd-udevd", "262-r6", [*listed, "usr/lib/udev/hwdb.bin"])
        r.write_db()
        r.cached(
            "systemd-udevd",
            "262-r6",
            {
                "bin/udevadm": ("->", "../usr/bin/udevadm"),
                "usr/bin/udevadm": UDEVADM_262,
                "usr/lib/udev/hwdb.bin": HWDB_262,
            },
        )
        return {"usr/bin/udevadm": UDEVADM_263, "usr/lib/udev/hwdb.bin": HWDB_263}

    def opened_packages(self):
        """The names of the cached packages the tool opens from now on."""
        opened = []
        real = tarfile.open

        def spy(name, *a, **k):
            opened.append(os.path.basename(name))
            return real(name, *a, **k)

        self.mod.tarfile.open = spy
        self.addCleanup(setattr, self.mod.tarfile, "open", real)
        return opened

    def test_restores_udevadm_from_the_installed_package(self):
        files = self.udevd_after_the_bad_upgrade()
        self.r.cached("systemd-udevd", "263_rc1-r0", files)
        rc, _, err = self.run_tool()
        self.assertEqual(rc, 0, err)
        with open(self.r.path("usr/bin/udevadm"), "rb") as f:
            self.assertEqual(f.read(), UDEVADM_263)
        self.assertEqual(stat.S_IMODE(os.stat(self.r.path("usr/bin/udevadm")).st_mode), 0o755)
        self.assertIn("restored /usr/bin/udevadm", err)
        self.assertEqual(self.mod.missing_files(self.r.root), [])

    def test_check_lists_without_touching(self):
        files = self.udevd_after_the_bad_upgrade()
        self.r.cached("systemd-udevd", "263_rc1-r0", files)
        rc, out, _ = self.run_tool("--check")
        self.assertEqual(rc, self.mod.EXIT_MISSING)
        self.assertEqual(out, "systemd-udevd\tusr/bin/udevadm\n")
        self.assertFalse(os.path.lexists(self.r.path("usr/bin/udevadm")))

    def test_nothing_missing_is_quiet(self):
        r = self.r
        r.put("usr/bin/udevadm", UDEVADM_263)
        r.package("systemd-udevd", "263_rc1-r0", ["usr/bin/udevadm"])
        r.write_db()
        self.assertEqual(self.run_tool(), (0, "", ""))
        self.assertEqual(self.run_tool("--check"), (0, "", ""))

    def test_picks_the_version_on_disk_whatever_the_database_says(self):
        # apk may not have rewritten its database yet when the trigger runs:
        # the version is chosen by the files on disk, not by V:.
        files = self.udevd_after_the_bad_upgrade()
        self.r.cached(
            "systemd-udevd",
            "262-r6",
            {"usr/bin/udevadm": UDEVADM_262, "usr/lib/udev/hwdb.bin": HWDB_262},
        )
        self.r.cached("systemd-udevd", "263_rc1-r0", files)
        rc, _, err = self.run_tool()
        self.assertEqual(rc, 0, err)
        with open(self.r.path("usr/bin/udevadm"), "rb") as f:
            self.assertEqual(f.read(), UDEVADM_263)

    def test_never_uses_another_version(self):
        self.udevd_after_the_bad_upgrade()
        self.r.cached(
            "systemd-udevd",
            "262-r6",
            {"usr/bin/udevadm": UDEVADM_262, "usr/lib/udev/hwdb.bin": HWDB_262},
        )
        rc, _, err = self.run_tool()
        self.assertEqual(rc, self.mod.EXIT_MISSING)
        self.assertFalse(os.path.lexists(self.r.path("usr/bin/udevadm")))
        self.assertIn("apk fix systemd-udevd", err)

    def test_a_copy_that_fails_its_checksum_is_not_used(self):
        files = self.udevd_after_the_bad_upgrade()
        self.r.cached("systemd-udevd", "263_rc1-r0", files, corrupt=("usr/bin/udevadm",))
        rc, _, err = self.run_tool()
        self.assertEqual(rc, self.mod.EXIT_MISSING)
        self.assertFalse(os.path.lexists(self.r.path("usr/bin/udevadm")))
        self.assertIn("does not match its checksum", err)

    def test_no_cached_package_leaves_it_for_apk_fix(self):
        self.udevd_after_the_bad_upgrade()
        rc, _, err = self.run_tool()
        self.assertEqual(rc, self.mod.EXIT_MISSING)
        self.assertIn("WARNING /usr/bin/udevadm of systemd-udevd is missing", err)

    def test_a_package_whose_name_prefixes_another_is_not_confused(self):
        # A file of `systemd` is missing; `systemd-udevd-263...apk` starts with
        # `systemd-` but is another package (a version starts with a digit).
        r = self.r
        os.makedirs(r.path("usr/bin"))
        r.put("usr/lib/udev/hwdb.bin", HWDB_263)
        r.package("systemd", "263_rc1-r0", ["usr/bin/udevadm", "usr/lib/udev/hwdb.bin"])
        r.write_db()
        r.cached("systemd-udevd", "263_rc1-r0", {"usr/bin/udevadm": UDEVADM_263, "usr/lib/udev/hwdb.bin": HWDB_263})
        rc, _, _ = self.run_tool()
        self.assertEqual(rc, self.mod.EXIT_MISSING)
        self.assertFalse(os.path.lexists(r.path("usr/bin/udevadm")))

    def test_restores_a_symlink(self):
        r = self.r
        r.put("usr/bin/udevadm", UDEVADM_263)
        r.put("usr/lib/udev/hwdb.bin", HWDB_263)
        r.package(
            "systemd-udevd",
            "263_rc1-r0",
            ["usr/bin/udevadm", "usr/lib/udev/hwdb.bin", "usr/lib/systemd/systemd-udevd"],
        )
        r.write_db()
        os.makedirs(r.path("usr/lib/systemd"))
        r.cached(
            "systemd-udevd",
            "263_rc1-r0",
            {
                "usr/bin/udevadm": UDEVADM_263,
                "usr/lib/udev/hwdb.bin": HWDB_263,
                "usr/lib/systemd/systemd-udevd": ("->", "../../bin/udevadm"),
            },
        )
        rc, _, err = self.run_tool()
        self.assertEqual(rc, 0, err)
        self.assertEqual(os.readlink(r.path("usr/lib/systemd/systemd-udevd")), "../../bin/udevadm")

    def test_a_dangling_link_counts_as_present(self):
        # systemd-udevd -> udevadm is dangling while udevadm is gone; only
        # udevadm is missing, the link is what the package shipped.
        self.udevd_after_the_bad_upgrade()
        missing = self.mod.missing_files(self.r.root)
        self.assertEqual(missing, [("systemd-udevd", "usr/bin/udevadm")])

    def test_never_writes_over_an_existing_path(self):
        files = self.udevd_after_the_bad_upgrade()
        self.r.cached("systemd-udevd", "263_rc1-r0", files)
        t = tarfile.open(os.path.join(self.r.cache, "systemd-udevd-263_rc1-r0.0123abcd.apk"), "r:gz")
        m = t.getmember("usr/bin/udevadm")
        self.r.put("usr/bin/udevadm", b"appeared meanwhile")
        self.assertFalse(self.mod._place(t, m, self.r.path("usr/bin/udevadm")))
        with open(self.r.path("usr/bin/udevadm"), "rb") as f:
            self.assertEqual(f.read(), b"appeared meanwhile")
        self.assertEqual([n for n in os.listdir(self.r.path("usr/bin")) if n.startswith(".nq-apk-restore")], [])
        t.close()

    def test_trigger_mode_restores_and_never_fails(self):
        self.r.cached("systemd-udevd", "263_rc1-r0", self.udevd_inside_the_transaction())
        rc, _, err = self.run_tool("--trigger")
        self.assertEqual(rc, 0)
        self.assertIn("restored /usr/bin/udevadm", err)
        with open(self.r.path("usr/bin/udevadm"), "rb") as f:
            self.assertEqual(f.read(), UDEVADM_263)

    def test_trigger_mode_does_not_cry_wolf_over_a_stale_database(self):
        # Inside the transaction the database still lists the replaced
        # version's files: no per-file WARNING, one line pointing at --check.
        self.udevd_inside_the_transaction()
        rc, _, err = self.run_tool("--trigger")
        self.assertEqual(rc, 0)
        self.assertNotIn("WARNING", err)
        self.assertIn("nq-apk-restore --check", err)

    def test_trigger_mode_opens_no_package_for_files_an_upgrade_removed(self):
        # The cottage Q, 2026-12-23: 104 upgraded packages had dropped a file
        # (libfoo.so.1 -> libfoo.so.2). Unpacking all of them from the cache
        # took 7 minutes, with the database still unwritten. Such a file was
        # listed under its real path only, so no link can have misled apk.
        r = self.r
        os.makedirs(r.path("usr/bin"))
        os.symlink("usr/bin", r.path("bin"))
        r.merge_lib()
        r.put("usr/lib/libfoo.so.2", b"foo 2")
        r.package("foo", "1-r0", ["usr/lib/libfoo.so.1", "usr/bin/foo-old"])
        r.write_db()
        r.cached("foo", "1-r0", {"usr/lib/libfoo.so.1": b"foo 1", "usr/bin/foo-old": b"old"})
        r.cached("foo", "2-r0", {"usr/lib/libfoo.so.2": b"foo 2"})
        opened = self.opened_packages()
        rc, _, err = self.run_tool("--trigger")
        self.assertEqual(rc, 0)
        self.assertEqual(opened, [])
        # Still counted: after a hand-run `apk upgrade` this line is the only
        # pointer to --check.
        self.assertIn("2 file(s)", err)
        self.assertIn("nq-apk-restore --check", err)

    def test_trigger_mode_opens_only_the_package_that_lost_a_file(self):
        r = self.r
        r.package("foo", "1-r0", ["usr/lib/libfoo.so.1"])
        r.cached("foo", "2-r0", {"usr/lib/libfoo.so.2": b"foo 2"})
        r.cached("systemd-udevd", "263_rc1-r0", self.udevd_inside_the_transaction())
        opened = self.opened_packages()
        _, _, err = self.run_tool("--trigger")
        self.assertIn("restored /usr/bin/udevadm", err)
        self.assertEqual({n.rsplit("-", 2)[0] for n in opened}, {"systemd-udevd"})

    def test_trigger_mode_restores_a_file_that_moved_out_of_the_alias(self):
        # The old version listed only bin/udevadm, the new one ships
        # usr/bin/udevadm: removing the old entry deletes the new file.
        files = self.udevd_inside_the_transaction(listed=("bin/udevadm",))
        self.r.cached("systemd-udevd", "263_rc1-r0", files)
        rc, _, err = self.run_tool("--trigger")
        self.assertEqual(rc, 0)
        self.assertIn("restored /usr/bin/udevadm", err)
        with open(self.r.path("usr/bin/udevadm"), "rb") as f:
            self.assertEqual(f.read(), UDEVADM_263)

    def test_trigger_mode_follows_a_chain_of_links(self):
        # systemd's init on a unit: listed as sbin/init and usr/sbin/init, with
        # /sbin -> usr/sbin and /usr/sbin -> bin; the new version ships
        # usr/bin/init. One lost file, restored once.
        r = self.r
        os.makedirs(r.path("usr/bin"))
        os.symlink("bin", r.path("usr/sbin"))
        os.symlink("usr/sbin", r.path("sbin"))
        r.put("usr/lib/systemd/systemd", b"systemd 263")
        r.package("systemd", "262-r6", ["sbin/init", "usr/sbin/init", "usr/lib/systemd/systemd"])
        r.write_db()
        self.assertEqual(self.mod.lost_through_links(self.mod.missing_files()), [("systemd", "usr/bin/init")])
        init = ("->", "../lib/systemd/systemd")
        r.cached("systemd", "263-r0", {"usr/bin/init": init, "usr/lib/systemd/systemd": b"systemd 263"})
        rc, _, err = self.run_tool("--trigger")
        self.assertEqual((rc, err.count("restored")), (0, 1), err)
        self.assertNotIn("not on disk", err)
        self.assertEqual(os.readlink(r.path("usr/bin/init")), init[1])

    def test_trigger_mode_finds_a_loss_below_an_alias_and_across_packages(self):
        # /lib -> usr/lib, a directory below it, and the two entries in two
        # packages: `old` listed the alias path, `new` owns the real file.
        r = self.r
        r.merge_lib()
        os.makedirs(r.path("usr/lib/udev/rules.d"))
        r.put("usr/lib/udev/new.conf", b"conf")
        r.package("old", "1-r0", ["lib/udev/rules.d/50-x.rules"])
        r.package("new", "1-r0", ["usr/lib/udev/rules.d/50-x.rules", "usr/lib/udev/new.conf"])
        r.write_db()
        r.cached("new", "1-r0", {"usr/lib/udev/rules.d/50-x.rules": b"rule", "usr/lib/udev/new.conf": b"conf"})
        rc, _, err = self.run_tool("--trigger")
        self.assertEqual(rc, 0)
        with open(r.path("usr/lib/udev/rules.d/50-x.rules"), "rb") as f:
            self.assertEqual(f.read(), b"rule", err)

    def test_two_cached_versions_that_disagree_restore_nothing(self):
        # An old and a new udevd share every other file: the version on disk
        # cannot be told, so the file is not guessed.
        files = self.udevd_after_the_bad_upgrade()
        self.r.cached("systemd-udevd", "263_rc1-r0", files)
        self.r.cached("systemd-udevd", "263_rc0-r0", dict(files, **{"usr/bin/udevadm": UDEVADM_262}))
        rc, _, err = self.run_tool()
        self.assertEqual(rc, self.mod.EXIT_MISSING)
        self.assertFalse(os.path.lexists(self.r.path("usr/bin/udevadm")))
        self.assertIn("disagree", err)

    def test_two_cached_copies_that_agree_restore_it(self):
        files = self.udevd_after_the_bad_upgrade()
        self.r.cached("systemd-udevd", "263_rc1-r0", files)
        os.makedirs(self.r.path("etc/apk/cache"))
        make_apk(self.r.path("etc/apk/cache/systemd-udevd-263_rc1-r0.0123abcd.apk"), files)
        rc, _, err = self.run_tool()
        self.assertEqual(rc, 0, err)

    def test_only_the_merged_directories_are_scanned(self):
        # A file can only go through a /bin, /sbin, /lib or /usr/sbin link;
        # usr/share (most of the database) is not lstat-ed at all.
        r = self.r
        os.makedirs(r.path("usr/bin"))
        r.package("x", "1-r0", ["usr/share/x/data", "usr/bin/x", "lib/firmware/x.bin", "etc/x.conf"])
        r.write_db()
        self.assertEqual(self.mod.missing_files(r.root), [("x", "usr/bin/x"), ("x", "lib/firmware/x.bin")])

    def test_a_missing_verdict_is_not_a_crash_status(self):
        # A Python crash exits 1; "missing" must be told apart from it.
        self.assertNotIn(self.mod.EXIT_MISSING, (0, 1, 2))

    def test_never_restores_through_an_alias_link(self):
        # With a stale database the alias entry (bin/udevadm) is "missing" too;
        # placing it through /bin -> usr/bin would block the real file.
        r = self.r
        os.makedirs(r.path("usr/bin"))
        os.symlink("usr/bin", r.path("bin"))
        r.put("usr/lib/udev/hwdb.bin", HWDB_263)
        r.package("systemd-udevd", "262-r6", ["bin/udevadm", "usr/lib/udev/hwdb.bin"])
        r.write_db()
        r.cached(
            "systemd-udevd",
            "262-r6",
            {"bin/udevadm": ("->", "../usr/bin/udevadm"), "usr/lib/udev/hwdb.bin": HWDB_263},
        )
        rc, _, _ = self.run_tool()
        self.assertEqual(rc, self.mod.EXIT_MISSING)
        self.assertFalse(os.path.lexists(r.path("usr/bin/udevadm")))

    @unittest.skipUnless(hasattr(os, "setxattr"), "needs os.setxattr (Linux)")
    def test_binary_xattrs_come_back_byte_for_byte(self):
        files = self.udevd_after_the_bad_upgrade()
        self.r.cached("systemd-udevd", "263_rc1-r0", files)
        t = tarfile.open(os.path.join(self.r.cache, "systemd-udevd-263_rc1-r0.0123abcd.apk"), "r:gz")
        m = t.getmember("usr/bin/udevadm")
        cap = b"\x01\x00\x00\x02\x80\x00\x00\x00"
        m.pax_headers["SCHILY.xattr.user.nqtest"] = cap.decode("utf-8", "surrogateescape")
        dest = self.r.path("usr/bin/udevadm")
        try:
            self.assertTrue(self.mod._place(t, m, dest))
        except OSError as e:  # a filesystem without user xattrs
            self.skipTest(f"no user xattrs here: {e}")
        finally:
            t.close()
        self.assertEqual(os.getxattr(dest, "user.nqtest"), cap)

    @unittest.skipUnless(hasattr(os, "setxattr"), "needs os.setxattr (Linux)")
    def test_a_failed_write_leaves_no_temporary_file(self):
        files = self.udevd_after_the_bad_upgrade()
        self.r.cached("systemd-udevd", "263_rc1-r0", files)
        t = tarfile.open(os.path.join(self.r.cache, "systemd-udevd-263_rc1-r0.0123abcd.apk"), "r:gz")
        m = t.getmember("usr/bin/udevadm")
        m.pax_headers["SCHILY.xattr.trusted.nq"] = "x"
        real = self.mod.os.setxattr

        def boom(*a, **k):
            raise OSError(95, "not supported")

        self.mod.os.setxattr = boom
        try:
            with self.assertRaises(OSError):
                self.mod._place(t, m, self.r.path("usr/bin/udevadm"))
        finally:
            self.mod.os.setxattr = real
            t.close()
        self.assertEqual(os.listdir(self.r.path("usr/bin")), [])

    def test_owner_is_resolved_by_name_in_the_target_root(self):
        r = self.r
        os.makedirs(r.path("etc"))
        with open(r.path("etc/group"), "w") as f:
            f.write(f"root:x:0:\nmessagebus:x:{os.getgid()}:\n")
        with open(r.path("etc/passwd"), "w") as f:
            f.write(f"root:x:{os.getuid()}:0::/root:/bin/sh\n")
        m = tarfile.TarInfo("usr/lib/dbus-1.0/dbus-daemon-launch-helper")
        m.uname, m.gname, m.uid, m.gid = "root", "messagebus", 4242, 4343
        self.assertEqual(self.mod._ids(m), (os.getuid(), os.getgid()))
        m.uname, m.gname = "", ""
        self.assertEqual(self.mod._ids(m), (4242, 4343))

    def test_usage(self):
        rc, _, _ = self.run_tool("--bogus")
        self.assertEqual(rc, 2)


class TriggerTest(unittest.TestCase):
    """The device trigger watches the merged directories and calls the tool,
    never failing on its exit status."""

    def setUp(self):
        here = os.path.join(HERE, "..")
        with open(os.path.join(here, "APKBUILD")) as f:
            self.apkbuild = f.read()
        with open(os.path.join(here, "device-google-steelhead.trigger")) as f:
            self.trigger = f.read()

    def test_watches_the_merged_directories(self):
        line = next(ln for ln in self.apkbuild.splitlines() if ln.startswith("triggers="))
        dirs = line.split("=", 2)[2].strip('"').split(":")
        for d in ("/usr/bin", "/usr/sbin", "/bin", "/sbin", "/lib", "/usr/lib", "/usr/lib/systemd"):
            self.assertIn(d, dirs)

    def test_runs_the_tool_and_ignores_its_status(self):
        self.assertIn("/usr/libexec/nexusq/nq-apk-restore --trigger || true", self.trigger)

    def test_tool_is_installed_where_the_trigger_calls_it(self):
        self.assertIn('"$pkgdir"/usr/libexec/nexusq/nq-apk-restore', self.apkbuild)


if __name__ == "__main__":
    unittest.main()
