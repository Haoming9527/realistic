"""Measure stroke projection, exposure travel and thin-lens defocus numerically."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/realistic"
SCRIPT = SKILL / "scripts/detail.py"


def pose(n, x=0, z=0, **options):
    return {
        "frame": n,
        "eye": [x, 0, z],
        "target": [x, 2, z],
        "lens_mm": 40,
        **options,
    }


def track(*frames):
    return {
        "size": [2000, 1000],
        "sensor_width_mm": 40,
        "anchors": {"start": [-0.1, 2, 0], "end": [0.1, 2, 0]},
        "frames": list(frames),
    }


class Detail(unittest.TestCase):
    def cli(self, data, *args, code=0):
        result = subprocess.run(
            [sys.executable, "-EBS", SCRIPT, "-", "--width-mm", "4", *map(str, args)],
            input=json.dumps(data),
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        if code == 2:
            self.assertNotIn("Traceback", result.stderr)
            self.assertFalse(result.stdout)
            return None
        return json.loads(result.stdout)

    def test_documented_grazing_score(self):
        text = (SKILL / "references/scene/detail.md").read_text(encoding="utf-8")
        track_data = json.loads(text.split("```json")[1].split("```")[0])
        report = self.cli(track_data, "--focus-m", 2.5, "--f-stop", 4)
        self.assertAlmostEqual(report["width_px"], 0.39604, places=5)
        self.assertAlmostEqual(report["cross_motion_px"], 1.98020, places=5)
        self.assertAlmostEqual(report["coc_px"], 1.98209, places=5)

    def test_true_midpoint_at_unequal_depths(self):
        data = track(pose(0))
        data["anchors"] = {"a": [-0.1, 1, 0], "b": [0.1, 3, 0]}
        report = self.cli(data, "--line", "a", "b", "--normal", -10, 1, 0)
        self.assertEqual(report["center_px"], [1000, 500])
        self.assertEqual(report["depth_m"], 2)
        self.assertAlmostEqual(report["length_px"], 200 + 200 / 3)
        self.assertAlmostEqual(report["width_px"], 4)
        self.assertIsNone(report["cross_motion_px"])
        self.assertIsNone(report["coc_px"])

    def test_discard_along_line_separation(self):
        data = track(pose(0))
        # Edge-on surface. Both projected edges move along the stroke.
        data["anchors"] = {"start": [0.4, 2, 0], "end": [0.6, 2, 0]}
        report = self.cli(data, "--focus-m", 2, "--f-stop", 2)
        self.assertEqual(report["width_px"], 0)
        self.assertEqual(report["coc_px"], 0)

    def test_shutter_motion(self):
        data = track(pose(0), pose(1, 0.003, 0.004), pose(2, 0.006, 0.008))
        report = self.cli(data, "--normal", 0, 1, 0)
        self.assertAlmostEqual(report["motion_px"], 10)
        self.assertAlmostEqual(report["cross_motion_px"], 8)
        self.assertAlmostEqual(report["cross_span_px"], 8)

    def test_moving_stroke_reversal(self):
        moving = {"start": [-0.1, 2, 0.003], "end": [0.1, 2, 0.003]}
        data = track(pose(0), pose(1, anchors=moving), pose(2))
        report = self.cli(data, "--normal", 0, 1, 0)
        self.assertEqual(report["cross_motion_px"], 0)
        self.assertAlmostEqual(report["cross_span_px"], 3)

    def test_undefined_measurements(self):
        for data in [
            track(pose(0), pose(1)),
            track(pose(0), pose(1, cut=True), pose(2)),
            track(pose(0, anchors={"start": None})),
            track(pose(0, anchors={"end": [0, -1, 0]})),
            track(pose(0, anchors={"start": [0, 1, 0], "end": [0, 2, 0]})),
        ]:
            self.cli(data, code=2)
        for args in [
            ["--normal", 1, 0, 0],
            ["--focus-m", 2],
            ["--f-stop", 4],
            ["--focus-m", 0.04, "--f-stop", 4],
            ["--width-mm", "nan"],
        ]:
            self.cli(track(pose(0)), *args, code=2)


if __name__ == "__main__":
    unittest.main()
