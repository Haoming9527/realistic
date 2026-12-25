"""Compare existing capture rounds without running a renderer."""

import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/realistic/scripts"
sys.path.insert(0, str(SCRIPTS))
import progress


class Progress(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.a = {
            "settings": {"engine": "Cycles", "size": [4, 2], "samples": 16},
            "views": {"near": {"camera": "rig v2", "measurements": {"gap_px": 2}}},
            "resources": {"capture_s": 25, "peak_mib": 120},
        }
        self.b = copy.deepcopy(self.a)
        self.b["resources"]["capture_s"] = 28
        self.b["views"]["near"]["measurements"]["gap_px"] = 0

    def save(self):
        paths = []
        for name, data in [("old", self.a), ("new", self.b)]:
            folder = self.root / name
            folder.mkdir(exist_ok=True)
            path = folder / "capture.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            paths.append(path)
        return paths

    def test_no_fixed_limits_or_engine_assumptions(self):
        for engine in ("Three.js", "Cycles", "Unreal Engine 5", "Godot 4"):
            for data in (self.a, self.b):
                data["settings"]["engine"] = engine
            report = progress.compare(*self.save())
            self.assertEqual(report["incomparable"], [])
            self.assertEqual(
                report["resources"]["capture_s"],
                {"before": 25, "after": 28, "delta": 3},
            )
            self.assertEqual(
                report["views"]["near"]["measurements"]["gap_px"]["delta"], -2
            )

    def test_user_tolerances_and_missing_values(self):
        self.a["tolerances"] = {"capture_s": {"rise": 3}}
        self.a["views"]["near"]["tolerances"] = {"gap_px": {"drop": 1}}
        del self.b["resources"]["peak_mib"]
        report = progress.compare(*self.save())
        self.assertFalse(report["resources"]["capture_s"]["inspect"])
        self.assertTrue(report["views"]["near"]["measurements"]["gap_px"]["inspect"])
        self.assertNotIn("peak_mib", report["resources"])
        self.assertTrue(any("peak_mib" in issue for issue in report["incomparable"]))

    def test_changed_settings_and_partial_coverage(self):
        self.b["settings"]["samples"] = 32
        report = progress.compare(*self.save())
        self.assertFalse(report["resources"] or report["views"])
        self.assertIn("samples", report["incomparable"][0])
        self.b["settings"]["samples"] = 16
        self.a["views"]["wide"] = {"camera": "far"}
        self.a["views"]["turn"] = {"camera": "rig v1"}
        self.b["views"]["turn"] = {"camera": "rig v2"}
        report = progress.compare(*self.save())
        self.assertEqual(list(report["views"]), ["near"])
        self.assertFalse(report["resources"])
        self.assertEqual(len(report["incomparable"]), 3)

    def test_existing_images_in_different_folders(self):
        for data in self.a, self.b:
            data["views"]["near"]["image"] = "near.ppm"
        self.a["views"]["near"]["regions"] = {
            "enamel": {"box": [0, 0, 0.5, 1], "max_rgb_mae": 1},
            "rim": {"box": [0.5, 0, 0.5, 1]},
        }
        before, after = self.save()
        for path, paint in ((before, b"\x60\x00\x00"), (after, b"\x00\x60\x00")):
            (path.parent / "near.ppm").write_bytes(
                b"P6\n4 2\n255\n" + (paint * 2 + b"\xff" * 6) * 2
            )
        cmd = [sys.executable, "-EBS", SCRIPTS / "progress.py", before, after]
        result = subprocess.run(
            cmd, check=False, cwd=self.root, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        areas = json.loads(result.stdout)["views"]["near"]["regions"]
        self.assertEqual(areas["enamel"]["rgb_mae"], 64)
        self.assertTrue(areas["enamel"]["inspect"])
        self.assertEqual(areas["rim"]["rgb_mae"], 0)
        self.assertNotIn("inspect", areas["rim"])
        (after.parent / "near.ppm").write_bytes(b"P6\n2 2\n255\n" + b"\x80" * 12)
        report = progress.compare(before, after)
        self.assertFalse(report["resources"] or report["views"])
        self.assertIn("size", report["incomparable"][0])

    def test_decimal_tolerance_and_missing_image(self):
        self.a["resources"] = {"frame_ms": 12.2}
        self.b["resources"] = {"frame_ms": 12.3}
        self.a["tolerances"] = {"frame_ms": {"rise": 0.1}}
        self.assertFalse(
            progress.compare(*self.save())["resources"]["frame_ms"]["inspect"]
        )
        self.a["views"]["near"]["image"] = "absent.ppm"
        report = progress.compare(*self.save())
        self.assertFalse(report["resources"] or report["views"])
        self.assertIn("image", report["incomparable"][0])

    def test_invalid_input(self):
        for tolerances in ({"capture_s": {"rise": -1}}, {"lost": {"drop": 1}}):
            self.a["tolerances"] = tolerances
            with self.assertRaises(ValueError):
                progress.compare(*self.save())
        del self.a["tolerances"]
        for value in (True, float("nan"), float("inf"), -5):
            self.b["resources"]["peak_mib"] = value
            with self.assertRaises(ValueError):
                progress.compare(*self.save())
