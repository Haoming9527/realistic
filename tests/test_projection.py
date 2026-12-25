"""Check camera geometry, shot boundaries and errors with synthetic tracks."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPT = Path(__file__).resolve().parents[1] / "skills/realistic/scripts/projection.py"


def pose(frame, x=0, **keys):
    return {
        "frame": frame,
        "eye": [x, 0, 1],
        "target": [x, 2, 1],
        "lens_mm": 36,
        **keys,
    }


def track(*frames):
    return {
        "size": [1000, 500],
        "sensor_width_mm": 36,
        "anchors": {"post": [0, 2, 1], "spire": [0, 20, 1]},
        "frames": list(frames),
    }


class Projection(unittest.TestCase):
    def cli(self, data, *args, baseline=None, code=0):
        cmd = [sys.executable, str(SCRIPT), "-", *args]
        if baseline is not None:
            folder = TemporaryDirectory()
            self.addCleanup(folder.cleanup)
            path = Path(folder.name) / "baseline.json"
            path.write_text(json.dumps(baseline), encoding="utf-8")
            cmd.extend(["--baseline", str(path)])
        result = subprocess.run(
            cmd, input=json.dumps(data), capture_output=True, text=True, check=False
        )
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        if code == 2:
            self.assertNotIn("Traceback", result.stderr)
            self.assertFalse(result.stdout)
            return
        report = json.loads(result.stdout)
        self.assertEqual(report["passed"], code == 0)
        return report

    def test_portable_camera_constraints_are_opt_in(self):
        self.cli(track(pose(4), pose(5)), "--portable")
        for data in [
            track(pose(0), pose(2)),
            track(pose(0), pose(1, cut=True)),
            track(pose(0, up=[1, 0, 1])),
            track(pose(0, target=[0, 0.00001, 1])),
            track(pose(0, lens_mm=0.5)),
            track(pose(0, lens_mm=2000)),
            dict(track(pose(0)), sensor_width_mm=0.1),
        ]:
            with self.subTest(data=data):
                self.cli(data)
                self.cli(data, "--portable", code=2)

    def test_metric_parallax_and_focal_length(self):
        data = track(pose(0), pose(1, 0.02), pose(2, 0.02, lens_mm=72))
        first, second, third = self.cli(data)["frames"]
        self.assertEqual(first["points"]["post"]["xy_px"], [500, 250])
        self.assertEqual(second["points"]["post"]["xy_px"], [490, 250])
        self.assertEqual(second["points"]["post"]["px_per_frame"], 10)
        self.assertEqual(second["points"]["spire"]["px_per_frame"], 1)
        self.assertEqual(third["points"]["post"]["xy_px"], [480, 250])

    def test_up_axis_and_roll(self):
        data = track(
            pose(1, target=[0, 0, 0], up=[0, 1, 0]),
            pose(2, target=[0, 0, 0], up=[1, 0, 0]),
        )
        data["anchors"] = {"feature": [1, 2, -9]}
        a, b = self.cli(data)["frames"]
        self.assertEqual(a["points"]["feature"]["xy_px"], [600, 50])
        self.assertEqual(b["points"]["feature"]["xy_px"], [300, 150])

    def test_oblique_moving_anchor(self):
        camera = {"eye": [10, 10, 0], "target": [13, 14, 0]}
        data = track(
            pose(1, **camera),
            pose(2, **camera, anchors={"door": [16.8, 17.4, 0.5]}),
        )
        data["anchors"] = {"door": [16, 18, 0]}
        first, second = self.cli(data)["frames"]
        self.assertAlmostEqual(first["points"]["door"]["depth_m"], 10)
        point = second["points"]["door"]
        self.assertAlmostEqual(point["xy_px"][0], 600)
        self.assertAlmostEqual(point["xy_px"][1], 200)
        self.assertAlmostEqual(point["travel_px"], (100**2 + 50**2) ** 0.5)

    def test_threshold_skips_only_the_cut(self):
        data = track(pose(1), pose(2, 0.02), pose(3, 0.5, cut=True), pose(4, 0.6))
        report = self.cli(data, "--max-step-px", "10", code=1)
        self.assertEqual(report["issues"], [[4, "post", "step"]])
        self.assertNotIn("travel_px", report["frames"][2]["points"]["post"])
        self.assertEqual(report["frames"][3]["points"]["post"]["travel_px"], 50)

    def test_acceleration_catches_equal_speed_reversals(self):
        guide = SCRIPT.parents[1] / "references/camera/motion.md"
        pan = json.loads(
            guide.read_text(encoding="utf-8").split("```json\n")[1].split("```")[0]
        )
        smooth = self.cli(pan, "--max-accel-px", "0")
        self.assertIsNone(smooth["first_accel_issue"])
        self.assertEqual(
            smooth["frames"][1]["points"]["post"]["accel_px_per_frame2"], 0
        )
        jitter = track(pose(1), pose(2, 0.02), pose(3), pose(4, 0.02))
        steps = self.cli(jitter, "--max-step-px", "10")
        self.assertNotIn("first_accel_issue", steps)
        self.assertNotIn("accel_px_per_frame2", steps["frames"][1]["points"]["post"])
        self.cli(jitter, "--max-accel-px", "20")
        report = self.cli(jitter, "--max-step-px", "10", "--max-accel-px", "2", code=1)
        self.assertEqual(report["issues"], [[2, "post", "accel"], [3, "post", "accel"]])
        first = report["first_accel_issue"]
        self.assertEqual(first["anchor"], "post")
        self.assertEqual(first["frame"], 2)
        self.assertEqual(first["triplet"], [1, 2, 3])
        self.assertEqual(first["diagnosis"], "direction reverses")
        self.assertEqual(first["incoming_px_per_frame"], [-10, 0])
        self.assertEqual(first["outgoing_px_per_frame"], [10, 0])
        self.assertEqual(first["accel_px_per_frame2"], 20)
        self.assertEqual(first["limit_px_per_frame2"], 2)

    def test_moving_subject_turns_at_constant_speed(self):
        data = track(
            pose(4),
            pose(5, anchors={"post": [0.02, 2, 1]}),
            pose(6, anchors={"post": [0.02, 2, 1.02]}),
        )
        report = self.cli(data, "--max-accel-px", "14", code=1)
        self.assertEqual(report["issues"], [[5, "post", "accel"]])
        turn = report["frames"][1]["points"]["post"]
        self.assertAlmostEqual(turn["accel_px_per_frame2"], 200**0.5)
        self.assertEqual(report["first_accel_issue"]["outgoing_px_per_frame"], [0, -10])

    def test_acceleration_resets_at_cuts_and_detects_a_hold(self):
        data = track(
            pose(0),
            pose(1, 0.02),
            pose(2, 0.2, cut=True),
            pose(3, 0.22),
            pose(4, 0.22),
            pose(5, 0.24),
            pose(10, cut=True),
        )
        report = self.cli(data, "--max-accel-px", "1", code=1)
        self.assertEqual(report["issues"], [[3, "post", "accel"], [4, "post", "accel"]])
        self.assertEqual(report["first_accel_issue"]["triplet"], [2, 3, 4])
        self.assertEqual(report["first_accel_issue"]["diagnosis"], "motion stops")
        for index in (0, 1, 2, 5, 6):
            point = report["frames"][index]["points"]["post"]
            self.assertNotIn("accel_px_per_frame2", point)

    def test_acceleration_skips_only_incomplete_triplets(self):
        for unavailable in (None, [0, -1, 1]):
            data = track(
                pose(1),
                pose(2),
                pose(3, anchors={"post": unavailable}),
                pose(4),
                pose(5),
                pose(6),
            )
            report = self.cli(data, "--max-accel-px", "0", code=1)
            self.assertEqual(len(report["issues"]), 1)
            frames = report["frames"]
            for sample in frames[1:4]:
                self.assertNotIn("accel_px_per_frame2", sample["points"]["post"])
                self.assertEqual(sample["points"]["spire"]["accel_px_per_frame2"], 0)
            self.assertEqual(frames[4]["points"]["post"]["accel_px_per_frame2"], 0)

    def test_sparse_samples(self):
        data = track(pose(1), pose(5, 0.04))
        last = self.cli(data)["frames"][-1]
        self.assertEqual(last["gap_frames"], 4)
        self.assertEqual(last["points"]["post"]["px_per_frame"], 5)
        self.cli(data, "--max-step-px", "10", code=2)
        sparse = track(pose(1), pose(2), pose(4), pose(5))
        self.cli(sparse, "--max-accel-px", "10", code=2)
        for sample in self.cli(sparse)["frames"]:
            self.assertNotIn("accel_px_per_frame2", sample["points"]["post"])
        data["frames"][-1]["cut"] = True
        self.cli(data, "--max-step-px", "0")

    def test_unprojectable_and_outside(self):
        data = track(
            pose(1),
            pose(2, anchors={"post": None, "spire": [0, -1, 1]}),
            pose(3, anchors={"spire": [4, 0, 1]}),
            pose(4, anchors={"post": [2, 2, 1]}),
        )
        report = self.cli(data, code=1)
        self.assertEqual(
            report["issues"],
            [
                [2, "post", "missing"],
                [2, "spire", "behind_or_at_eye"],
                [3, "spire", "behind_or_at_eye"],
            ],
        )
        self.assertNotIn("travel_px", report["frames"][2]["points"]["post"])
        self.assertEqual(report["frames"][3]["points"]["post"]["state"], "offscreen")

    def test_baseline_drift_including_cut(self):
        original = track(pose(1), pose(2, cut=True))
        changed = track(pose(1), pose(2, 0.02, cut=True))
        args = ["--max-drift-px", "1"]
        report = self.cli(changed, *args, baseline=original, code=1)
        self.assertEqual(report["issues"], [[2, "post", "drift"]])
        self.assertEqual(report["frames"][1]["points"]["post"]["drift_px"], 10)
        self.cli(original, *args, baseline=original)
        del changed["anchors"]["post"]
        report = self.cli(changed, baseline=original, code=1)
        self.assertEqual(
            report["issues"], [[1, "post", "missing"], [2, "post", "missing"]]
        )

    def test_baseline_mismatch(self):
        data = track(pose(1), pose(2))
        for original in [
            track(pose(1)),
            track(pose(1), pose(2, cut=True)),
            dict(data, size=[2, 1]),
        ]:
            self.cli(data, baseline=original, code=2)
        self.cli(data, "--max-drift-px", "2", code=2)

    def test_missing_baseline_points(self):
        original = track(pose(1))
        original["anchors"] = {"post": [0, -1, 1]}
        result = self.cli(track(pose(1)), baseline=original, code=1)
        self.assertEqual(
            result["issues"],
            [
                [1, "post", "baseline_behind_or_at_eye"],
                [1, "spire", "baseline_missing"],
            ],
        )

    def test_invalid_inputs(self):
        for data in [
            track(),
            track(pose(2), pose(2)),
            track(pose(-1)),
            track(pose(0, cut=1)),
            track(pose(1, target=[0, 0, 1])),
            track(pose(1, up=[0, -1, 0])),
            track(pose(1, eye=[0, 1])),
            track(pose(1, lens_mm=False)),
            track(pose(1, lens_mm=float("nan"))),
            track(pose(1, lens_mm=0)),
            track(pose(1, anchors={"undeclared": [0, 0, 0]})),
            track(pose(1, cuts=True)),
            dict(track(pose(1)), anchors={}),
            dict(track(pose(1)), size=[5, -1]),
            dict(track(pose(1)), sensor_width_mm=0),
        ]:
            with self.subTest(data=data):
                self.cli(data, code=2)
        for limit in ("nan", "-1", "inf"):
            self.cli(track(pose(1)), "--max-step-px", limit, code=2)
            self.cli(track(pose(1)), "--max-accel-px", limit, code=2)


if __name__ == "__main__":
    unittest.main()
