"""Compare synthetic pixel samples with Blender reflection rays, without rendering."""

import json
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from .test_lightpath import BLENDER, blender
    from .test_patches import png
    from .test_sightline import SCRIPT
else:
    from test_lightpath import BLENDER, blender
    from test_patches import png
    from test_sightline import SCRIPT


# The orthographic camera sees only the floor. Above the camera the canopy
# moves from the left to the right half of the reflection.
SETUP = """
scene.render.resolution_percentage = 20
for frame, x in [(1, -1), (9, 1)]:
    roof.location = (x, 0, 5)
    roof.keyframe_insert('location', frame=frame)
scene.frame_set(1)
"""


@unittest.skipUnless(BLENDER and shutil.which("ffmpeg"), "Requires Blender and ffmpeg")
class ReflectionContrast(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.image = Path(folder.name) / "sample.png"

    def trace(self, *args, setup="", image=True, reflector=True, error=None):
        result = blender(
            SETUP + setup,
            "-P",
            str(SCRIPT),
            "--",
            "--subject",
            "Canopy",
            "--min-direct",
            "0",
            "--columns",
            "8",
            *(["--reflector", "floor"] if reflector else []),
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

    def test_frame_signed_luma_and_geometric_pass(self):
        png(self.image, [[120] * 40 + [40] * 40] * 80)
        self.assertEqual(self.trace()["reflection_contrast"]["median"], 80)
        report = self.trace("--frame", "9")
        contrast = report.pop("reflection_contrast")
        self.assertEqual(report, self.trace("--frame", "9", image=False))
        self.assertEqual(report["frame"], 9)
        self.assertTrue(report["passed"])
        self.assertEqual(report["reflected_subject_hits"], 32)
        self.assertEqual(contrast["pairs"], 32)
        self.assertEqual(contrast["pair_radius_px"], 64)
        self.assertIn("reflected subject minus nearby control", contrast["units"])
        self.assertIn("texture", contrast["limits"])
        self.assertEqual(contrast["median"], -80)
        png(self.image, [[120] * 80] * 80)
        flat = self.trace()
        self.assertTrue(flat["passed"])
        self.assertEqual(flat["reflection_contrast"]["median"], 0)

    def test_region_and_nearest_control(self):
        png(self.image, [[0] * 35 + [30] * 5 + [y] * 40 for y in range(80)])
        args = ("--frame", "9", "--region", ".25", ".5", ".75", ".75", "--pair-radius")
        contrast = self.trace(*args, "5")["reflection_contrast"]
        self.assertEqual(contrast["pairs"], 4)
        self.assertEqual(contrast["median"], 19.5)
        self.assertEqual((contrast["p10"], contrast["p90"]), (12, 27))
        empty = self.trace(*args, "4")["reflection_contrast"]
        self.assertEqual(empty["pairs"], 0)
        self.assertIn("radius", empty["note"])

    def test_missing_controls_and_different_material(self):
        png(self.image, [[120] * 40 + [40] * 40] * 80)
        split = """
mesh = floor.data
mesh.clear_geometry()
mesh.from_pydata([(x,y,0) for y in (-3,3) for x in (-3,0,3)], [], [(0,1,4,3),(1,2,5,4)])
for name in ('A', 'B'):
    mesh.materials.append(bpy.data.materials.new(name))
mesh.polygons[1].material_index = 1
"""
        separate = self.trace(setup=split)
        self.assertIn("material", separate["reflection_contrast"]["note"])
        only_subject = self.trace("--region", "0", "0", ".5", "1")
        self.assertIn("control", only_subject["reflection_contrast"]["note"])
        for report in (separate, only_subject):
            self.assertTrue(report["passed"])
            contrast = report["reflection_contrast"]
            self.assertEqual(contrast["pairs"], 0)
            for key in ("median", "p10", "p90"):
                self.assertIsNone(contrast[key])

    def test_invalid_options(self):
        self.trace(reflector=False, error="--image needs --reflector")
        self.trace("--pair-radius", "1", image=False, error="needs --image")
        self.trace("--pair-radius", "0", error="positive pixel radius")


if __name__ == "__main__":
    unittest.main()
