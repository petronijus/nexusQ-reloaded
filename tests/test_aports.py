"""Tripwires for the aports: what abuild silently ignores must not drift.

docker-build.sh and scripts/build-kernel-boot.sh copy EVERY
kernel/patches/*.patch into the kernel aport, but abuild applies only the
patches named in the APKBUILD's `source=`. A patch that is committed but not
listed is staged, never applied, and the build still succeeds — the kernel just
lacks the fix (bit us with patch 0012, the UTMI clock). The reverse, a listed
patch that does not exist, fails the build late, after the docker setup.

For the aports whose files live next to their APKBUILD, a file that is not in
`source=` never reaches $srcdir: it is dead weight that reads as shipped.

Every aport is either published by OTA (pmos/ota-packages.list) or deliberately
flash-only (pmos/image-only-packages.list), never both and never neither: the
OTA install gate trusts the second list as "already on every unit", so a name
moved there to quiet the gate would hide an OTA miss.

And where one source is kept twice — once next to the aport that packs it,
once next to the unit tests that exercise it — the two must stay identical.
"""

import hashlib
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PMOS = ROOT / "pmos"
# abuild runs these itself; they are named by convention, not listed in source=.
INSTALL_SCRIPT = re.compile(r"\.(pre|post)-(install|upgrade|deinstall)$|\.trigger$")


def sources(apkbuild: Path) -> list[str]:
    """The file names in an APKBUILD's source="…" (URLs and `name::url` renames excluded)."""
    m = re.search(r'^source="(.*?)"', apkbuild.read_text(), re.S | re.M)
    if not m:
        return []
    words = m.group(1).split()
    return [w for w in words if "://" not in w]


class KernelPatches(unittest.TestCase):
    def test_every_committed_patch_is_applied_and_every_listed_patch_exists(self):
        committed = {p.name for p in (ROOT / "kernel" / "patches").glob("*.patch")}
        listed = {s for s in sources(PMOS / "linux-google-steelhead" / "APKBUILD") if s.endswith(".patch")}
        self.assertTrue(committed, "no kernel patches found; the layout changed")
        self.assertEqual(
            sorted(committed - listed),
            [],
            "in kernel/patches but not in source= of pmos/linux-google-steelhead/APKBUILD: "
            "staged by the build, never applied",
        )
        self.assertEqual(sorted(listed - committed), [], "in source= but missing from kernel/patches")


class SelfContainedAports(unittest.TestCase):
    """Aports that carry their own files (the others are staged by docker-build.sh)."""

    APORTS = [
        d
        for d in sorted(PMOS.iterdir())
        if (d / "APKBUILD").is_file() and any(p.name != "APKBUILD" for p in d.iterdir() if p.is_file())
    ]

    def test_the_self_contained_aports_are_found(self):
        self.assertIn(PMOS / "device-google-steelhead", self.APORTS)

    def test_every_file_next_to_an_apkbuild_is_in_its_source_list(self):
        for aport in self.APORTS:
            with self.subTest(aport=aport.name):
                listed = {Path(s).name for s in sources(aport / "APKBUILD")}
                stray = sorted(
                    p.name
                    for p in aport.iterdir()
                    if p.is_file()
                    and p.name != "APKBUILD"
                    and not INSTALL_SCRIPT.search(p.name)
                    and p.name not in listed
                )
                self.assertEqual(stray, [], f"files in pmos/{aport.name}/ that source= does not list")

    def test_every_listed_local_source_exists(self):
        for aport in self.APORTS:
            with self.subTest(aport=aport.name):
                missing = sorted(s for s in sources(aport / "APKBUILD") if "$" not in s and not (aport / s).is_file())
                self.assertEqual(missing, [], f"source= of pmos/{aport.name} names files that do not exist")


class StagedFromUserspace(unittest.TestCase):
    """Aports whose files docker-build.sh copies in from userspace/ at build time."""

    # aport -> (the userspace/ dirs its sources come from, the docker-build.sh
    # block that stages them)
    STAGED = {
        "nexusq-sgx": (("userspace/nexusq-sgx",), "NEXUSQSGX_DIR=", "Installed: nexusq-sgx "),
        "nexusq-setup": (
            ("userspace/nexusq-setup", "userspace/nexusq-setup/nexusq_setup"),
            "NEXUSQWIZ_DIR=",
            "Installed: nexusq-setup ",
        ),
    }

    def test_every_local_source_exists_and_is_staged(self):
        build = (ROOT / "docker-build.sh").read_text()
        for aport, (srcdirs, start, end) in self.STAGED.items():
            with self.subTest(aport=aport):
                block = build[build.index(start) : build.index(end)]
                local = [s for s in sources(PMOS / aport / "APKBUILD") if "$" not in s and "://" not in s]
                self.assertTrue(local, f"pmos/{aport} lists no local source")
                missing = sorted(s for s in local if not any((ROOT / d / s).is_file() for d in srcdirs))
                self.assertEqual(missing, [], f"source= of pmos/{aport} names files missing from {srcdirs}")
                unstaged = sorted(s for s in local if not re.search(rf"(?<![\w.-]){re.escape(s)}(?![\w.-])", block))
                self.assertEqual(unstaged, [], f"docker-build.sh does not stage these {aport} sources")


class PrivatePrefixMesa(unittest.TestCase):
    """nexusq-sgx-mesa installs a second libEGL/libgbm/libGLESv2 in /usr/lib/sgx-mesa.

    abuild must find those sonames in the package (ldpath) and advertise them
    under a prefix (sonameprefix). Without ldpath the build fails on its own
    NEEDED libglapi.so.0; without sonameprefix the apk provides so:libEGL.so.1
    and apk may satisfy another package's libEGL dependency with this private
    copy instead of Alpine's Mesa.
    """

    def test_ldpath_and_sonameprefix(self):
        text = (PMOS / "nexusq-sgx-mesa" / "APKBUILD").read_text()
        self.assertRegex(text, r'(?m)^ldpath="/usr/lib/sgx-mesa"$')
        self.assertRegex(text, r'(?m)^sonameprefix="\$pkgname:"$')
        self.assertRegex(text, r"--libdir=lib/sgx-mesa")


class GadgetConsoleNoTtyReset(unittest.TestCase):
    """The USB gadget getty must not reset its TTY (device r128).

    systemd's executor holds the /dev/console lock while it writes the reset
    to the service's tty; ttyGS0 takes no byte without a USB host, so a getty
    restart after a cable pull kept the lock forever and PID 1 hung at its
    next TTY reset (docs/gpu-sgx540/stall-and-panic-2026-10-12.md).
    """

    DEVICE = PMOS / "device-google-steelhead"
    DROPIN = "serial-getty-ttyGS0-no-tty-reset.conf"
    TARGET = "/usr/lib/systemd/system/serial-getty@ttyGS0.service.d/10-nexusq-no-tty-reset.conf"

    def test_the_drop_in_turns_tty_reset_off(self):
        lines = [ln.strip() for ln in (self.DEVICE / self.DROPIN).read_text().splitlines() if not ln.startswith("#")]
        lines = [ln for ln in lines if ln]
        self.assertEqual(lines[0], "[Service]")
        self.assertIn("TTYReset=no", lines)

    def test_package_installs_it_for_ttyGS0(self):
        apkbuild = (self.DEVICE / "APKBUILD").read_text()
        self.assertIn(self.DROPIN, sources(self.DEVICE / "APKBUILD"))
        install = re.search(
            r'install -Dm644 "\$srcdir"/' + re.escape(self.DROPIN) + r'\s*\\\s*\n\s*"\$pkgdir"(\S+)', apkbuild
        )
        self.assertIsNotNone(install, "package() does not install the drop-in")
        self.assertEqual(install.group(1), self.TARGET)


class SgxAppHints(unittest.TestCase):
    """nexusq-sgx r1 ships /etc/powervr.ini with a parameter buffer big enough
    that glmark2's terrain no longer overflows the tile accelerator."""

    INI = ROOT / "userspace" / "nexusq-sgx" / "powervr.ini"

    def test_default_section_sets_the_parameter_buffer(self):
        lines = [ln.strip() for ln in self.INI.read_text().splitlines() if ln.strip() and not ln.startswith(";")]
        self.assertEqual(lines[0], "[default]")
        hint = dict(ln.split("=", 1) for ln in lines[1:])
        self.assertGreaterEqual(int(hint["ParamBufferSize"]), 8 << 20)

    def test_package_installs_it_in_etc(self):
        apkbuild = (PMOS / "nexusq-sgx" / "APKBUILD").read_text()
        self.assertIn("powervr.ini", sources(PMOS / "nexusq-sgx" / "APKBUILD"))
        self.assertRegex(apkbuild, r'install -Dm644 powervr\.ini "\$pkgdir"/etc/powervr\.ini')


def _list_entries(path: Path) -> list[str]:
    lines = (line.split("#", 1)[0].strip() for line in path.read_text().splitlines())
    return [line for line in lines if line]


class OtaPackageLists(unittest.TestCase):
    OTA = _list_entries(PMOS / "ota-packages.list")
    IMAGE_ONLY = _list_entries(PMOS / "image-only-packages.list")
    IMAGE_ONLY_NAMES = [e.split("=", 1)[0] for e in IMAGE_ONLY]
    APORTS = sorted(d.name for d in PMOS.iterdir() if (d / "APKBUILD").is_file())

    def test_image_only_entries_pin_the_oldest_version_in_the_field(self):
        for entry in self.IMAGE_ONLY:
            with self.subTest(entry=entry):
                self.assertRegex(entry, r"^[a-z0-9][a-z0-9.+_-]*=[0-9][^=\s]*-r[0-9]+$", "want <name>=<version>-r<N>")

    def test_no_package_is_in_both_lists(self):
        self.assertEqual(sorted(set(self.OTA) & set(self.IMAGE_ONLY_NAMES)), [])

    def test_every_aport_is_in_exactly_one_list(self):
        self.assertTrue(self.APORTS, "no aports found; the layout changed")
        listed = set(self.OTA) | set(self.IMAGE_ONLY_NAMES)
        self.assertEqual(
            [a for a in self.APORTS if a not in listed],
            [],
            "an aport in neither pmos/ota-packages.list nor pmos/image-only-packages.list: "
            "decide whether units get it by OTA",
        )

    def test_every_image_only_package_is_an_aport(self):
        self.assertEqual([n for n in self.IMAGE_ONLY_NAMES if n not in self.APORTS], [])


class ShippedCopies(unittest.TestCase):
    """One source, two copies: the build packs one, the unit tests read the other."""

    # (the copy the aport packs, the copy `just test-c` tests)
    PAIRS = [
        ("pmos/device-google-steelhead/nq-healthd.c", "userspace/nq-healthd/nq-healthd.c"),
    ]

    def test_the_shipped_copy_is_the_tested_copy(self):
        for shipped, tested in self.PAIRS:
            with self.subTest(shipped=shipped):
                self.assertEqual(
                    hashlib.sha256((ROOT / shipped).read_bytes()).hexdigest(),
                    hashlib.sha256((ROOT / tested).read_bytes()).hexdigest(),
                    f"{shipped} and {tested} differ: the device would run code the tests never saw. "
                    f"Edit {tested}, then copy it over {shipped}.",
                )


if __name__ == "__main__":
    unittest.main()
