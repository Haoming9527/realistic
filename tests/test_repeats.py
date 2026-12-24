"""Repetition tests using metric anchors and a calibrated camera."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "skills/realistic/scripts")
)
from projection import validate
from repeats import find


class Repetitions(unittest.TestCase):
    def setUp(self):
        cam = {"eye": [0, 0, 1], "target": [0, 2, 1], "lens_mm": 36}
        _, self.frames = validate(
            {
                "size": [1000, 600],
                "sensor_width_mm": 36,
                "anchors": {
                    "near": [0, 5, 1],
                    "far": [0.4, 20, 1],
                    "other": [-0.4, 4, 1],
                    "behind": [0, -1, 1],
                    "invisible": [40, 1, 1],
                },
                "frames": [
                    dict(cam, frame=1),
                    dict(cam, frame=2, anchors={"far": [0.1, 20, 1]}),
                    dict(cam, frame=3, cut=True, anchors={"near": None}),
                ],
            }
        )
        self.tags = {
            "near": ["hat", "turn"],
            "far": ["turn", "hat"],
            "other": ["bag"],
            "behind": ["hat"],
            "invisible": ["hat"],
        }

    def test_keys_together_in_frame(self):
        found = find(self.frames, self.tags, 25)
        self.assertEqual(found["pair_count"], 1)
        hit = found["pairs"][0]
        self.assertEqual(hit["labels"], ["hat", "turn"])
        self.assertEqual(hit["frame"], 2)
        self.assertEqual(hit["matching_samples"], 2)
        self.assertAlmostEqual(hit["closest_px"], 5)

    def test_distance_and_size(self):
        self.assertEqual(find(self.frames, self.tags, 25, 2)["pair_count"], 0)
        self.assertEqual(find(self.frames, self.tags, 4)["pair_count"], 0)
        self.assertEqual(find(self.frames, self.tags, 5)["pair_count"], 1)

    def test_bad_inputs(self):
        for tags in (
            {},
            {"near": "coat", "far": ["coat"]},
            {"bad": ["hat"], "near": ["hat"]},
            dict(self.tags, near=["x", "x"]),
        ):
            with self.assertRaises(ValueError):
                find(self.frames, tags, 5)
        for r, d in ((0, 1), (-1, None), (math.inf, 2), (2, 0.74)):
            with self.assertRaises(ValueError):
                find(self.frames, self.tags, r, d)
