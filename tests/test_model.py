"""Exercise the inline mountain view using the local Pages files."""

import importlib.util
import json
import math
import os
import runpy
import struct
import unittest
from io import BytesIO
from urllib.parse import urlsplit

if __package__:
    from .test_gallery import SITE, URL, serve
else:
    from test_gallery import SITE, URL, serve


TERRAIN = "media/mountain-orbit.png"
MOBILE_TERRAIN = "media/mountain-orbit-small.png"


class MountainAsset(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec("PIL"), "Pillow required for the height field")
    def test_relief_on_all_four_sides(self):
        from PIL import Image

        with Image.open(SITE / TERRAIN) as terrain:
            self.assertEqual(terrain.mode, "RGB")
            self.assertEqual(terrain.size, (2049, 2049))
            self.assertLess(*terrain.getextrema()[2])  # B stores illumination.
            # Sample the elevation (RG, big-endian decimetres) on each
            # flank, excluding the distant peaks and the edge of the map.
            center = terrain.width // 2
            profiles = set()
            for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                profile = []
                for distance in range(0, center // 2, 16):
                    r, g, _ = terrain.getpixel((center + distance * dx, center + distance * dy))
                    profile.append((256 * r + g) / 10 - 3000)
                self.assertGreater(profile[0] - min(profile), 100)
                profiles.add(tuple(profile))
            self.assertEqual(len(profiles), 4)

    def test_indexed_terrain(self):
        raw = (SITE / "media/mountain.glb").read_bytes()
        self.assertEqual(struct.unpack_from("<4sII", raw), (b"glTF", 2, len(raw)))
        size, tag = struct.unpack_from("<I4s", raw, 12)
        self.assertEqual(tag, b"JSON")
        model = json.loads(raw[20:20 + size])
        binary = memoryview(raw)[28 + size:]
        self.assertEqual(struct.unpack_from("<I4s", raw, 20 + size), (len(binary), b"BIN\0"))
        self.assertEqual(model["asset"]["version"], "2.0")
        buffer, = model["buffers"]
        self.assertNotIn("uri", buffer)
        self.assertEqual(buffer["byteLength"], len(binary))
        self.assertFalse(model.get("images"))

        def block(index, kind, component, stride):
            a = model["accessors"][index]
            view = model["bufferViews"][a["bufferView"]]
            self.assertEqual((a["type"], a["componentType"]), (kind, component))
            self.assertEqual((view["buffer"], view.get("byteStride", 0)), (0, 0))
            start = view.get("byteOffset", 0)
            end = start + view["byteLength"]
            self.assertLessEqual(end, len(binary))
            start += a.get("byteOffset", 0)
            self.assertEqual(end - start, a["count"] * stride)
            return a["count"], binary[start:end]

        depths = []
        for mesh in model["meshes"]:
            primitive, = mesh["primitives"]
            self.assertEqual(primitive.get("mode", 4), 4)  # TRIANGLES
            attrs = primitive["attributes"]
            count, vertices = block(attrs["POSITION"], "VEC3", 5126, 12)
            self.assertEqual(block(attrs["NORMAL"], "VEC3", 5126, 12)[0], count)
            self.assertEqual(block(attrs["COLOR_0"], "VEC4", 5121, 4)[0], count)
            indices, data = block(primitive["indices"], "SCALAR", 5123, 2)
            self.assertGreater(indices, 0)
            self.assertEqual(indices % 3, 0)
            self.assertLess(max(struct.iter_unpack("<H", data))[0], count)
            distances = [-z for _, _, z in struct.iter_unpack("<fff", vertices)]
            depths.append((min(distances), max(distances)))
        # At least one ridge lies entirely behind another along the camera axis.
        self.assertLess(min(far for _, far in depths), max(near for near, _ in depths))


def touch_gesture(page, frames):
    session = page.context.new_cdp_session(page)
    try:
        for i, points in enumerate(frames):
            session.send("Input.dispatchTouchEvent", {
                "type": "touchMove" if i else "touchStart",
                "touchPoints": [{"id": finger, "x": x, "y": y}
                                for finger, (x, y) in enumerate(points)],
            })
        session.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    finally:
        session.detach()


def drag(page, box, touch, dx=.3, dy=0):
    dx *= box["width"]
    dy *= box["height"]
    x = round(box["x"] + (box["width"] - dx) / 2)
    y = round(box["y"] + (box["height"] - dy) / 2)
    if touch:
        touch_gesture(page, [[(x + i * dx / 3, y + i * dy / 3)] for i in range(4)])
    else:
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x + dx, y + dy, steps=3)
        page.mouse.up()


@unittest.skipUnless(os.getenv("REALISTIC_BROWSER_TEST"), "Set REALISTIC_BROWSER_TEST for Chromium")
class MountainModel(unittest.TestCase):
    def chromium(self, *args):
        from playwright.sync_api import sync_playwright

        helper = SITE.parent / "skills/realistic/scripts/three/browser_check.py"
        find_chrome = runpy.run_path(str(helper))["find_chrome"]
        playwright = sync_playwright().start()
        self.addCleanup(playwright.stop)
        browser = playwright.chromium.launch(
            executable_path=find_chrome(os.getenv("REALISTIC_CHROME")), args=list(args)
        )
        self.addCleanup(browser.close)
        return browser

    def test_lighting_study(self):
        from playwright.sync_api import expect

        browser = self.chromium()
        for width, touch in [(320, True), (1366, False)]:
            with self.subTest(width=width):
                page = browser.new_page(
                    viewport={"width": width, "height": 820}, has_touch=touch,
                    reduced_motion="reduce" if touch else "no-preference",
                )
                page.route("**/*", serve)
                page.goto(URL + "#how-it-works")
                study = page.locator("#how-it-works figure")
                art = study.locator(".study-art")
                expect(study.get_by_role("button", name="Blueprint", pressed=True)).to_be_visible()
                self.assertTrue(study.evaluate("el => el.scrollWidth <= el.clientWidth"))
                expect(art.locator(".study-shade")).to_have_count(0)
                for name in ("Relight", "Inspect"):
                    button = study.get_by_role("button", name=name)
                    if touch:
                        button.tap()
                    else:
                        button.press("Space")
                    expect(button).to_have_attribute("aria-pressed", "true")
                    expect(study.get_by_role("button", pressed=True)).to_have_count(1)
                    if name == "Relight":
                        expect(art.locator(".study-shade")).to_have_css("opacity", "1")
                lens = art.locator(".study-lens")
                expect(lens).to_have_css("opacity", "1")
                position = lens.evaluate("el => getComputedStyle(el).transform")
                if touch:
                    art.tap(position={"x": 60, "y": 60})
                else:
                    button.press("ArrowLeft")
                self.assertNotEqual(lens.evaluate("el => getComputedStyle(el).transform"), position)
                if touch:
                    scroll = page.evaluate("scrollY")
                    drag(page, art.bounding_box(), True, dx=0, dy=.5)
                    self.assertAlmostEqual(page.evaluate("scrollY"), scroll, delta=1)
                    bounds = art.bounding_box()
                    self.assertGreater(lens.bounding_box()["y"] - bounds["y"], bounds["height"] * .55)
                    # Grab off-center and reverse direction. The pixel beneath
                    # the fingertip should always appear at the lens center.
                    for u, v in [(0.52, 0.72), (0.04, 0.09), (0.95, 0.88), (0.43, 0.36)]:
                        point = (bounds["x"] + u * bounds["width"], bounds["y"] + v * bounds["height"])
                        touch_gesture(page, [[point]])
                        ring = lens.bounding_box()
                        detail = lens.locator("img").bounding_box()
                        for axis, size, fraction in [("x", "width", u), ("y", "height", v)]:
                            self.assertAlmostEqual(ring[axis] + ring[size] / 2,
                                                   detail[axis] + detail[size] * fraction, delta=2)
                    button.tap()
                    expect(art).to_have_css("touch-action", "auto")
                self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                page.close()

    def test_viewer(self):
        browser = self.chromium("--use-angle=swiftshader", "--enable-unsafe-swiftshader")
        # Both quarter-turn gestures span an integral number of CSS pixels.
        for width, height in [(1360, 820), (390, 844)]:
            with self.subTest(width=width):
                phone = width < 500
                page = browser.new_page(
                    viewport={"width": width, "height": height},
                    has_touch=phone, reduced_motion="reduce" if phone else "no-preference",
                )
                try:
                    self.check_viewer(page, phone)
                finally:
                    page.close()

    def open_mountain(self, page):
        from playwright.sync_api import expect

        page.route("**/*", serve)
        page.goto(URL + "#mountains")
        page.evaluate("document.fonts.ready")
        page.evaluate("document.querySelector('.vista img').decode()")
        page.evaluate("document.getElementById('mountains').scrollIntoView({behavior:'instant'})")
        expect(page.locator(".model-launch, .model-example, #mountain-model")).to_have_count(0)
        expect(page.get_by_text("View in 3D")).to_have_count(0)
        return page.locator(".vista #model-canvas")

    def check_process_link(self, page, phone=False):
        from playwright.sync_api import expect

        link = page.locator('.prologue a[href="#how-it-works"]')
        expect(link).to_be_in_viewport()
        scroll = page.evaluate("scrollY")
        if phone:
            link.tap()
        else:
            link.click()
        page.wait_for_function("start => scrollY > start + 10", arg=scroll)
        expect(page.locator("#how-it-works .rule")).to_be_in_viewport()
        expect(page).to_have_url(URL + "#how-it-works")

    def check_viewer(self, page, phone):
        from PIL import Image, ImageChops
        from playwright.sync_api import expect

        models = []
        expected = urlsplit(URL + (MOBILE_TERRAIN if phone else TERRAIN)).path

        def track(request):
            path = urlsplit(request.url).path
            if path.endswith(".glb") or "/media/mountain-orbit" in path:
                models.append(path)

        page.on("request", track)
        # Each new pose must reach a depth-tested terrain draw. Merely
        # translating the still or drawing a background quad cannot pass.
        page.add_init_script("""(() => {
            document.addEventListener("mountain-camera", e => window.camera = e.detail.view, true);
            const gl = WebGL2RenderingContext.prototype, draw = gl.drawElements;
            gl.drawElements = function(mode, count, ...rest) {
                if (this.canvas.id === "model-canvas" && mode === this.TRIANGLES &&
                    count > 6 && this.isEnabled(this.DEPTH_TEST))
                    window.drawn = window.camera;
                return draw.call(this, mode, count, ...rest);
            };
        })()""")
        canvas = self.open_mountain(page)
        expect(canvas).to_have_attribute("data-ready", "true", timeout=30000)
        expect(canvas).to_be_in_viewport()
        expect(canvas).to_have_attribute("tabindex", "0")
        expect(canvas).to_have_accessible_name("Mountain in 3D")
        expect(canvas).to_have_attribute("data-offset", "0,0")
        expect(canvas).to_have_attribute("data-zoom", "1")
        self.assertEqual(models, [expected])
        scroll = page.evaluate("scrollY")
        box = page.locator(".vista").bounding_box()
        # Compare the ridge above the moving mist and away from text and focus rings.
        clip = {"x": box["x"] + box["width"] * .25, "y": box["y"] + box["height"] * .32,
                "width": box["width"] * .5, "height": box["height"] * .22}

        def frame(moving=False):
            if moving:
                page.wait_for_function("window.drawn === window.camera && !!window.camera")
                expect(canvas).to_have_attribute("data-settled", "", timeout=15000)
            page.evaluate("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
            return Image.open(BytesIO(page.screenshot(clip=clip))).convert("RGB")

        original = frame()

        def changed_pixels(view, reference=original):
            difference = ImageChops.difference(reference, view).convert("L")
            return sum(difference.histogram()[8:])

        # Start and end on the same side so the loop also checks the live
        # mesh against itself, away from the still used at the opening pose.
        views = []
        for quarter in range(1, 6):
            drag(page, box, phone, dx=90 / (180 if phone else 160))
            camera = page.evaluate("window.camera")
            self.assertAlmostEqual(math.remainder(camera["yaw"] - quarter * math.pi / 2, math.tau), 0)
            self.assertEqual(camera["pitch"], 0)
            self.assertEqual(camera["zoom"], 1)
            views.append(frame(moving=True))
        right, back, left, front, repeated = views
        threshold = original.width * original.height / 100
        for i, view in enumerate(views[:4]):
            for other in views[:i]:
                self.assertGreater(changed_pixels(view, other), threshold)
        self.assertGreater(changed_pixels(back, front.transpose(Image.Transpose.FLIP_LEFT_RIGHT)), threshold)
        self.assertLess(changed_pixels(repeated, right), changed_pixels(left, right) / 5)
        self.assertAlmostEqual(page.evaluate("scrollY"), scroll, delta=1)
        expect(canvas).not_to_have_attribute("data-offset", "0,0")
        canvas.focus()
        page.keyboard.press("Home")
        expect(canvas).to_have_attribute("data-offset", "0,0")
        self.assertEqual(page.evaluate("window.camera"), {"yaw": 0, "pitch": 0, "zoom": 1})
        self.assertLess(changed_pixels(frame()), changed_pixels(right) / 5)

        # Zoom alone must redraw the terrain without moving the page.
        x = box["x"] + box["width"] / 2
        y = box["y"] + box["height"] / 2
        if phone:
            gaps = [box["width"] * i / 12 for i in range(1, 5)]
            touch_gesture(page, [[(x - gap, y), (x + gap, y)] for gap in gaps])
        else:
            page.mouse.move(x, y)
            page.mouse.wheel(0, -120)
        expect(canvas).not_to_have_attribute("data-zoom", "1")
        zoom = page.evaluate("window.camera.zoom")
        self.assertGreater(zoom, 1)
        self.assertGreater(changed_pixels(frame(moving=True)), threshold)
        self.assertAlmostEqual(page.evaluate("scrollY"), scroll, delta=1)
        if phone:
            self.assertGreaterEqual(zoom, 2.5)
            self.assertEqual(page.evaluate("visualViewport.scale"), 1)

        drag(page, box, phone)
        drag(page, box, phone, dx=0, dy=.3)
        camera = page.evaluate("window.camera")
        self.assertGreater(camera["yaw"], 0)
        self.assertGreater(camera["pitch"], 0)
        self.assertEqual(camera["zoom"], zoom)
        self.assertAlmostEqual(page.evaluate("scrollY"), scroll, delta=1)
        if not phone:
            page.mouse.wheel(0, 120)
            page.wait_for_function("zoom => window.camera.zoom < zoom", arg=zoom)
            self.assertAlmostEqual(page.evaluate("window.camera.yaw"), camera["yaw"])
            self.assertAlmostEqual(page.evaluate("window.camera.pitch"), camera["pitch"])
        canvas.focus()
        page.keyboard.press("Home")
        expect(canvas).to_have_attribute("data-zoom", "1")
        expect(canvas).to_have_attribute("data-offset", "0,0")

        if not phone:
            page.keyboard.press("+")
            zoom = page.evaluate("window.camera.zoom")
            self.assertGreater(zoom, 1)
            page.keyboard.press("-")
            self.assertLess(page.evaluate("window.camera.zoom"), zoom)
            page.keyboard.press("+")
            page.keyboard.press("ArrowRight")
            self.assertGreater(page.evaluate("window.camera.yaw"), 0)
            page.keyboard.press("Escape")
            expect(canvas).to_have_attribute("data-offset", "0,0")
            expect(canvas).to_have_attribute("data-zoom", "1")
            page.keyboard.press("+")
            page.keyboard.press("ArrowUp")
            self.assertGreater(page.evaluate("window.camera.pitch"), 0)
            page.mouse.dblclick(x, y)
            expect(canvas).to_have_attribute("data-offset", "0,0")
            expect(canvas).to_have_attribute("data-zoom", "1")

            page.keyboard.press("End")
            self.assertAlmostEqual(page.evaluate("window.camera.yaw"), math.pi)
            self.assertLess(changed_pixels(frame(moving=True), back), changed_pixels(back) / 5)
            page.evaluate("scrollTo({top:0,behavior:'instant'})")
            expect(canvas).to_have_attribute("data-offset", "0,0")
            expect(canvas).to_have_attribute("inert", "")
            page.evaluate("document.getElementById('mountains').scrollIntoView({behavior:'instant'})")
            expect(canvas).not_to_have_attribute("inert", "")

        self.assertEqual(page.url, URL + "#mountains")
        self.assertAlmostEqual(page.evaluate("scrollY"), scroll, delta=1)
        self.check_process_link(page, phone)
        if phone:
            page.evaluate("document.getElementById('mountains').scrollIntoView({behavior:'instant'})")
            expect(canvas).to_have_attribute("data-ready", "true")
            drag(page, box, touch=True, dx=0, dy=-.3)
            page.wait_for_function("start => scrollY > start + 10", arg=scroll)
            expect(canvas).to_have_attribute("data-offset", "0,0")
            expect(canvas).to_have_attribute("data-zoom", "1")
        self.assertEqual(models, [expected])

    def test_keyboard_without_webgl(self):
        from playwright.sync_api import expect

        page = self.chromium("--disable-webgl").new_page(reduced_motion="reduce")
        canvas = self.open_mountain(page)
        expect(page.locator(".vista img")).to_be_in_viewport()
        expect(canvas).not_to_have_attribute("data-ready", "true")
        drag(page, page.locator(".vista").bounding_box(), touch=False)
        expect(canvas).to_have_attribute("data-offset", "0,0")
        link = page.locator('.prologue a[href="#how-it-works"]')
        link.press("Enter")
        expect(page.locator("#how-it-works .rule")).to_be_in_viewport()


if __name__ == "__main__":
    unittest.main()
