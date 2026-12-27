"""Verify sunlight, secondary bounce energy and local probe shading."""

import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from .three_runtime import FIXTURES, requires_three, stage_three
else:
    from three_runtime import FIXTURES, requires_three, stage_three

ROOT = Path(__file__).resolve().parents[1]
HELPERS = ROOT / "skills/realistic/scripts/three"


class Hybrid(unittest.TestCase):
    @requires_three
    def test_indirect_light(self):
        subprocess.run(["node", FIXTURES / "hybrid.mjs"], check=True, timeout=20)

    @unittest.skipUnless(os.getenv("REALISTIC_BROWSER_TEST"), "Opt in to Chromium")
    def test_webgl(self):
        from PIL import Image

        with TemporaryDirectory() as folder:
            site = Path(folder) / "site"
            views = Path(folder) / "views"
            stage_three(site / "lib")
            shutil.copyfile(HELPERS / "hybrid.mjs", site / "hybrid.mjs")
            shutil.copyfile(FIXTURES / "hybrid.html", site / "index.html")
            subprocess.run(
                [
                    sys.executable, HELPERS / "browser_check.py", site, views,
                    "--view", "/?red", "--view", "/?blue", "--width", "256",
                    "--height", "128", "--gpu", "software", "--settle", "100",
                ],
                check=True, timeout=40,
            )
            for idx, component in [(1, 0), (2, 2)]:
                with Image.open(views / f"view-{idx}.png") as image:
                    for x in (64, 192):  # lightmap and moving subject shader
                        rgb = image.getpixel((x, 64))
                        self.assertGreater(rgb[component], 90)
                        self.assertLess(rgb[2 - component], 10)
