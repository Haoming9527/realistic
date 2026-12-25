"""Exercise the installed ES module against the offline Three.js build shipped with this repo."""

import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("node"), "Node.js is required for Three.js checks")
class ThreeComponents(unittest.TestCase):
    def test_walk(self):
        subprocess.run(
            ["node", str(ROOT / "tests/test_walk.mjs")], check=True, timeout=15
        )

    def test_standalone_install(self):
        with TemporaryDirectory() as folder:
            kit = Path(folder) / "kit.mjs"
            for name in ("kit.mjs", "bounce.mjs", "framing.mjs"):
                shutil.copyfile(
                    ROOT / "skills/realistic/scripts/three" / name, kit.with_name(name)
                )
            result = subprocess.run(
                ["node", str(ROOT / "tests/test_three_components.mjs"), kit.as_uri()],
                check=False,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
