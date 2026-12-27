"""Responsive ridge imagery, WebGL mist and its fallbacks in Chromium."""

import struct
from urllib.parse import urlsplit

from .gallery_fixtures import URL, decoded_size, serve

RIDGES = {w: URL + f"media/optimized/ridge-{w}.webp" for w in (960, 1440, 1920, 3840)}


class MountainBrowserChecks:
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
