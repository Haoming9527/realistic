"""Exercise the continuity CLI on small, synthetic RGB arrays."""

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPT = (
    Path(__file__).resolve().parents[1] / "skills/realistic/scripts/media/continuity.py"
)


class Continuity(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.here = Path(folder.name)

    def picture(self, name, values, width=1, height=1):
        self.assertEqual(len(values), width * height * 3)
        header = f"P6\n# synthetic RGB\n{width} {height}\n255\n".encode()
        (self.here / name).write_bytes(header + bytes(values))

    def cli(self, *args, code=0):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            check=False,
            cwd=self.here,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        if code == 2:
            self.assertNotIn("Traceback", result.stderr)
            self.assertFalse(result.stdout)
            return None
        return json.loads(result.stdout)

    def test_unchanged_ppm(self):
        # The binary raster begins with whitespace and a comment character.
        self.picture("binary.ppm", [10, 35, 32])
        (self.here / "plain.ppm").write_text("P3\n1 1\n255\n10 # R\n35 32\n")
        report = self.cli("binary.ppm", "plain.ppm", "--threshold", "0")
        self.assertNotIn("passed", report)
        pair = report["forward"]
        self.assertEqual(pair["changed_pixels"], 0)
        self.assertEqual(pair["mean_delta"], 0)
        self.assertIsNone(pair["peak_xy"])
        self.assertIsNone(pair["busiest_tile"])

    def test_color_and_limits(self):
        self.picture("a", [40, 50, 60] * 2, 2)
        self.picture("b", [43, 47, 60, 40, 50, 55], 2)
        args = ["a", "b", "--threshold", "3", "--max-fraction"]
        pair = self.cli(*args, "0.5")["forward"]
        self.assertTrue(pair["passed"])
        self.assertEqual(pair["changed_pixels"], 1)
        self.assertEqual(pair["changed_fraction"], 0.5)
        self.assertEqual(pair["peak_xy"], [1, 0])
        self.assertEqual(pair["mean_delta"], 4)
        self.assertFalse(self.cli(*args, "0.49", code=1)["passed"])

    def test_local_jump_only_on_return(self):
        w, h = 40, 36
        a = bytearray(w * h * 3)
        self.picture("still", a, w, h)
        for x, y, delta in [(0, 0, 255), (35, 34, 70), (36, 34, 60), (4, 2, 30)]:
            a[3 * (y * w + x)] = delta
        self.picture("jump", a, w, h)
        args = [
            "still",
            "still",
            "--reverse",
            "still",
            "jump",
            "--region",
            "3",
            "2",
            "35",
            "33",
            "--max-fraction",
            "0.01",
            "--max-tile-pixels",
        ]
        report = self.cli(*args, "1", code=1)
        self.assertTrue(report["forward"]["passed"])
        self.assertFalse(report["reverse"]["passed"])
        self.assertFalse(report["passed"])
        pair = report["reverse"]
        self.assertEqual(pair["peak_delta"], 70)
        self.assertEqual(pair["peak_xy"], [35, 34])
        self.assertEqual(pair["changed_pixels"], 3)
        self.assertAlmostEqual(pair["changed_fraction"], 3 / (35 * 33))
        self.assertEqual(
            pair["busiest_tile"], {"region": [35, 34, 3, 1], "changed_pixels": 2}
        )
        self.assertTrue(self.cli(*args, "2")["passed"])

    def test_bad_inputs(self):
        self.picture("a", [1, 2, 3])
        self.picture("b", [1, 2, 3] * 2, 2)
        self.cli("a", "b", code=2)
        self.cli("a", "a", "--reverse", "b", "b", code=2)
        self.cli("a", "missing", code=2)
        for raster in [b"\x01", b"\x01\x02\x03\x04"]:
            (self.here / "bad").write_bytes(b"P6\n1 1\n255\n" + raster)
            self.cli("a", "bad", code=2)
        for flags in [
            "--region 0 0 2 1",
            "--region -1 0 1 1",
            "--region 0 0 0 1",
            "--threshold nan",
            "--threshold 256",
            "--threshold -1",
            "--max-fraction inf",
            "--max-fraction 1.1",
            "--max-fraction -0.1",
            "--max-tile-pixels 1025",
            "--max-tile-pixels -1",
        ]:
            with self.subTest(flags=flags):
                self.cli("a", "a", *flags.split(), code=2)

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg required for PNG only")
    def test_lossless_png(self):
        self.picture("a.ppm", [0, 17, 255, 99, 80, 15], 2)
        subprocess.run(
            ["ffmpeg", "-nostdin", "-v", "error", "-i", "a.ppm", "a.png"],
            cwd=self.here,
            check=True,
        )
        result = self.cli("a.ppm", "a.png", "--threshold", "0", "--max-fraction", "0")
        self.assertTrue(result["passed"])


if __name__ == "__main__":
    unittest.main()
