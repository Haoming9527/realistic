"""Check terrain inputs and the doorway without invoking Blender or downloading terrain."""

import importlib.util
import unittest
from pathlib import Path

if __package__:
    from .site_checks.landforms import LandformChecks
    from .site_checks.rocks import RockChecks
    from .site_checks.shadows import ShadowChecks
    from .site_checks.snow import SnowChecks
else:
    from site_checks.landforms import LandformChecks
    from site_checks.rocks import RockChecks
    from site_checks.shadows import ShadowChecks
    from site_checks.snow import SnowChecks


@unittest.skipUnless(
    importlib.util.find_spec("PIL"), "Pillow required for the ridge check"
)
class Doorway(unittest.TestCase):
    def test_mist_maps_cover_the_valley(self):
        from PIL import Image

        media = Path(__file__).resolve().parents[1] / "web/media"
        for suffix, scale in [("", 1), ("-4k", 2)]:
            with (
                self.subTest(suffix=suffix),
                Image.open(media / f"mountains-depth{suffix}.png") as depth,
            ):
                self.assertEqual(depth.mode, "L")
                self.assertEqual(depth.size, (1920 * scale, 1460 * scale))
                self.assertIsNone(
                    depth.crop((0, 0, depth.width, 590 * scale)).getbbox()
                )
                # The valley must have solid rock behind the mist, including
                # near crags in front of the first volume sample at 3160 m.
                near, far = depth.crop((0, 955 * scale, *depth.size)).getextrema()
                self.assertGreater(near, 0)
                self.assertLess(near * 50, 3160)
                self.assertGreater(far * 50, 5000)
        with Image.open(media / "mountains-sun.png") as sun:
            self.assertEqual(sun.mode, "L")
            self.assertEqual(sun.size, (681, 381))
            low, high = sun.getextrema()
            self.assertLess(low * 690 / 255 - 400, 0)
            self.assertGreater(high * 690 / 255 - 400, 0)
        with Image.open(media / "mountains-wind.png") as wind:
            self.assertEqual(wind.mode, "RGB")
            self.assertEqual(wind.size, sun.size)
            floor, clearance, blocker = wind.getextrema()
            self.assertLess(floor[0], floor[1])
            self.assertGreater(clearance[1], floor[1])
            self.assertEqual(blocker, (0, 255))

    def test_entrance_and_valley_share_one_landscape(self):
        import re
        from PIL import Image

        web = Path(__file__).resolve().parents[1] / "web"
        html = (web / "index.html").read_text(encoding="utf-8")
        tags = re.findall(r'<img\s[^>]*src="media/optimized/ridge-1920\.webp"[^>]*>', html)
        self.assertEqual(len(tags), 2)
        for attr in ("sizes", "srcset"):
            values = [re.search(rf'{attr}="([^"]+)"', tag)[1] for tag in tags]
            self.assertEqual(values[0], values[1])
        candidates = re.search(r'srcset="([^"]+)"', tags[0])[1].split(",")
        self.assertEqual(len(candidates), 4)
        for entry, width in zip(candidates, (960, 1440, 1920, 3840)):
            path, descriptor = entry.split()
            self.assertEqual(descriptor, f"{width}w")
            with Image.open(web / path) as ridge:
                self.assertEqual(ridge.size, (width, width * 1460 // 1920))
        script = (web / "air.js").read_text(encoding="utf-8")
        for kind in ("depth", "depth-4k", "sun", "wind"):
            name = f"media/mountains-{kind}.png"
            self.assertIn(name, script)
            self.assertTrue((web / name).is_file())

    def test_published_landscape_preserves_the_entrance_relief(self):
        from PIL import Image

        from showcase.mountains.check import measure

        media = Path(__file__).resolve().parents[1] / "web/media"
        self.assertLess(
            (media / "mountains-mobile-4k.webp").stat().st_size,
            (media / "mountains-4k.webp").stat().st_size / 2,
        )
        with Image.open(media / "arch.png") as arch:
            for suffix, scale in [("", 1), ("-4k", 2), ("-mobile-4k", 2)]:
                with (
                    self.subTest(suffix=suffix),
                    Image.open(media / f"mountains{suffix}.webp") as scene,
                ):
                    self.assertEqual(scene.size, (1920 * scale, 1460 * scale))
                    self.assertTrue(
                        measure(
                            arch.convert("RGB"), scene.convert("RGB"), match_relief=True
                        )
                    )

    def test_4k_depth_resolves_edges_between_standard_samples(self):
        from PIL import Image, ImageChops

        media = Path(__file__).resolve().parents[1] / "web/media"
        with (
            Image.open(media / "mountains-depth.png") as base,
            Image.open(media / "mountains-depth-4k.png") as detail,
        ):
            # Pixel-center rays should agree on broad surfaces. At a ridge
            # they can strike different slopes, unlike nearest upsampling.
            replicated = base.resize(detail.size, Image.Resampling.NEAREST)
            histogram = ImageChops.difference(detail, replicated).histogram()
            total = sum(histogram)
            self.assertGreater(sum(histogram[:2]), total * 0.98)
            self.assertGreater(sum(histogram[3:]), 100)

    def test_color_changes_can_preserve_ridge_detail(self):
        from PIL import Image

        from showcase.mountains.check import compare_relief

        with Image.open(
            Path(__file__).resolve().parents[1] / "web/media/arch.png"
        ) as source:
            artwork = source.convert("RGB")

        def original(x, y):
            return artwork.getpixel((x, y))

        def cooler(x, y):
            r, g, b = original(x, y)
            return r * 0.72, g * 0.94, b + 14

        self.assertTrue(compare_relief(original, cooler))
        self.assertFalse(compare_relief(original, lambda x, y: (158, 91, 65)))


@unittest.skipUnless(
    importlib.util.find_spec("numpy"), "NumPy required for the terrain builder"
)
class Survey(LandformChecks, RockChecks, ShadowChecks, SnowChecks, unittest.TestCase):
    """Run the terrain checks together under the same NumPy requirement."""
