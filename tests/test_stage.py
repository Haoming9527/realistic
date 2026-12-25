"""Check shot placement in a standalone Blender install, without rendering."""

import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/realistic/scripts"
FIXTURE = Path(__file__).parent / "fixtures/blender_stage.py"
BLENDER = shutil.which("blender")


@unittest.skipUnless(BLENDER, "Blender unavailable")
class StageTests(unittest.TestCase):
    def test_camera_and_paths(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            shutil.copytree(
                SCRIPTS,
                root / "realistic/scripts",
                ignore=shutil.ignore_patterns("__pycache__"),
            )
            result = subprocess.run(
                [
                    BLENDER,
                    "-b",
                    "--factory-startup",
                    "--disable-autoexec",
                    "-t",
                    "1",
                    "--python-exit-code",
                    "1",
                    "-P",
                    shutil.copy2(FIXTURE, root),
                ],
                cwd=root,
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn(
                "Verified camera, mirror and sunlight, including forward shadows",
                result.stdout,
            )


if __name__ == "__main__":
    unittest.main()
