"""Trace a synthetic set in headless Blender without rendering any images."""

import json
import shutil
import subprocess
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/realistic/scripts/lightpath.py"
BLENDER = shutil.which("blender")
SETUP = """
import bpy
import math
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.resolution_x = scene.render.resolution_y = 400
bpy.ops.object.camera_add(location=(0, 0, 4))
scene.camera = bpy.context.object
cam = scene.camera.data
cam.type = 'ORTHO'
cam.ortho_scale = 4
cam.clip_end = 5
bpy.ops.mesh.primitive_plane_add(size=6)
floor = bpy.context.object
floor.name = 'Tile floor'
# This canopy sits outside the camera but shadows exactly the right half.
bpy.ops.mesh.primitive_plane_add(size=2, location=(3, 0, 2))
roof = bpy.context.object
roof.name = 'Canopy'
roof.scale.y = 2
bpy.ops.object.light_add(type='SUN', rotation=(0, math.pi / 4, 0))
lamp = bpy.context.object
lamp.name = 'Key'
"""


def blender(code, *args):
    return subprocess.run(
        [
            BLENDER,
            "-b",
            "--factory-startup",
            "--python-exit-code",
            "2",
            "--python-expr",
            SETUP + code,
            *args,
        ],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


@unittest.skipUnless(BLENDER, "Blender unavailable")
class LightPathTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        answer = blender(
            f"import sys, json\nsys.path.insert(0, {str(SCRIPT.parent)!r})\n"
            """
from lightpath import inspect
def trace(**opts):
    graph = bpy.context.evaluated_depsgraph_get()
    return inspect(scene, graph, '^tile', 'Key', columns=8, **opts)

results = dict(sun=trace(), right=trace(region=[.5, 0, 1, 1]))
results['clear'] = trace(through='^canopy')
roof.visible_shadow = False
results['disabled'] = trace()
roof.visible_shadow = True
cam.clip_end = 3
results['clipped'] = trace()
cam.clip_end = 5
lamp.rotation_euler.y = math.pi
results['back'] = trace()
lamp.rotation_euler.y = 0
roof.location.x = 1
results['hidden'] = trace()
results['pane'] = trace(through='canopy')
roof.hide_render = True
results['removed'] = trace()
roof.hide_render = False
roof.visible_camera = False
results['shadow'] = trace()
cam.type = 'PERSP'
results['perspective'] = trace()
cam.type = 'ORTHO'
lamp.data.type = 'POINT'
lamp.location.z = 2
roof.location = (0, 0, 3)
results['beyond'] = trace()
roof.location.z = 1
results['between'] = trace()
roof.location.z = 3
lamp.data.type = 'SPOT'
lamp.data.spot_size = 2 * math.atan(.8 / 2)
results['spot'] = trace()
lamp.data.type = 'AREA'
lamp.data.shape = 'RECTANGLE'
lamp.data.size, lamp.data.size_y = 4., 2.
results['panel_clear'] = trace()
# At z=1, the right half of the lamp lies behind a screen. Its center
# ray alone is a poor predictor of how much of the panel is visible.
roof.location = (2,0,1)
roof.scale.x = 2
results['panel_half'] = trace()
lamp.data.shape = 'ELLIPSE'
results['ellipse'] = trace()
lamp.data.shape = 'DISK'
results['disk'] = trace()
lamp.data.shape = 'SQUARE'
lamp.data.size=1.
results['panel_small'] = trace()
results['panel_fine'] = trace(area_grid=7)
lamp.rotation_euler.y = math.pi
results['panel_turned'] = trace()
lamp.rotation_euler.y = 0.
roof.scale.x = 1
try:
    trace(area_grid=4)
except ValueError as exc:
    assert 'area grid' in str(exc)
else:
    raise AssertionError('The grid must include the emitter center')
lamp.data.type = 'SUN'
lamp.rotation_euler.y = math.pi / 4
roof.location = (3, 0, 2)
roof.visible_camera = True
bpy.ops.object.select_all(action='DESELECT')
floor.select_set(True)
roof.select_set(True)
bpy.context.view_layer.objects.active = floor
bpy.ops.object.join()
scene.unit_settings.scale_length = .001
results['self'] = trace()
print('PATHS', json.dumps(results))
"""
        )
        if answer.returncode:
            raise RuntimeError(answer.stdout + answer.stderr)
        cls.paths = json.loads(answer.stdout.split("PATHS ")[1].splitlines()[0])

    def test_offscreen_and_self_shadow(self):
        sun = self.paths["sun"]
        self.assertEqual(sun["lit"], 32)
        self.assertEqual(sun["blockers"], [["Canopy", 32]])
        self.assertEqual(self.paths["self"]["blockers"], [["Tile floor", 32]])
        right = self.paths["right"]
        self.assertEqual(right["grid"], [8, 16])
        self.assertEqual(right["blocked"], 128)

    def test_visibility_and_clipping(self):
        self.assertEqual(self.paths["clipped"]["receiver_hits"], 0)
        self.assertEqual(self.paths["hidden"]["receiver_hits"], 32)
        for key in ("shadow", "perspective"):
            self.assertEqual(self.paths[key]["blocked"], 32, key)
        self.assertEqual(self.paths["between"]["blocked"], 64)
        for key in ("clear", "disabled", "pane", "removed", "beyond"):
            self.assertEqual(self.paths[key]["lit"], 64, key)

    def test_orientation_and_cone(self):
        self.assertEqual(self.paths["back"]["backfacing"], 64)
        self.assertEqual(self.paths["spot"]["outside_cone"], 52)
        self.assertEqual(self.paths["spot"]["lit"], 12)
        for key, result in self.paths.items():
            counts = ("lit", "blocked", "backfacing", "outside_cone")
            self.assertEqual(
                sum(result[c] for c in counts), result["receiver_hits"], key
            )

    def test_area_penumbra(self):
        panel = self.paths["panel_half"]
        self.assertEqual(panel["source_samples"], 25)
        self.assertEqual(panel["eligible_rays"], 1600)
        self.assertEqual(panel["open_rays"], 800)
        self.assertEqual(panel["blockers"], [["Canopy", 800]])
        self.assertEqual(panel["partial"], 48)
        self.assertEqual(panel["full"], 8)
        self.assertEqual(panel["blocked"], 8)
        self.assertEqual(self.paths["panel_clear"]["full"], 64)
        self.assertEqual(self.paths["panel_turned"]["outside_cone"], 64)
        self.assertEqual(self.paths["panel_small"]["partial"], 16)
        self.assertEqual(self.paths["panel_fine"]["source_samples"], 49)

    def test_curved_light_boundary(self):
        for key in ("ellipse", "disk"):
            paths = self.paths[key]
            self.assertEqual(paths["source_samples"], 21)
            self.assertEqual(paths["open_rays"], 64 * 21 // 2)
            self.assertEqual(paths["full"] + paths["partial"], paths["lit"])
            self.assertEqual(
                paths["open_rays"] + sum(k for _, k in paths["blockers"]),
                paths["eligible_rays"],
            )

    def test_cli(self):
        for light, minimum, status in (("Key", 32, 0), ("Key", 33, 1), ("key", 1, 2)):
            answer = blender(
                "",
                "-P",
                str(SCRIPT),
                "--",
                "--receiver",
                "floor",
                "--light",
                light,
                "--columns",
                "8",
                "--frame",
                "9",
                "--min-lit",
                str(minimum),
            )
            self.assertEqual(answer.returncode, status, answer.stdout + answer.stderr)
            if status == 2:
                self.assertIn("exact name", answer.stdout + answer.stderr)
            else:
                report = json.JSONDecoder().raw_decode(
                    answer.stdout[answer.stdout.index("{") :]
                )[0]
                self.assertEqual(report["frame"], 9)
                self.assertEqual(report["passed"], status == 0)


if __name__ == "__main__":
    unittest.main()
