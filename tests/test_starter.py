"""Exercise the standalone daylight study from outside its installation."""

import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/realistic/scripts"
FIXTURE = Path(__file__).resolve().parent / "fixtures/blender_starter.py"
BLENDER = shutil.which("blender")
# Factory resets clear ordinary handlers. Stop this subprocess before any render.
NO_RENDER = """
import bpy, os
@bpy.app.handlers.persistent
def reject_render(*args):
    print("Unexpected render", flush=True)
    os._exit(1)
bpy.app.handlers.render_init.append(reject_render)
"""


class Starter(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        scripts = self.root / "realistic/scripts"
        shutil.copytree(
            SCRIPTS / "window_study",
            scripts / "window_study",
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        (scripts / "camera").mkdir()
        shutil.copy2(SCRIPTS / "camera/joints.py", scripts / "camera")
        for name in ("starter.py", "lightpath.py", "sightline.py"):
            shutil.copy2(SCRIPTS / name, scripts)
        self.script = scripts / "starter.py"

    def command(self, *args, status=0):
        result = subprocess.run(
            args, cwd=self.root, check=False, capture_output=True, text=True, timeout=60
        )
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, status, output)
        return output

    def blender(self, *args, status=0):
        return self.command(
            BLENDER,
            "-b",
            "--factory-startup",
            "--disable-autoexec",
            "--threads",
            "1",
            "--python-exit-code",
            "1",
            "--python-expr",
            NO_RENDER,
            *args,
            status=status,
        )

    def test_help_and_input_checks_without_blender(self):
        cli = (sys.executable, "-IS", self.script)
        help_text = self.command(*cli, "--help")
        for flag in ("--output", "--empty", "--elevation"):
            self.assertIn(flag, help_text)
        for path, reason in (
            ("study.png", ".blend"),
            ("missing/new.blend", "directory"),
        ):
            with self.subTest(path=path):
                self.assertIn(reason, self.command(*cli, "--output", path, status=2))
        for angle in ("0", "71", "nan"):
            with self.subTest(angle=angle):
                output = self.command(
                    *cli, "--output", "new.blend", "--elevation", angle, status=2
                )
                self.assertIn("elevation", output.splitlines()[-1])
        self.assertFalse((self.root / "new.blend").exists())

    @unittest.skipUnless(BLENDER, "Blender unavailable")
    def test_build_and_reopen(self):
        for mode, args in (
            ("default", ()),
            ("empty", ("--empty", "--elevation", "32")),
        ):
            with self.subTest(mode=mode):
                path = self.root / f"{mode} study.blend"
                self.blender("-P", self.script, "--", "--output", path.name, *args)
                self.assertTrue(path.is_file())
                output = self.blender(
                    path, "-P", FIXTURE, "--", self.script.parent, mode
                )
                self.assertIn(f"Verified {mode}", output)

    @unittest.skipUnless(BLENDER, "Blender unavailable")
    def test_protects_existing_files_and_loaded_scenes(self):
        existing = self.root / "existing.blend"
        existing.write_bytes(b"keep me")
        start = ("-P", self.script, "--", "--output")
        self.assertIn("new .blend", self.blender(*start, existing, status=2))
        self.assertEqual(existing.read_bytes(), b"keep me")
        self.blender(*start, "open.blend", "--empty")
        result = self.blender(
            self.root / "open.blend", *start, "refused.blend", status=2
        )
        self.assertIn("no file", result)
        self.assertFalse((self.root / "refused.blend").exists())


if __name__ == "__main__":
    unittest.main()
