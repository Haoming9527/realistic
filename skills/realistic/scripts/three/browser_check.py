#!/usr/bin/env python3
"""Capture two or three views of a local static WebGL build in Chromium."""

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import statistics
import sys
from io import BytesIO
from pathlib import Path
from urllib.parse import unquote, urlsplit

ORIGIN = "https://scene.invalid"


def find_chrome(explicit=None):
    """Prefer an explicit executable, then installed browsers, then Playwright."""
    if explicit:
        return os.path.expanduser(explicit)
    for name in ("google-chrome", "chromium", "chromium-browser"):
        found = shutil.which(name)
        if found:
            return found
    if sys.platform == "win32":
        folders = ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")
        candidates = (
            Path(os.environ[key]) / "Google/Chrome/Application/chrome.exe"
            for key in folders if os.environ.get(key)
        )
    elif sys.platform == "darwin":
        candidates = (
            root / "Google Chrome.app/Contents/MacOS/Google Chrome"
            for root in (Path("/Applications"), Path.home() / "Applications")
        )
    else:
        return None
    return next((str(path) for path in candidates if path.is_file()), None)


# Observe the first submitted WebGL2 screen draw, then remove the draw hooks.
PROBE = """
(() => {
  const proto = WebGL2RenderingContext.prototype;
  // Read link status at capture time, after the application has submitted its frame.
  const link = proto.linkProgram, pending = new WeakMap();
  proto.linkProgram = function(program) {
    const result = link.call(this, program);
    if (!pending.has(this)) pending.set(this, new Set());
    pending.get(this).add(program);
    return result;
  };
  window.__sceneLinkErrors = gl => {
    const errors = [];
    for (const program of pending.get(gl) || []) {
      if (gl.isProgram(program) && !gl.getProgramParameter(program, gl.LINK_STATUS))
        errors.push((gl.getProgramInfoLog(program) || 'no program log').slice(0, 200));
    }
    pending.delete(gl);
    return errors;
  };
  const names = ['drawArrays','drawElements','drawArraysInstanced','drawElementsInstanced'];
  const original = names.map(k => proto[k]);
  const sources = new WeakMap(), flat = CanvasRenderingContext2D.prototype;
  const draw = flat.drawImage;
  function presented(gl) {
    window.__sceneGL = gl;
    window.__firstDraw = performance.now();
    names.forEach((k,j) => proto[k] = original[j]);
    flat.drawImage = draw;
  }
  // A renderer can accumulate samples from a detached WebGL canvas onto a visible canvas.
  flat.drawImage = function(source, ...args) {
    const result = draw.call(this, source, ...args);
    if (this.canvas.isConnected && sources.has(source)) presented(sources.get(source));
    return result;
  };
  names.forEach((name,i) => {
    proto[name] = function(...args) {
      const result = original[i].apply(this, args);
      if (!this.getParameter(this.DRAW_FRAMEBUFFER_BINDING)) {
        if (this.canvas.isConnected) presented(this);
        else sources.set(this.canvas, this);
      }
      return result;
    };
  });
})();
"""
STATS = """
() => {
  const gl = window.__sceneGL, ext = gl.getExtension('WEBGL_debug_renderer_info');
  return {
    renderer: ext && gl.getParameter(ext.UNMASKED_RENDERER_WEBGL),
    shader_errors: window.__sceneLinkErrors(gl),
    framebuffer: [gl.drawingBufferWidth, gl.drawingBufferHeight],
    first_draw_ms: Math.round(window.__firstDraw), lost: gl.isContextLost()
  };
}
"""
CADENCE = """
() => new Promise(resolve => {
  const stamps = [];
  const timer = setTimeout(() => resolve([]), 3000);
  requestAnimationFrame(function frame(t) {
    stamps.push(t);
    if (t - stamps[0] < 500) requestAnimationFrame(frame);
    else {
      clearTimeout(timer);
      resolve(stamps.slice(1).map((v,i) => v - stamps[i]));
    }
  });
})
"""


def local_asset(root, url):
    """Serve a static build from disk without binding a port or following escapes."""
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc != "scene.invalid":
        return None
    path = unquote(parsed.path).lstrip("/")
    if "\\" in path or "\0" in path or any(p.startswith(".") for p in path.split("/")):
        return None
    candidate = root / path
    try:
        if candidate.is_dir():
            candidate /= "index.html"
        if (
            candidate.is_relative_to(root)
            and candidate.resolve() == candidate
            and candidate.is_file()
        ):
            return candidate
    except (OSError, RuntimeError):
        pass
    return None


def classify_renderer(renderer):
    """Use device evidence. Masked strings and unfamiliar drivers stay unknown."""
    name = (renderer or "").casefold()
    if re.search(
        r"swiftshader|llvmpipe|softpipe|lavapipe|swrast|software|basic render|\bwarp\b",
        name,
    ):
        return "software"
    if re.search(r"\b(?:unknown|webkit webgl|generic|unavailable)\b", name):
        return "unknown"
    if re.search(
        r"\b(?:geforce|quadro|radeon|adreno|mali|powervr|nvidia\s+[a-z]+\d+"
        r"|apple (?:gpu|[am]\d+)|intel(?:\(r\))? (?:arc|iris|[u]?hd))\b",
        name,
    ):
        return "hardware"
    return "unknown"


def visit(page, action, options):
    if action.startswith("/"):
        page.goto(ORIGIN + action, wait_until="domcontentloaded")
        page.wait_for_function("!!window.__sceneGL")
    elif action.startswith("key:"):
        _, key, ms = action.split(":")
        page.keyboard.down(key)
        try:
            page.wait_for_timeout(int(ms))
        finally:
            page.keyboard.up(key)
    else:
        _, dx, dy = action.split(":")
        x, y = options.width / 2, options.height / 2
        page.mouse.move(x - int(dx) / 2, y - int(dy) / 2)
        page.mouse.down()
        page.mouse.move(x + int(dx) / 2, y + int(dy) / 2, steps=12)
        page.mouse.up()
    page.wait_for_timeout(options.settle)
    gl = page.evaluate(STATS)
    if gl["lost"] or not all(gl["framebuffer"]):
        raise ValueError("Lost or empty WebGL2 drawing buffer")
    gl["backend"] = classify_renderer(gl["renderer"])
    if options.gpu == "require" and gl["backend"] != "hardware":
        raise ValueError("No hardware renderer detected. Check the graphics driver.")
    return gl


def edge_fraction(gray):
    """Share of two-pixel neighbours with at least eight levels of contrast."""
    from PIL import ImageChops

    w, h = gray.size
    count = total = 0
    for x, y in ((2, 0), (0, 2)):
        a = gray.crop((0, 0, w - x, h - y))
        b = gray.crop((x, y, w, h))
        count += sum(ImageChops.difference(a, b).histogram()[8:])
        total += (w - x) * (h - y)
    return count / total


def capture(page, options, index, action, errors):
    from PIL import Image, ImageChops, ImageStat

    row = visit(page, action, options)
    name = f"view-{index}.png"
    for detail in row["shader_errors"]:
        errors.append(f"{name} WebGL shader link failed. {detail}")
    target = options.out / name
    raw = page.screenshot(path=target)
    image = Image.open(BytesIO(raw)).convert("RGB")
    gray = image.convert("L")
    hist = gray.histogram()
    row.update(
        action=action,
        file=name,
        sha256=hashlib.sha256(raw).hexdigest(),
        luma_sd=round(ImageStat.Stat(gray).stddev[0], 2),
        edge_fraction=round(edge_fraction(gray), 7),
        dark_fraction=round(sum(hist[:4]) / sum(hist), 4),
        bright_fraction=round(sum(hist[252:]) / sum(hist), 4),
    )
    if row["luma_sd"] < 1:
        errors.append(f"{name} is nearly uniform. Inspect the actual scene.")
    elif row["edge_fraction"] == 0:
        errors.append(
            f"{name} has no distinct edges. Check camera obstruction and focus."
        )
    if options.baseline:
        baseline = (options.baseline / name).read_bytes()
        prior = options.previous[index - 1]
        if hashlib.sha256(baseline).hexdigest() != prior["sha256"]:
            raise ValueError(f"Baseline {name} changed since capture")
        if gl_diff := [k for k in ("renderer", "framebuffer") if row[k] != prior[k]]:
            raise ValueError("Incompatible baseline " + ", ".join(gl_diff))
        ref = Image.open(BytesIO(baseline)).convert("RGB")
        if ref.size != image.size:
            raise ValueError("Different reference viewport")
        delta = ImageChops.difference(image, ref)
        change = statistics.mean(ImageStat.Stat(delta).mean) / 255
        row["mean_rgb_change"] = round(change, 6)
        if options.max_change is not None and change > options.max_change:
            errors.append(f"{name} exceeded the reference change limit")
    return row


def run(play, options, report):
    errors = report["errors"]

    def handle(route):
        path = local_asset(options.site, route.request.url)
        if path is None or route.request.method != "GET":
            target = route.request.url.split("?")[0]
            if target.startswith(ORIGIN + "/"):
                target = target[len(ORIGIN) :][:160]
            else:
                target = "external origin"
            errors.append(
                f"Missing or blocked {route.request.resource_type} at {target}"
            )
            return route.abort()
        # JavaScript module loading must not depend on the host MIME registry.
        if path.suffix.lower() in (".js", ".mjs"):
            return route.fulfill(path=path, content_type="text/javascript")
        route.fulfill(path=path)

    args = ["--enable-gpu"]
    if options.gpu == "software":
        args += ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
    elif options.gpu == "require" and sys.platform.startswith("linux"):
        args += ["--use-gl=angle", "--use-angle=gl"]
    browser = play.chromium.launch(
        executable_path=find_chrome(options.chrome), args=args, chromium_sandbox=True
    )
    try:
        report["browser"] = browser.version
        if options.baseline and options.previous_browser != browser.version:
            raise ValueError(
                f"Incompatible baseline browser version. Expected {options.previous_browser}, "
                f"received {browser.version}."
            )
        context = browser.new_context(
            viewport={"width": options.width, "height": options.height},
            device_scale_factor=1,
            service_workers="block",
            accept_downloads=False,
        )
        if not hasattr(context, "route_web_socket"):
            raise ValueError("Install Playwright 1.48 or later")
        context.route("**/*", handle)

        def block_socket(ws):
            errors.append("WebSocket blocked for offline capture")
            ws.close()

        context.route_web_socket("**/*", block_socket)
        page = context.new_page()
        page.set_default_timeout(12000)
        page.add_init_script(PROBE)
        page.on("pageerror", lambda err: errors.append(str(err)[:240]))
        page.on(
            "console",
            lambda msg: errors.append(msg.text[:240]) if msg.type == "error" else None,
        )
        for i, action in enumerate(options.view, 1):
            row = capture(page, options, i, action, errors)
            if any(row["sha256"] == prior["sha256"] for prior in report["views"]):
                errors.append(
                    f"{row['file']} repeats a previous view. Check the pose or controls."
                )
            report["views"].append(row)
            if errors:
                break
        if not errors:
            times = page.evaluate(CADENCE)
            if not times:
                raise ValueError("No animation callbacks on final view")
            report["raf_ms"] = {
                "samples": len(times),
                "median": round(statistics.median(times), 2),
                "p95": round(sorted(times)[math.ceil(0.95 * len(times)) - 1], 2),
            }
    finally:
        browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path, help="Dedicated static build directory")
    parser.add_argument(
        "out", type=Path, help="New private directory outside the build"
    )
    parser.add_argument(
        "--view",
        action="append",
        required=True,
        help="/path?pose=1, key:w:800 or drag:300:0",
    )
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument(
        "--settle", type=int, default=500, help="Milliseconds after each action"
    )
    parser.add_argument("--chrome", help="Chromium executable")
    parser.add_argument(
        "--gpu", choices=("auto", "require", "software"), default="auto"
    )
    parser.add_argument("--baseline", type=Path)
    parser.add_argument(
        "--max-change", type=float, help="Allowed mean RGB change from 0 to 1"
    )
    args = parser.parse_args()
    args.site = args.site.resolve()
    if not args.site.is_dir() or args.out.resolve().is_relative_to(args.site):
        parser.error("Use a static site directory and a separate capture directory")
    if not (2 <= len(args.view) <= 3 and args.view[0].startswith("/")):
        parser.error(
            "Supply two or three --view entries starting with a site-relative URL"
        )
    for action in args.view:
        if action.startswith("/") and not action.startswith("//"):
            continue
        if re.fullmatch(r"key:[a-zA-Z0-9]+:[1-9][0-9]{0,3}", action):
            continue
        if re.fullmatch(r"drag:-?[0-9]{1,4}:-?[0-9]{1,4}", action):
            continue
        parser.error("Expected /path, key:w:800 or drag:300:0")
    if not (
        0 <= args.settle <= 30000
        and 64 <= args.width <= 4096
        and 64 <= args.height <= 4096
    ):
        parser.error("Invalid viewport or settle delay")
    if args.max_change is not None and not (
        args.baseline and 0 <= args.max_change <= 1
    ):
        parser.error("--max-change needs --baseline and a fraction between 0 and 1")
    try:
        import PIL.Image  # noqa: F401
        from playwright.sync_api import Error, sync_playwright
    except ImportError:
        parser.error("Install playwright>=1.48 and pillow, then install Chromium")
    os.umask(0o077)
    try:
        if args.baseline:
            old = json.loads((args.baseline / "report.json").read_text(encoding="utf-8"))
            if (
                not old["passed"]
                or [v["action"] for v in old["views"]] != args.view
                or old["viewport"] != [args.width, args.height]
                or old["settle_ms"] != args.settle
            ):
                parser.error(
                    "Baseline must have passed with the same actions, delay and viewport"
                )
            args.previous_browser = old["browser"]
            args.previous = old["views"]
            for view in args.previous:
                if not {"renderer", "framebuffer", "sha256"}.issubset(view):
                    parser.error("Baseline report lacks WebGL or image data")
        args.out.mkdir(parents=True, exist_ok=False)
    except (OSError, ValueError, KeyError, TypeError) as e:
        parser.error(str(e))
    report = {
        "viewport": [args.width, args.height],
        "settle_ms": args.settle,
        "errors": [],
        "views": [],
    }
    try:
        with sync_playwright() as play:
            run(play, args, report)
    except (Error, OSError, ValueError) as e:
        report["errors"].append(str(e).partition("\n")[0][:250])
        report["errors"].append(
            "Check Chromium launch permissions, local assets and WebGL2 screen draws."
        )
    report["passed"] = not report["errors"]
    data = json.dumps(report, indent=2)
    (args.out / "report.json").write_text(data + "\n", encoding="utf-8")
    print(data)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
