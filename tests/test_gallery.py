"""Exercise the GitHub Pages comparison gallery with the local deployment files."""

import hashlib
import json
import os
import re
import runpy
import struct
import unittest

# test_model also imports SITE, URL and serve from this module.
if __package__:
    from .site_checks.gallery_browser import GalleryBrowserChecks
    from .site_checks.gallery_fixtures import (
        BENCHMARKS, DATE, SCENES, SITE, URL, optimized_base, scene_fragment, serve,
    )
    from .site_checks.mountain_browser import MountainBrowserChecks
else:
    from site_checks.gallery_browser import GalleryBrowserChecks
    from site_checks.gallery_fixtures import (
        BENCHMARKS, DATE, SCENES, SITE, URL, optimized_base, scene_fragment, serve,
    )
    from site_checks.mountain_browser import MountainBrowserChecks

SKILL_REVISION = "a0f386cd41d706523bfe11e5f7cb4f7045ee5f1e"
SIDES = ("without-realistic", "with-realistic")
# Published baseline files at 41a22bc6, independent of the new run records.
BASELINE_SHA256 = {
    "pier": "6e4059d6e21e36a14ba8334a763a5c195131ec3f8e1f3bcdccab2b974aa2a01d",
    "station": "d49f5c765d02cafec9836f7a901075e0fe669ff752e68de9a3d9f2921b81fdb6",
    "night-shift": "f9b632200de95b37c1ed1b4d3b33b1a6a49280c92bd04980812cc7600dcc3592",
    "iss": "7027653682b06d9f340d6f1a4fd039c5afe3237463c9b6eb428a62c03fa14de3",
}


def media_paths(label):
    if label == "station":
        return "media/without.png", "media/gallery/station-with.webp", "media/gallery/station-thumb.webp"
    directory = "pier-v2" if label == "pier" else label
    return tuple(f"media/gallery/{directory}/{name}.webp" for name in ("without", "with", "thumb"))


class PublishedBenchmarks(unittest.TestCase):
    def webp_size(self, data):
        self.assertEqual(data[8:16], b"WEBPVP8L")
        # Lossless WebP packs width and height minus one into consecutive 14-bit fields.
        dimensions = int.from_bytes(data[21:25], "little")
        return [1 + (dimensions & 0x3fff), 1 + ((dimensions >> 14) & 0x3fff)]

    def test_harbor_fills_the_same_viewport(self):
        record = BENCHMARKS / f"threejs/{DATE}-pier/run.json"
        runs = json.loads(record.read_text(encoding="utf-8"))["runs"]
        size = runs["without-realistic"]["size"]
        for side in SIDES:
            with self.subTest(side=side):
                run = runs[side]
                capture = run["capture"]
                self.assertEqual(capture["dpr"], 1)
                self.assertEqual(run["size"], size)
                self.assertEqual(capture["canvas_rect"], [0, 0, *size])
                for field in ("buffer", "css_viewport", "canvas_size"):
                    self.assertEqual(capture[field], size, field)

    def test_run_records_match_published_images(self):
        for engine, label, *_ in SCENES.values():
            with self.subTest(scene=label):
                folder = BENCHMARKS / engine / f"{DATE}-{label}"
                record = json.loads((folder / "run.json").read_text(encoding="utf-8"))
                prompt = (folder / "prompt.txt").read_text(encoding="utf-8").strip()
                self.assertEqual(record["prompt"], prompt)
                self.assertEqual((record["model"], record["effort"]), ("gpt-6.3-astra", "low"))
                self.assertEqual(set(record["runs"]), set(SIDES))
                baseline, assisted_image, _ = media_paths(label)
                baseline_size = record["runs"]["without-realistic"]["size"]
                for side, path in zip(SIDES, (baseline, assisted_image)):
                    with self.subTest(side=side):
                        run = record["runs"][side]
                        assisted = side == "with-realistic"
                        self.assertEqual(run["inputs"], ["text", "skill"] if assisted else ["text"])
                        self.assertEqual(run["skill_revision"], SKILL_REVISION if assisted else None)
                        self.assertEqual(run["session_date"], DATE if assisted else "2026-12-25")
                        self.assertEqual(run["status"], "completed")
                        for key in ("source_sha256", "public_events_sha256"):
                            self.assertRegex(run[key], r"^[0-9a-f]{64}$")
                        if label == "station" and not assisted:
                            self.assertIsNone(run.get("events_sha256"))
                        else:
                            self.assertRegex(run["events_sha256"], r"^[0-9a-f]{64}$")
                        cropped = label == "station" and assisted
                        raw_path = "media/with.png" if cropped else path
                        data = (SITE / raw_path).read_bytes()
                        digest = hashlib.sha256(data).hexdigest()
                        if not assisted:
                            self.assertEqual(digest, BASELINE_SHA256[label])
                        if label == "station":
                            self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
                            self.assertEqual(list(struct.unpack_from(">II", data, 16)), run["size"])
                            self.assertNotIn("webp_sha256", run)
                            self.assertEqual(digest, run["source_sha256"])
                        else:
                            self.assertEqual(self.webp_size(data), run["size"])
                            self.assertEqual(digest, run["webp_sha256"])
                        if cropped:
                            self.assertEqual(run["size"], [1600, 1040])
                            display = run["display"]
                            image = (SITE / path).read_bytes()
                            self.assertEqual(display["crop_xywh"], [0, 16, 1600, 960])
                            self.assertEqual(display["sha256"], hashlib.sha256(image).hexdigest())
                            self.assertEqual(self.webp_size(image), display["size"])
                            self.assertEqual(display["size"], baseline_size)
                        else:
                            self.assertEqual(run["size"], baseline_size)

    def test_readmes_use_unversioned_gallery_paths(self):
        for filename in ("README.md", "README_zh-CN.md"):
            text = (SITE.parent / filename).read_text(encoding="utf-8")
            for scene, (_, label, _, _) in SCENES.items():
                with self.subTest(readme=filename, scene=scene):
                    images = re.findall(rf'href="[^"]+/{scene_fragment(scene)}"><img src="web/([^"]+)"', text)
                    self.assertEqual(images, list(media_paths(label)[:2]))

    def test_only_gallery_runs_are_published(self):
        script = (SITE / "page.js").read_text(encoding="utf-8")
        records = set(re.findall(r'record: "([^"]+)"', script))
        self.assertEqual(
            records, {f"{engine}/{DATE}-{label}" for engine, label, *_ in SCENES.values()}
        )
        for filename in ("prompt.txt", "run.json"):
            paths = BENCHMARKS.glob(f"*/*/{filename}")
            self.assertEqual(
                {p.parent.relative_to(BENCHMARKS).as_posix() for p in paths}, records
            )
        html = (SITE / "index.html").read_text(encoding="utf-8")
        originals = {p for _, label, *_ in SCENES.values() for p in media_paths(label)}
        self.assertEqual(
            {p.relative_to(SITE).as_posix() for p in (SITE / "media/gallery").rglob("*.webp")},
            {p for p in originals if p.startswith("media/gallery/")},
        )
        # The page lazy-loads the first pair and builds each full srcset in select().
        previews, pairs = set(), set()
        for scene, (engine, label, *_) in SCENES.items():
            base = optimized_base(scene)
            record = BENCHMARKS / engine / f"{DATE}-{label}/run.json"
            width = json.loads(record.read_text(encoding="utf-8"))["runs"]["without-realistic"]["size"][0]
            previews.update(f"{base}-{w}.webp" for w in (96, 192, 320))
            for side in ("without", "with"):
                pairs.update(f"{base}-{side}-{w}.webp" for w in (320, 640, 960, width))
        images = {
            p.relative_to(SITE).as_posix() for p in (SITE / "media/optimized").glob("*.webp")
            if not p.name.startswith(("arch-", "ridge-"))
        }
        self.assertEqual(images, previews | pairs)
        gallery = html.split('<section class="journey"', 1)[1].split("</section>", 1)[0]
        inline = set(re.findall(r'media/optimized/[\w-]+\.webp', gallery))
        self.assertEqual(
            inline, previews | {"media/optimized/demo-without-320.webp", "media/optimized/demo-with-320.webp"}
        )


@unittest.skipUnless(os.getenv("REALISTIC_BROWSER_TEST"), "Set REALISTIC_BROWSER_TEST for Chromium")
class Gallery(GalleryBrowserChecks, MountainBrowserChecks, unittest.TestCase):
    def test_comparisons(self):
        from playwright.sync_api import sync_playwright

        helper = SITE.parent / "skills/realistic/scripts/three/browser_check.py"
        find_chrome = runpy.run_path(str(helper))["find_chrome"]
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                executable_path=find_chrome(os.getenv("REALISTIC_CHROME")),
                args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
            )
            for width in (375, 1440):
                with self.subTest(width=width):
                    self.check_viewport(browser, width)
            self.check_navigation(browser)
            self.check_mountain_sources(browser)
            self.check_static_mountain(browser)
            self.check_valley_mist(browser)
            self.check_depth_fallback(browser)
            self.check_missing_valley_map(browser)
            self.check_scroll(browser)
            browser.close()
