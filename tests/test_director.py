"""Check camera math against the measured projection without rendering images."""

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
import director
import projection

sys.path.pop(0)


class Director(unittest.TestCase):
    def setUp(self):
        self.track = director.orbit([0, -5, 1.6], [0, 0, 1], frames=25)
        self.track["anchors"]["near"] = [1, -1, 1.3]
        _, self.points = projection.validate(self.track)

    def test_arc(self):
        poses = self.track["frames"]
        for p in poses:
            self.assertAlmostEqual(math.hypot(*p["eye"][:2]), 5)
            self.assertEqual(p["eye"][2], 1.6)
        self.assertAlmostEqual(poses[-1]["eye"][0], 5 * math.sin(math.radians(18)))
        self.assertLess(poses[1]["eye"][0], 0.01)
        for bad in [[0, 0, 1], [0, 0, 2]]:
            with self.assertRaises(ValueError):
                director.orbit(bad, [0, 0, 1])
        with self.assertRaises(ValueError):
            director.orbit([0, -5, 1], [0, 0, 1], frames=1)

    def compare(self, result):
        rows = json.loads(result.stdout.split("CHECK=")[1].splitlines()[0])
        self.assertEqual(len(rows), 3)
        for i, actual in zip((1, 13, 25), rows):
            expected = self.points[i]["points"]["near"]["xy_px"]
            self.assertLess(math.dist(actual, expected), 0.001)

    @unittest.skipUnless(
        shutil.which("node") and (ROOT / "tests/vendor/three/three.module.js").is_file(),
        "Node and the site Three.js module required",
    )
    def test_three(self):
        source = """
import * as T from './tests/vendor/three/three.module.js';
import {director} from './skills/realistic/scripts/three/director.mjs';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const track = JSON.parse(readFileSync(0, 'utf8'));
const camera = new T.PerspectiveCamera(45, 16/9);
const seek = director(T, camera, track, 24);
assert.equal(seek(0.25/24), 1.25);
const check = [-1, .5, 2].map(t=>{
    seek(t);
    const p = new T.Vector3(1, 1.3, 1).project(camera);
    return [(1+p.x)*960,(1-p.y)*540];
});
console.log('CHECK='+JSON.stringify(check));
track.frames[2].cut=true;
assert.throws(()=>director(T, camera, track));
"""
        self.compare(
            subprocess.run(
                ["node", "--input-type=module", "-e", source],
                cwd=ROOT,
                text=True,
                input=json.dumps(self.track),
                check=True,
                capture_output=True,
            )
        )

    @unittest.skipUnless(
        (ROOT / ".work/blender").exists() or shutil.which("blender"), "Blender required"
    )
    def test_blender(self):
        exe = ROOT / ".work/blender"
        args = [str(exe)] if exe.exists() else ["blender", "-b", "--factory-startup"]
        source = f"""
import bpy,sys
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
sys.path.insert(0,{str(SCRIPTS)!r})
import director,json
track={self.track!r}
s=bpy.context.scene
s.render.resolution_x,s.render.resolution_y=track["size"]
initial=s.camera
c=director.blender_camera(s,track)
assert initial == s.camera
rows=[]
for frame in [1,13,25]:
    s.frame_set(frame)
    p=world_to_camera_view(s,c,Vector(track["anchors"]["near"]))
    rows.append([p.x*1920,(1-p.y)*1080])
print("CHECK="+json.dumps(rows))
"""
        self.compare(
            subprocess.run(
                [
                    *args,
                    "--disable-autoexec",
                    "--python-exit-code",
                    "1",
                    "--python-expr",
                    source,
                ],
                text=True,
                check=True,
                capture_output=True,
                timeout=40,
            )
        )


if __name__ == "__main__":
    unittest.main()
