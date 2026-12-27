"""Compile the Reflector overlay and test WebGL pixels in a local Chromium page."""

import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from .three_runtime import FIXTURES, stage_three
else:
    from three_runtime import FIXTURES, stage_three


@unittest.skipUnless(
    os.getenv("REALISTIC_BROWSER_TEST"), "Set REALISTIC_BROWSER_TEST for Chromium"
)
class Puddles(unittest.TestCase):
    def test_reflector(self):
        root = Path(__file__).resolve().parents[1]
        helpers = root / "skills/realistic/scripts/three"
        with TemporaryDirectory() as folder:
            site = Path(folder) / "site"
            stage_three(site / "lib")
            shutil.copyfile(helpers / "puddles.mjs", site / "puddles.mjs")
            shutil.copyfile(FIXTURES / "puddles.html", site / "index.html")
            run = subprocess.run(
                [
                    sys.executable,
                    helpers / "browser_check.py",
                    site,
                    Path(folder) / "views",
                    "--view",
                    "/?dry",
                    "--view",
                    "/?wet",
                    "--width",
                    "256",
                    "--height",
                    "128",
                    "--gpu",
                    "software",
                    "--settle",
                    "50",
                ],
                check=False,
                capture_output=True,
                text=True,
                timeout=40,
            )
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            from PIL import Image

            def samples(i):
                with Image.open(Path(folder) / "views" / f"view-{i}.png") as img:
                    return list(img.crop((40, 16, 216, 112)).getchannel(0).tobytes())

            dry, wet = samples(1), samples(2)
            self.assertLess(max(dry) - min(dry), 2)
            self.assertGreater(sum(v <= max(dry) + 1 for v in wet), len(wet) * 0.05)
            self.assertGreater(sum(v > max(dry) + 10 for v in wet), len(wet) * 0.05)
            self.assertGreater(len(set(wet)), 8)
