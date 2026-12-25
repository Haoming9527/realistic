"""Project real Blender boundaries into synthetic PNGs. No renders required."""

import json
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from .test_lightpath import BLENDER, SCRIPT, blender
    from .test_patches import png
else:
    from test_lightpath import BLENDER, SCRIPT, blender
    from test_patches import png


@unittest.skipUnless(BLENDER and shutil.which("ffmpeg"), "Requires Blender and ffmpeg")
class BoundaryTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.image = Path(folder.name) / "end %d.png"

    def trace(self, *args, setup="", image=True, error=None):
        result = blender(
            "scene.render.resolution_percentage = 20\nroof.location.x = 1\n" + setup,
            "-t",
            "1",
            "-P",
            str(SCRIPT.with_name("sightline.py")),
            "--",
            "--subject",
            "^Tile",
            "--beside",
            "^Canopy",
            "--columns",
            "8",
            *(["--image", str(self.image)] if image else []),
            *args,
        )
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, 2 if error else 0, output)
        if error:
            self.assertIn(error, output)
            self.assertNotIn("Traceback", output)
            return
        return json.JSONDecoder().raw_decode(output[output.index("{") :])[0]

    def test_geometry_and_locked_still(self):
        geometry = self.trace(image=False)
        self.assertEqual(
            geometry["boundary"], {"neighbor_hits": 32, "contacts": 8, "spans": 8}
        )
        png(self.image, [[0] * 30 + [10] * 10 + [90] * 10 + [120] * 30] * 80)
        shot = self.trace()
        self.assertEqual(shot["passed"], geometry["passed"])
        step = shot["boundary"]
        self.assertEqual(
            (step["measured"], step["across"], step["excess"]), (8, 80, 60)
        )
        self.assertEqual((step["within_subject"], step["within_neighbor"]), (10, 30))
        # Exactly the same visible objects can have no readable edge.
        png(self.image, [[42] * 80] * 80)
        self.assertEqual(self.trace()["boundary"]["across"], 0)

    def test_vertical_reversed_order_and_region(self):
        png(self.image, [[150] * 80] * 40 + [[100] * 80] * 40, depth=16)
        report = self.trace(
            "--region",
            ".25",
            ".25",
            ".75",
            ".75",
            setup="roof.scale.xy = (2,1)\nroof.location.xy = (0,1)",
        )
        self.assertEqual(report["boundary"]["spans"], 8)
        self.assertAlmostEqual(report["boundary"]["across"], 50 / 257, places=4)

    def test_unmeasurable_is_not_zero(self):
        png(self.image, [[120] * 80] * 80)
        for setup, message in (
            ("roof.hide_render = True", "No selected"),
            ("roof.location.x = 2.5", "two cells"),
        ):
            result = self.trace(setup=setup)["boundary"]
            self.assertIsNone(result["across"])
            self.assertIsNone(result["excess"])
            self.assertIn(message, result["note"])
        self.assertIn("too fine", self.trace("--columns", "240")["boundary"]["note"])
        self.trace("--pair-radius", "20", error="needs --reflector")
        self.trace("--beside", "tile", error="overlap")

    def test_portrait_png_with_unaligned_width(self):
        # FFmpeg pads the internal row to more than 1080 columns.
        png(self.image, [[30] * 540 + [120] * 540] * 1350)
        setup = """scene.render.resolution_percentage = 100
scene.render.resolution_x = 1080
scene.render.resolution_y = 1350
"""
        result = self.trace(setup=setup)["boundary"]
        self.assertEqual((result["measured"], result["across"]), (10, 90))
