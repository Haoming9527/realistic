"""Exercise a standalone installation against the checkout's pinned Three.js dependency."""

import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from .three_runtime import FIXTURES, requires_three
else:
    from three_runtime import FIXTURES, requires_three

ROOT = Path(__file__).resolve().parents[1]


@requires_three
class ThreeComponents(unittest.TestCase):
    def test_walk(self):
        subprocess.run(
            ["node", FIXTURES / "walk.mjs"], check=True, timeout=15
        )

    def test_standalone_install(self):
        with TemporaryDirectory() as folder:
            kit = Path(folder) / "kit.mjs"
            for name in ("kit.mjs", "bounce.mjs", "framing.mjs"):
                shutil.copyfile(
                    ROOT / "skills/realistic/scripts/three" / name, kit.with_name(name)
                )
            result = subprocess.run(
                ["node", FIXTURES / "components.mjs", kit.as_uri()],
                check=False,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
