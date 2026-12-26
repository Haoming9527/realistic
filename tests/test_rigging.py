"""Exercise the guide's two-bone IK recipe in an empty Blender session."""

import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

GUIDE = Path(__file__).resolve().parents[1] / "skills/realistic/references/blender/rigging.md"


@unittest.skipUnless(shutil.which("blender"), "Blender unavailable")
class Rigging(unittest.TestCase):
    def test_reach_and_miss(self):
        recipe = GUIDE.read_text(encoding="utf-8").split("```python\n")[1].split("```")[0]
        checks = """
assert worst_mm < 1, errors
sample(13)
assert abs(rig.matrix_world.translation.x - 0.12) < 1e-5
wrist.location.y = 0.85
error_mm, _ = sample(1)
assert error_mm > 200, error_mm
"""
        with TemporaryDirectory() as folder:
            script = Path(folder) / "reach.py"
            script.write_text(recipe + checks, encoding="utf-8")
            result = subprocess.run(
                [
                    shutil.which("blender"),
                    "-b",
                    "--factory-startup",
                    "--disable-autoexec",
                    "-t",
                    "1",
                    "--python-exit-code",
                    "2",
                    "-P",
                    script,
                ],
                cwd=folder,
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
