"""Check support and visibility independently. All tests use geometry, with no rendering."""

import json
import unittest

if __package__:
    from .test_lightpath import BLENDER, SCRIPT, blender
else:
    from test_lightpath import BLENDER, SCRIPT, blender


@unittest.skipUnless(BLENDER, "Requires Blender")
class JointTests(unittest.TestCase):
    def trace(self, *args, setup="", error=None):
        # Two horizontal meshes meet at the left edge of the canopy, initially
        # occupying exactly half of the same 400 px orthographic view.
        proc = blender(
            "roof.location = (1,0,0)\nfloor.location.x = -3\n" + setup,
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
            "32",
            "--min-direct",
            "0",
            *args,
        )
        text = proc.stdout + proc.stderr
        self.assertEqual(proc.returncode, 2 if error else 0, text)
        if error:
            self.assertIn(error, text)
            self.assertNotIn("Traceback", text)
            return
        return json.JSONDecoder().raw_decode(text[text.index("{") :])[0]

    def test_contact_and_gap_can_project_identically(self):
        a = self.trace("--joint", "0", "0", "0")
        b = self.trace("--joint", "0", "0", "0", setup="roof.location.z = .05")
        self.assertEqual(a["joint"]["center_px"], [200, 200])
        self.assertEqual(a["grid"], [32, 32])
        self.assertEqual(a["boundary"], b["boundary"])
        self.assertEqual(a["boundary"]["contacts"], 32)
        self.assertEqual(a["joint"]["subject"]["visible_samples"], 512)
        self.assertAlmostEqual(a["joint"]["support"]["offset_bu"], 0)
        self.assertAlmostEqual(b["joint"]["support"]["offset_bu"], 0.05, places=5)

    def test_foreground_can_hide_a_correct_join(self):
        report = self.trace(
            "--joint",
            "0",
            "0",
            "0",
            setup="""
bpy.ops.mesh.primitive_plane_add(size=2,location=(0,0,1))
bpy.context.object.name = 'Screen'
""",
        )
        for part in ("subject", "support"):
            self.assertEqual(report["joint"][part]["visible_samples"], 0)
            self.assertLess(report["joint"][part]["offset_bu"], 1e-5)
        self.assertEqual(report["main_surfaces"], [["Screen", 1024]])

    def test_fitting_and_contact_are_separate(self):
        report = self.trace(
            "--joint",
            "0",
            "0",
            "0",
            setup="""
bpy.ops.mesh.primitive_cube_add(size=.1,location=(0,0,.05))
bpy.context.object.name='Tile fixing'
bpy.context.object.scale.z=.5
""",
        )
        part = report["joint"]["subject"]
        self.assertEqual(part["object"], "Tile floor")
        self.assertEqual(part["others_in_view"], [["Tile fixing", 100]])
        self.assertEqual(part["visible_samples"], 462)
        self.assertEqual(report["boundary"]["neighbor_hits"], 462)

    def test_shifted_perspective_and_cropped_square(self):
        report = self.trace(
            "--joint",
            "0",
            "0",
            "0",
            setup="""
cam.type = 'PERSP'
cam.shift_x = -.35
scene.render.resolution_percentage = 50
scene.render.resolution_x = 300
""",
        )
        self.assertAlmostEqual(report["joint"]["center_px"][0], 145, delta=0.01)
        self.assertEqual(report["grid"], [21, 32])
        self.assertEqual(report["region"][2], 1)

    def test_clip_to_picture(self):
        report = self.trace("--joint", "0", "1.96", "0")
        self.assertTrue(report["joint"]["clipped"])
        self.assertEqual(report["grid"], [32, 20])
        self.assertEqual(report["region"][1], 0)
        self.assertEqual(report["rays"], 32 * 20)

    def test_instanced_selectors_cannot_mix_different_occurrences(self):
        instance = """
collection=bpy.data.collections.new('Copies')
collection.objects.link(roof)
obj=bpy.data.objects.new('Instance',None)
scene.collection.objects.link(obj)
obj.instance_type='COLLECTION'
obj.instance_collection=collection
obj.location=(-.25,0,1)
"""
        self.trace("--joint", "0", "0", "0", setup=instance, error="uninstanced meshes")
        # Unrelated instances should still be able to block a valid joint.
        report = self.trace(
            "--joint",
            "0",
            "0",
            "0",
            setup=instance.replace(
                "collection.objects.link(roof)",
                "collection.objects.link(bpy.data.objects.new('Trim',roof.data.copy()))",
            ),
        )
        self.assertEqual(report["joint"]["support"]["visible_samples"], 0)

    def test_invalid_requests_are_explicit(self):
        for p, msg in [
            (["0", "0", "6"], "clipping range"),
            (["0", "-5", "0"], "outside the frame"),
            (["nan", "0", "0"], "finite world"),
            (["0", "0", "0", "--region", "0", "0", "1", "1"], "replaces --region"),
        ]:
            self.trace("--joint", *p, error=msg)
        self.trace(
            "--joint", "0", "0", "0", setup="roof.hide_render=True", error="evaluable"
        )


if __name__ == "__main__":
    unittest.main()
