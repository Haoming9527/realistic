"""Run joint visibility checks using the project's offline Three.js build."""

import shutil
import subprocess
import unittest
from pathlib import Path


@unittest.skipUnless(shutil.which("node"), "Node.js is required for Three.js checks")
class JointVisibility(unittest.TestCase):
    def test_camera_rays(self):
        subprocess.run(
            ["node", str(Path(__file__).with_suffix(".mjs"))], check=True, timeout=15
        )
