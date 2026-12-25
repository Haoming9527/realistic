"""Run the installed material example in headless Blender without rendering."""

import os
import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
BLENDER = shutil.which("blender")


@unittest.skipUnless(BLENDER, "Blender unavailable")
class MaterialMaps(unittest.TestCase):
    def test_materials(self):
        with TemporaryDirectory() as folder:
            result = subprocess.run(
                [
                    BLENDER, "-b", "--factory-startup", "--disable-autoexec",
                    "-t", "1", "--python-exit-code", "1",
                    "-P", ROOT / "tests/fixtures/pbr_maps.py",
                ],
                cwd=folder,
                env=dict(os.environ, R=str(ROOT / "skills/realistic")),
                capture_output=True,
                text=True,
                timeout=45,
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Verified material maps", result.stdout)


if __name__ == "__main__":
    unittest.main()
