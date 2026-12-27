"""Offline boundaries plus an opt-in, real Chromium regression test."""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

if __package__:
    from . import three_runtime
else:
    import three_runtime

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "skills/realistic/scripts/three/browser_check.py"
)
spec = importlib.util.spec_from_file_location("browser_check", SCRIPT)
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
PAGE = """<!doctype html>
<style>*{margin:0}</style><canvas width=256 height=128></canvas>
<script>
const gl=document.querySelector('canvas').getContext('webgl2');
const program=gl.createProgram();
function add(type,text){
  const shader=gl.createShader(type);
  gl.shaderSource(shader,text);
  gl.compileShader(shader);
  gl.attachShader(program,shader);
}
add(gl.VERTEX_SHADER,'#version 300 es\\nvoid main(){gl_Position=vec4(vec2(gl_VertexID==1?1.:-1.,gl_VertexID==2?1.:-1.),0.,1.);}');
add(gl.FRAGMENT_SHADER,'#version 300 es\\nprecision mediump float; out vec4 color; void main(){color=vec4(1.,1.,1.,1.);}');
gl.linkProgram(program);
gl.useProgram(program);
gl.clearColor(location.search ? .6 : .1,0,0,1);
gl.clear(gl.COLOR_BUFFER_BIT);
gl.drawArrays(gl.TRIANGLES,0,3);
</script>"""


class BrowserCheck(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.site = self.root / "site"
        self.site.mkdir()
        self.entry = self.site / "index.html"
        self.entry.write_text(PAGE)

    def test_missing_three_dependency(self):
        library = self.site / "lib"
        with patch.object(three_runtime, "THREE", self.root / "missing"):
            with self.assertRaisesRegex(FileNotFoundError, "npm ci --ignore-scripts"):
                three_runtime.stage_three(library)
        self.assertFalse(library.exists())

    def test_isolated_origin(self):
        (self.root / "private").write_text("private")
        (self.site / ".env").touch()
        self.assertEqual(
            check.local_asset(self.site, check.ORIGIN + "/?pose=2"), self.entry
        )
        for path in ["/.env", "/%2eenv", "/%2e%2e/private", "/bad%00", "/..%5Cprivate"]:
            with self.subTest(path=path):
                self.assertIsNone(check.local_asset(self.site, check.ORIGIN + path))
        for url in [
            "https://elsewhere.invalid/",
            check.ORIGIN + ".example/",
            "http://scene.invalid/index.html",
        ]:
            self.assertIsNone(check.local_asset(self.site, url))

    @patch.object(shutil, "which", return_value=None)
    def test_browser_discovery(self, which):
        # Simulate desktop installations without requiring a browser or display.
        self.assertEqual(check.find_chrome("chosen browser"), "chosen browser")
        which.assert_not_called()
        with patch.object(sys, "platform", "win32"), patch.dict(
            os.environ, {"PROGRAMFILES": str(self.root / "Program Files")}, clear=True
        ):
            self.assertIsNone(check.find_chrome())
            chrome = self.root / "Program Files/Google/Chrome/Application/chrome.exe"
            chrome.parent.mkdir(parents=True)
            chrome.touch()
            self.assertEqual(check.find_chrome(), str(chrome))
        with patch.object(sys, "platform", "darwin"), patch.object(
            Path, "home", return_value=self.root
        ), patch.object(Path, "is_file", new=lambda path: path.is_relative_to(self.root)):
            chrome = self.root / "Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
            self.assertEqual(check.find_chrome(), str(chrome))
        which.side_effect = lambda name: "/browser" if name == "chromium-browser" else None
        self.assertEqual(check.find_chrome(), "/browser")

    def test_portable_module_route_and_native_defaults(self):
        play = Mock()
        browser = play.chromium.launch.return_value
        browser.new_context.return_value.new_page.side_effect = ValueError("stop before drawing")
        options = Mock(site=self.site, gpu="auto", chrome="chosen", baseline=None)
        with self.assertRaisesRegex(ValueError, "stop before drawing"):
            check.run(play, options, {"errors": []})
        self.assertEqual(play.chromium.launch.call_args.kwargs["args"], ["--enable-gpu"])
        handler = browser.new_context.return_value.route.call_args.args[1]
        for filename in ("entry.js", "helper.mjs"):
            path = self.site / filename
            path.touch()
            route = Mock()
            route.request.url = check.ORIGIN + "/" + filename
            route.request.method = "GET"
            handler(route)
            route.fulfill.assert_called_once_with(path=path, content_type="text/javascript")

    def test_hardware_requires_an_identified_device(self):
        page = Mock()
        options = Mock(gpu="require", settle=0)
        for renderer, backend in (
            (None, "unknown"),
            ("Unknown", "unknown"),
            ("WebKit WebGL", "unknown"),
            ("ANGLE (Mesa, lavapipe)", "software"),
            ("ANGLE (NVIDIA, llvmpipe)", "software"),
            ("Microsoft Basic Render Driver", "software"),
            ("ANGLE (NVIDIA Corporation, NVIDIA GB10/PCIe, OpenGL 4.5.0)", "hardware"),
            ("ANGLE (Apple, ANGLE Metal Renderer: Apple M2 Pro)", "hardware"),
        ):
            with self.subTest(renderer=renderer):
                page.evaluate.return_value = {
                    "renderer": renderer,
                    "framebuffer": [256, 128],
                    "lost": False,
                }
                self.assertEqual(check.classify_renderer(renderer), backend)
                if backend == "hardware":
                    self.assertEqual(
                        check.visit(page, "/", options)["backend"], backend
                    )
                else:
                    with self.assertRaisesRegex(ValueError, "hardware"):
                        check.visit(page, "/", options)

    def test_symlink(self):
        try:
            (self.site / "file").symlink_to(self.entry)
        except OSError:
            self.skipTest("Symlinks unavailable")
        self.assertIsNone(check.local_asset(self.site, check.ORIGIN + "/file"))

    def run_cli(self, out, *args, code=2):
        p = subprocess.run(
            [sys.executable, SCRIPT, self.site, self.root / out, *args],
            check=False,
            capture_output=True,
            text=True,
            timeout=40,
        )
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        if code != 2:
            report = json.loads(p.stdout)
            self.assertEqual(
                report, json.loads((self.root / out / "report.json").read_text())
            )
            self.assertEqual(report["passed"], code == 0)
            return report

    def test_input(self):
        self.run_cli("no", "--view", "/")
        self.run_cli("no", "--view", "/", "--view", "//other")
        self.run_cli("no", "--view", "/", "--view", "key:w:-10")
        self.run_cli("no", "--view", "/", "--view", "/x", "--max-change", ".1")
        self.run_cli("site/out", "--view", "/", "--view", "/x")

    @unittest.skipUnless(
        os.getenv("REALISTIC_BROWSER_TEST"), "Set REALISTIC_BROWSER_TEST for Chromium"
    )
    def test_present_via_second_canvas(self):
        self.entry.write_text(
            PAGE.replace(
                "document.querySelector('canvas')", "document.createElement('canvas')"
            ).replace(
                "</script>",
                """
              document.querySelector('canvas').getContext('2d').drawImage(gl.canvas,0,0);
            </script>""",
            )
        )
        report = self.run_cli(
            "composite",
            "--view",
            "/",
            "--view",
            "/?side",
            "--width",
            "256",
            "--height",
            "128",
            "--settle",
            "20",
            code=0,
        )
        self.assertEqual(report["views"][0]["framebuffer"], [300, 150])
        self.assertEqual(report["viewport"], [256, 128])

    @unittest.skipUnless(
        os.getenv("REALISTIC_BROWSER_TEST"), "Set REALISTIC_BROWSER_TEST for Chromium"
    )
    def test_obstruction_and_silent_shader_failure(self):
        config = [
            "--view",
            "/",
            "--view",
            "/?side",
            "--width",
            "256",
            "--height",
            "128",
        ]
        gradient = (
            PAGE.replace("gl_VertexID==1?1.", "gl_VertexID==1?3.")
            .replace("gl_VertexID==2?1.", "gl_VertexID==2?3.")
            .replace(
                "color=vec4(1.,1.,1.,1.)", "color=vec4(vec3(gl_FragCoord.x/256.),1.)"
            )
        )
        self.entry.write_text(gradient)
        report = self.run_cli("gradient", *config, code=1)
        self.assertGreater(report["views"][0]["luma_sd"], 30)
        self.assertIn("no distinct edges", report["errors"][0])
        # An otherwise working draw can conceal a second program that never linked.
        self.entry.write_text(
            PAGE.replace(
                "</script>",
                """const broken = gl.createProgram();
            const bad = gl.createShader(gl.VERTEX_SHADER);
            gl.shaderSource(bad, 'varying vec3 p;#define STANDARD');
            gl.compileShader(bad);
            gl.attachShader(broken,bad);
            gl.linkProgram(broken);
            </script>""",
            )
        )
        report = self.run_cli("shader", *config, code=1)
        self.assertGreater(report["views"][0]["edge_fraction"], 0)
        self.assertIn("shader link failed", " ".join(report["errors"]))

    @unittest.skipUnless(
        os.getenv("REALISTIC_BROWSER_TEST"), "Set REALISTIC_BROWSER_TEST for Chromium"
    )
    def test_regression(self):
        config = [
            "--view",
            "/",
            "--view",
            "/?side",
            "--width",
            "256",
            "--height",
            "128",
            "--settle",
            "10",
        ]
        report = self.run_cli("first", *config, code=0)
        self.assertEqual(report["views"][0]["framebuffer"], [256, 128])
        self.assertGreater(report["raf_ms"]["samples"], 1)
        self.run_cli("first", *config)
        baseline = ["--baseline", self.root / "first", "--max-change", "0"]
        self.run_cli("same", *config, *baseline, code=0)
        self.entry.write_text(PAGE.replace(".6 : .1", ".3 : .1"))
        result = self.run_cli("changed", *config, *baseline, code=1)
        self.assertGreater(result["views"][1]["mean_rgb_change"], 0)
        report["browser"] = "0.0"
        (self.root / "first/report.json").write_text(json.dumps(report))
        result = self.run_cli("other-browser", *config, *baseline, code=1)
        self.assertIn("browser version", result["errors"][0])
        self.entry.write_text(PAGE.replace(".6 : .1", ".1 : .1"))
        result = self.run_cli("duplicate", *config, code=1)
        self.assertIn("repeats", result["errors"][0])
        self.entry.write_text(PAGE + "<img src='/not-found.png'>")
        result = self.run_cli("missing", *config, code=1)
        self.assertIn("not-found.png", " ".join(result["errors"]))

    @unittest.skipUnless(
        os.getenv("REALISTIC_BROWSER_TEST"), "Set REALISTIC_BROWSER_TEST for Chromium"
    )
    def test_color_bleeding_respects_partition(self):
        from PIL import Image, ImageStat

        root = Path(__file__).resolve().parents[1]
        three_runtime.stage_three(self.site / "lib")
        shutil.copyfile(root / "tests/visual/three/bounce.html", self.entry)
        shutil.copyfile(SCRIPT.parent / "bounce.mjs", self.site / "bounce.mjs")
        self.run_cli(
            "light",
            "--view",
            "/?blue",
            "--view",
            "/?red",
            "--width",
            "400",
            "--height",
            "200",
            "--settle",
            "50",
            code=0,
        )

        def patch(i, x):
            with Image.open(self.root / "light" / f"view-{i}.png") as frame:
                return ImageStat.Stat(frame.crop((x, 90, x + 80, 180))).mean[:3]

        blue, red = patch(1, 60), patch(2, 60)
        self.assertGreater(red[0] - blue[0], 12)
        self.assertGreater(blue[2] - red[2], 12)
        for a, b in zip(patch(1, 260), patch(2, 260)):
            self.assertLess(abs(a - b), 1)
