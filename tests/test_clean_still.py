"""Synthetic RGB8 targets for the optional, standalone still filter."""

import runpy
import struct
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from .test_patches import png
else:
    from test_patches import png

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "skills/realistic/scripts/media/clean_still.py"
)
helper = runpy.run_path(str(SCRIPT))
np = helper["np"]
denoise = helper["denoise"]


class Command(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.source = Path(folder.name) / "raw still.png"
        self.output = self.source.with_name("clean.png")
        png(self.source, [[20] * 8] * 8)

    def invoke(self, *args, code=0, isolated=False):
        result = subprocess.run(
            [sys.executable, "-IBS" if isolated else "-B", SCRIPT, *args],
            cwd=self.source.parent,
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(result.returncode, code, result.stderr)
        return result.stdout + result.stderr

    def test_help_and_dependency_message_without_site_packages(self):
        self.assertIn("--strength", self.invoke("--help", isolated=True))
        message = self.invoke(self.source, self.output, code=2, isolated=True)
        self.assertIn("NumPy and Pillow", message)
        self.assertFalse(self.output.exists())

    def test_never_overwrite_an_existing_file(self):
        original = self.source.read_bytes()
        self.output.write_bytes(b"keep")
        for destination in (self.source, self.output, self.source.with_suffix(".jpg")):
            message = self.invoke(self.source, destination, code=2, isolated=True)
            self.assertIn("new .png", message)
        self.assertEqual(self.source.read_bytes(), original)
        self.assertEqual(self.output.read_bytes(), b"keep")

    @unittest.skipIf(np is None, "Requires NumPy and Pillow")
    def test_png_round_trip(self):
        from PIL import Image, PngImagePlugin

        image = Image.new("RGB", (9, 13), (36, 48, 72))
        image.putpixel((4, 6), (236, 248, 172))
        tags = PngImagePlugin.PngInfo()
        tags.add(b"sRGB", b"\0")
        tags.add(b"gAMA", struct.pack(">I", 45455))
        image.save(self.source, pnginfo=tags)
        original = self.source.read_bytes()
        self.invoke(self.source, self.output, "--strength", "0.5")
        self.assertEqual(self.source.read_bytes(), original)
        with Image.open(self.output) as result:
            self.assertEqual((result.size, result.mode), (image.size, "RGB"))
            self.assertEqual(result.info["gamma"], 0.45455)
            self.assertEqual(result.info["srgb"], 0)
            self.assertEqual(result.getpixel((4, 6)), (136, 148, 122))
            self.assertEqual(result.getpixel((0, 0)), (36, 48, 72))

    @unittest.skipIf(np is None, "Requires NumPy and Pillow")
    def test_reject_unsupported_inputs_without_writing(self):
        from PIL import Image

        self.source.write_bytes(self.source.read_bytes()[:-12])
        self.invoke(self.source, self.output, code=2)
        for options in ({"depth": 16}, {"alpha": 255}):
            png(self.source, [[20] * 8] * 8, **options)
            self.invoke(self.source, self.output, code=2)
        image = Image.new("RGB", (8, 8), "red")
        image.save(self.source, transparency=(255, 0, 0))
        self.invoke(self.source, self.output, code=2)
        other = Image.new("RGB", image.size, "blue")
        image.save(self.source, save_all=True, append_images=[other])
        self.invoke(self.source, self.output, code=2)
        self.assertFalse(self.output.exists())


@unittest.skipIf(np is None, "Requires NumPy and Pillow")
class Filter(unittest.TestCase):
    def test_shadow_variation_and_mean_across_strip_boundaries(self):
        base = np.array([32, 36, 40])
        noise = np.random.default_rng(2026).normal(0, 8, (132, 96, 3))
        raw = np.rint(base + noise).clip(0, 255).astype(np.uint8)
        full = denoise(raw)
        light = denoise(raw, 0.5)
        self.assertLess((full - base).std(), (raw - base).std() / 2)
        self.assertLess((full - base).std(), (light - base).std())
        self.assertLess((light - base).std(), (raw - base).std())
        np.testing.assert_allclose(full.mean((0, 1)), raw.mean((0, 1)), atol=0.1)
        np.testing.assert_array_equal(full[62:66], denoise(raw[58:70])[4:8])

    def test_one_pixel_strokes_holes_and_chromatic_edges(self):
        target = np.full((15, 15, 3), 48, dtype=np.uint8)
        target[4:9, 3:6] = 212
        target[5:8:2, 4] = 48
        target[:, 9:] = [200, 0, 0]
        target[:, 11] = [0, 59, 0]
        np.testing.assert_array_equal(denoise(target), target)
        faint = np.full((9, 9, 3), 48, dtype=np.uint8)
        faint[:, 4] = 58
        np.testing.assert_array_equal(denoise(faint), faint)

    def test_bright_dark_and_color_impulses(self):
        target = np.full((11, 17, 3), 96, dtype=np.uint8)
        noisy = target.copy()
        noisy[5, 3:14:5] = [[0, 0, 0], [255, 255, 255], [96, 230, 96]]
        np.testing.assert_array_equal(denoise(noisy), target)
        np.testing.assert_array_equal(denoise(target[:1, :1]), target[:1, :1])
        for value in (0, -1, 1.1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                denoise(target, value)


if __name__ == "__main__":
    unittest.main()
