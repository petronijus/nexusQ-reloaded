"""Tripwires for what README.md and INSTALL.md state as fact.

From v2.1.0 to v2.5.0 ten releases went out and README.md was not touched once:
it called v2.0.2 the latest tag and counted 44 kernel patches where there were
80. Nothing noticed, because `just lint-docs` proves that the names in the docs
exist, not that the numbers are right, and the release gate read INSTALL.md only.

So every fact here that the repo can answer is asked of the repo. The prose
around it stays with the nexusq-docs agent.
"""

import json
import re
import unittest
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
INSTALL = (ROOT / "INSTALL.md").read_text(encoding="utf-8")
CHANGELOG = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
MILESTONE = re.compile(r"^(\d+\.\d+\.\d+) ─+ (.*)$", re.M)


def released() -> list[str]:
    """The versions the CHANGELOG has released, newest first."""
    return re.findall(r"^## \[(\d+\.\d+\.\d+)\]", CHANGELOG, re.M)


def key(version: str) -> tuple[int, ...]:
    return tuple(map(int, version.split(".")))


class TestRelease(unittest.TestCase):
    def test_the_readme_marks_the_newest_release(self):
        marked = [v for v, text in MILESTONE.findall(README) if text.rstrip().endswith("← latest release")]
        self.assertEqual(marked, released()[:1], "README.md → Milestones: move '← latest release' to the new line")

    def test_every_release_has_its_milestone(self):
        have = {v for v, _ in MILESTONE.findall(README)}
        missing = [v for v in released() if key(v) >= (1, 13, 0) and v not in have]
        self.assertEqual(missing, [], "README.md → Milestones has no line for these releases")

    def test_the_install_guide_is_about_the_newest_release(self):
        marker = re.match(r"<!-- RELEASE: v(\S+) -->", INSTALL)
        self.assertIsNotNone(marker)
        self.assertEqual(marker[1], released()[0])


class TestNumbers(unittest.TestCase):
    def test_kernel_version_and_patches(self):
        patches = sorted(p.name for p in (ROOT / "kernel/patches").glob("[0-9]*.patch"))
        apkbuild = (ROOT / "pmos/linux-google-steelhead/APKBUILD").read_text(encoding="utf-8")
        version = re.search(r"^pkgver=(\S+)", apkbuild, re.M)[1]
        self.assertEqual(set(re.findall(r"\b(\d+) patches", README)), {str(len(patches))})
        self.assertIn(f"numbered to {patches[-1][:4]}", README)
        self.assertIn(f"(mainline {version} + ", README)

    def test_home_assistant_entities(self):
        path = str(ROOT / "userspace/nexusq-mqtt/nexusq-mqtt")
        loader = SourceFileLoader("nexusq_mqtt_docs", path)
        mqtt = module_from_spec(spec_from_loader(loader.name, loader))
        loader.exec_module(mqtt)
        count = len(mqtt.discovery_configs("node", "Name", "prefix"))
        self.assertIn(f"({count} health entities", README)

    def test_python_version(self):
        minor = re.search(r'^python := "(\S+)"', (ROOT / "justfile").read_text(encoding="utf-8"), re.M)[1]
        for name in ("AGENTS.md", "docs/development.md", "tools/dev/doctor.sh", ".claude/rules/daemons.md"):
            text = (ROOT / name).read_text(encoding="utf-8")
            # "Python ≥ 3.14 only" and "≥ 3.9" state a language feature's minimum, not the pin.
            stated = set(re.findall(r"(?:Python |PYTHON=|Alpine's |python3 )(3\.\d+)", text))
            self.assertEqual(stated, {minor}, f"{name} names another Python than the justfile")
        self.assertIn(f"Python {minor} since", README)


class TestLayout(unittest.TestCase):
    def test_every_package_and_program_is_in_the_layout(self):
        layout = re.search(r"```\nkernel/ .*?```", README, re.S)[0]
        names = set(re.findall(r"[a-z][a-z0-9-]+", layout))
        for top in ("pmos", "userspace"):
            for path in sorted((ROOT / top).iterdir()):
                if path.is_dir() and not path.name.startswith((".", "__")):
                    with self.subTest(f"{top}/{path.name}"):
                        self.assertIn(path.name, names, "README.md → Build from source, the layout block")


class TestReleaseNotes(unittest.TestCase):
    def test_the_notes_are_not_behind_the_changelog(self):
        notes = json.loads((ROOT / "pmos/release-notes.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(key(notes["version"].lstrip("v")), key(released()[0]))


if __name__ == "__main__":
    unittest.main()
