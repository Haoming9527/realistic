"""Check interrupted still sequences with small, independent local inputs."""

import shutil
import subprocess
import unittest
from argparse import Namespace
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from unittest.mock import patch

from skills.realistic.scripts import production


class FrameRecovery(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory(prefix="recovery check ")
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def check(self, suffix, *pictures):
        pattern = f"take %03d [a] #.{suffix}"
        for index, data in enumerate(pictures, 1):
            (self.folder / pattern.replace("#", str(index))).write_bytes(data)
        report = production.sequence(Namespace(
            directory=self.folder, pattern=pattern, first=1, last=len(pictures), decode=True,
        ))
        self.assertTrue(report["decode_checked"])
        self.assertEqual(report["errors"], report["decode_failed"])
        return report["decode_failed"]

    def test_require_one_decoded_frame_and_no_error_diagnostics(self):
        one = b"frame=0\nprogress=continue\nframe=1\nprogress=end\n"
        results = [
            subprocess.CompletedProcess([], code, stdout=out, stderr=err)
            for code, out, err in [
                (0, one, b""), (0, one, b"[mjpeg] overread 8\n"), (1, one, b""),
                (0, b"frame=0\n", b""), (0, one + b"frame=2\n", b""),
            ]
        ]
        with patch.object(production.subprocess, "run", side_effect=results):
            jpeg = b"\xff\xd8\xff\xd9"
            self.assertEqual(self.check("jpg", *([jpeg] * len(results))), [2, 3, 4, 5])

    def test_jpeg_end_marker_before_trailing_data(self):
        result = subprocess.CompletedProcess([], 0, stdout=b"frame=1\n", stderr=b"")
        with patch.object(production.subprocess, "run", return_value=result):
            jpeg = b"\xff\xd8\xff\xd9" + bytes(65535)
            self.assertEqual(self.check("jpg", jpeg, jpeg[:2]), [2])

    def test_no_filename_or_playlist_input(self):
        result = subprocess.CompletedProcess([], 1, stdout=b"", stderr=b"")
        with patch.object(production.subprocess, "run", return_value=result) as run:
            self.check("avif", b"ffconcat version 1.0\nfile other.ppm\n", b"\0\0\0 ftypavif")
        self.assertEqual(run.call_count, 2)
        for call, demuxer in zip(run.call_args_list, ["image2pipe", "mov"]):
            command = call.args[0]
            self.assertEqual(command[command.index("-i") + 1], "pipe:0")
            self.assertEqual(command[command.index("-protocol_whitelist") + 1], "pipe")
            self.assertEqual(command[command.index("-f") + 1], demuxer)

    def encode(self, suffix, *options):
        if not shutil.which("ffmpeg"):
            self.skipTest("Requires FFmpeg")
        pixels = b"P6\n32 32\n255\n" + Random(123).randbytes(32 * 32 * 3)
        path = self.folder / f"source.{suffix}"
        for args in [
            ["-i", "pipe:0", "-frames:v", "1", *options, path],
            ["-i", path, "-f", "null", "-"],
        ]:
            result = subprocess.run(
                ["ffmpeg", "-nostdin", "-v", "error", *args],
                input=pixels, capture_output=True, timeout=10,
            )
            if result.returncode or result.stderr:
                self.skipTest(f"FFmpeg cannot round-trip {suffix}: {result.stderr!r}")
        return path.read_bytes()

    def test_half_float_exr(self):
        image = self.encode("exr", "-format", "half", "-compression", "zip16")
        self.assertEqual(self.check("exr", image, image[:32]), [2])

    def test_avif(self):
        image = self.encode("avif")
        self.assertEqual(self.check("avif", image, image[:32]), [2])

    def test_truncated_jpeg(self):
        image = self.encode("jpg")
        self.assertEqual(self.check("jpg", image, image[:len(image) // 2], image[:-2]), [2, 3])

    @unittest.skipUnless(shutil.which("ffmpeg"), "Requires FFmpeg")
    def test_one_picture_per_file(self):
        picture = b"P6\n1 1\n255\nabc"
        self.assertEqual(self.check("ppm", picture, picture * 2), [2])


if __name__ == "__main__":
    unittest.main()
