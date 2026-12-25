"""Check daylight axes, color values and invalid inputs outside any editor."""

import json
import math
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from skills.realistic.scripts import scene_look
from skills.realistic.scripts.unreal.ue_stage import sun_angles

BRASS = {"base_color": [0.8, 0.5, 0.2], "roughness": 0.31, "metalness": 1}


class SceneLook(unittest.TestCase):
    def test_daylight_and_materials(self):
        look = {"materials": {"brass": BRASS}, "toward_sun": [2, -3, 6]}
        for engine in scene_look.ENGINES:
            with self.subTest(engine=engine):
                result = scene_look.prepare(look, engine)
                self.assertEqual(result["materials"]["brass"], BRASS)
                if engine == "unreal":
                    pitch, yaw, _ = sun_angles([*result["sun_angles_deg"], 1000])
                    pitch, yaw = map(math.radians, (pitch, yaw))
                    # Undo the incoming-ray sign and swap X and Y back.
                    source = [-math.sin(yaw) * math.cos(pitch),
                              -math.cos(yaw) * math.cos(pitch), -math.sin(pitch)]
                else:
                    x, y, z = result["toward_sun"]
                    source = [x, y, z] if engine == "blender" else [x, -z, y]
                for axis, value in zip(source, look["toward_sun"]):
                    self.assertAlmostEqual(axis, value / 7)

    def test_bad_look(self):
        for invalid in ({}, {"materials": {}}, {"toward_sun": [0, 0, -1]},
                        {"toward_sun": [1, 2, True]}, {"sun": [1, 2, 3]},
                        {"materials": {" ": BRASS}}, {"materials": {"bad": []}}):
            with self.assertRaises(ValueError):
                scene_look.prepare(invalid, "godot")
        for override in ({"base_color": [0, 0]}, {"base_color": [1, 2, 3]},
                         {"roughness": float("nan")}, {"metalness": False},
                         {"metallic": 1}, {"roughness": -0.3}):
            with self.assertRaises(ValueError):
                scene_look.prepare({"materials": {"m": {**BRASS, **override}}}, "unreal")

    def test_standalone(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "scene look.json"
            cmd = [sys.executable, "-BS", scene_look.__file__, "threejs", path]
            path.write_text('{"toward_sun":[0,0,1]}', encoding="utf-8")
            out = subprocess.check_output(cmd, cwd=root)
            self.assertEqual(json.loads(out), {"toward_sun": [0, 1, 0]})
            path.write_text('{"materials": {}, "materials": {}}', encoding="utf-8")
            result = subprocess.run(cmd, capture_output=True, cwd=root)
            self.assertEqual(result.returncode, 2)
            self.assertIn(b"Duplicate JSON key", result.stderr)
