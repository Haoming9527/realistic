"""Exercise the on-demand mountain viewer using the local Pages files."""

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


def drag(page, box, touch):
    x = box["x"] + box["width"] / 2
    y = box["y"] + box["height"] / 2
    step = box["width"] / 10
    if touch:
        session = page.context.new_cdp_session(page)
        for i in range(4):
            session.send("Input.dispatchTouchEvent", {
                "type": "touchMove" if i else "touchStart",
                "touchPoints": [{"x": x + i * step, "y": y}],
            })
        session.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        session.detach()
    else:
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x + 3 * step, y, steps=3)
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

    def check_viewer(self, page, phone):
        from PIL import Image, ImageChops
        from playwright.sync_api import expect

        models = []

        def track(request):
            path = urlsplit(request.url).path
            if path.endswith(".glb"):
                models.append(path)

        page.on("request", track)
        page.route("**/*", serve)
        page.goto(URL + "#mountains")
        page.evaluate("document.fonts.ready")
        launch = page.locator(".model-launch")
        expect(launch).to_be_in_viewport()
        scroll = page.evaluate("scrollY")
        self.assertEqual(models, [])
        if phone:
            launch.tap()
        else:
            launch.click()
        dialog = page.locator("dialog#mountain-model:modal")
        expect(dialog).to_have_attribute("data-state", "ready", timeout=30000)
        canvas = dialog.locator("#model-canvas")
        expect(canvas).to_be_visible()
        self.assertTrue(canvas.evaluate("c => c.width > 0 && c.height > 0"))
        original = canvas.element_handle()
        self.assertEqual(models, [MODEL_PATH])
        box = canvas.bounding_box()

        def frame():
            # Exclude the sky gradient that also flips when the light moves.
            clip = {"x": box["x"] + box["width"] / 4, "y": box["y"] + box["height"] / 4,
                    "width": box["width"] / 2, "height": box["height"] / 2}
            pixels = page.screenshot(clip=clip, style=".model-sky { visibility: hidden }")
            return Image.open(BytesIO(pixels)).convert("RGB")

        expect(canvas).to_have_attribute("data-offset", "0,0")
        drag(page, box, phone)
        expect(canvas).not_to_have_attribute("data-offset", "0,0")
        dragged = frame()
        dialog.locator(".model-reset").click()
        expect(canvas).to_have_attribute("data-offset", "0,0")
        centered = frame()

        def check_change(image):
            difference = ImageChops.difference(centered, image).convert("L")
            self.assertGreater(sum(difference.histogram()[8:]), centered.width * centered.height / 100)

        check_change(dragged)
        if phone:
            dialog.locator(".model-back").tap()
        else:
            for selector in (".model-light", ".model-wire"):
                button = dialog.locator(selector)
                expect(button).to_have_attribute("aria-pressed", "false")
                button.click()
                expect(button).to_have_attribute("aria-pressed", "true")
                page.evaluate("new Promise(requestAnimationFrame)")
                check_change(frame())
                expect(canvas).to_have_attribute("data-offset", "0,0")
                button.click()
                expect(button).to_have_attribute("aria-pressed", "false")
            for key in ("ArrowRight", "ArrowUp"):
                previous = canvas.get_attribute("data-offset")
                canvas.press(key)
                expect(canvas).not_to_have_attribute("data-offset", previous)
            page.keyboard.press("Escape")
        expect(page.locator("#mountain-model")).to_be_hidden()
        expect(launch).to_be_focused()
        self.assertEqual(page.url, URL + "#mountains")
        self.assertAlmostEqual(page.evaluate("scrollY"), scroll, delta=1)

        page.evaluate("document.getElementById('how-it-works').scrollIntoView({behavior:'instant'})")
        inline = page.locator("#model-home #model-canvas")
        expect(inline).to_be_in_viewport()
        self.assertTrue(inline.evaluate("(canvas, original) => canvas === original", original))
        self.assertEqual(models, [MODEL_PATH])

    def test_keyboard_without_webgl(self):
        from playwright.sync_api import expect

        page = self.chromium("--disable-webgl").new_page(reduced_motion="reduce")
        page.route("**/*", serve)
        page.goto(URL + "#mountains")
        page.locator(".model-launch").press("Enter")
        dialog = page.locator("dialog#mountain-model:modal")
        expect(dialog).to_have_attribute("data-state", "error", timeout=15000)
        link = dialog.locator("a.model-download")
        expect(link).to_be_visible()
        self.assertEqual(urlsplit(link.evaluate("a => a.href")).path, MODEL_PATH)
        self.assertGreaterEqual(link.evaluate("a => a.tabIndex"), 0)
        link.focus()
        expect(link).to_be_focused()


if __name__ == "__main__":
    unittest.main()
