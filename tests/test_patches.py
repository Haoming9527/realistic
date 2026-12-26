"""Check patch measurements on synthetic RGB samples, without site packages."""

import json
import math
import struct
import subprocess
import sys
import unittest
import zlib
from pathlib import Path
from statistics import fmean
from tempfile import TemporaryDirectory

SCRIPT = Path(__file__).resolve().parents[1] / "skills/realistic/scripts/patches.py"


def png(path, rows, depth=8, alpha=None):
    def chunk(tag, data):
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data))
        )

    header = struct.pack(
        ">IIBBBBB", len(rows[0]), len(rows), depth, 2 if alpha is None else 6, 0, 0, 0
    )
    data = bytearray()
    for row in rows:
        data.append(0)
        for value in row:
            channels = (value,) * 3 if isinstance(value, int) else value
            if alpha is not None:
                channels += (alpha,)
            for channel in channels:
                data.extend(channel.to_bytes(depth // 8, "big"))
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(data))
        + chunk(b"IEND", b"")
    )


class Patches(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.before, self.after = self.root / "before.png", self.root / "after.png"

    def test_visible_edge_at_display_size(self):
        # One bright thread in a dark field, then a broader rim with equal brightness.
        png(self.before, [[10, 10, 10, 210, 10, 10, 10, 10]] * 4)
        png(self.after, [[210 * 257] * 4 + [10 * 257] * 4] * 4, depth=16)
        args = ["--edge", "thread", 3, 1, 5, 1, "--downsample", 4]
        result = self.cli(*args, "--edge", "fold", 3, 1, 2, 1)
        edge = result["edges"]["thread"]
        self.assertEqual(edge["before"]["native"]["difference"], 200)
        self.assertEqual(edge["before"]["display"]["difference"], 50)
        self.assertEqual(edge["after"]["display"]["difference"], 200)
        self.assertTrue(result["edges"]["fold"]["before"]["display"]["same_pixel"])
        first = self.cli(*args, single=True)
        self.assertEqual(first["edges"]["thread"], {"before": edge["before"]})
        self.cli(*args, *args, code=2)
        self.cli("--edge", "rim", -1, 0, 2, 0, code=2)
        self.cli("--edge", "rim", 2, 2, 2, 2, code=2)
        self.cli(*args, "--downsample", 0, code=2)
        self.cli(*args, "--patch", "one", 0, 0, 2, 2, code=2)

    def cli(self, *args, code=0, single=False):
        paths = [self.before] if single else [self.before, self.after]
        result = subprocess.run(
            [sys.executable, "-EBS", SCRIPT, *paths, *map(str, args)],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        if code == 2:
            self.assertFalse(result.stdout)
            self.assertNotIn("Traceback", result.stderr)
            return
        return json.loads(result.stdout)

    def test_repeat_at_different_brightness_and_contrast(self):
        rows = [[(13 * x + y * y) % 70 for x in range(9)] for y in range(7)]
        png(self.before, [[0] + row + [50 + 2 * v for v in row] for row in rows])
        original = self.before.read_bytes()
        args = ["--repeat", 1, 0, 9, 7, 10, 0, "--radius", 2, "--downsample", 2]
        pair = self.cli(*args, single=True)["repeat"]
        self.assertEqual(pair["rects"], [[1, 0, 10, 7], [10, 0, 19, 7]])
        self.assertEqual(pair["sample_size"], [5, 4])
        self.assertEqual(pair["residual_correlation"], 1)
        a, b = pair["residual_rms"]
        self.assertGreater(a, 0)
        self.assertAlmostEqual(2 * a, b, places=3)
        self.assertEqual(self.before.read_bytes(), original)
        self.assertEqual(list(self.root.iterdir()), [self.before])

    def test_repeat_distinguishes_direction_polarity_and_flat_areas(self):
        # Equal local contrast in vertical stripes, horizontal stripes and a negative.
        stripes = [80, 120] * 2
        rows = [stripes + [v] * 4 + stripes[::-1] + [110] * 4 for v in stripes]
        png(self.before, rows)

        def pair(x, step=1):
            return self.cli(
                "--repeat", 0, 0, 4, 4, x, 0, "--downsample", step, single=True
            )["repeat"]

        self.assertEqual(pair(4)["residual_correlation"], 0)
        self.assertEqual(pair(8)["residual_correlation"], -1)
        flat = pair(12)
        self.assertEqual(flat["residual_rms"], [20, 0])
        self.assertIsNone(flat["residual_correlation"])
        self.assertIsNone(pair(8, 2)["residual_correlation"])

    def test_invalid_repeat(self):
        png(self.before, [[10] * 8] * 4)
        for rects in [
            (-1, 0, 4, 4, 4, 0),
            (0, 0, 4, 4, 5, 0),
            (0, 0, 4, 4, 4, 1),
            (0, 0, 0, 4, 4, 0),
            (0, 0, 4, 4, 0, 0),
        ]:
            self.cli("--repeat", *rects, single=True, code=2)
        args = ["--repeat", 0, 0, 4, 4, 4, 0]
        self.cli(*args, "--downsample", 5, single=True, code=2)
        self.cli(*args, "--radius", 1, single=True, code=2)
        self.cli(*args, code=2)

    def test_target_and_protected_wear(self):
        marks = [[32, 224] * 3, [224, 32] * 3] * 3
        png(self.before, [row + row for row in marks])
        png(self.after, [[128] * 6 + row for row in marks])
        args = ["--patch", "target", 0, 0, 6, 6, "--patch", "wear", 6, 0, 12, 6]
        report = self.cli(*args, "--radius", 32)
        self.assertEqual(report["size"], [12, 6])
        target, wear = (report["patches"][key] for key in ["target", "wear"])
        self.assertEqual(target["delta"]["mean"], 0)
        self.assertEqual(target["before"]["residual_rms"], 96)
        self.assertEqual(target["after"]["abs_residual_p95"], 0)
        self.assertEqual(target["delta"]["abs_residual_p95"], -96)
        self.assertEqual(target["luma_mae"], 96)
        self.assertTrue(all(v == 0 for v in wear["delta"].values()))
        self.assertEqual(wear["luma_mae"], 0)
        self.assertEqual(set(self.root.iterdir()), {self.before, self.after})
        png(self.after, [[128] * 12] * 6)
        wiped = self.cli(*args, "--radius", 32)["patches"]["wear"]
        self.assertEqual(wiped["delta"]["residual_rms"], -96)

    def test_box_against_direct_average_at_edges_and_center(self):
        rows = [[(37 * x + 11 * y) % 256 for x in range(8)] for y in range(7)]
        png(self.before, rows)
        png(self.after, [list(reversed(row)) for row in rows])
        patch = self.cli("--patch", "p", 0, 0, 8, 7, "--radius", 2)["patches"]["p"]
        residuals = []
        for y, row in enumerate(rows):
            for x, value in enumerate(row):
                neighbors = [
                    p
                    for line in rows[max(0, y - 2) : y + 3]
                    for p in line[max(0, x - 2) : x + 3]
                ]
                residuals.append(abs(value - fmean(neighbors)))
        rms = math.sqrt(fmean(d * d for d in residuals))
        self.assertAlmostEqual(patch["before"]["residual_rms"], rms, places=4)
        self.assertAlmostEqual(
            patch["before"]["abs_residual_p95"], sorted(residuals)[53], places=4
        )
        self.assertEqual(patch["delta"]["residual_rms"], 0)
        self.assertGreater(patch["luma_mae"], 0)

    def test_opaque_16_bit_matches_8_bit_and_keeps_low_bits(self):
        rows = [[0, 16, 21, 120, 239, 240, 255] * 2] * 5
        png(self.before, rows)
        png(self.after, [[v * 257 for v in row] for row in rows], depth=16, alpha=65535)
        args = ["--patch", "p", 0, 0, 14, 5]
        patch = self.cli(*args)["patches"]["p"]
        self.assertEqual(patch["luma_mae"], 0)
        self.assertEqual(patch["before"], patch["after"])
        self.assertEqual(patch["before"]["p05"], 0)
        self.assertEqual(patch["before"]["p95"], 255)
        for key in ["shadows_pct", "highlights_pct"]:
            self.assertAlmostEqual(patch["before"][key], 200 / 7, places=4)
        png(
            self.after,
            [[v * 257 + int(v < 255) for v in row] for row in rows],
            depth=16,
        )
        self.assertAlmostEqual(
            self.cli(*args)["patches"]["p"]["luma_mae"], 6 / 7 / 257, places=4
        )

    def test_crop_origin_and_exclusive_edges(self):
        red = (255, 0, 0)
        rows = [[255] * 5, [255, red, red, 255, 255], [255] * 5]
        png(self.before, rows)
        png(self.after, [[0] * 5, [0, red, red, 0, 0], [0] * 5])
        patch = self.cli("--patch", "red", 1, 1, 3, 2)["patches"]["red"]
        self.assertEqual(patch["sample_size"], [2, 1])
        self.assertEqual(patch["before"]["mean"], 54.213)
        self.assertEqual(patch["after"]["residual_rms"], 0)
        self.assertEqual(patch["luma_mae"], 0)

    def test_tone_shift_and_nearest_rank_percentiles(self):
        png(self.before, [list(range(20))])
        png(self.after, [list(range(236, 256))])
        patch = self.cli("--patch", "p", 0, 0, 20, 1)["patches"]["p"]
        self.assertEqual(patch["before"]["p05"], 0)
        self.assertEqual(patch["before"]["p95"], 18)
        self.assertEqual(patch["delta"]["mean"], 236)
        self.assertEqual(patch["delta"]["shadows_pct"], -85)
        self.assertEqual(patch["delta"]["highlights_pct"], 80)
        self.assertEqual(patch["delta"]["residual_rms"], 0)

    def test_downsample_averages_blocks_and_keeps_partial_edges(self):
        rows = [[10, 30, 20], [30, 10, 20], [20, 20, 80]]
        png(self.before, rows)
        png(self.after, [[20, 20, 20], [20, 20, 20], [20, 20, 80]])
        report = self.cli("--patch", "p", 0, 0, 3, 3, "--downsample", 2)
        self.assertEqual(report["radius"], 4)
        self.assertEqual(report["downsample"], 2)
        patch = report["patches"]["p"]
        self.assertEqual(patch["sample_size"], [2, 2])
        self.assertEqual(patch["before"]["mean"], 35)
        self.assertEqual(patch["luma_mae"], 0)

    def test_invalid_patches_settings_and_images(self):
        rows = [[31] * 5] * 3
        png(self.before, rows)
        png(self.after, rows)
        args = ["--patch", "p", 0, 0, 5, 3]
        self.cli(code=2)
        self.cli(*args, *args, code=2)
        self.cli("--patch", " ", 0, 0, 5, 3, code=2)
        for rect in [
            (-1, 0, 5, 3),
            (0, -1, 5, 3),
            (1, 0, 1, 3),
            (0, 2, 5, 1),
            (0, 0, 6, 3),
            (0, 0, 5, 4),
            (0, 1.5, 4, 3),
        ]:
            self.cli("--patch", "p", *rect, code=2)
        for option, values in [
            ("--radius", [1, 33, 2.5]),
            ("--downsample", [0, -1, 1.5, 4]),
        ]:
            for value in values:
                self.cli(*args, option, value, code=2)
        png(self.after, rows + [rows[0]])
        self.cli(*args, code=2)
        png(self.after, rows, alpha=254)
        self.cli(*args, code=2)
        self.after.write_bytes(self.before.read_bytes()[:-7])
        self.cli(*args, code=2)


if __name__ == "__main__":
    unittest.main()
