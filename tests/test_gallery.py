"""Exercise the GitHub Pages comparison gallery with the local deployment files."""

import hashlib
import json
import os
import shutil
import unittest
from pathlib import Path
from urllib.parse import urlsplit

SITE = Path(__file__).resolve().parents[1] / "docs"
URL = "https://example.invalid/realistic/"


def serve(route):
    if not route.request.url.startswith(URL):
        return route.abort()
    file = SITE / urlsplit(route.request.url).path.removeprefix("/realistic/")
    if file.is_dir():
        file /= "index.html"
    if file.resolve().is_relative_to(SITE) and file.is_file():
        return route.fulfill(path=file)
    return route.fulfill(status=404)


@unittest.skipUnless(
    os.getenv("REALISTIC_BROWSER_TEST"), "Set REALISTIC_BROWSER_TEST for Chromium"
)
class Gallery(unittest.TestCase):
    def test_comparisons(self):
        from playwright.sync_api import sync_playwright

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                executable_path=shutil.which("google-chrome")
                or shutil.which("chromium")
            )
            for width in (375, 1440):
                with self.subTest(width=width):
                    self.check_viewport(browser, width)
            browser.close()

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
        page.goto(URL + "#studio")

        def check(scene):
            page.wait_for_selector(f'[data-scene="{scene}"][aria-pressed="true"]')
            page.wait_for_function(
                "!document.querySelector('#pair').hasAttribute('aria-busy')"
            )
            page.evaluate(
                "Promise.all([...document.querySelectorAll('#frames img')].map(i=>i.decode()))"
            )
            files = page.locator("#frames img").evaluate_all("imgs=>imgs.map(i=>i.src)")
            self.assertEqual(
                files,
                page.locator(".downloads a").evaluate_all(
                    "a=>a.slice(0,2).map(x=>x.href)"
                ),
            )
            engine = "blender" if scene == "demo" else "threejs"
            label = "station" if scene == "demo" else scene
            if scene in ("hangar", "pier"):
                label += "-v2"
            record = f"benchmarks/{engine}/2026-12-25-{label}"
            self.assertEqual(
                page.locator(".protocol > a").get_attribute("href"),
                "https://github.com/Haoming9527/realistic/tree/main/" + record,
            )
            folder = SITE.parent / record
            text = (folder / "prompt.txt").read_text().strip()
            self.assertEqual(page.locator("#shared").inner_text(), text)
            self.assertEqual(
                page.locator("#test-type").inner_text().upper(), "GPT-6.3 ASTRA LOW"
            )
            for side, url in zip(("without-realistic", "with-realistic"), files):
                image = SITE / url.removeprefix(URL)
                if scene == "demo":
                    item = json.loads((folder / side / "input.json").read_text())
                    self.assertEqual(item["input"][0]["text"], text)
                    self.assertEqual(
                        image.read_bytes(),
                        next((folder / side).glob("*.png")).read_bytes(),
                    )
                else:
                    item = json.loads((folder / "run.json").read_text())
                    self.assertEqual(item["prompt"], text)
                    arm = item["runs"][side]
                    expected_hash = arm["webp_sha256"]
                    self.assertEqual(
                        hashlib.sha256(image.read_bytes()).hexdigest(), expected_hash
                    )
                    self.assertEqual(
                        arm["inputs"],
                        ["text"] if side == "without-realistic" else ["text", "skill"],
                    )
                self.assertEqual(
                    (item["model"], item["effort"]), ("gpt-6.3-astra", "low")
                )
                if scene == "hangar":
                    branch = side.removesuffix("-realistic")
                    root = SITE / "threejs" / "hangar-v2" / branch
                    fileset = arm["site_sha256"]
                    self.assertIn("index.html", fileset)
                    self.assertIn("LICENSE", fileset)
                    for name, digest in fileset.items():
                        asset = (root / name).resolve()
                        self.assertTrue(asset.is_relative_to(root))
                        self.assertEqual(
                            hashlib.sha256(asset.read_bytes()).hexdigest(), digest
                        )
            self.assertEqual(page.locator(".models").is_visible(), scene == "hangar")
            if scene == "hangar":
                links = page.locator(".models a").evaluate_all("a=>a.map(i=>i.href)")
                self.assertEqual(
                    links,
                    [
                        URL + "threejs/hangar-v2/" + side + "/"
                        for side in ("without", "with")
                    ],
                )
            self.assertEqual(page.locator("#logs").is_visible(), scene == "demo")
            self.assertEqual(page.locator("#reveal").count(), 1)
            self.assertEqual(
                page.locator(".protocol p").all_text_contents(),
                ["Same prompt, model and effort. Only the right side used Realistic."],
            )
            self.assertEqual(page.evaluate("document.body.scrollWidth"), width)

        check("studio")
        scenes = page.locator("[data-scene]").evaluate_all(
            "tabs => tabs.map(t=>t.dataset.scene)"
        )
        self.assertEqual(len(scenes), len(set(scenes)))
        self.assertEqual(scenes, ["demo", "hangar", "studio", "pier"])
        for scene in [id for id in scenes if id != "studio"]:
            page.locator(f'[data-scene="{scene}"]').click()
            check(scene)
        page.go_back()
        check("hangar")
        page.go_forward()
        check(scenes[-1])
        page.reload()
        check(scenes[-1])
        page.locator("#frames").scroll_into_view_if_needed()
        rect = page.locator("#frames").bounding_box()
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

        def touch(kind, fraction=None):
            points = []
            if fraction is not None:
                points.append(
                    {
                        "x": rect["x"] + rect["width"] * fraction,
                        "y": rect["y"] + rect["height"] / 4,
                    }
                )
            session.send(
                "Input.dispatchTouchEvent", {"type": kind, "touchPoints": points}
            )

        touch("touchStart", 0.15)
        for i in range(2, 10):
            touch("touchMove", i / 10)
        touch("touchEnd")
        self.assertAlmostEqual(int(page.locator("#reveal").input_value()), 10, delta=2)
        for value in ("100", "0"):
            page.locator(f'[data-position="{value}"]').tap()
            self.assertEqual(page.locator("#reveal").input_value(), value)
        session.detach()
