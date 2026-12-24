"""Synthetic cloth geometry only. Run via unittest discovery."""

import json
import math
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPT = Path(__file__).resolve().parents[1] / "skills/realistic/scripts/fabric.py"
sys.path.insert(0, str(SCRIPT.parent))
import fabric

REST = [[0, 0, 0], [1, 0, 0], [0, 1, 0]]
TRI = [[0, 1, 2]]


class Fabric(unittest.TestCase):
    def cli(self, data, *args, code=0):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "cloth.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(path), *args],
                check=False,
                capture_output=True,
                text=True,
            )
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        return json.loads(result.stdout) if result.stdout else None

    def test_diagonal_fold_preserves_lengths(self):
        # Move just the far corner around the diagonal hinge.
        flat = [*REST, [1, 1, 0]]
        folded = [*REST, [0.5, 0.5, math.sqrt(0.5)]]
        data = {
            "rest": flat,
            "triangles": [*TRI, [1, 3, 2]],
            "pins": [1, 2],
            "samples": [{"frame": 4.5, "vertices": folded}],
        }
        report = self.cli(data)
        self.assertNotIn("passed", report)
        for key in ["stretch_pct", "compression_pct", "pin_drift"]:
            self.assertEqual(report[key]["value"], 0)

    def test_shear_principal_stretches(self):
        sample = {"frame": 2, "vertices": [[0, 0, 0], [1, 0, 0], [1, 1, 0]]}
        report = fabric.measure(REST, TRI, [sample])
        phi = (1 + math.sqrt(5)) / 2
        self.assertAlmostEqual(report["stretch_pct"]["value"], 100 * (phi - 1))
        self.assertAlmostEqual(report["compression_pct"]["value"], 100 * (1 - 1 / phi))
        self.assertNotIn("pin_drift", report)

    def test_worst_samples_and_moving_anchor(self):
        data = {
            "rest": REST,
            "triangles": TRI,
            "pins": [0],
            "samples": [
                {"frame": 1, "vertices": [[0, 0, 0], [1.25, 0, 0], [0, 1, 0]]},
                {"frame": 2, "vertices": [[3, 4, 0], [4, 4, 0], [3, 4.75, 0]]},
            ],
        }
        args = [
            "--max-stretch-pct",
            "25",
            "--max-compression-pct",
            "25",
            "--max-pin",
            "0",
        ]
        report = self.cli(data, *args, code=1)
        self.assertEqual(report["stretch_pct"]["frame"], 1)
        self.assertEqual(report["compression_pct"]["frame"], 2)
        self.assertEqual(report["pin_drift"], {"value": 5, "frame": 2, "vertex": 0})
        data["samples"][1]["pin_targets"] = [[3, 4, 0]]
        self.assertTrue(self.cli(data, *args)["passed"])
        self.assertFalse(
            self.cli(data, "--max-compression-pct", "24", code=1)["passed"]
        )

    def test_invalid_geometry_and_limits(self):
        sample = {"frame": 0, "vertices": REST}
        data = {"rest": REST, "triangles": TRI, "samples": [sample]}
        flat = [[0, 0, 0], [1, 0, 0], [2, 0, 0]]
        for invalid in [
            {"triangles": []},
            {"triangles": [[0, 1, 1]]},
            {"triangles": [[-1, 1, 2]]},
            {"triangles": [*TRI, [2, 1, 0]]},
            {"triangles": [[0, 1, 3]]},
            {
                "rest": [*REST, [0, 0, 1], [0, -1, 0]],
                "triangles": [*TRI, [1, 0, 3], [0, 1, 4]],
            },
            {"rest": flat},
            {"pins": [False]},
            {"pins": [0, 0]},
            {"samples": []},
            {"samples": [sample, sample]},
            {"samples": [{**sample, "vertices": flat}]},
            {"samples": [{**sample, "vertices": REST[:2]}]},
            {"samples": [{**sample, "triangles": [[2, 1, 0]]}]},
            {"samples": [{**sample, "triangles": [[False, 1, 2]]}]},
            {"samples": [{**sample, "vertices": [[0, math.inf, 0], *REST[1:]]}]},
            {"samples": [{**sample, "frame": math.nan}]},
            {"samples": [{**sample, "pin_targets": [[0, 0, 0]]}]},
        ]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                fabric.measure(**{**data, **invalid})
        for flag, value in [
            ("--max-pin", "1"),
            ("--max-stretch-pct", "-1"),
            ("--max-compression-pct", "101"),
            ("--max-stretch-pct", "nan"),
        ]:
            self.cli(data, flag, value, code=2)

    @unittest.skipUnless(shutil.which("blender"), "Blender is optional")
    def test_blender_evaluated_quad_and_moving_pins(self):
        setup = """
import bpy
mesh = bpy.data.meshes.new("Test")
mesh.from_pydata([(0,0,0),(1,0,0),(1,1,0),(0,1,0)], [], [(0,1,2,3)])
mesh.update()
flag = bpy.data.objects.new("Flag", mesh)
pole = bpy.data.objects.new("Pole", None)
for obj in (flag, pole):
    bpy.context.scene.collection.objects.link(obj)
flag.parent = pole
flag.vertex_groups.new(name="Pins").add([0,3], 1.0, 'REPLACE')
flag.shape_key_add(name="Rest")
wind = flag.shape_key_add(name="Wind")
wind.data[1].co.x = wind.data[2].co.x = 1.125
for frame, weight in [(1,0),(3,1)]:
    wind.value = weight
    wind.keyframe_insert(data_path="value", frame=frame)
    pole.location.x = weight * 0.4
    pole.keyframe_insert(data_path="location", frame=frame)
"""
        result = subprocess.run(
            [
                "blender",
                "-b",
                "--factory-startup",
                "--python-exit-code",
                "2",
                "--python-expr",
                setup,
                "--python",
                str(SCRIPT),
                "--",
                "--object",
                "Flag",
                "--rest-frame",
                "1",
                "--frames",
                "1.5",
                "2",
                "3",
                "--pin-group",
                "Pins",
                "--anchor",
                "Pole",
                "--max-stretch-pct",
                "12",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 1, result.stderr + result.stdout)
        report, _ = json.JSONDecoder().raw_decode(
            result.stdout[result.stdout.index("{") :]
        )
        self.assertEqual(report["triangles"], 2)
        self.assertAlmostEqual(report["stretch_pct"]["value"], 12.5, places=4)
        self.assertAlmostEqual(report["pin_drift"]["value"], 0)


if __name__ == "__main__":
    unittest.main()
