"""Validate matched Blender and Three.js exposure, focus and motion on two paths."""

import json
import math
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/realistic/scripts"
sys.path.insert(0, str(SCRIPTS))
from camera.adaptation import Response, meter, readings

sys.path.pop(0)

if __package__:
    from .three_runtime import FIXTURES, requires_three
else:
    from three_runtime import FIXTURES, requires_three


def scene(walking):
    # Crossing a bright opening and returning to shade, or static dim broadcast.
    levels = readings([(1, 0.18), (9, 1.8), (21, 0.018)]) if walking else [0.018] * 21
    poses = [
        {
            "frame": i + 1,
            "lens_mm": 35,
            "eye": [0, i * 0.06 if walking else 0, 1.6],
            "target": [0, 5, 1.6],
        }
        for i in range(21)
    ]
    track = {
        "size": [640, 360],
        "sensor_width_mm": 36,
        "anchors": {"focus": [0, 5, 1.6]},
        "frames": poses,
    }
    return {"track": track, "levels": levels, "walking": walking}


class Adaptation(unittest.TestCase):
    def test_stops_and_meter(self):
        self.assertAlmostEqual(meter([[100, 0, 0], [0.18] * 3, [0] * 3]), 0.18)
        self.assertAlmostEqual(readings([(5, 0.018), (7, 1.8)])[1], 0.18)
        self.assertLess(Response().step(10, 0.25)[0], -1)
        self.assertLess(Response().step(0, 0.25)[0], 0.5)
        self.assertEqual(Response().step(0, 100), (2, 0, 0))
        for invalid in [[], [(0, 0)], [(2, 1), (1, 1)]]:
            with self.assertRaises(ValueError):
                readings(invalid)
        for bad in [(1, 0, 1), (1, -1, 0), (math.nan, 0.1, 0)]:
            with self.assertRaises(ValueError):
                Response().step(*bad)

    def test_frame_rate_and_blocked_walk(self):
        for fps in [24, 60, 120]:
            response = Response()
            for _ in range(fps):
                row = response.step(1, 1 / fps, 1.2 / fps)
            if fps == 24:
                reference = row
            for a, b in zip(reference, row):
                self.assertAlmostEqual(a, b)
            self.assertGreater(abs(row[1]), 0.001)
            self.assertLess(max(map(abs, response.step(1, 1, 0)[1:])), 0.00001)

    def verify(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        data = json.loads(result.stdout.split("CAMCHECK=")[1].splitlines()[0])
        self.assertEqual(len(data), 2)
        for rows, walking in zip(data, [True, False]):
            self.assertEqual(len(rows), 21)
            response = Response()
            for i, (row, level) in enumerate(zip(rows, scene(walking)["levels"])):
                ev, x, y = response.step(
                    level, 1 / 24 if i else 0, 0.06 if walking and i else 0
                )
                for got, wanted in zip(row, [ev, x, 1.6 + y]):
                    self.assertAlmostEqual(got, wanted, places=5)

    @requires_three
    def test_three(self):
        self.verify(
            subprocess.run(
                ["node", FIXTURES / "adaptation.mjs"],
                check=False,
                text=True,
                input=json.dumps([scene(True), scene(False)]),
                cwd=ROOT,
                capture_output=True,
                timeout=20,
            )
        )

    @unittest.skipUnless(shutil.which("blender"), "Requires Blender")
    def test_blender(self):
        exe = ROOT / ".work/blender"
        args = [str(exe)] if exe.exists() else ["blender", "-b", "--factory-startup"]
        source = f"""
import bpy,json,sys
sys.path.insert(0, {str(SCRIPTS)!r})
from camera.adaptation import blender_shot, lens_falloff
img=bpy.data.images.new('Grid', 9, 5, alpha=True, float_buffer=True)
img.pixels[:]=[2, 1, .5, .75]*45
assert lens_falloff(img) is img
falloff=lens_falloff(img, 2)
assert abs(falloff.pixels[0]-2/(1+(8**2+4**2)/(9**2+5**2))**2)<1e-5
assert falloff.pixels[22*4]==2 and falloff.pixels[3]==.75
assert img.pixels[0]==2 and falloff.pixels[0]==falloff.pixels[44*4]
output=[]
for data in {[scene(True), scene(False)]!r}:
    s=bpy.data.scenes.new('Meter test')
    bpy.context.window.scene=s
    s.render.fps=24
    s.view_settings.exposure=1
    camera=blender_shot(s,data['track'],data['levels'],walking=data['walking'],focus_m=4,f_stop=2)
    assert camera.data.dof.use_dof and camera.data.dof.focus_distance==4
    assert camera.data.dof.aperture_fstop==2
    s.camera=camera
    try:
        blender_shot(s,data['track'],data['levels'])
    except ValueError as exc:
        assert 'exposure keys' in str(exc)
    else:
        raise AssertionError('Existing exposure keys should have been preserved')
    rows=[]
    for frame in range(1,22):
        s.frame_set(frame)
        rows.append([s.view_settings.exposure-1,camera.location.x,camera.location.z])
    output.append(rows)
print("CAMCHECK="+json.dumps(output))
"""
        self.verify(
            subprocess.run(
                [
                    *args,
                    "--disable-autoexec",
                    "--python-exit-code",
                    "1",
                    "--python-expr",
                    source,
                ],
                check=False,
                text=True,
                capture_output=True,
                timeout=45,
            )
        )
