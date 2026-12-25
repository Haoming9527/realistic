"""Exercise delivery checks using disposable local colors and tones."""

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPT = (
    Path(__file__).resolve().parents[1] / "skills/realistic/scripts/media/delivery.py"
)
WHITE = "color=white:s=64x48:r=10:d=1"
TONE = "sine=f=440:r=48000:d=1"


@unittest.skipUnless(
    shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required"
)
class Delivery(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.here = Path(folder.name)

    def ffmpeg(self, *args):
        subprocess.run(
            ["ffmpeg", "-nostdin", "-v", "error", *args],
            cwd=self.here,
            check=True,
            timeout=20,
        )

    def clip(self, name, source=WHITE, *options):
        self.ffmpeg(
            "-f", "lavfi", "-i", source, "-c:v", "ffv1", "-vsync", "0", *options, name
        )

    def check(self, *args, code=0):
        result = subprocess.run(
            [sys.executable, "-EBS", SCRIPT, *args],
            cwd=self.here,
            check=False,
            capture_output=True,
            text=True,
            timeout=20,
        )
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        if code == 2:
            self.assertTrue(result.stderr)
            return
        report = json.loads(result.stdout)
        self.assertEqual(report["passed"], code == 0)
        return report

    def test_flashes_and_partial_exceptions(self):
        self.clip(
            "cut.mkv",
            WHITE + ",drawbox=c=black:t=fill:enable='lt(n,2)+eq(n,5)+gte(n,8)'",
        )
        detected = self.check("cut.mkv", code=1)
        self.assertEqual(detected["unexpected_black_frames"], 5)
        self.assertEqual(
            [(r["first"], r["last"]) for r in detected["black_ranges"]],
            [(1, 2), (6, 6), (9, 10)],
        )
        args = ["cut.mkv", "--allow-black", "1", "2", "--allow-black", "9", "9"]
        result = self.check(*args, code=1)
        self.assertEqual(result["unexpected_black_frames"], 2)
        ranges = result["black_ranges"]
        self.assertEqual([r["allowed"] for r in ranges], [True, False, True, False])
        self.assertEqual(ranges[1]["first_time_s"], 0.5)
        self.assertEqual(ranges[-1]["last_time_s"], 0.9)
        self.check(*args, "--allow-black", "6", "6", "--allow-black", "10", "10")
        self.check("cut.mkv", "--allow-black", "1", "11", code=2)

    def test_pixel_threshold(self):
        self.clip("half.mkv", WHITE + ",drawbox=x=0:w=32:c=black:t=fill")
        self.check("half.mkv")
        self.check("half.mkv", "--threshold", "1", "--percent", "50", code=1)
        self.check("half.mkv", "--percent", "51")
        self.check("half.mkv", "--percent", "0", code=2)
        self.check("half.mkv", "--threshold", "256", code=2)

    def test_variable_timestamps_and_short_file(self):
        self.clip("source.mkv")
        self.clip("gap.mkv", WHITE + ",setpts='PTS+gte(N,3)'")
        self.clip("short.mkv", WHITE, "-frames:v", "5")
        args = ["--master", "source.mkv"]
        result = self.check("gap.mkv", *args, code=1)["timing"]
        self.assertEqual(result["first_mismatch_frame"], 4)
        self.assertEqual(result["max_paired_drift_s"], 0.1)
        self.check("gap.mkv", *args, "--pts-tolerance", "1/10")
        short = self.check("short.mkv", *args, code=1)
        self.assertEqual(short["frames"], 5)
        self.assertEqual(short["timing"]["first_mismatch_frame"], 6)
        self.check("source.mkv", *args, "--audio", "copy", code=2)
        self.check("source.mkv", "--audio", "pcm", code=2)
        self.check("source.mkv", *args, "--pts-tolerance", "nan", code=2)

    def test_final_frame_cut_short(self):
        # Both clips have pictures at 0.0 to 0.9 seconds. Only their end differs.
        half = "color=white:s=64x48:r=20:d=1,select='not(mod(n,2))'"
        for name, source in [("master.mp4", WHITE), ("early.mp4", half)]:
            self.ffmpeg(
                "-f", "lavfi", "-i", source, "-vsync", "0", "-c:v", "mpeg4", name
            )
        result = self.check("early.mp4", "--master", "master.mp4", code=1)["timing"]
        self.assertIsNone(result["first_mismatch_frame"])
        self.assertEqual(result["duration_delta_s"], -0.05)

    def test_aac_copy_and_replacement(self):
        self.ffmpeg(
            "-f",
            "lavfi",
            "-i",
            WHITE,
            "-f",
            "lavfi",
            "-i",
            TONE,
            "-c:v",
            "mpeg4",
            "-c:a",
            "aac",
            "master.mp4",
        )
        self.ffmpeg("-i", "master.mp4", "-c", "copy", "copy.mp4")
        self.ffmpeg(
            "-i",
            "master.mp4",
            "-f",
            "lavfi",
            "-i",
            "sine=f=880:r=48000:d=1",
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "changed.mp4",
        )
        args = ["--master", "master.mp4", "--audio", "copy"]
        match = self.check("copy.mp4", *args)["audio"]
        self.assertTrue(match["packets_match"] and match["pcm_match"])
        changed = self.check("changed.mp4", *args, code=1)["audio"]
        self.assertFalse(changed["packets_match"])
        self.assertFalse(changed["pcm_match"])

    def test_lossless_recode_and_shift(self):
        self.ffmpeg(
            "-f",
            "lavfi",
            "-i",
            WHITE,
            "-f",
            "lavfi",
            "-i",
            TONE,
            "-c:v",
            "ffv1",
            "-c:a",
            "pcm_s16le",
            "mix.mkv",
        )
        self.ffmpeg("-i", "mix.mkv", "-c:v", "copy", "-c:a", "flac", "lossless.mkv")
        args = ["lossless.mkv", "--master", "mix.mkv", "--audio"]
        recoded = self.check(*args, "copy", code=1)["audio"]
        self.assertFalse(recoded["packets_match"])
        self.assertTrue(recoded["pcm_match"])
        self.check(*args, "pcm")
        self.ffmpeg(
            "-i",
            "mix.mkv",
            "-itsoffset",
            "0.1",
            "-i",
            "mix.mkv",
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c",
            "copy",
            "late.mkv",
        )
        shifted = self.check(
            "late.mkv", "--master", "mix.mkv", "--audio", "copy", code=1
        )["audio"]
        self.assertTrue(shifted["packets_match"] and shifted["pcm_match"])
        self.assertFalse(shifted["packet_timing_match"])


if __name__ == "__main__":
    unittest.main()
