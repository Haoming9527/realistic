"""Exercise an isolated skill installation with project-defined inputs only."""

import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


class ProjectPortability(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(prefix="independent project ")
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name).resolve()
        source = Path(__file__).resolve().parents[1] / "skills/realistic"
        self.skill = shutil.copytree(
            source,
            self.work / "installed skills" / source.name,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )

    def cli(self, script, *inputs, code=0):
        files = []
        for index, data in enumerate(inputs):
            name = f"project input {index}.json"
            (self.work / name).write_text(json.dumps(data), encoding="utf-8")
            files.append(name)
        result = subprocess.run(
            [sys.executable, "-EBS", self.skill / "scripts" / script, *files],
            cwd=self.work,
            check=False,
            text=True,
            capture_output=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        return json.loads(result.stdout)

    def test_project_track_through_sampling_and_projection(self):
        anchors = {"edge A/7": [0.5, 4, 0], "mark.2": [0, 8, 0.5]}
        # Hold through offset 3, cut to a new position at 8, then slide right.
        keys = [(0, 0), (3, 0), (8, -0.5), (10, 0.5)]
        for start, size, lens, sensor in (
            (0, [810, 1440], 45, 30),
            (1001, [3000, 750], 14, 28),
        ):
            with self.subTest(start=start, size=size):
                track = {
                    "size": size,
                    "sensor_width_mm": sensor,
                    "anchors": anchors,
                    "frames": [
                        {
                            "frame": start + offset,
                            "eye": [x, 0, 0],
                            "target": [x, 1, 0],
                            "lens_mm": lens,
                            "cut": offset == 8,
                        }
                        for offset, x in keys
                    ],
                }
                sampled = self.cli("rail.py", track)
                report = self.cli("projection.py", sampled)
                self.assertEqual(report["size"], size)
                frames = report["frames"]
                offsets = [0, 1, 2, 3, 8, 9, 10]
                self.assertEqual([f["frame"] - start for f in frames], offsets)
                cuts = [f["frame"] for f in frames if f["cut"]]
                self.assertEqual(cuts, [start + 8])
                width, height = size
                focal_px = width * lens / sensor
                for frame, eye_x in zip(frames, [0, 0, 0, 0, -0.5, 0, 0.5]):
                    points = frame["points"]
                    self.assertEqual(points.keys(), anchors.keys())
                    for name, (x, depth, z) in anchors.items():
                        u, v = points[name]["xy_px"]
                        scale = focal_px / depth
                        self.assertAlmostEqual(u, width / 2 + scale * (x - eye_x))
                        self.assertAlmostEqual(v, height / 2 - scale * z)

    def test_core_guides_take_shot_inputs_from_the_project(self):
        # Keep runnable fixtures in tests or optional technical references. The main
        # workflow, including camera transfer, must work without example assets.
        guides = [self.skill / "SKILL.md"]
        for section in ("camera", "workflow"):
            guides.extend((self.skill / "references" / section).glob("*.md"))
        for guide in guides:
            with self.subTest(guide=guide.name):
                body = guide.read_text(encoding="utf-8")
                # Local schema links and external URLs are not shot inputs.
                body = re.sub(r"\]\([^)]+\)", "]", body)
                self.assertNotRegex(
                    body,
                    r"(?i)\b[\w.-]+\.(?:blend|tscn|uproject|glb|gltf|json|png|exr|mp4|mkv|wav)\b",
                )
                self.assertNotRegex(
                    body,
                    r'(?i)"(?:eye|target|anchors|lens_mm|sensor_width_mm)"\s*:'
                    r"|--(?:fps|seconds|frames?|size|rate|allow-black)\s+[0-9]"
                    r"|\b\d+(?:[./]\d+)?[ -]?(?:fps|khz|frame)\b"
                    r"|\b(?:at|to|through|from) frame [1-9]\d*\b",
                )

    def test_same_gap_under_different_project_requirements(self):
        bounds = {
            "objects": [
                {"id": "upper", "min": [0, 0, 1.25], "max": [1, 1, 2]},
                {"id": "lower", "min": [0, 0, 0], "max": [1, 1, 1]},
            ]
        }
        pair = {"a": "upper", "b": "lower"}
        gap = {**pair, "kind": "clearance", "minimum": 0.25}
        contact = {**pair, "kind": "contact", "axis": "z", "tolerance": 0.001}
        allowed = self.cli("geometry_check.py", bounds, {"checks": [gap]})
        failed = self.cli("geometry_check.py", bounds, {"checks": [contact]}, code=1)
        self.assertTrue(allowed["passed"])
        self.assertFalse(failed["passed"])
        self.assertEqual(allowed["results"][0]["distance_m"], 0.25)
        self.assertEqual(failed["results"][0]["gap_m"], 0.25)


if __name__ == "__main__":
    unittest.main()
