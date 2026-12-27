"""Build anonymous pictures and synthetic responses, then run the review CLI."""

import json
import os
import struct
import subprocess
import sys
import unittest
import zlib
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills/realistic/scripts/review.py"
PNG = b"\x89PNG\r\n\x1a\n"


def chunk(tag, data):
    return (
        struct.pack(">I", len(data))
        + tag
        + data
        + struct.pack(">I", zlib.crc32(tag + data))
    )


def picture(path, seed=0, width=3, depth=8, alpha=None, filtered=True):
    """Encode five rows using each prediction filter and a private text chunk."""
    channels = 3 if alpha is None else 4
    stride = channels * (depth // 8)
    expected = bytearray()
    encoded = bytearray()
    above = bytes(width * stride)
    for y in range(5):
        row = bytearray()
        for x in range(width):
            for c in range(channels):
                byte = (x * 133 + y * 67 + c * 39 + seed) % 256 if c < 3 else alpha
                row.extend(bytes([byte]) * (depth // 8))
                if c < 3:
                    expected.extend(bytes([byte]) * (depth // 8))
        encoded.append(y if filtered else 0)
        for i, value in enumerate(row):
            a = row[i - stride] if i >= stride else 0
            b = above[i]
            c = above[i - stride] if i >= stride else 0
            paeth = min((a, b, c), key=lambda v: abs(a + b - c - v))
            prediction = [0, a, b, (a + b) // 2, paeth][y] if filtered else 0
            encoded.append((value - prediction) % 256)
        above = row
    header = struct.pack(
        ">IIBBBBB", width, 5, depth, 2 if alpha is None else 6, 0, 0, 0
    )
    path.write_bytes(
        PNG
        + chunk(b"IHDR", header)
        + chunk(b"tEXt", b"Title\0private")
        + chunk(b"IDAT", zlib.compress(encoded, 1))
        + chunk(b"IEND", b"")
    )
    return expected


def finding(label, issue, **details):
    return {
        "picture": label,
        "issue": issue,
        "explanation": "The shadow starts too far from the load point.",
        "suggested_repair": "Align the wheel with the height of the paving.",
        "verification": "Check for a continuous contact shadow under the tire.",
        **details,
    }


def report(*verdicts, **overrides):
    """Build a synthetic reviewer response, independent of the review tool."""
    subjects = {
        "pass": ("photographic", "The tread flattens against the uneven paving."),
        "fail": ("rendered", "A strip of daylight separates the tire from the road."),
        "inconclusive": ("inconclusive", "Spray hides the tire where it meets the road."),
    }
    observations = {
        "A": (
            "Low sunlight picks out the near lane.",
            "The car and railing cast long shadows in the same direction.",
            "Chips in the far curb have short shadows on their right edges.",
        ),
        "B": (
            "The car fills the bend in the road.",
            "The far wall loses contrast behind the spray.",
            "A puddle catches a broken reflection of the railing.",
        ),
        "C": (
            "A rim of sunlight runs along the roof.",
            "The light falls off across the car as it enters the shade.",
            "Distant fence posts soften toward the edge of the frame.",
        ),
    }
    pictures = {}
    for label, verdict in zip("ABC", verdicts):
        first, frame, elsewhere = observations[label]
        pictures[label] = {
            "first": first,
            "frame": ["photographic", frame],
            "subject": list(subjects[verdict]),
            "elsewhere": ["photographic", elsewhere],
            "verdict": verdict,
        }
    faults = [
        finding(label, "Daylight under the loaded tire.")
        for label, verdict in zip("ABC", verdicts)
        if verdict == "fail"
    ]
    result = {
        "pictures": pictures,
        "preserve": "Keep the soft shadow from the railing across the road.",
        "reconsider": (
            "A continuous shadow under the tread could resolve the gap."
            if faults
            else "A gap under the loaded wheel would change my assessment."
        ),
        "reason": (
            "The wheel appears suspended above the paving."
            if faults
            else "The tire contact and the direction of the shadows agree."
        ),
        "confidence": 86,
        "overall": "fail" if faults else "pass",
        "findings": faults,
    }
    if len(verdicts) > 1:
        result["continuity"] = ["consistent", "The sun stays on the driver's side."]
    return {**result, **overrides}


class ReviewCLI(unittest.TestCase):
    def cli(self, action, *args, code=0, script=SCRIPT):
        result = subprocess.run(
            [sys.executable, "-IBS", script, action, self.log, *args],
            env={
                **os.environ,
                "TMPDIR": str(self.root),
                "TEMP": str(self.root),
                "TMP": str(self.root),
            },
            cwd=self.root,
            text=True,
            capture_output=True,
            check=False,
            timeout=10,
        )
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        if code == 2:
            self.assertFalse(result.stdout)
            self.assertNotIn("Traceback", result.stderr)
            return None
        return json.loads(result.stdout)

    def record(self, reviewer, response, *args, code=0):
        path = self.root / "private-report.json"
        path.write_text(json.dumps(response), encoding="utf-8")
        if "--packet" not in args:
            args = (*args, "--packet", json.loads(self.log.read_text())["rounds"][-1]["packet"])
        return self.cli(
            "record", "--reviewer", reviewer, "--report", path, *args, code=code
        )
