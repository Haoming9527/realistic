"""Exercise art direction on engine-independent, already captured frames."""

import json
import shutil
import struct
import subprocess
import sys
import unittest
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory

TOOL = Path(__file__).resolve().parents[1] / "skills/realistic/scripts/art_direction.py"


class ArtDirection(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.assets = self.root / "art brief"
        self.assets.mkdir()
        self.data = {
            "reference": self.save("reference.ppm", [180, 60, 100, 100]),
            "capture": self.save("frame.ppm", [40, 100, 60, 160]),
            "focus": "vessel",
            "regions": {
                "vessel": [0, 0, 0.25, 1],
                "wall": [0.25, 0, 0.25, 1],
                "desk": [0.5, 0, 0.5, 1],
            },
        }

    def save(self, name, values):
        pixels = b"".join(bytes((v,) * 3 if isinstance(v, int) else v) for v in values)
        (self.assets / name).write_bytes(
            f"P6\n{len(values)} 1\n255\n".encode() + pixels
        )
        return name

    def run_helper(self, *args, code=0):
        target = self.assets / "look.json"
        target.write_text(json.dumps(self.data), encoding="utf-8")
        result = subprocess.run(
            [sys.executable, "-EBS", TOOL, target, *args],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
            timeout=12,
        )
        self.assertEqual(result.returncode, code, result.stderr)
        if code:
            self.assertNotIn("Traceback", result.stderr)
            return result.stderr
        return json.loads(result.stdout)

    def test_hierarchy_and_sheet_leave_originals_intact(self):
        image = self.assets / "frame.ppm"
        original = image.read_bytes()
        report = self.run_helper("--sheet", "private.png")
        first, second = report["focus_minus_region_luma"]
        self.assertEqual(first["against"], "wall")
        self.assertEqual(
            (first["reference"], first["capture"], first["delta"]), (120, -60, -180)
        )
        self.assertIn("reversed", first["inspect"])
        self.assertEqual(second["delta"], -150)
        self.assertNotIn("passed", report)
        self.assertNotIn("score", report)
        png = (self.root / "private.png").read_bytes()
        self.assertEqual(struct.unpack(">II", png[16:24]), (16, 1))
        length = struct.unpack(">I", png[33:37])[0]
        row = zlib.decompress(png[41 : 41 + length])
        self.assertEqual(row[1:4], bytes([180] * 3))
        self.assertEqual(row[-12:], original[-12:])
        self.run_helper("--sheet", "private.png", code=2)
        self.assertEqual((self.root / "private.png").read_bytes(), png)
        self.assertEqual(image.read_bytes(), original)

    def test_independent_crops_and_exposure_shift(self):
        self.data["capture"] = self.save("coast.ppm", [90, 90, 90, 210, 210, 210])
        self.data["regions"] = {
            "ridge": {"reference": [0, 0, 0.25, 1], "capture": [0.5, 0, 0.5, 1]},
            "shore": {"reference": [0.25, 0, 0.25, 1], "capture": [0, 0, 0.5, 1]},
        }
        self.data["focus"] = "ridge"
        report = self.run_helper()
        self.assertEqual(report["focus_minus_region_luma"][0]["delta"], 0)
        ridge = report["regions"]["ridge"]
        self.assertEqual(ridge["capture"]["box_px"], [3, 0, 3, 1])
        self.assertEqual(ridge["delta_luma"], 30)
        self.assertEqual(ridge["delta_color_rgb"], [0, 0, 0])

    def test_warm_cast_and_weak_separation(self):
        self.data["capture"] = self.save("frame.ppm", [(180, 130, 90), 120, 50, 50])
        report = self.run_helper()
        r, _, b = report["regions"]["vessel"]["delta_color_rgb"]
        self.assertGreater(r, 0)
        self.assertLess(b, 0)
        self.assertIn("Weaker", report["focus_minus_region_luma"][0]["inspect"])

    def test_invalid_evidence(self):
        for box in [
            [0, 0, 0.5, 1],
            [0, 0, 0.01, 1],
            [0, 0, 2, 1],
            [False, 0, 0.25, 1],
            [0, 0, float("nan"), 1],
            {"capture": [0, 0, 0.25, 1]},
        ]:
            with self.subTest(box=box):
                self.data["regions"]["vessel"] = box
                self.run_helper("--sheet", "unused.png", code=2)
                self.assertFalse((self.root / "unused.png").exists())
        self.data["capture"] = self.data["reference"]
        self.assertIn("distinct images", self.run_helper(code=2))

    @unittest.skipUnless(shutil.which("ffmpeg"), "PNG input uses FFmpeg")
    def test_png_result_can_be_read_back(self):
        self.run_helper("--sheet", "private.png")
        self.data["capture"] = "../private.png"
        self.data["regions"] = {"key": [0, 0, 0.25, 1], "shadow": [0.75, 0, 0.25, 1]}
        self.data["focus"] = "key"
        report = self.run_helper()
        self.assertEqual(report["regions"]["shadow"]["capture"]["luma"], 90)


if __name__ == "__main__":
    unittest.main()
