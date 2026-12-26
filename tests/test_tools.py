"""Run with python3 -m unittest discover -s tests from the checkout."""

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

TOOLS = Path(__file__).resolve().parents[1] / "skills" / "realistic" / "scripts"
sys.path.insert(0, str(TOOLS))
import receipts
import world


class Tools(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.here = Path(folder.name)

    def cli(self, *args, code=0):
        command = [sys.executable, str(TOOLS / "world.py"), *args]
        result = subprocess.run(
            command, cwd=self.here, capture_output=True, text=True, check=False
        )
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        return json.loads(result.stdout) if result.stdout else None

    def test_timing(self):
        data = self.cli(
            "plan",
            "--seconds",
            "20",
            "--fps",
            "24",
            "--ends",
            "120",
            "216",
            "312",
            "480",
            "--cold",
            "4",
            "--warm",
            "1",
            "2",
            "--batch",
            "60",
        )
        self.assertEqual(data["frames"], 480)
        self.assertEqual(data["samples_per_channel"], 960000)
        self.assertEqual(data["observed_range_projection_s"], [504, 976])
        fractional = self.cli(
            "plan",
            "--seconds",
            "1001/100",
            "--fps",
            "24000/1001",
            "--ends",
            "3",
            "61",
            "240",
            "--rate",
            "44100",
        )
        self.assertEqual(sum(s["samples"] for s in fractional["shots"]), 441441)
        self.cli("plan", "--seconds", "10", "--fps", "24000/1001", code=2)
        self.cli(
            "plan", "--seconds", "1", "--fps", "24", "--ends", "12", "12", "24", code=2
        )

    def test_verify_frame_timebase(self):
        clip = self.here / "clip.avi"
        clip.touch()
        args = SimpleNamespace(
            file=clip, seconds="1/12", fps="24", rate=48000, size=None, audio=False
        )
        size = {"width": 16, "height": 16}
        video = {**size, "index": 0, "avg_frame_rate": "24", "time_base": "1/23"}
        frames = [{**size, "best_effort_timestamp": i} for i in range(2)]
        with (
            patch.object(world, "single_video", return_value=(video, [])),
            patch.object(subprocess, "run") as probe,
        ):
            probe.return_value.stderr = b""
            probe.return_value.stdout = json.dumps({"frames": frames})
            with self.assertRaisesRegex(ValueError, "Time base too coarse"):
                world.verify(args)
            video["time_base"] = "1/24"
            self.assertEqual(world.verify(args)["frames"], 2)
            frames[1]["best_effort_timestamp"] = 2
            probe.return_value.stdout = json.dumps({"frames": frames})
            with self.assertRaisesRegex(ValueError, "Unexpected time at frame 2"):
                world.verify(args)

    def test_recovery(self):
        source = self.here / "geometry"
        raw, final = self.here / "raw", self.here / "final"
        source.write_bytes(b"scene")
        valid = lambda p: p.read_bytes() == b"picture"
        write = lambda p: p.write_bytes(b"picture")
        key = receipts.identity({"shutter": 0.5}, {"geometry": source})
        self.assertTrue(receipts.produce(raw, key, write, valid))
        self.assertFalse(receipts.produce(raw, key, write, valid))
        look = receipts.identity({"gain": 1}, {"raw": raw})

        def crash(p):
            p.write_bytes(b"partial")
            raise RuntimeError()

        with self.assertRaises(RuntimeError):
            receipts.produce(final, look, crash, valid)
        self.assertFalse(final.exists())
        self.assertTrue(receipts.ready(raw, key))
        receipts.produce(final, look, write, valid)
        self.assertFalse(
            receipts.ready(final, receipts.identity({"gain": 2}, {"raw": raw}))
        )
        self.assertFalse(
            receipts.ready(
                raw, receipts.identity({"shutter": 0.25}, {"geometry": source})
            )
        )
        final.write_bytes(b"corrupt")
        self.assertFalse(receipts.ready(final, look))
        self.assertTrue(receipts.produce(final, look, write, valid))
        self.assertTrue(receipts.ready(raw, key))
        source.write_bytes(b"new scene")
        self.assertFalse(
            receipts.ready(
                raw, receipts.identity({"shutter": 0.5}, {"geometry": source})
            )
        )

    @unittest.skipUnless(
        shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required"
    )
    def test_change_control(self):
        for filename, values in [
            ("a.ppm", [40, 40, 70, 50, 50, 50]),
            ("b.ppm", [78, 45, 45, 55, 55, 55]),
        ]:
            (self.here / filename).write_bytes(b"P6\n2 1\n255\n" + bytes(values))
        args = [
            "compare",
            "a.ppm",
            "b.ppm",
            "--receiver",
            "0",
            "0",
            "1",
            "1",
            "--control",
            "1",
            "0",
            "1",
            "1",
        ]
        self.assertEqual(
            self.cli(*args, "--expect", "red")["receiver_minus_control"], [33, 0, -30]
        )
        self.cli(*args, "--expect", "blue", code=1)
        self.cli(*args, "--control", "2", "0", "1", "1", code=2)

    @unittest.skipUnless(
        shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required"
    )
    def test_cadence(self):
        # Changing right half while the left half holds, then vice versa.
        # The first and last runs both count their first frame.
        raw = b"".join(
            (bytes([v1]) * 48 + bytes([v2]) * 48) * 12
            for v1, v2 in [(0, 0), (0, 60), (45, 120), (80, 180), (80, 240), (80, 240)]
        )
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-s",
                "32x12",
                "-r",
                "24000/1001",
                "-i",
                "-",
                "-c:v",
                "ffv1",
                "clip.mkv",
            ],
            cwd=self.here,
            input=raw,
            check=True,
        )
        args = ["cadence", "clip.mkv", "--threshold", "0"]
        data = self.cli(*args)
        self.assertEqual(data["frames"], 6)
        self.assertEqual(len(data["holds"]), 1)
        self.assertEqual(data["holds"][0]["first"], 5)
        roi = self.cli(*args, "--region", "0", "0", "16", "12")
        self.assertEqual(
            [(x["first"], x["last"]) for x in roi["holds"]], [(1, 2), (4, 6)]
        )
        self.assertAlmostEqual(roi["holds"][-1]["first_time_s"], 0.125, places=3)
        self.assertEqual(len(self.cli(*args, "--minimum", "3")["holds"]), 0)
        self.cli(*args, "--threshold", "nan", code=2)
        self.cli(*args, "--region", "17", "0", "17", "12", code=2)
        self.cli(*args, "--minimum", "1", code=2)

    @unittest.skipUnless(
        shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required"
    )
    def test_decode(self):
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=s=160x96:d=1:r=24",
                "-f",
                "lavfi",
                "-i",
                "anullsrc=r=48000:cl=stereo:d=1",
                "-c:v",
                "mpeg4",
                "-c:a",
                "aac",
                "clip.mp4",
            ],
            cwd=self.here,
            check=True,
        )
        args = [
            "verify",
            "clip.mp4",
            "--seconds",
            "1",
            "--fps",
            "24",
            "--size",
            "160",
            "96",
            "--audio",
            "--channels",
            "2",
        ]
        self.assertEqual(self.cli(*args)["timeline_samples"], 48000)
        self.cli(*args, "--fps", "25", code=2)
        self.cli(*args, "--seconds", "2", code=2)
        self.cli(*args, "--channels", "1", code=2)
        with (self.here / "clip.mp4").open("r+b") as f:
            f.truncate(512)
        self.cli(*args, code=2)


if __name__ == "__main__":
    unittest.main()
