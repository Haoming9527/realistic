"""Exercise world-space landmark fitting and independent reprojection checks."""

import json
import math
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "skills" / "realistic"
SCRIPT = ROOT / "scripts" / "reconstruct.py"


def example():
    guide = ROOT / "references" / "scene" / "reconstruction.md"
    return json.loads(
        guide.read_text(encoding="utf-8").split("```json\n")[1].split("```")[0]
    )


class Reconstruction(unittest.TestCase):
    def cli(self, data, *, code=0, limit=2, angle=2, engine=None):
        result = subprocess.run(
            [
                sys.executable,
                "-EBS",
                SCRIPT,
                "-",
                "--max-error-px",
                str(limit),
                "--min-angle-deg",
                str(angle),
                *(["--engine", engine] if engine else []),
            ],
            input=json.dumps(data),
            check=False,
            text=True,
            capture_output=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        if code == 2:
            self.assertNotIn("Traceback", result.stderr)
            self.assertFalse(result.stdout)
            return
        report = json.loads(result.stdout)
        self.assertEqual(report["passed"], code == 0)
        return report

    def test_plinth_and_holdout(self):
        data = example()
        report = self.cli(data, limit=0)
        self.assertLess(math.dist(report["anchors"]["foot"], [0, 5, 0]), 1e-10)
        self.assertLess(math.dist(report["anchors"]["joint"], [0, 5, 1.5]), 1e-10)
        detail = report["details"]["joint"]
        self.assertEqual(set(detail["fit_views"]), {"front", "right"})
        self.assertLess(detail["ray_gap_m"], 1e-10)
        self.assertAlmostEqual(
            detail["one_px_shift_m"], 5 / 199 * math.sqrt(1.05), places=6
        )

        data["views"]["check"]["anchors"]["joint"][0] -= 0.02
        report = self.cli(data, code=1)
        self.assertEqual(set(report["anchors"]), {"foot"})
        failed = report["details"]["joint"]
        self.assertEqual(failed["candidate_m"], detail["candidate_m"])
        self.assertEqual(failed["issue"], "reprojection")
        self.assertAlmostEqual(failed["reprojection"]["check"]["error_px"], 10)

    def test_destination_axes_and_units(self):
        data = example()
        for camera in data["views"].values():
            camera["eye"][0] += 0.4
            camera["target"][0] += 0.4
        for engine, units, point in [
            ("blender", "m", [0.4, 5, 1.5]),
            ("threejs", "m", [0.4, 1.5, -5]),
            ("godot", "m", [0.4, 1.5, -5]),
            ("unreal", "cm", [500, 40, 150]),
        ]:
            with self.subTest(engine=engine):
                report = self.cli(data, engine=engine)
                self.assertLess(
                    math.dist(report["anchors"]["joint"], [0.4, 5, 1.5]), 1e-10
                )
                native = report["native"]
                self.assertEqual(native["units"], units)
                self.assertLess(math.dist(native["positions"]["joint"], point), 1e-10)

    def test_overhead_portrait_sloping_plane(self):
        # Camera looks straight down. Ray (0.1, 0.2, -1) hits z=y.
        data = {
            "views": {
                "top": {
                    "size": [600, 900],
                    "sensor_width_mm": 30,
                    "lens_mm": 30,
                    "eye": [0, 0, 1.2],
                    "target": [0, 0, 0],
                    "up": [0, 1, 0],
                    "anchors": {"seam": [0.6, 330 / 900]},
                }
            },
            "planes": {"seam": {"point": [0, 0, 0], "normal": [0, -2, 2]}},
        }
        report = self.cli(data)
        self.assertLess(math.dist(report["anchors"]["seam"], [0.1, 0.2, 0.2]), 1e-10)
        data["planes"]["seam"]["point"] = [0, 0, 2]
        report = self.cli(data, code=1)
        self.assertEqual(report["details"]["seam"]["issue"], "plane_behind_or_at_eye")

    def test_same_station_pan_and_unresolved_depth(self):
        data = example()
        del data["views"]["right"]
        report = self.cli(data, code=1)
        self.assertEqual(report["details"]["joint"]["issue"], "need_baseline_or_plane")
        data["views"]["right"] = dict(data["views"]["front"], target=[0.1, 1, 1])
        report = self.cli(data, code=1)
        self.assertNotIn("joint", report["anchors"])

    def test_nonintersecting_or_poorly_conditioned_rays(self):
        for xy, issue in [
            ([0.5, 0.3], "weak_angle"),
            ([0.499, 0.3], "weak_angle"),
            ([0.6, 0.3], "rays_diverge"),
            ([0.3, 0.4], "reprojection"),
        ]:
            with self.subTest(xy=xy):
                data = example()
                data["views"]["right"]["anchors"]["joint"] = xy
                report = self.cli(data, code=1)
                self.assertEqual(report["details"]["joint"]["issue"], issue)
        data = example()
        data["views"]["right"]["anchors"]["joint"] = [0.499, 0.3]
        report = self.cli(data, angle=0.01, code=1)
        self.assertIsNone(report["details"]["joint"]["one_px_shift_m"])

    def test_incorrect_camera_and_landmark_data(self):
        for change in [
            {"sensor_width_mm": 0},
            {"lens_mm": True},
            {"size": [100, 0]},
            {"eye": [0, 0, float("nan")]},
            {"check_only": "false"},
            {"up": [0, 1, 0]},
            {"anchors": {"joint": [0.1, 1.2]}},
        ]:
            with self.subTest(change=change):
                data = example()
                data["views"]["front"].update(change)
                self.cli(data, code=2)
        data = example()
        data["planes"]["foot"]["normal"] = [0, 0, 0]
        self.cli(data, code=2)
        self.cli(example(), code=2, angle=0)
        self.cli(example(), code=2, limit=float("inf"))


if __name__ == "__main__":
    unittest.main()
