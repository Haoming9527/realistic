"""Navigation, installation, scene comparisons and input gestures in Chromium."""

import json
import re

from .gallery_fixtures import (
    BENCHMARKS, DATE, SCENES, URL, decoded_size, optimized_base, scene_fragment, serve,
)


class GalleryBrowserChecks:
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
