"""Numerical Blender tests. No pictures are rendered."""

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/realistic/scripts/sightline.py"
BLENDER = shutil.which("blender")
SETUP = """import bpy
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.resolution_x=600
sc.render.resolution_y=400
bpy.ops.object.camera_add(location=(0,-5,1.8))
cam=bpy.context.object
sc.camera=cam
cam.rotation_euler=(Vector((0,0,.25))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=35
cam.data.ortho_scale=7
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,.2,.5))
bpy.context.object.name='Red pillar'
bpy.ops.mesh.primitive_plane_add(size=8,location=(0,0,0))
bpy.context.object.name='Mirror'
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,-3.,1.))
wall=bpy.context.object
wall.name='Front wall'
wall.scale=(10,.05,8)
"""


@unittest.skipUnless(BLENDER, "Blender unavailable")
class SightlineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as tmp:
            code = (
                SETUP
                + """
import sys,json
sys.path.insert(0,"""
                + repr(str(SCRIPT.parent))
                + """)
from sightline import inspect
def trace(**opts):
    graph=bpy.context.evaluated_depsgraph_get()
    return inspect(sc,graph,'pillar','mirror',columns=40,**opts)
blocked=trace()
clear=trace(through='wall')
lower=trace(through='wall',region=[.3,.54,.7,.87])
edge=trace(through='wall',region=[0.,0.,.05,1.])
try:
    trace(through='wall',region=[0.,.1,1.,.1])
    raise AssertionError('Empty region accepted')
except ValueError:
    pass
cam.data.type='ORTHO'
ortho=trace(through='wall')
bpy.data.objects['Mirror'].location.x=50
lost=trace(through='wall')
print('RESULT:',json.dumps([blocked,clear,ortho,lost,lower,edge]))
"""
            )
            script = Path(tmp) / "test.py"
            script.write_text(code)
            answer = subprocess.run(
                [
                    BLENDER,
                    "-b",
                    "--factory-startup",
                    "--python-exit-code",
                    "2",
                    "-P",
                    str(script),
                ],
                check=False,
                text=True,
                capture_output=True,
                timeout=60,
            )
            if answer.returncode:
                raise RuntimeError(answer.stdout + answer.stderr)
            cls.blocked, cls.clear, cls.ortho, cls.lost, cls.lower, cls.edge = (
                json.loads(answer.stdout.split("RESULT: ")[1].splitlines()[0])
            )

    def test_obstructed(self):
        self.assertEqual(self.blocked["direct_hits"], 0)
        self.assertEqual(self.blocked["reflected_subject_hits"], 0)
        self.assertEqual(self.blocked["main_surfaces"][0][0], "Front wall")

    def test_paths(self):
        for result in (self.clear, self.ortho):
            self.assertGreater(result["direct_hits"], 0)
            self.assertGreater(result["reflected_subject_hits"], 0)
            self.assertLessEqual(
                result["reflected_subject_hits"], result["reflector_hits"]
            )

    def test_mirror_missed(self):
        self.assertGreater(self.lost["direct_hits"], 0)
        self.assertEqual(self.lost["reflected_subject_hits"], 0)

    def test_receiver_region(self):
        self.assertEqual(self.lower["region"], [0.3, 0.54, 0.7, 0.87])
        self.assertEqual(self.lower["grid"], [40, 22])
        self.assertGreater(self.lower["reflected_subject_hits"], 0)
        x0, y0, x1, y1 = self.lower["reflected_sample_bounds"]
        self.assertTrue(0.3 < x0 <= x1 < 0.7 and 0.54 < y0 <= y1 < 0.87)
        self.assertEqual(self.edge["reflected_subject_hits"], 0)
        self.assertIsNone(self.edge["reflected_sample_bounds"])


if __name__ == "__main__":
    unittest.main()
