"""World-space relationship checks run without a renderer or installed packages."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/realistic"
sys.path.insert(0, str(SKILL / "scripts"))
import geometry_check


def box(name, lo, hi):
    return {"id": name, "min": lo, "max": hi}


def measure(a, b, **rule):
    plan = {"checks": [dict(a=a["id"], b=b["id"], **rule)]}
    return geometry_check.check_geometry({"objects": [a, b]}, plan)["results"][0]


class GeometryCheck(unittest.TestCase):
    def test_guide_in_cli_and_after_bad_repair(self):
        guide = SKILL / "references/scene/geometry-check.md"
        parts = guide.read_text(encoding="utf-8").split("```json\n")
        bounds, plan = [json.loads(p.split("```")[0]) for p in parts[1:]]
        with tempfile.TemporaryDirectory() as folder:
            config = Path(folder) / "plan with spaces.json"
            config.write_text(json.dumps(plan), encoding="utf-8-sig")
            cmd = [sys.executable, "-EBS", geometry_check.__file__, "-", config]

            def run(payload, status):
                result = subprocess.run(
                    cmd,
                    input=payload,
                    check=False,
                    text=True,
                    capture_output=True,
                    cwd=folder,
                    timeout=10,
                )
                self.assertEqual(result.returncode, status, result.stderr)
                if status == 2:
                    self.assertNotIn("Traceback", result.stderr)
                    self.assertFalse(result.stdout)
                    return
                output = json.loads(result.stdout)
                self.assertEqual(output["passed"], status == 0)
                return output["results"]

            self.assertEqual(len(run(json.dumps(bounds), 0)), 4)
            bounds["objects"][1] = box("case", [-0.1, 0, 0.82], [0.5, 0.4, 1.1])
            support, size, center, clearance = run(json.dumps(bounds), 1)
            self.assertAlmostEqual(support["gap_m"], 0.02)
            self.assertAlmostEqual(size["resize_by_m"], 0.02)
            self.assertAlmostEqual(center["shift_a_m"], -0.2)
            self.assertAlmostEqual(clearance["shortfall_m"], 0.1)
            run('{"objects":[], "objects":[]}', 2)
            run('{"objects":[]}', 2)

    def test_contact_is_directional_and_checks_both_other_axes(self):
        wall = box("plane", [0, 0, 0], [0, 3, 3])

        def contact(x, y, z, fraction=0):
            part = box("bracket", [x, y, z], [x + 1, y + 1, z + 1])
            return measure(
                part,
                wall,
                kind="contact",
                axis="x",
                tolerance=0.001,
                min_coverage=fraction,
            )

        self.assertTrue(contact(0.001, 0, 0)["passed"])
        self.assertFalse(contact(-0.002, 0, 0)["passed"])
        self.assertFalse(contact(0, 3, 0)["passed"])
        self.assertEqual(contact(0, 0, 4)["overlap_m"]["z"], -1)
        self.assertTrue(contact(0, 2.5, 2.5, 0.25)["passed"])
        self.assertFalse(contact(0, 2.5, 2.5, 0.3)["passed"])

    def test_free_floating_pair_and_unrelated_objects(self):
        probe = box("probe", [4, 5, 0], [5, 7, 1])
        dish = box("dish", [0, 0, 0], [1, 1, 1])
        bounds = {"objects": [probe, dish, box("overlap", [0, 0, 0], [9, 9, 9])]}
        plan = {
            "checks": [{"kind": "clearance", "a": "probe", "b": "dish", "minimum": 5}]
        }
        report = geometry_check.check_geometry(bounds, plan)
        self.assertTrue(report["passed"])
        self.assertEqual(len(report["results"]), 1)
        self.assertEqual(report["results"][0]["distance_m"], 5)

    def test_alignment_on_each_edge(self):
        part = box("jamb", [0, 0, 0], [1, 2, 1])
        guide = box("guide", [-1, 1, 0], [1, 6, 1])
        for edge, shift in (("min", 1), ("center", 2.5), ("max", 4)):
            row = measure(
                part, guide, kind="alignment", axis="y", tolerance=2, edge=edge
            )
            self.assertEqual(row["shift_a_m"], shift)
            self.assertEqual(row["passed"], shift <= 2)

    def test_invalid_input_never_passes(self):
        a = box("a", [0, 0, 0], [1, 1, 1])
        b = box("b", [0, 0, -1], [1, 1, 0])
        valid = {"kind": "contact", "a": "a", "b": "b", "axis": "z", "tolerance": 0}
        broken = [
            {"b": "unknown"},
            {"a": "b"},
            {"tolerance": -1},
            {"tolerance": True},
            {"axis": "up"},
            {"min_coverage": 1.1},
            {"kind": []},
            {"typo": True},
            {"tolerance": float("inf")},
        ]
        for changes in broken:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                geometry_check.check_geometry(
                    {"objects": [a, b]}, {"checks": [dict(valid, **changes)]}
                )
        for objects in [
            [],
            [a, b, a],
            [a, dict(b, min=[1, 2, 3])],
            [a, dict(b, min=[float("nan")] * 3)],
            [a, dict(b, max=[0, 0, 0])],
            [a, dict(b, max=[0, 0])],
        ]:
            with self.subTest(objects=objects), self.assertRaises(ValueError):
                geometry_check.check_geometry({"objects": objects}, {"checks": [valid]})
        with self.assertRaises(ValueError):
            geometry_check.check_geometry({"objects": [a, b]}, {"checks": []})


if __name__ == "__main__":
    unittest.main()
