"""Exercise the comparison CLI with tiny synthetic PNGs, no renderer."""

import json
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

SCRIPT = (
    Path(__file__).resolve().parents[1] / "skills/realistic/scripts/compare_views.py"
)


def png(seed, width=3):
    def chunk(kind, data):
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data))
        )

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, 1, 8, 2, 0, 0, 0))
        + chunk(b"tEXt", b"producer\0private-builder")
        + chunk(b"IDAT", zlib.compress(b"\0" + bytes([seed]) * 3 * width))
        + chunk(b"IEND", b"")
    )


class CompareViews(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for n, side in enumerate(["before", "after"]):
            (self.root / side).mkdir()
            for j, view in enumerate(["start", "detail"]):
                (self.root / side / (view + ".png")).write_bytes(png(n * 41 + j))
        self.out = self.root / "packet"
        self.blind = self.out / "blind"
        self.ballot = self.root / "ballot.json"
        self.vote = {
            "A": [5, 4, 5, 5, 4, 5],
            "B": [2, 5, 2, 2, 3, 2],
            "preference": "tie",
            "evidence": ["The desk in A is grounded.", "B has clearer grain."],
            "repair": "Widen the contact shadow under B’s desk and check the foot.",
        }

    def cli(self, *args, fail=False):
        proc = subprocess.run(
            [sys.executable, "-B", SCRIPT, *args],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 2 if fail else 0, proc.stderr)
        return proc.stdout

    def stage(self, fail=False):
        self.cli(
            "prepare",
            ".",
            "packet",
            "--mode",
            "walk",
            "--views",
            "start",
            "detail",
            fail=fail,
        )

    def report(self, fail=False, **changes):
        self.ballot.write_text(json.dumps({**self.vote, **changes}))
        return self.cli("report", "packet", "ballot.json", fail=fail)

    def test_labels_tied_preference_and_regression(self):
        self.stage()
        self.assertEqual(
            sorted(p.name for p in self.blind.iterdir()),
            ["A-1.png", "A-2.png", "B-1.png", "B-2.png", "ballot.json", "brief.md"],
        )
        self.assertIn("photorealism", (self.blind / "brief.md").read_text(encoding="utf-8"))
        for path in self.blind.glob("*.png"):
            self.assertNotIn(b"private-builder", path.read_bytes())
        key = json.loads((self.out / "key.json").read_text())["key"]
        self.stage(fail=True)
        result = json.loads(self.report())
        self.assertEqual(result["preference"], "tie")
        self.assertEqual(result["scores"][key["A"]]["total"], 28)
        self.assertEqual(result["delta"]["total"], 12 if key["A"] == "after" else -12)
        self.assertEqual("materials" in result["regressions"], key["A"] == "after")
        self.report(fail=True, preference="neither")

    def test_reject_invalid_and_changed(self):
        self.stage()
        self.report(fail=True, A=[False] * 6)
        self.report(fail=True, B=[6] * 6)
        self.report(fail=True, evidence=["Missing second view"])
        self.report(fail=True, preference="after")
        self.report(fail=True, repair=" ")
        (self.blind / "A-2.png").write_bytes(png(3))
        self.report(fail=True)
        self.assertFalse((self.out / "report.json").exists())

    def test_mismatched_views_and_identical_sets(self):
        self.cli(
            "prepare", ".", "packet", "--mode", "film", "--views", "start", fail=True
        )
        self.cli("prepare", ".", "packet", "--views", "../hidden", fail=True)
        self.cli("prepare", ".", "packet", "--views", "start", "start", fail=True)
        other = self.root / "after/start.png"
        other.write_bytes(png(1, width=4))
        self.stage(fail=True)
        other.write_bytes(png(0))
        self.cli("prepare", ".", "packet", "--views", "start", fail=True)
        self.assertFalse(self.out.exists())
        self.stage()
        self.report(preference="neither")
        self.assertEqual(
            json.loads((self.out / "report.json").read_text())["identical_views"], [1]
        )

    def test_duplicate_frames_and_ambiguous_votes(self):
        (self.root / "after/detail.png").write_bytes(png(41))
        self.stage(fail=True)
        self.assertFalse(self.out.exists())
        (self.root / "after/detail.png").write_bytes(png(42))
        self.stage()
        self.ballot.write_text('{"preference":"A",' + json.dumps(self.vote)[1:])
        self.cli("report", "packet", "ballot.json", fail=True)
        self.assertFalse((self.out / "report.json").exists())

    def test_one_still(self):
        self.cli("prepare", ".", "packet", "--views", "start")
        self.report(preference="B", evidence=["B shows the window reflected in the glaze."])
        result = json.loads((self.out / "report.json").read_text())
        self.assertEqual(result["preference"], result["key"]["B"])
