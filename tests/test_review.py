"""Exercise review bookkeeping with small synthetic pixel arrays only."""

import json
import os
import struct
import subprocess
import sys
import unittest
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPT = Path(__file__).resolve().parents[1] / "skills/realistic/scripts/review.py"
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


class Review(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.log = self.root / "private" / "review.json"
        self.first = picture(self.root / "first.png", alpha=255)
        self.second = picture(self.root / "second.png", seed=9, depth=16)
        self.frames = ["--frame", "24", "first.png", "--frame", "81", "second.png"]

    def cli(self, action, *args, code=0):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), action, str(self.log), *args],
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
        )
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        if code == 2:
            self.assertFalse(result.stdout)
            self.assertNotIn("Traceback", result.stderr)
            return None
        return json.loads(result.stdout)

    def test_packet_and_first_pass(self):
        picture(self.root / "third.png", seed=37)
        result = self.cli("prepare", *self.frames, "--frame", "127", "third.png")
        packet = Path(result["packet"])
        self.assertEqual(
            sorted(p.name for p in packet.iterdir()), ["A.png", "B.png", "C.png"]
        )
        self.assertNotIn(str(self.log), json.dumps(result))
        if os.name == "posix":
            self.assertEqual(self.log.stat().st_mode & 0o077, 0)
            self.assertEqual(packet.stat().st_mode & 0o077, 0)
        for name, expected in [("A.png", self.first), ("B.png", self.second)]:
            data = (packet / name).read_bytes()
            self.assertEqual(data[:8], PNG)
            self.assertNotIn(b"private", data)
            offset = len(PNG)
            for tag in [b"IHDR", b"IDAT", b"IEND"]:
                n, kind = struct.unpack_from(">I4s", data, offset)
                self.assertEqual(tag, kind)
                if tag == b"IDAT":
                    raw = zlib.decompress(data[offset + 8 : offset + 8 + n])
                    pitch = len(raw) // 5
                    self.assertEqual(raw[::pitch], bytes(5))
                    self.assertEqual(
                        b"".join(
                            raw[i + 1 : i + pitch] for i in range(0, len(raw), pitch)
                        ),
                        expected,
                    )
                offset += n + 12
            self.assertEqual(offset, len(data))
        self.assertEqual(self.cli("status", code=1)["packet"], str(packet))
        self.cli(
            "record",
            "--reviewer",
            "one",
            "--views",
            "pass",
            "pass",
            "pass",
            "--overall",
            "pass",
        )
        self.assertEqual(self.cli("status")["state"], "approved")
        self.cli(
            "prepare",
            *self.frames,
            "--frame",
            "127",
            "third.png",
            "--change",
            "test",
            code=2,
        )

    def test_failure_and_retry(self):
        self.cli("prepare", *self.frames)
        self.cli("prepare", *self.frames, "--change", "test", code=2)
        fail = ["--reviewer", "M1", "--views", "pass", "fail", "--overall", "fail"]
        finding = ["--finding", "B", "Upper edge floats"]
        self.cli("record", *fail, *finding)
        self.assertEqual(self.cli("status", code=1)["state"], "needs_changes")
        self.cli("record", *fail, *finding, code=2)
        change = ["--change", "B upper edge lowered into contact"]
        # Same visible content after changing filters, bit depth and opacity layout.
        picture(self.root / "first.png", depth=16, filtered=False)
        self.cli("prepare", *self.frames, *change, code=2)
        swapped = ["--frame", "24", "second.png", "--frame", "81", "first.png"]
        self.cli("prepare", *swapped, *change, code=2)
        picture(self.root / "first.png", seed=3)
        self.cli("prepare", *self.frames, code=2)
        self.cli("prepare", *self.frames[:4], "82", "second.png", *change, code=2)
        self.cli("prepare", *self.frames, *change)
        success = ["--views", "pass", "pass", "--overall", "pass"]
        self.cli("record", "--reviewer", "m1", *success, code=2)
        self.cli("record", "--reviewer", "M2", *success)
        history = self.cli("handoff")
        self.assertEqual(history["state"], "approved")
        self.assertEqual(history["round"], 2)
        self.assertEqual(history["frames"], {"A": 24, "B": 81})
        self.assertEqual(history["rounds"][0]["findings"][0]["issue"], finding[-1])
        self.assertEqual(history["rounds"][1]["changes"], [change[-1]])
        self.assertNotIn("packet", json.dumps(history))
        self.assertNotIn("pixels", json.dumps(history))

    def test_bad_packets(self):
        self.cli("status", code=2)
        self.cli("prepare", *self.frames[:3], code=2)
        self.cli("prepare", *self.frames, *self.frames, code=2)
        self.cli("prepare", *self.frames[:-1], "./first.png", code=2)
        for number in ["0", "-4", "81"]:
            self.cli("prepare", "--frame", number, *self.frames[2:], code=2)
        for options in [{"width": 1}, {"alpha": 254}]:
            picture(self.root / "first.png", **options)
            self.cli("prepare", *self.frames, code=2)
        damaged = (self.root / "second.png").read_bytes()
        for data in [b"file", damaged[:-1], damaged[:-1] + b"x", damaged + damaged]:
            (self.root / "first.png").write_bytes(data)
            self.cli("prepare", *self.frames, code=2)
        self.assertFalse(self.log.exists())
        self.assertFalse(list(self.root.glob("pictures-*")))

    def test_repeated_failures_keep_original_constraints(self):
        change = ["--change", "Adjusted the support height"]
        for attempt in range(8):
            picture(self.root / "first.png", seed=attempt)
            self.cli("prepare", *self.frames, *(change if attempt else []))
            self.cli(
                "record",
                "--reviewer",
                f"r{attempt}",
                "--views",
                "fail",
                "pass",
                "--overall",
                "fail",
                "--finding",
                "A",
                "Gap under left post",
            )
        picture(self.root / "first.png", seed=0)
        self.cli("prepare", *self.frames, *change, code=2)
        for file in ["first.png", "second.png"]:
            picture(self.root / file, width=4)
        self.cli("prepare", *self.frames, *change, code=2)
        self.assertEqual(self.cli("status", code=1)["round"], 8)

    def test_bad_verdicts_leave_round_open(self):
        self.cli("prepare", *self.frames)
        initial = self.log.read_bytes()
        for flags in [
            "--views pass --overall pass",
            "--views fail pass --overall pass",
            "--views fail pass --overall fail",
            "--views pass pass --overall pass --finding A test",
            "--views fail pass --overall fail --finding C test",
            "--views fail pass --overall fail" + " --finding A test" * 6,
            "--views pass pass --overall pass --reviewer another",
        ]:
            self.cli("record", "--reviewer", "one", *flags.split(), code=2)
            self.assertEqual(self.log.read_bytes(), initial)


if __name__ == "__main__":
    unittest.main()
