"""Synthetic camera moves, interpolation limits and projection compatibility."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SKILL = Path(__file__).resolve().parents[1] / "skills/realistic"
RAIL = SKILL / "scripts/rail.py"
PROJECTION = SKILL / "scripts/projection.py"


def pose(frame, x=0, **fields):
    return {
        "frame": frame,
        "eye": [x, 0, 1],
        "target": [x, 5, 1],
        "lens_mm": 36,
        **fields,
    }


def track(*poses):
    return {
        "size": [1000, 500],
        "sensor_width_mm": 36,
        "anchors": {"post": [0, 2, 1]},
        "frames": list(poses),
    }


class Rail(unittest.TestCase):
    def cli(self, data, *args, code=0, script=RAIL, path="-"):
        result = subprocess.run(
            [sys.executable, "-EBS", script, path, *args],
            input=data if isinstance(data, str) else json.dumps(data),
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        if code == 2:
            self.assertNotIn("Traceback", result.stderr)
            self.assertFalse(result.stdout)
            return result.stderr
        return json.loads(result.stdout)

    def test_lateral_move_with_holds_in_projection(self):
        data = track(pose(1, -0.15), pose(7, -0.15), pose(31, 0.15), pose(36, 0.15))
        data["anchors"] = {"near": [0, 2, 1], "far": [0, 20, 1]}
        with TemporaryDirectory() as directory:
            path = Path(directory) / "keys.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            dense = self.cli("", path=path)
        report = self.cli(dense, "--max-step-px", "10", script=PROJECTION)
        self.assertTrue(report["passed"])
        frames = report["frames"]
        self.assertEqual(len(frames), 36)
        for name, travel in [("near", 150), ("far", 15)]:
            x = [f["points"][name]["xy_px"][0] for f in frames]
            self.assertEqual(x[18], 500)
            self.assertEqual(x[0] - x[-1], travel)
            self.assertEqual(x[:7], [x[0]] * 7)
            self.assertEqual(x[30:], [x[-1]] * 6)

    def test_nonuniform_time_and_interior_slope(self):
        data = track(pose(0, 0), pose(2, 2), pose(8, 14))
        frames = self.cli(data)["frames"]
        self.assertEqual([frames[i] for i in (0, 2, 8)], data["frames"])
        # Secants 1 and 2 give an interior derivative of 24/19 per frame.
        self.assertAlmostEqual(frames[1]["eye"][0], 1 + (0.75 - 24 / 19) / 4)
        self.assertAlmostEqual(frames[5]["eye"][0], 8 + (24 / 19 - 2.75) * 0.75)

    def test_bounds_on_each_channel_and_holds(self):
        keys = [
            pose(t, x, target=[-x, 5, x], up=[x / 10, 0, 1], lens_mm=36 - x)
            for t, x in [(0, 0), (9, 0.01), (11, -5), (16, -5), (19, 3), (39, 3.1)]
        ]
        frames = self.cli(track(*keys))["frames"]
        for a, b in zip(keys, keys[1:]):
            segment = frames[a["frame"] : b["frame"] + 1]
            channels = [[f["lens_mm"] for f in segment]]
            for field in ("eye", "target", "up"):
                channels.extend(list(col) for col in zip(*(f[field] for f in segment)))
            for channel in channels:
                self.assertEqual(
                    channel, sorted(channel, reverse=channel[0] > channel[-1])
                )

    def test_cuts_single_key_and_linear_pair(self):
        keys = [
            pose(3, 20, cut=True),
            pose(10, 2, cut=True, anchors={"post": None}),
            pose(14, 6, lens_mm=40, up=[0.2, 0, 1]),
            pose(15, -16, cut=True),
        ]
        data = track(*keys)
        dense = self.cli(data)
        self.assertEqual(dense["anchors"], data["anchors"])
        frames = dense["frames"]
        self.assertEqual([f["frame"] for f in frames], [3, 10, 11, 12, 13, 14, 15])
        self.assertEqual([frames[i] for i in (0, 1, 5, 6)], keys)
        self.assertEqual([f["eye"][0] for f in frames], [20, 2, 3, 4, 5, 6, -16])
        self.assertEqual(frames[3]["lens_mm"], 38)
        self.assertEqual(frames[3]["up"], [0.1, 0, 1])
        self.assertNotIn("anchors", frames[3])
        self.assertEqual(self.cli(dense), dense)

    def test_reject_degenerate_intermediate_pose(self):
        for end in [
            pose(4, target=[0, -5, 1]),
            pose(4, target=[0, -5, 3]),
            pose(4, up=[0, 0, -1]),
        ]:
            with self.subTest(end=end):
                message = self.cli(track(pose(0), end), code=2)
                self.assertIn("Frame 2", message)

    def test_invalid_tracks(self):
        for data in [
            track(),
            track(pose(1), pose(1)),
            track(pose(4), pose(2, cut=True)),
            track(pose(1.5)),
            track(pose(-1)),
            track(pose(1, cut=1)),
            track(pose(1, lens_mm=0)),
            track(pose(1, eye=[float("nan"), 0, 1])),
            track(pose(1, anchors={"unlisted": None})),
            track(pose(1, other=True)),
            '{"frames": [], "frames": []}',
        ]:
            with self.subTest(data=data):
                self.cli(data, code=2)


if __name__ == "__main__":
    unittest.main()
