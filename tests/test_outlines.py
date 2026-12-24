"""Tests for repeated silhouettes. No render is needed."""

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/realistic/scripts"
sys.path.insert(0, str(SCRIPTS))
from outlines import compare


class OutlineChecks(unittest.TestCase):
    def test_removes_shift_and_tilt(self):
        a = [1, 3, 3, 4, 8, 5, 2, 3, 7, 6, 4]
        b = [20 + j * 0.2 + 1.25 * h for j, h in enumerate(a)]
        b[7] = None
        output = compare(a, b)
        self.assertEqual(output["paired_columns"], 10)
        self.assertAlmostEqual(output["correlation"], 1)
        self.assertAlmostEqual(
            output["relief_rms_px"][0] * 1.25, output["relief_rms_px"][1]
        )
        self.assertLess(compare(a, b[::-1])["correlation"], 0.8)

    def test_no_data_cannot_pass_for_a_match(self):
        a = [1, 3, 5, 1, 1] * 5
        for b in ([1] * 25, list(range(25)), [None] * 25, a[:10] + [None] * 15):
            with self.subTest(b=b):
                self.assertIsNone(compare(a, b)["correlation"])
        with self.assertRaises(ValueError):
            compare(a, a[1:])

    @unittest.skipUnless(shutil.which("blender"), "Blender unavailable")
    def test_blender_mirror_and_real_occlusion(self):
        code = """
import sys, bpy, json, math
sys.path.insert(0,SCRIPTS_PATH)
from outlines import inspect
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.resolution_x=500
s.render.resolution_y=200
s.render.resolution_percentage=100
bpy.ops.object.camera_add(location=(0,-10,0),rotation=(math.pi/2,0,0))
s.camera=bpy.context.object
s.camera.data.type='ORTHO'
s.camera.data.ortho_scale=10.
def block(x,y,ztop,w,name):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x,y,(ztop-1.5)*.5))
    ob=bpy.context.object
    ob.dimensions=(w,.12,ztop+1.5)
    ob.name=name
for j,h in enumerate((.4,1.12,.12,.36,.04,.96,1.28,.0)):
    for sign in (-1,1):
        block(sign*(4.25-.5*j),0,h,.5,'post')
def trace(**kw):
    return inspect(s,bpy.context.evaluated_depsgraph_get(),'^post',(.05,.1,.45,.9),(.55,.1,.95,.9),columns=80,**kw)
normal=trace()
block(2.5,-1,1.5,4.,'pane')
blocked=trace()
through=trace(through='pane')
print('RESULT:', json.dumps([normal,blocked,through]))
"""
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "verify.py"
            path.write_text(code.replace("SCRIPTS_PATH", repr(str(SCRIPTS))))
            result = subprocess.run(
                [
                    "blender",
                    "-b",
                    "--factory-startup",
                    "--disable-autoexec",
                    "--python-exit-code",
                    "2",
                    "-P",
                    str(path),
                ],
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        normal, blocked, through = json.loads(
            result.stdout.split("RESULT: ")[1].splitlines()[0]
        )
        self.assertEqual(normal, through)
        self.assertAlmostEqual(normal["mirrored"]["correlation"], 1)
        self.assertLess(normal["same_direction"]["correlation"], 0.5)
        self.assertEqual(normal["mirrored"]["paired_columns"], 80)
        self.assertEqual(blocked["regions"][1]["missing"], 80)
        self.assertIsNone(blocked["mirrored"]["correlation"])


if __name__ == "__main__":
    unittest.main()
