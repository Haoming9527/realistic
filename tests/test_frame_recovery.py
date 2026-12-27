"""Check interrupted still sequences with small, independent local inputs."""

import importlib.util
import shutil
import struct
import subprocess
import unittest
from argparse import Namespace
from io import BytesIO
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from unittest.mock import patch

from skills.realistic.scripts import production

requires_ffmpeg_and_pillow = unittest.skipUnless(
    shutil.which("ffmpeg") and importlib.util.find_spec("PIL"), "Requires FFmpeg and Pillow"
)


def picture(image, fmt, **options):
    output = BytesIO()
    image.save(output, fmt, **options)
    return output.getvalue()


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

    def test_jpeg_scan_boundary_and_metadata_between_scans(self):
        # Exercise marker traversal independently of the decoder's error recovery.
        scan = b"\xff\xda\x00\x08\x01\x01\x00\x00\x3f\x00"
        prefix = b"\xff\xd8" + scan + bytes(65535) + b"\xff\x00\xd9\xff\xd0"
        comment = b"\xff\xfe\x00\x04\xff\xd9"
        later = prefix + comment + scan + bytes(65535)
        for data, expected in (
            (prefix, False), (prefix + comment, False), (later + b"\xff", False),
            (later + b"\xff\xd9", True), (later + b"\xff\xff\xd9", True),
            (b"\xff\xd8\xff\xe1\x00\x10\xff\xd9", False),
        ):
            with self.subTest(tail=data[-10:]):
                self.assertEqual(production.has_jpeg_end(BytesIO(data), len(data)), expected)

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

    @requires_ffmpeg_and_pillow
    def test_jpeg_thumbnail_cannot_supply_outer_end_marker(self):
        from PIL import Image

        image = Image.new("RGB", (16, 16), "red")
        outer = picture(image, "JPEG")
        progressive = picture(image, "JPEG", progressive=True)
        # A JFXX APP0 segment just after JFIF contains a complete JPEG thumbnail.
        payload = b"JFXX\0\x10" + picture(image.resize((4, 4)), "JPEG")
        app0 = b"\xff\xe0" + (len(payload) + 2).to_bytes(2, "big") + payload
        offset = 4 + int.from_bytes(outer[4:6], "big")
        jpeg = outer[:offset] + app0 + outer[offset:]
        self.assertEqual(self.check("jpg", jpeg + b"metadata", jpeg[:-2], progressive), [2])

    @requires_ffmpeg_and_pillow
    def test_png_animation_control_vs_plain_text(self):
        from PIL import Image, PngImagePlugin

        image = Image.new("RGB", (16, 16), "red")
        tags = PngImagePlugin.PngInfo()
        tags.add_text("Comment", "acTL")
        still = picture(image, "PNG", pnginfo=tags)
        other = Image.new("RGB", image.size, "blue")
        animated = picture(image, "PNG", save_all=True, append_images=[other])
        self.assertEqual(self.check("png", still, animated), [2])

    @requires_ffmpeg_and_pillow
    def test_tiff_pages_and_nested_exif(self):
        from PIL import Image

        image = Image.new("RGB", (16, 16), "red")
        other = Image.new("RGB", image.size, "blue")
        tags = {34665: {36867: "2025:01:01 01:02:03"}}  # Exif IFD with DateTimeOriginal.
        still = picture(image, "TIFF", tiffinfo=tags)
        pages = picture(image, "TIFF", save_all=True, append_images=[other])
        self.assertEqual(self.check("tif", still, pages), [2])

    @patch.object(production.subprocess, "run")
    def test_tiff_directory_bounds_and_byte_order(self, run):
        # Isolate the page check from decoder support for BigTIFF. Place the
        # directory after some image data, with one entry and a next-IFD link.
        run.return_value = subprocess.CompletedProcess([], 0, stdout=b"frame=1\n", stderr=b"")
        for prefix, order in ((b"II", "<"), (b"MM", ">")):
            classic = prefix + struct.pack(order + "HI", 42, 24)
            big = prefix + struct.pack(order + "HHHQ", 43, 8, 0, 24)
            for header, directory_format, link in (
                (classic, "HHHII", "I"), (big, "QHHQQ", "Q"),
            ):
                with self.subTest(header=header):
                    entries = struct.pack(order + directory_format, 1, 273, 4, 1, 16)
                    directory = header.ljust(24, b"\0") + entries
                    still = directory + struct.pack(order + link, 0)
                    cycle = directory + struct.pack(order + link, 24)
                    failed = self.check("tiff", still, cycle, still[:-1], directory[:-1])
                    self.assertEqual(failed, [2, 3, 4])

            oversized = big[:8] + b"\xff" * 8
            too_many = big.ljust(24, b"\0") + b"\xff" * 8 + bytes(8)
            self.assertEqual(self.check("tif", big[:-1], oversized, too_many), [1, 2, 3])

    @unittest.skipUnless(shutil.which("ffmpeg"), "Requires FFmpeg")
    def test_one_picture_per_file(self):
        picture = b"P6\n1 1\n255\nabc"
        self.assertEqual(self.check("ppm", picture, picture * 2), [2])


if __name__ == "__main__":
    unittest.main()
