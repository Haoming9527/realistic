"""Check shadow measurements against synthetic camera-aligned PNGs without rendering."""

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
class ShadowContrast(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.image = Path(folder.name) / "frame %04d.png"

    def trace(self, *args, setup="", error=None, image=True):
        result = blender(
            "scene.render.resolution_percentage = 20\n" + setup,
            "-P",
            str(SCRIPT),
            "--",
            "--receiver",
            "floor",
            "--light",
            "Key",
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

    def test_nearest_lit_sample_and_region_registration(self):
        rows = [[0] * 35 + [175] * 5 + [35 + y] * 40 for y in range(80)]
        rows[5][45], rows[75][75] = 255, 0
        png(self.image, rows)
        report = self.trace()
        contrast = report.pop("shadow_contrast")
        self.assertEqual(report, self.trace(image=False))
        self.assertEqual(contrast["pair_radius_px"], 64)
        self.assertEqual(contrast["pairs"], 32)
        self.assertEqual(contrast["median"], 100)
        self.assertEqual((contrast["p10"], contrast["p90"]), (65, 135))
        top = self.trace("--region", ".25", "0", ".75", ".25", "--pair-radius", "5")
        self.assertEqual(top["shadow_contrast"]["pairs"], 4)
        self.assertEqual(top["shadow_contrast"]["median"], 130.5)

    def test_camera_intercept_and_penumbra(self):
        png(self.image, [[220] * 10 + [120] * 60 + [20] * 10] * 80)
        covered = self.trace(setup="lamp.rotation_euler.y = 0\nroof.location = (1,0,2)")
        self.assertEqual(covered["receiver_hits"], 32)
        self.assertEqual(covered["shadow_contrast"]["pairs"], 0)
        panel = """
lamp.rotation_euler.y = 0
lamp.location.z = 2
lamp.data.type = 'AREA'
lamp.data.shape = 'RECTANGLE'
lamp.data.size, lamp.data.size_y = 4, 2
roof.location = (2, 0, 1)
roof.scale.x = 2
roof.visible_camera = False
"""
        report = self.trace("--pair-radius", "70", setup=panel)
        self.assertEqual(report["partial"], 48)
        self.assertEqual(report["shadow_contrast"]["pairs"], 8)
        self.assertEqual(report["shadow_contrast"]["median"], 200)
        empty = self.trace("--pair-radius", "69", setup=panel)["shadow_contrast"]
        self.assertEqual(empty["pairs"], 0)
        self.assertIn("radius", empty["note"])
        for key in ("median", "p10", "p90"):
            self.assertIsNone(empty[key])

    def test_object_and_material_boundaries(self):
        png(self.image, [[180] * 40 + [30] * 40] * 80)
        objects = """
floor.location.x = -1.5
floor.scale.x = .5
bpy.ops.mesh.primitive_plane_add(size=6, location=(1.5,0,0))
bpy.context.object.scale.x = .5
bpy.context.object.name = 'Second floor'
"""
        materials = """
mesh = floor.data
mesh.clear_geometry()
mesh.from_pydata([(x,y,0) for y in (-3,3) for x in (-3,0,3)], [], [(0,1,4,3),(1,2,5,4)])
for name in ('A', 'B'):
    mesh.materials.append(bpy.data.materials.new(name))
mesh.polygons[1].material_index = 1
"""
        for setup in (objects, materials):
            report = self.trace(setup=setup)
            self.assertEqual((report["full"], report["blocked"]), (32, 32))
            self.assertEqual(report["shadow_contrast"]["pairs"], 0)
            self.assertIn("material", report["shadow_contrast"]["note"])
        shared = self.trace(setup=materials + "mesh.materials[1] = mesh.materials[0]")
        self.assertEqual(shared["shadow_contrast"]["pairs"], 32)

    def test_signed_display_luma_and_16_bit_precision(self):
        rows = [[(2571, 0, 0)] * 40 + [(0, 2570, 0)] * 40] * 80
        png(self.image, rows, depth=16, alpha=65535)
        self.assertEqual(self.trace()["shadow_contrast"]["median"], -5.0252)

    def test_invalid_inputs(self):
        self.trace("--pair-radius", "1", image=False, error="needs --image")
        self.trace("--pair-radius", "0", error="positive pixel radius")
        self.trace(error="existing local PNG")
        self.image.write_bytes(b"invalid")
        self.trace(error="Expected a PNG still")
        png(self.image, [[0] * 80] * 79)
        self.trace(error="80x80")
        png(self.image, [[0] * 80] * 80, alpha=128)
        self.trace(error="Flatten transparent")
        data = bytearray(self.image.read_bytes())
        data[-13] ^= 1  # Corrupt the IDAT checksum.
        self.image.write_bytes(data)
        self.trace(error="decode the full PNG")


if __name__ == "__main__":
    unittest.main()
