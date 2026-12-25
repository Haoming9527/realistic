"""Check the optional HDR finish without spending another scene render."""

import os
import shutil
import struct
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/realistic/scripts/media"
BLENDER = os.environ.get("BLENDER") or shutil.which("blender")
OIDN = os.environ.get("REALISTIC_OIDN")


def check_blender():
    import bpy

    sys.path.insert(0, str(SCRIPTS))
    import develop
    import guided

    check = unittest.TestCase()
    folder = Path.cwd()
    s = bpy.context.scene
    if not (4, 0) <= bpy.app.version[:2] < (5, 0):
        with check.assertRaisesRegex(ValueError, "4.x"):
            guided.capture(s, folder / "passes")
        print("Checked pass export")
        return
    s.render.engine = "CYCLES"
    develop.setup(s, strength=0.035)
    output = guided.capture(s, folder / "passes")
    check.assertEqual([slot.path for slot in output.file_slots], list(guided.NAMES))
    check.assertTrue(all(v.is_linked for v in list(output.inputs)[:3]))
    check.assertEqual(
        [output.inputs[i].links[0].from_socket.name for i in (1, 2)],
        ["Denoising Albedo", "Denoising Normal"],
    )
    check.assertEqual(output.format.color_depth, "32")
    with check.assertRaises(ValueError):
        guided.capture(s, folder / "passes")
    scene = bpy.data.scenes.new("Warp")
    scene.render.engine = "CYCLES"
    scene.view_settings.view_transform = "AgX"
    develop.setup(scene, distortion=0.01)
    with check.assertRaises(ValueError):
        guided.capture(scene, folder / "another")
    (folder / "reserved").touch()
    with check.assertRaisesRegex(ValueError, "fresh pass directory"):
        guided.capture(s, folder)
    files = []
    cfg = s.render.image_settings
    cfg.file_format = "OPEN_EXR"
    cfg.color_depth = "32"
    cfg.color_mode = "RGB"
    for i, name in enumerate((*guided.NAMES, "misaligned")):
        im = bpy.data.images.new(
            name, width=32 if i < 3 else 30, height=18, float_buffer=True
        )
        im.pixels.foreach_set([0.1, 0.25, 0.5, 1.0] * (im.size[0] * 18))
        p = folder / (name + ".exr")
        im.save_render(str(p), scene=s)
        files.append(p)
        bpy.data.images.remove(im)
    orig = len(bpy.data.images)
    with check.assertRaisesRegex(ValueError, "aligned"):
        guided.finish(
            s, [files[0], files[1], files[3]], sys.executable, folder / "wrong.png"
        )
    with check.assertRaisesRegex(ValueError, "separate"):
        guided.finish(s, [files[0]] * 3, sys.executable, folder / "same.png")
    with (
        patch.object(guided.subprocess, "run"),
        check.assertRaisesRegex(ValueError, "incomplete"),
    ):
        guided.finish(s, files[:3], sys.executable, folder / "empty.png")
    check.assertFalse((folder / "empty.png").exists())
    result = folder / "test.png"

    def copy_color(args, stdin, stdout, **kwargs):
        check.assertEqual(args[1:], ["32", "18", "2"])
        data = stdin.read()
        check.assertEqual(len(data), 3 * 32 * 18 * 16)
        stdout.write(data[: len(data) // 3])

    with patch.object(guided.subprocess, "run", side_effect=copy_color):
        guided.finish(s, files[:3], sys.executable, result, threads=2)
    check.assertEqual(result.read_bytes()[24:26], bytes([16, 2]))
    with check.assertRaisesRegex(ValueError, "new PNG"):
        guided.finish(s, files[:3], sys.executable, result)
    check.assertEqual(len(bpy.data.images), orig)
    check.assertEqual(
        (cfg.file_format, cfg.color_depth, cfg.color_mode), ("OPEN_EXR", "32", "RGB")
    )
    print("Checked pass export")


class FinishTests(unittest.TestCase):
    def test_worker_uses_host_library_path_without_changing_blender(self):
        with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
            import guided

        with TemporaryDirectory() as d:
            lib = Path(d).resolve() / "OIDN runtime"
            lib.mkdir()
            parent = {"PATH": "host", "LD_LIBRARY_PATH": "blender"}
            with patch.dict(os.environ, parent, clear=True):
                self.assertEqual(guided._worker_environment(None), parent)
                for platform, key in (
                    ("linux", "LD_LIBRARY_PATH"),
                    ("darwin", "DYLD_LIBRARY_PATH"),
                    ("win32", "PATH"),
                ):
                    with self.subTest(platform=platform), patch.object(sys, "platform", platform):
                        env = guided._worker_environment(lib)
                        expected = str(lib)
                        if platform == "win32":
                            expected += os.pathsep + "host"
                        self.assertEqual(env, {**parent, key: expected})
                        self.assertEqual(dict(os.environ), parent)
                with self.assertRaisesRegex(ValueError, "trusted"):
                    guided._worker_environment(Path(__file__))

    @unittest.skipUnless(BLENDER, "Blender not installed")
    def test_passes(self):
        with TemporaryDirectory() as d:
            proc = subprocess.run(
                [
                    BLENDER,
                    "-b",
                    "--factory-startup",
                    "--disable-autoexec",
                    "-t",
                    "1",
                    "--python-exit-code",
                    "2",
                    "-P",
                    str(Path(__file__).resolve()),
                ],
                check=False,
                cwd=d,
                capture_output=True,
                text=True,
                timeout=80,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("Checked pass export", proc.stdout)

    @unittest.skipUnless(
        OIDN and shutil.which("c++"),
        "Set REALISTIC_OIDN to a trusted local OIDN 2 development prefix",
    )
    def test_hdr_worker(self):
        with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
            import guided

        with TemporaryDirectory() as d:
            lib = Path(OIDN).resolve() / "lib"
            runtime = lib.parent / "bin" if os.name == "nt" else lib
            binary = Path(d) / ("denoise_hdr.exe" if os.name == "nt" else "denoise_hdr")
            subprocess.run(
                [
                    "c++",
                    "-std=c++11",
                    "-O2",
                    str(SCRIPTS / "denoise_hdr.cpp"),
                    "-I" + str(lib.parent / "include"),
                    "-L" + str(lib),
                    "-lOpenImageDenoise",
                    "-o",
                    str(binary),
                ],
                check=True,
                timeout=45,
            )

            def invoke(data):
                return subprocess.run(
                    [str(binary), "64", "64", "1"],
                    check=False,
                    input=data,
                    env=guided._worker_environment(runtime),
                    capture_output=True,
                    timeout=60,
                )

            def mono(rgb):
                return struct.pack("=4f", *rgb, 1) * (64 * 64)

            data = mono([2, 0.3, 0.1]) + mono([0.4, 0.4, 0.4]) + mono([0, 0, 1])
            proc = invoke(data)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(len(proc.stdout), 64 * 64 * 16)
            px = list(struct.iter_unpack("=4f", proc.stdout))
            self.assertTrue(all(v[-1] == 1 for v in px))
            self.assertGreater(px[32 * 64 + 32][0], 1)
            for bad in (
                data[:-4],
                data + b"!",
                struct.pack("f", float("nan")) + data[4:],
            ):
                self.assertNotEqual(invoke(bad).returncode, 0)


if __name__ == "__main__":
    if "bpy" in sys.modules:
        check_blender()
    else:
        unittest.main()
