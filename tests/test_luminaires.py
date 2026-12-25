"""Exercise a disposable Cycles rig without rendering."""

import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

BLENDER = shutil.which("blender")
ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(BLENDER, "Requires Blender")
class LuminaireTests(unittest.TestCase):
    def test_lights_and_panorama(self):
        with TemporaryDirectory() as folder:
            result = subprocess.run(
                [
                    BLENDER,
                    "-b",
                    "--factory-startup",
                    "--disable-autoexec",
                    "-t",
                    "1",
                    "--python-exit-code",
                    "2",
                    "-P",
                    ROOT / "tests/fixtures/luminaires.py",
                    "--",
                    ROOT / "skills",
                ],
                cwd=folder,
                capture_output=True,
                text=True,
                timeout=45,
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Verified luminaires", result.stdout)


if __name__ == "__main__":
    unittest.main()
