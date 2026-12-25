"""Check supplied texture bindings against the offline Three.js build."""

import shutil
import subprocess
import unittest
from pathlib import Path


@unittest.skipUnless(shutil.which("node"), "Node.js is required for Three.js checks")
class ThreePBRMaps(unittest.TestCase):
    def test_materials(self):
        subprocess.run(
            ["node", str(Path(__file__).with_suffix(".mjs"))], check=True, timeout=15
        )
