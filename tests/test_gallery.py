"""Exercise the GitHub Pages comparison gallery with the local deployment files."""

import hashlib
import json
import os
import re
import runpy
import struct
import unittest
from pathlib import Path
from urllib.parse import urlsplit

SITE = Path(__file__).resolve().parents[1] / "web"
BENCHMARKS = SITE.parent / "benchmarks"
URL = "https://example.invalid/realistic/"
DATE = "2026-12-26"
RIDGES = {w: URL + f"media/optimized/ridge-{w}.webp" for w in (960, 1440, 1920, 3840)}
SKILL_REVISION = "a0f386cd41d706523bfe11e5f7cb4f7045ee5f1e"
SIDES = ("without-realistic", "with-realistic")
SCENES = {
    "pier": ("threejs", "pier", "Harbor", "Three.js"),
    "demo": ("blender", "station", "Departure", "Blender"),
    "hangar": ("unreal", "night-shift", "Night Shift", "Unreal Engine"),
    "iss": ("godot", "iss", "ISS", "Godot 4.5"),
}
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


def scene_fragment(scene):
    return "#" + SCENES[scene][2].lower().replace(" ", "-")


def optimized_base(scene):
    return "media/optimized/" + ("flight" if scene == "hangar" else scene)


def decoded_size(image):
    # naturalWidth is density-corrected for srcset. Read the decoded pixels.
    return image.evaluate("""async img => {
        const bitmap = await createImageBitmap(img);
        const size = [bitmap.width, bitmap.height];
        bitmap.close();
        return size;
    }""")


def serve(route):
    if not route.request.url.startswith(URL):
        return route.abort()
    file = SITE / urlsplit(route.request.url).path.removeprefix("/realistic/")
    if file.is_dir():
        file /= "index.html"
    if file.resolve().is_relative_to(SITE) and file.is_file():
        return route.fulfill(path=file)
    return route.fulfill(status=404)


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
class Gallery(unittest.TestCase):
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

    def check_navigation(self, browser):
        from playwright.sync_api import expect

        for width, motion in [(320, "reduce"), (390, "no-preference"), (901, "reduce"), (1440, "no-preference")]:
            page = browser.new_page(
                viewport={"width": width, "height": 844}, reduced_motion=motion, has_touch=width < 500,
            )
            page.set_default_timeout(5000)
            page.route("**/*", serve)
            page.goto(URL + "#install")
            page.evaluate("document.fonts.ready")
            expect(page.locator("#tab-agent")).to_be_in_viewport()
            page.goto(URL + "#top")
            install = page.locator("header").get_by_role("link", name="Install", exact=True)
            expect(install).to_be_in_viewport()
            self.assertEqual(install.get_attribute("href"), "#install")
            link = page.get_by_role("link", name="GitHub", exact=True)
            self.assertEqual(link.get_attribute("href"), "https://github.com/Haoming9527/realistic")
            self.assertTrue(link.locator("svg").is_visible())
            self.assertLessEqual(page.locator("header .brand").bounding_box()["x"] +
                                 page.locator("header .brand").bounding_box()["width"],
                                 page.locator("header nav").bounding_box()["x"])
            navigation = page.locator("header, .rule")
            for role in ("link", "button"):
                shortcuts = navigation.get_by_role(role, name=re.compile(r"^(Scenes|Benchmarks)$", re.IGNORECASE),
                                                   include_hidden=True)
                self.assertEqual(shortcuts.count(), 0)
            if width < 500:
                install.tap()
            else:
                install.click()
            expect(page).to_have_url(URL + "#install")
            expect(page.locator("#tab-agent")).to_be_in_viewport()
            expect(page.locator("#tab-agent")).to_have_attribute("aria-selected", "true")
            expect(page.locator("#via-agent")).to_be_visible()
            self.assertEqual(len({tab.bounding_box()["y"] for tab in page.get_by_role("tab").all()}), 1)
            page.close()

    def check_mountain_source(self, page, width, *, opening=False):
        page.wait_for_function("""([src, opening]) => {
            const loaded = img => img.complete && img.currentSrc === src;
            return loaded(document.querySelector('.vista img')) &&
              (!opening || loaded(document.querySelector('.opening img')));
        }""", arg=[RIDGES[width], opening], timeout=15000)
        self.assertEqual(decoded_size(page.locator(".vista img")), [width, width * 73 // 96])

    def check_mountain_sources(self, browser):
        for width, height, dpr, touch, initial, expanded in [
            (390, 844, 1, False, 960, 1440), (915, 412, 2, False, 1440, 3840),
            (800, 1200, 1, False, 960, 1920), (3840, 2160, 1, False, 1440, 3840),
            (1440, 900, 2, False, 3840, 3840), (390, 844, 3, False, 1920, 3840),
            (390, 844, 3, True, 1920, 3840), (844, 390, 3, True, 1920, 3840),
            (915, 412, 2, True, 1440, 3840), (1024, 1366, 2, True, 1920, 3840),
        ]:
            with self.subTest(mountain=(width, height, dpr, touch)):
                page = browser.new_page(
                    viewport={"width": width, "height": height}, device_scale_factor=dpr, has_touch=touch,
                )
                page.set_default_timeout(10000)
                page.route("**/*", serve)
                requests = []
                page.on("request", lambda req, seen=requests: seen.append(req.url))
                page.goto(URL)
                self.check_mountain_source(page, initial, opening=True)
                self.assertEqual([u for u in requests if u in RIDGES.values()], [RIDGES[initial]])
                # Only the moving landscape needs a larger source once the approach begins.
                page.evaluate("scrollTo(0, 1)")
                self.check_mountain_source(page, expanded)
                self.assertEqual(page.locator(".opening img").evaluate("img => img.currentSrc"), RIDGES[initial])
                if width == 800:
                    # Only the height changes. A taller portrait crop needs the larger image.
                    page.set_viewport_size({"width": width, "height": 1440})
                    self.check_mountain_source(page, 3840)
                page.close()

    def check_static_mountain(self, browser):
        page = browser.new_page(reduced_motion="reduce")
        page.route("**/*", serve)
        page.goto(URL)
        for width, height, source in [(568, 320, 960), (844, 390, 960), (390, 844, 1440),
                                      (1366, 820, 1920), (1920, 800, 3840),
                                      (1080, 1920, 3840), (3840, 2160, 3840)]:
            with self.subTest(static_view=(width, height)):
                page.set_viewport_size({"width": width, "height": height})
                page.evaluate("document.getElementById('mountains').scrollIntoView()")
                self.check_mountain_source(page, source)
                self.assertTrue(page.locator(".terrain-credit").evaluate("""credit =>
                  credit.getBoundingClientRect().bottom <= credit.closest(".stage").getBoundingClientRect().bottom
                """))
                # Recover the visible part of the original landscape under object-fit: cover.
                box = page.locator(".vista img").evaluate("""img => {
                  const {width, height} = img.getBoundingClientRect();
                  const [x, y] = getComputedStyle(img).objectPosition.split(" ").map(parseFloat);
                  const zoom = Math.max(width/1920, height/1460);
                  const left = x/100 * (1920 - width/zoom);
                  const top = y/100 * (1460 - height/zoom);
                  return [left, top, left+width/zoom, top+height/zoom];
                }""")
                # Include the full solar disk and the summit below it.
                self.assertLess(box[0], 988)
                self.assertLess(box[1], 539)
                self.assertGreater(box[2], 1128)
                self.assertGreater(box[3], 650)
        page.close()

    def check_valley_mist(self, browser):
        from io import BytesIO

        from PIL import Image, ImageChops

        page = browser.new_page(viewport={"width": 1080, "height": 800})
        page.set_default_timeout(5000)
        page.route("**/*", serve)
        page.goto(URL + "#mountains")
        page.evaluate("document.querySelector('.vista img').decode()")
        page.evaluate("document.getElementById('mountains').scrollIntoView()")
        air = page.locator(".vista canvas.vista-air")
        self.assertEqual(air.get_attribute("aria-hidden"), "true")
        self.assertTrue(air.evaluate("""c =>
            c.tabIndex < 0 && getComputedStyle(c).pointerEvents === 'none'"""))

        def valley():
            # Clear of the caption and links in both mountain crops.
            clip = {"x": 520, "y": 560, "width": 256, "height": 108}
            return Image.open(BytesIO(page.screenshot(clip=clip))).convert("RGB")

        def difference():
            # Let Chromium present the new layout before sampling.
            page.evaluate("new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
            before = valley()
            page.wait_for_timeout(1200)
            return ImageChops.difference(before, valley())

        air.wait_for(state="visible", timeout=15000)
        # A half-resolution layer produces alternating soft and sharp
        # rows under the full-size terrain. Keep both grids aligned.
        width, height = air.evaluate("c => [c.width, c.height]")
        self.assertGreaterEqual(width, 1080)
        self.assertGreaterEqual(height, 800)
        self.assertEqual(width * 73, height * 96)
        # Ignore single-level rounding differences from compositing.
        self.assertGreater(sum(difference().convert("L").histogram()[2:]), 100)

        page.set_viewport_size({"width": 1920, "height": 1460})
        page.evaluate("document.getElementById('mountains').scrollIntoView()")
        page.wait_for_function("""() => {
            const air = document.querySelector('.vista-air')
            return air.width === 1920 && air.height === 1460
        }""")
        # Moving the window to a 4K desktop must upgrade the terrain depth too.
        with page.expect_response("**/mountains-depth-4k.png*", timeout=15000) as depth:
            page.set_viewport_size({"width": 3840, "height": 2160})
            page.evaluate("document.getElementById('mountains').scrollIntoView()")
        self.assertEqual(depth.value.status, 200)
        self.assertEqual(struct.unpack_from(">II", depth.value.body(), 16), (3840, 2920))
        self.check_mountain_source(page, 3840)
        page.wait_for_function("""() => {
            const air = document.querySelector('.vista-air');
            return !air.hidden && air.width > 1920 && air.width * 73 === air.height * 96;
        }""")
        # Compare on the same animation frame while the camera settles after resize.
        self.assertTrue(air.evaluate("""air => {
            const mist = air.getBoundingClientRect();
            const mountain = document.querySelector('.vista img').getBoundingClientRect();
            return ['left', 'top', 'width', 'height'].every(key => Math.abs(mist[key] - mountain[key]) < .01);
        }"""))
        page.set_viewport_size({"width": 1080, "height": 800})
        page.evaluate("document.getElementById('mountains').scrollIntoView()")
        page.wait_for_function("() => document.querySelector('.vista-air').width < 1920")
        page.emulate_media(reduced_motion="reduce")
        page.wait_for_selector("html:not(.travel)")
        page.evaluate("document.getElementById('mountains').scrollIntoView()")
        self.assertTrue(air.is_hidden())
        self.assertIsNone(difference().getbbox())
        page.close()
        self.check_mist_gpu_wait(browser)

    def check_mist_gpu_wait(self, browser):
        page = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=2)
        page.route("**/*", serve)
        # Keep the real asset selection, canvas and animation loop. Substitute
        # deterministic fences for expensive, machine-dependent 4K draws.
        page.add_init_script("""(() => {
            const gl = WebGL2RenderingContext.prototype;
            const events = window.mistEvents = [];
            const waits = [0, 0, 1, 1, 2];
            gl.drawArrays = function() {
                events.push(['draw', this.canvas.width, this.canvas.height]);
            };
            gl.fenceSync = () => ({remaining: waits.shift() ?? 0, ready: false});
            gl.clientWaitSync = function(fence, flags, timeout) {
                if (flags !== 0 || timeout !== 0) return this.WAIT_FAILED;
                if (fence.ready) return this.ALREADY_SIGNALED;
                if (fence.remaining-- > 0) return this.TIMEOUT_EXPIRED;
                fence.ready = true;
                return this.CONDITION_SATISFIED;
            };
            gl.deleteSync = function(fence) {
                events.push([fence.ready ? 'done' : 'early', this.canvas.width, this.canvas.height]);
            };
        })()""")
        try:
            page.goto(URL + "#mountains")
            page.evaluate("document.getElementById('mountains').scrollIntoView({behavior:'instant'})")
            # Two fast frames earn a native trial. Single misses on separate
            # frames do not accumulate. Two on one fence end the trial only
            # after completion. Three more fast frames must not restart it.
            small, native = [2304, 1752], [3840, 2920]
            sizes = [small] * 2 + [native] * 3 + [small] * 4
            expected = [[event, *size] for size in sizes for event in ("draw", "done")]
            page.wait_for_function("n => window.mistEvents.length >= n", arg=len(expected), timeout=15000)
            self.assertEqual(page.evaluate("n => window.mistEvents.slice(0, n)", len(expected)), expected)
            self.check_mountain_source(page, 3840)
        finally:
            page.close()
        self.check_mist_switches(browser)

    def check_mist_switches(self, browser):
        page = browser.new_page(viewport={"width": 800, "height": 500}, device_scale_factor=2)
        page.set_default_timeout(15000)
        pending = []
        page.route("**/*", serve)
        page.route(RIDGES[1920], pending.append)
        page.add_init_script("""(() => {
            const gl = WebGL2RenderingContext.prototype, upload = gl.texImage2D;
            const media = window.matchMedia.bind(window), events = window.mistEvents = [];
            let resolution, detailed = false;
            window.matchMedia = query => {
                const result = media(query);
                if (query.includes('resolution')) resolution = result;
                return result;
            };
            gl.texImage2D = function(...args) {
                upload.apply(this, args);
                // Only the volume renderer drives this simulated display change.
                if (!this.canvas.matches(".vista-air") || args.at(-1)?.naturalWidth !== 3840) return;
                // Move to DPR 1 without a resize, before the first detailed draw.
                detailed = true;
                queueMicrotask(() => {
                    Object.defineProperty(window, 'devicePixelRatio', {value: 1, configurable: true});
                    resolution?.dispatchEvent(new Event('change'));
                });
            };
            gl.drawArrays = function() {
                if (!detailed) return;
                events.push(['draw', this.canvas.width]);
                // Resize back while the small frame is still in flight.
                if (events.length === 1) queueMicrotask(() => {
                    Object.defineProperty(window, 'devicePixelRatio', {value: 2});
                    dispatchEvent(new Event('resize'));
                });
            };
            gl.fenceSync = function() { return {width: this.canvas.width, detailed}; };
            gl.clientWaitSync = function(fence) {
                if (fence.detailed) events.push(['done', fence.width]);
                return this.CONDITION_SATISFIED;
            };
            gl.deleteSync = () => {};
        })()""")
        try:
            # Keep a small image decode outstanding while srcset selects 4K.
            page.goto(URL + "#mountains", wait_until="domcontentloaded")
            page.evaluate("""() => {
                document.getElementById('mountains').scrollIntoView({behavior:'instant'});
                const img = document.querySelector('.vista img');
                window.oldDecode = img.decode().then(() => 'resolved', error => error.name);
            }""")
            self.assertTrue(pending)
            with page.expect_request(RIDGES[3840]):
                page.set_viewport_size({"width": 1920, "height": 1080})
                # The taller viewport pins the stage and moves the mountain marker.
                page.wait_for_selector("html.travel")
                page.evaluate("document.getElementById('mountains').scrollIntoView({behavior:'instant'})")
            for route in pending:
                route.abort()
            self.check_mountain_source(page, 3840)
            self.assertEqual(page.evaluate("window.oldDecode"), "EncodingError")
            # Only completed 2304-wide frames qualify for the native trial.
            expected = [[event, width] for width in (1920, 2304, 2304) for event in ("draw", "done")]
            expected.append(["draw", 3840])
            page.wait_for_function("n => window.mistEvents.length >= n", arg=len(expected))
            self.assertEqual(page.evaluate("n => window.mistEvents.slice(0, n)", len(expected)), expected)
        finally:
            page.close()

    def check_depth_fallback(self, browser):
        # A lost depth request should reduce only the motion layer. Keep the
        # full landscape and retry with the smaller depth exactly once.
        requested = []

        def unavailable(route):
            path = urlsplit(route.request.url).path
            if "mountains-depth" in path:
                requested.append(path.rsplit("/", 1)[-1])
                if path.endswith("-4k.png"):
                    return route.fulfill(status=404)
            return serve(route)

        page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
        page.route("**/*", unavailable)
        page.goto(URL + "#mountains")
        page.evaluate("document.getElementById('mountains').scrollIntoView()")
        self.check_mountain_source(page, 3840)
        air = page.locator(".vista-air")
        air.wait_for(state="visible", timeout=15000)
        self.assertEqual(requested, ["mountains-depth-4k.png", "mountains-depth.png"])
        self.assertEqual(air.evaluate("c => [c.width, c.height]"), [1920, 1460])
        page.close()

    def check_missing_valley_map(self, browser):
        def missing_wind(route):
            if urlsplit(route.request.url).path.endswith("/mountains-wind.png"):
                return route.fulfill(status=404)
            return serve(route)

        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.set_default_timeout(5000)
        page.route("**/*", missing_wind)
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        with page.expect_response("**/mountains-wind.png*") as response:
            page.goto(URL + "#mountains")
            page.evaluate("document.getElementById('mountains').scrollIntoView()")
        self.assertEqual(response.value.status, 404)
        page.evaluate("document.querySelector('.vista img').decode()")
        page.wait_for_function("document.querySelector('.vista').style.clipPath === 'none'")
        self.assertTrue(page.locator(".vista img").is_visible())
        self.assertTrue(page.locator(".vista-air").is_hidden())
        self.assertFalse(errors)
        page.close()

    def check_scroll(self, browser):
        from playwright.sync_api import expect

        install_command = "npx realistic install"
        for width, height in [(390, 844), (1366, 820)]:
            page = browser.new_page(viewport={"width": width, "height": height})
            page.set_default_timeout(4000)
            page.route("**/*", serve)
            page.goto(URL)
            page.wait_for_selector("html.travel.chapters")
            page.evaluate("navigator.clipboard.writeText = async text => { window.lastCopy = text }")
            self.assertEqual(page.locator(".prologue .eyebrow").text_content().strip(), "Made with Realistic")
            quick = page.locator(".intro .quick")
            self.assertEqual(quick.get_attribute("aria-label"), "Copy install command " + install_command)
            self.assertEqual(page.locator(".intro p").count(), 0)
            rect = quick.bounding_box()
            self.assertGreaterEqual(rect["x"], 0)
            self.assertLessEqual(rect["x"] + rect["width"], width)
            self.assertLessEqual(rect["y"] + rect["height"], height)
            quick.click()
            self.assertEqual(page.evaluate("window.lastCopy"), install_command)
            # A jump to the mountain marker should finish the reveal at the scroll destination.
            state = page.evaluate("""async () => {
              document.getElementById('mountains').scrollIntoView();
              await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
              const caption = document.querySelector('.prologue');
              return [getComputedStyle(document.querySelector('.hero-art')).visibility,
                getComputedStyle(document.querySelector('.vista')).clipPath,
                getComputedStyle(caption).opacity, caption.inert];
            }""")
            self.assertEqual(state, ["hidden", "none", "1", False])
            # Evaluate the painted opening at fixed positions in both directions.
            # Resize recalculates from the exact scroll offset without wheel easing.
            page.evaluate("document.querySelector('.vista img').decode()")
            samples = page.evaluate("""() => {
              const img = document.querySelector('.vista img');
              const vista = img.closest('.vista');
              const stage = document.querySelector('.stage');
              const door = document.querySelector('.hero-art');
              const distance = document.querySelector('#top').offsetHeight - stage.offsetHeight;
              const results = [];
              for(let i=0;i<=80;i++) {
                scrollTo(0, distance * (1 - Math.abs(i - 40) / 40));
                dispatchEvent(new Event("resize"));
                const aperture = door.getBoundingClientRect(), box = img.getBoundingClientRect();
                const x = aperture.left, y = aperture.top, s = aperture.width;
                const coverage = Math.min(
                  Math.max(0,x+355*s/1254)-box.left, box.right-Math.min(innerWidth,x+891*s/1254),
                  Math.max(0,y+266*s/1254)-box.top, box.bottom-Math.min(innerHeight,y+950*s/1254));
                results.push([img.currentSrc, getComputedStyle(vista).opacity,
                  box.x+box.width*1022.5/1920,box.y+box.height*574/1460,box.width,coverage,
                  Number(getComputedStyle(img).opacity),
                  Math.abs(box.x+box.width*1022.5/1920 - (x+s*670/1254)),
                  Math.abs(box.y+box.height*573.5/1460 - (y+s*670/1254)),
                  Number(getComputedStyle(vista, '::after').opacity)]);
              }
              return results;
            }""")
            self.assertEqual(len({s[0] for s in samples}), 1)
            self.assertTrue(all(s[1] == "1" and s[5] >= -1 for s in samples))
            self.assertTrue(all(s[6] == 1 for s in samples))
            self.assertGreater(samples[0][9], 0)
            self.assertEqual(samples[40][9], 0)
            for s in samples[:5]:
                self.assertLess(max(s[7:9]), 1)
                self.assertEqual(s[2:5], samples[0][2:5])
            for i in range(40):
                self.assertLessEqual(samples[i + 1][9], samples[i][9])
                self.assertEqual(samples[i], samples[-i - 1])
                self.assertGreaterEqual(samples[i + 1][4], samples[i][4] - 0.1)
                self.assertLess(abs(samples[i + 1][3] - samples[i][3]), height * 0.05)
                self.assertLess(abs(samples[i + 1][2] - samples[i][2]), width * 0.05)
            page.mouse.wheel(0, int(1.45 * height))
            page.wait_for_function("document.querySelector('.vista').style.clipPath === 'none'")
            page.locator(".prologue .pill").click()
            self.assertEqual(page.url, URL + "#how-it-works")
            expect(page.locator("#how-it-works .rule")).to_be_in_viewport()
            for anchor in ("pier", "demo", "hangar", "iss", "orbit", "studio", "hangar", "demo", "pier"):
                scene = "iss" if anchor in ("orbit", "studio") else anchor
                page.evaluate("id => document.getElementById(id).scrollIntoView()", anchor)
                page.wait_for_selector(f'[data-scene="{scene}"][aria-pressed="true"]')
                page.wait_for_function("!document.querySelector('#pair').hasAttribute('aria-busy')")
                rect = page.locator(".demo").bounding_box()
                self.assertGreaterEqual(rect["y"], -1)
                self.assertLessEqual(rect["y"] + rect["height"], height + 1)
            page.mouse.wheel(0, round(page.locator("#install").bounding_box()["y"]))
            expect(page.locator("#tab-agent")).to_be_in_viewport()
            tabs = page.get_by_role("tab")
            self.assertEqual(
                tabs.all_text_contents(), ["Your agent", "CLI", "Skills", "Codex", "Claude plugin"]
            )
            methods = ("agent", "cli", "skills", "codex", "claude")
            self.assertEqual(page.locator('[role="tabpanel"]').count(), len(methods))
            for method in methods:
                tab = page.locator("#tab-" + method)
                tab.click()
                self.assertEqual(tab.get_attribute("aria-selected"), "true")
                colors = "t => [getComputedStyle(t).color, getComputedStyle(t).backgroundColor]"
                tab.hover()
                hovered = tab.evaluate(colors)
                page.mouse.move(0, 0)
                self.assertEqual(tab.evaluate(colors), hovered)
                self.assertEqual(page.locator('[role="tabpanel"]:visible').count(), 1)
                panel = page.locator("#via-" + method)
                self.assertTrue(panel.is_visible())
                for button in panel.locator("button").all():
                    code = button.get_attribute("data-target")
                    button.click()
                    self.assertEqual(
                        page.evaluate("window.lastCopy"), page.locator("#" + code).inner_text()
                    )
                self.assertEqual(page.evaluate("document.body.scrollWidth"), width)
            page.locator("#tab-agent").focus()
            for method in methods[1:]:
                page.keyboard.press("ArrowRight")
                self.assertTrue(page.locator(f"#tab-{method}:focus-visible").is_visible())
                self.assertTrue(page.locator("#via-" + method).is_visible())
            for method, selector, expected in (
                ("cli", "#cli-command", install_command),
                ("skills", "#command", "npx skills add Haoming9527/realistic"),
            ):
                page.locator("#tab-" + method).click()
                command = page.locator(selector)
                copy = page.locator(f"#via-{method} button")
                self.assertEqual(command.inner_text(), expected)
                copy.click()
                self.assertEqual(page.evaluate("window.lastCopy"), expected)
                expect(page.locator("#notice")).to_have_text("Install instructions copied")
                if width >= 500:
                    continue
                page.evaluate("document.fonts.ready")
                for phone in (320, 360, 375, 390, 393, 412, 430):
                    with self.subTest(method=method, phone=phone):
                        page.set_viewport_size({"width": phone, "height": height})
                        page.evaluate("window.lastCopy = null")
                        copy.click()
                        self.assertEqual(page.evaluate("window.lastCopy"), expected)
                        boxes = [tab.bounding_box() for tab in tabs.all()]
                        self.assertEqual(len(boxes), len(methods))
                        self.assertEqual(len({b["y"] for b in boxes}), 1)
                        button = copy.bounding_box()
                        for box in [*boxes, button]:
                            self.assertGreaterEqual(min(box["width"], box["height"]), 44)
                            self.assertGreaterEqual(box["x"], 0)
                            self.assertLessEqual(box["x"] + box["width"], phone)
                        # Measure the rendered text, since a fixed-height box can hide a second line.
                        text = command.evaluate("""code => {
                          const range = document.createRange();
                          range.selectNodeContents(code);
                          const rect = range.getBoundingClientRect();
                          return {lines: range.getClientRects().length,
                            size: parseFloat(getComputedStyle(code).fontSize),
                            fits: code.scrollWidth <= code.clientWidth && code.scrollHeight <= code.clientHeight,
                            left: rect.left, right: rect.right, center: rect.y + rect.height / 2};
                        }""")
                        self.assertEqual(text["lines"], 1)
                        self.assertGreaterEqual(text["size"], 11)
                        self.assertTrue(text["fits"])
                        self.assertGreaterEqual(text["left"], 0)
                        self.assertLessEqual(text["right"], button["x"])
                        self.assertLessEqual(button["y"], text["center"])
                        self.assertLessEqual(text["center"], button["y"] + button["height"])
            page.close()

    def check_viewport(self, browser, width):
        page = browser.new_page(
            viewport={"width": width, "height": 930},
            reduced_motion="reduce",
            has_touch=width < 500,
        )
        page.set_default_timeout(5000)
        page.route("**/*", serve)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "response",
            lambda r: errors.append(r.url) if r.status >= 400 else None,
        )
        page.goto(URL + "#orbit")

        def check(scene):
            page.wait_for_selector(f'[data-scene="{scene}"][aria-pressed="true"]')
            page.wait_for_function("!document.querySelector('#pair').hasAttribute('aria-busy')")
            page.evaluate("Promise.all([...document.querySelectorAll('#frames img')].map(i=>i.decode()))")
            images = page.locator("#frames img")
            self.assertEqual(page.locator(".extra > *").count(), 1)
            self.assertTrue(page.get_by_role("link", name="Benchmark details", exact=True).is_visible())
            engine, label, title, engine_label = SCENES[scene]
            self.assertEqual(page.locator("#engine").text_content(), engine_label)
            self.assertEqual(page.locator("#pair-title").text_content(), title)
            record = f"{engine}/{DATE}-{label}"
            self.assertEqual(
                page.locator(".extra > a").get_attribute("href"),
                "https://github.com/Haoming9527/realistic/tree/main/benchmarks/" + record,
            )
            folder = BENCHMARKS / record
            text = (folder / "prompt.txt").read_text(encoding="utf-8").strip()
            self.assertEqual(page.locator("#shared").inner_text(), text)
            if scene == "hangar":
                self.assertIn("Boeing 747-400", text)
                self.assertIn("direct 1280 × 720 capture of the native 3D viewport", text)
            elif scene == "iss":
                self.assertIn("International Space Station", text)
                self.assertIn("International Space Station", page.locator("#status").text_content())
            base = optimized_base(scene)
            thumb = page.locator(f'[data-scene="{scene}"] img')
            self.assertEqual(thumb.get_attribute("src"), f"{base}-192.webp")
            thumb.evaluate("img => img.decode()")
            self.assertEqual(thumb.evaluate("img => img.currentSrc"), URL + f"{base}-96.webp")
            self.assertEqual(page.locator("#test-type").inner_text().upper(), "GPT-6.3 ASTRA LOW")
            runs = json.loads((folder / "run.json").read_text(encoding="utf-8"))["runs"]
            w, h = runs["without-realistic"]["size"]
            slot = min(width * 0.9, 1312)
            candidates = (320, 640, 960, w)
            selected = next((n for n in candidates if n >= slot), w)
            self.assertEqual(images.count(), 2)
            for image, side in zip(images.all(), ("without", "with")):
                prefix = f"{base}-{side}-"
                self.assertEqual(image.evaluate("img => img.src"), URL + f"{prefix}{w}.webp")
                self.assertEqual(image.evaluate("img => img.currentSrc"), URL + f"{prefix}{selected}.webp")
                self.assertEqual(image.get_attribute("srcset"), ", ".join(
                    f"{prefix}{n}.webp {n}w" for n in candidates
                ))
                self.assertEqual(decoded_size(image), [selected, selected * h // w])
            # The source pixels keep the benchmark aspect ratio. Chrome rounds the
            # density-corrected natural dimensions used by the layout to integers.
            sizes = images.evaluate_all(
                "imgs => imgs.map(img => [img.naturalWidth, img.naturalHeight])"
            )
            self.assertEqual(sizes, [[int(slot), int(slot * h / w)]] * 2)
            attributes = images.evaluate_all(
                "imgs => imgs.map(img => [+img.getAttribute('width'), +img.getAttribute('height')])"
            )
            self.assertEqual(attributes, sizes)
            self.assertTrue(images.evaluate_all(
                "imgs => imgs.every(img => getComputedStyle(img).objectFit === 'contain')"
            ))
            # With object-fit: contain, both images must fill the frame without bars.
            frame = page.locator("#frames").bounding_box()
            self.assertAlmostEqual(frame["height"], frame["width"] * sizes[0][1] / sizes[0][0], delta=0.1)
            for image in images.all():
                self.assertEqual(image.bounding_box(), frame)
            self.assertEqual(page.locator(".models").count(), 0)
            self.assertEqual(page.locator('a[href*="/releases/"]').count(), 0)
            release = "https://github.com/Haoming9527/realistic/releases/download/logs-v1/logs.zip"
            self.assertIn(release, (folder / "README.md").read_text(encoding="utf-8"))
            self.assertEqual(page.locator("#reveal").count(), 1)
            self.assertEqual(page.evaluate("document.body.scrollWidth"), width)

        check("iss")  # Old #orbit links open the ISS comparison.
        self.assertEqual(page.url, URL + "#iss")
        scenes = page.locator("[data-scene]").evaluate_all("tabs => tabs.map(t=>t.dataset.scene)")
        self.assertEqual(len(scenes), len(set(scenes)))
        self.assertEqual(scenes, list(SCENES))
        for scene in scenes:
            page.locator(f'[data-scene="{scene}"]').click()
            self.assertEqual(page.url, URL + scene_fragment(scene))
            check(scene)
        page.go_back()
        check("hangar")
        page.go_forward()
        check(scenes[-1])
        page.reload()
        check(scenes[-1])
        page.locator("#frames").scroll_into_view_if_needed()
        rect = page.locator("#frames").bounding_box()
        # Grabbing off-center should preserve the offset even for tiny movements.
        divider = page.locator(".divider")
        start = divider.bounding_box()["x"]
        middle = rect["y"] + rect["height"] / 2
        page.mouse.move(start + 14, middle)
        page.mouse.down()
        page.mouse.move(start + 16, middle)
        page.mouse.up()
        self.assertAlmostEqual(divider.bounding_box()["x"], start + 2, delta=1)
        x = rect["x"] + rect["width"] * 0.85
        y = rect["y"] + rect["height"] * 0.21
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(rect["x"] - 4, y)
        page.mouse.up()
        self.assertEqual(page.locator("#reveal").input_value(), "100")
        page.locator("#reveal").press("Home")
        self.assertEqual(page.locator("#reveal").input_value(), "0")
        if width < 500:
            self.check_touch(page)
        self.assertFalse(errors)
        page.close()

    def check_touch(self, page):
        session = page.context.new_cdp_session(page)
        rect = page.locator("#frames").bounding_box()

        def touch(kind, fraction=None, vertical=0.25):
            points = []
            if fraction is not None:
                points.append(
                    {
                        "x": rect["x"] + rect["width"] * fraction,
                        "y": rect["y"] + rect["height"] * vertical,
                    }
                )
            session.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": points})

        touch("touchStart", 0.15)
        for i in range(2, 10):
            touch("touchMove", i / 10)
        touch("touchEnd")
        self.assertAlmostEqual(int(page.locator("#reveal").input_value()), 10, delta=2)
        # A diagonal start on the handle must not hand the gesture to page scroll.
        touch("touchStart", 0.9, 0.5)
        touch("touchMove", 0.89, 0.7)
        touch("touchMove", 0.6, 0.75)
        touch("touchEnd")
        self.assertAlmostEqual(int(page.locator("#reveal").input_value()), 40, delta=2)
        for value in ("100", "0"):
            page.locator(f'[data-position="{value}"]').tap()
            self.assertEqual(page.locator("#reveal").input_value(), value)
        session.detach()
