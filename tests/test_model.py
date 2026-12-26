"""Exercise the inline mountain view using the local Pages files."""

import json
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


MODEL_PATH = urlsplit(URL + "media/mountain.glb").path


class MountainAsset(unittest.TestCase):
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


def drag(page, box, touch, vertical=False):
    x = box["x"] + box["width"] / 2
    y = box["y"] + box["height"] / 2
    dx = 0 if vertical else box["width"] / 10
    dy = -box["height"] / 10 if vertical else 0
    if touch:
        touch_gesture(page, [[(x + i * dx, y + i * dy)] for i in range(4)])
    else:
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x + 3 * dx, y + 3 * dy, steps=3)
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

    def test_viewer(self):
        browser = self.chromium("--use-angle=swiftshader", "--enable-unsafe-swiftshader")
        for width, height in [(1366, 820), (390, 844)]:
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

        def track(request):
            path = urlsplit(request.url).path
            if path.endswith(".glb"):
                models.append(path)

        page.on("request", track)
        # Verify a drag draws the exported geometry, even when a translated
        # copy of the still could pass the image difference check.
        page.add_init_script("""(() => {
            window.triangles = 0;
            const gl = WebGL2RenderingContext.prototype, draw = gl.drawElements;
            gl.drawElements = function(mode, count, ...rest) {
                if (this.canvas.id === "model-canvas" && mode === this.TRIANGLES && count > 6)
                    window.triangles += count / 3;
                return draw.call(this, mode, count, ...rest);
            };
        })()""")
        canvas = self.open_mountain(page)
        expect(canvas).to_have_attribute("data-ready", "true", timeout=30000)
        expect(canvas).to_be_in_viewport()
        expect(canvas).to_have_attribute("data-offset", "0,0")
        expect(canvas).to_have_attribute("data-zoom", "1")
        self.assertEqual(models, [MODEL_PATH])
        scroll = page.evaluate("scrollY")
        box = page.locator(".vista").bounding_box()
        # Compare the ridge above the moving mist and away from text and focus rings.
        clip = {"x": box["x"] + box["width"] * .25, "y": box["y"] + box["height"] * .32,
                "width": box["width"] * .5, "height": box["height"] * .22}

        def frame():
            page.evaluate("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
            return Image.open(BytesIO(page.screenshot(clip=clip))).convert("RGB")

        original = frame()

        def changed_pixels():
            difference = ImageChops.difference(original, frame()).convert("L")
            return sum(difference.histogram()[8:])

        canvas.evaluate("""c => c.addEventListener('mountain-camera', e => window.camera = e.detail)""")
        drag(page, box, phone)
        expect(canvas).not_to_have_attribute("data-offset", "0,0")
        camera = page.evaluate("window.camera")
        self.assertLess(camera["x"], 0)
        self.assertEqual(camera["y"], 0)
        self.assertEqual(camera["zoom"], 1)
        self.assertAlmostEqual(page.evaluate("scrollY"), scroll, delta=1)
        changed = changed_pixels()
        self.assertGreater(changed, original.width * original.height / 100)
        self.assertGreaterEqual(page.evaluate("window.triangles"), 192_203)
        canvas.focus()
        page.keyboard.press("Home")
        expect(canvas).to_have_attribute("data-offset", "0,0")
        self.assertEqual(page.evaluate("window.camera.view"), {"eye": [0, 0], "zoom": 1, "pan": 0, "lift": 0})
        self.assertLess(changed_pixels(), changed / 5)

        # Zoom alone must redraw the terrain without moving the page.
        x = box["x"] + box["width"] / 2
        y = box["y"] + box["height"] / 2
        triangles = page.evaluate("window.triangles")
        if phone:
            gaps = [box["width"] * i / 12 for i in range(1, 5)]
            touch_gesture(page, [[(x - gap, y), (x + gap, y)] for gap in gaps])
        else:
            page.mouse.move(x, y)
            page.mouse.wheel(0, -120)
        expect(canvas).not_to_have_attribute("data-zoom", "1")
        zoom = page.evaluate("window.camera.zoom")
        self.assertGreater(zoom, 1)
        self.assertGreater(changed_pixels(), original.width * original.height / 100)
        self.assertGreater(page.evaluate("window.triangles"), triangles)
        self.assertAlmostEqual(page.evaluate("scrollY"), scroll, delta=1)
        if phone:
            self.assertGreaterEqual(zoom, 2.5)
            self.assertEqual(page.evaluate("visualViewport.scale"), 1)

        drag(page, box, phone)
        drag(page, box, phone, vertical=True)
        camera = page.evaluate("window.camera")
        self.assertLess(camera["x"], 0)
        self.assertLess(camera["y"], 0)
        self.assertEqual(camera["zoom"], zoom)
        self.assertAlmostEqual(page.evaluate("scrollY"), scroll, delta=1)
        if not phone:
            page.mouse.wheel(0, 120)
            page.wait_for_function("zoom => window.camera.zoom < zoom", arg=zoom)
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
            expect(canvas).not_to_have_attribute("data-offset", "0,0")
            page.keyboard.press("Escape")
            expect(canvas).to_have_attribute("data-offset", "0,0")
            expect(canvas).to_have_attribute("data-zoom", "1")
            page.keyboard.press("+")
            page.keyboard.press("ArrowUp")
            expect(canvas).not_to_have_attribute("data-offset", "0,0")
            page.mouse.dblclick(x, y)
            expect(canvas).to_have_attribute("data-offset", "0,0")
            expect(canvas).to_have_attribute("data-zoom", "1")

            page.keyboard.press("End")
            expect(canvas).to_have_attribute("data-offset", "1,0")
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
            drag(page, box, touch=True, vertical=True)
            page.wait_for_function("start => scrollY > start + 10", arg=scroll)
            expect(canvas).to_have_attribute("data-offset", "0,0")
            expect(canvas).to_have_attribute("data-zoom", "1")
        self.assertEqual(models, [MODEL_PATH])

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
