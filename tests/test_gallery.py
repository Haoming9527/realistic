"""Exercise the GitHub Pages comparison gallery with the local deployment files."""

import hashlib
import json
import os
import re
import runpy
import unittest
from pathlib import Path
from urllib.parse import urlsplit

SITE = Path(__file__).resolve().parents[1] / "web"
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


class PublishedBenchmarks(unittest.TestCase):
    def test_only_gallery_runs_are_published(self):
        script = (SITE / "page.js").read_text(encoding="utf-8")
        records = set(re.findall(r'record: "([^"]+)"', script))
        self.assertEqual(len(records), 4)
        directory = SITE.parent / "benchmarks"
        for filename in ("prompt.txt", "run.json"):
            paths = directory.glob(f"*/*/{filename}")
            self.assertEqual(
                {p.parent.relative_to(directory).as_posix() for p in paths}, records
            )
        html = (SITE / "index.html").read_text(encoding="utf-8")
        images = set(re.findall(r'media/gallery/[\w./-]+\.webp', script + html))
        self.assertEqual(
            {p.relative_to(SITE).as_posix() for p in (SITE / "media/gallery").rglob("*.webp")},
            images,
        )


@unittest.skipUnless(os.getenv("REALISTIC_BROWSER_TEST"), "Set REALISTIC_BROWSER_TEST for Chromium")
class Gallery(unittest.TestCase):
    def test_comparisons(self):
        from playwright.sync_api import sync_playwright

        helper = SITE.parent / "skills/realistic/scripts/three/browser_check.py"
        find_chrome = runpy.run_path(str(helper))["find_chrome"]
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                executable_path=find_chrome(os.getenv("REALISTIC_CHROME"))
            )
            for width in (375, 1440):
                with self.subTest(width=width):
                    self.check_viewport(browser, width)
            self.check_install_links(browser)
            self.check_scroll(browser)
            browser.close()

    def check_install_links(self, browser):
        for width, motion in [(320, "reduce"), (390, "no-preference"), (1440, "no-preference")]:
            page = browser.new_page(viewport={"width": width, "height": 844}, reduced_motion=motion)
            page.set_default_timeout(5000)
            page.route("**/*", serve)
            page.goto(URL)
            page.evaluate("document.fonts.ready")
            link = page.get_by_role("link", name="GitHub", exact=True)
            self.assertEqual(link.get_attribute("href"), "https://github.com/Haoming9527/realistic")
            self.assertTrue(link.locator("svg").is_visible())
            self.assertLessEqual(page.locator("header .brand").bounding_box()["x"] +
                                 page.locator("header .brand").bounding_box()["width"],
                                 page.locator("header nav").bounding_box()["x"])
            for selector in ("header", ".demo .rule"):
                button = page.locator(selector + ' a[href="#install"]')
                button.scroll_into_view_if_needed()
                page.evaluate("""() => {
                  window.steps = [];
                  window.onscroll = () => steps.push(scrollY);
                }""")
                button.click()
                page.wait_for_function("""() => location.hash === '#install' &&
                    document.activeElement.id === 'install' &&
                    document.querySelector('#tab-agent').getBoundingClientRect().bottom <= innerHeight &&
                    (Math.abs(document.querySelector('#install').getBoundingClientRect().top) < 2 ||
                     innerHeight + scrollY >= document.documentElement.scrollHeight - 1)""")
                if motion == "no-preference":
                    self.assertGreater(page.evaluate("steps.length"), 1)
                page.go_back()
                self.assertEqual(page.url, URL)
            page.close()

    def check_scroll(self, browser):
        install_command = "npx skills add Haoming9527/realistic"
        for width, height in [(390, 844), (1366, 820)]:
            page = browser.new_page(viewport={"width": width, "height": height})
            page.set_default_timeout(4000)
            page.route("**/*", serve)
            page.goto(URL)
            page.wait_for_selector("html.travel.chapters")
            page.evaluate("navigator.clipboard.writeText = async text => { window.lastCopy = text }")
            self.assertEqual(page.locator(".prologue .eyebrow").text_content().strip(), "Made with Realistic")
            quick = page.locator(".intro .quick")
            self.assertEqual(page.locator(".intro p").count(), 0)
            rect = quick.bounding_box()
            self.assertGreaterEqual(rect["x"], 0)
            self.assertLessEqual(rect["x"] + rect["width"], width)
            self.assertLessEqual(rect["y"] + rect["height"], height)
            quick.click()
            self.assertEqual(page.evaluate("window.lastCopy"), install_command)
            # Evaluate the painted opening at fixed positions in both directions.
            # Resize recalculates from the exact scroll offset without wheel easing.
            page.evaluate("document.querySelector('.vista img').decode()")
            samples = page.evaluate("""() => {
              const img = document.querySelector('.vista img');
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
                  Math.max(0,x+.284*s)-box.left, box.right-Math.min(innerWidth,x+.710*s),
                  Math.max(0,y+.213*s)-box.top, box.bottom-Math.min(innerHeight,y+.757*s));
                results.push([img.currentSrc, getComputedStyle(img.parentElement).opacity,
                  box.x+box.width*1022.5/1920,box.y+box.height*574/1460,box.width,coverage,
                  Number(getComputedStyle(img).opacity),
                  Math.abs(box.x+box.width*1022.5/1920 - (x+s*670/1254)),
                  Math.abs(box.y+box.height*573.5/1460 - (y+s*670/1254))]);
              }
              return results;
            }""")
            self.assertEqual(len({s[0] for s in samples}), 1)
            self.assertTrue(all(s[1] == "1" and s[5] >= -1 for s in samples))
            self.assertEqual(samples[0][6], 0)
            self.assertEqual(samples[5][6], 1)
            for s in samples:
                if s[6] < 1:
                    self.assertLess(max(s[7:]), 1)
            for i in range(40):
                self.assertEqual(samples[i], samples[-i - 1])
                self.assertGreaterEqual(samples[i + 1][4], samples[i][4] - 0.1)
                self.assertLess(abs(samples[i + 1][3] - samples[i][3]), height * 0.05)
                self.assertLess(abs(samples[i + 1][2] - samples[i][2]), width * 0.05)
            page.mouse.wheel(0, int(1.45 * height))
            page.wait_for_function("document.querySelector('.vista').style.clipPath === 'none'")
            page.locator(".prologue .pill").click()
            for anchor in ("pier", "demo", "hangar", "iss", "orbit", "studio", "hangar", "demo", "pier"):
                scene = "iss" if anchor in ("orbit", "studio") else anchor
                page.evaluate("id => document.getElementById(id).scrollIntoView()", anchor)
                page.wait_for_selector(f'[data-scene="{scene}"][aria-pressed="true"]')
                page.wait_for_function("!document.querySelector('#pair').hasAttribute('aria-busy')")
                rect = page.locator(".demo").bounding_box()
                self.assertGreaterEqual(rect["y"], -1)
                self.assertLessEqual(rect["y"] + rect["height"], height + 1)
            page.locator(".demo .rule a").click()
            page.evaluate("""() => {
              navigator.clipboard.writeText = async text => { window.lastCopy = text }
            }""")
            tabs = page.get_by_role("tab")
            self.assertEqual(
                tabs.all_text_contents(), ["Your agent", "Skills", "Codex", "Claude plugin"]
            )
            self.assertEqual(page.locator('[role="tabpanel"]').count(), 4)
            for method in ("agent", "skills", "codex", "claude"):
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
            page.locator("#tab-agent").press("ArrowRight")
            self.assertTrue(page.locator("#tab-skills:focus-visible").is_visible())
            command = page.locator("#command")
            copy = page.locator("#via-skills button")
            copy.click()
            page.wait_for_selector("#notice")
            self.assertEqual(page.locator("#notice").inner_text(), "Install instructions copied")
            self.assertEqual(command.inner_text(), install_command)
            if width < 500:
                page.evaluate("document.fonts.ready")
                for phone in (320, 360, 375, 390, 393, 412, 430):
                    with self.subTest(phone=phone):
                        page.set_viewport_size({"width": phone, "height": height})
                        page.evaluate("window.lastCopy = null")
                        copy.click()
                        self.assertEqual(page.evaluate("window.lastCopy"), install_command)
                        boxes = [tab.bounding_box() for tab in tabs.all()]
                        self.assertEqual(len(boxes), 4)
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
            files = page.locator("#frames img").evaluate_all("imgs=>imgs.map(i=>i.src)")
            self.assertEqual(len(files), 2)
            self.assertEqual(page.locator(".extra > *").count(), 1)
            self.assertTrue(page.get_by_role("link", name="Benchmark details", exact=True).is_visible())
            engine = {"demo": "blender", "iss": "godot", "hangar": "unreal"}.get(scene, "threejs")
            expected_label = {"blender": "Blender", "godot": "Godot 4.5", "threejs": "Three.js", "unreal": "Unreal Engine"}
            self.assertEqual(page.locator("#engine").text_content(), expected_label[engine])
            label = {"demo": "station", "hangar": "night-shift", "pier": "pier-v2"}.get(scene, scene)
            record = f"benchmarks/{engine}/2026-12-25-{label}"
            self.assertEqual(
                page.locator(".extra > a").get_attribute("href"),
                "https://github.com/Haoming9527/realistic/tree/main/" + record,
            )
            folder = SITE.parent / record
            text = (folder / "prompt.txt").read_text(encoding="utf-8").strip()
            self.assertEqual(page.locator("#shared").inner_text(), text)
            if scene in ("hangar", "iss"):
                if scene == "hangar":
                    self.assertEqual(page.locator("#pair-title").text_content(), "Night Shift")
                    self.assertIn("Boeing 747-400", text)
                    self.assertIn("direct 1280 × 720 capture of the native 3D viewport", text)
                else:
                    self.assertEqual(page.locator("#pair-title").text_content(), "ISS")
                    self.assertIn("International Space Station", text)
                    self.assertIn("International Space Station", page.locator("#status").text_content())
                path = f"media/gallery/{label}/"
                self.assertEqual(files, [URL + path + name for name in ("without.webp", "with.webp")])
                self.assertEqual(
                    page.locator(f'[data-scene="{scene}"] img').get_attribute("src"),
                    path + "thumb.webp",
                )
            self.assertEqual(page.locator("#test-type").inner_text().upper(), "GPT-6.3 ASTRA LOW")
            for side, url in zip(("without-realistic", "with-realistic"), files):
                image = SITE / url.removeprefix(URL)
                if scene == "demo":
                    item = json.loads((folder / side / "input.json").read_text(encoding="utf-8"))
                    self.assertEqual(item["input"][0]["text"], text)
                    self.assertEqual(
                        image.read_bytes(),
                        next((folder / side).glob("*.png")).read_bytes(),
                    )
                else:
                    item = json.loads((folder / "run.json").read_text(encoding="utf-8"))
                    self.assertEqual(item["prompt"], text)
                    arm = item["runs"][side]
                    expected_hash = arm["webp_sha256"]
                    self.assertEqual(hashlib.sha256(image.read_bytes()).hexdigest(), expected_hash)
                    self.assertEqual(
                        arm["inputs"],
                        ["text"] if side == "without-realistic" else ["text", "skill"],
                    )
                self.assertEqual((item["model"], item["effort"]), ("gpt-6.3-astra", "low"))
            self.assertEqual(page.locator(".models").count(), 0)
            self.assertEqual(page.locator('a[href*="/releases/"]').count(), 0)
            release = "https://github.com/Haoming9527/realistic/releases/download/logs-v1/logs.zip"
            self.assertIn(release, (folder / "README.md").read_text(encoding="utf-8"))
            self.assertEqual(page.locator("#reveal").count(), 1)
            self.assertEqual(page.evaluate("document.body.scrollWidth"), width)

        check("iss")  # Old #orbit links open the ISS comparison.
        scenes = page.locator("[data-scene]").evaluate_all("tabs => tabs.map(t=>t.dataset.scene)")
        self.assertEqual(len(scenes), len(set(scenes)))
        self.assertEqual(scenes, ["pier", "demo", "hangar", "iss"])
        for scene in scenes:
            page.locator(f'[data-scene="{scene}"]').click()
            self.assertEqual(page.url, URL + "#" + scene)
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
            session.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": points})

        touch("touchStart", 0.15)
        for i in range(2, 10):
            touch("touchMove", i / 10)
        touch("touchEnd")
        self.assertAlmostEqual(int(page.locator("#reveal").input_value()), 10, delta=2)
        for value in ("100", "0"):
            page.locator(f'[data-position="{value}"]').tap()
            self.assertEqual(page.locator("#reveal").input_value(), value)
        session.detach()
