"""Exercise portable replay records without loading or running their contents."""

import hashlib
import json
import runpy
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPT = Path(__file__).resolve().parents[1] / "skills/realistic/scripts/recipe.py"
PROMPT = "  Photograph a ceramic cup at 45°.\r\nSoft morning light.\n"


class Recipe(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)
        self.bundle = self.base / "First set"
        (self.bundle / "assets").mkdir(parents=True)
        self.manifest = self.bundle / "recipe.json"
        (self.bundle / "prompt.txt").write_bytes(PROMPT.encode())
        (self.bundle / "assets/cup–closeup.blend").write_bytes(b"1")
        self.options = [
            "--prompt=prompt.txt",
            "--tool=Blender 4.5.0",
            "--model=example",
            "--effort=high",
            "--revision=v1",
            "--step=Open the project.",
            "--file",
            "project",
            "assets/cup–closeup.blend",
        ]

    def invoke(self, action, *args, bad=False):
        result = subprocess.run(
            [sys.executable, "-IBS", SCRIPT, action, self.bundle, *args],
            cwd=self.base,
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(
            result.returncode, 2 if bad else 0, result.stderr + result.stdout
        )

    def create(self, *args, bad=False):
        self.invoke("create", *self.options, "--seed", "unknown", *args, bad=bad)

    def test_exact_prompt_metadata_and_declared_files_survive_move(self):
        (self.bundle / "private.txt").write_bytes(b"unrelated")
        (self.bundle / "build.py").write_bytes(b"raise RuntimeError")
        (self.bundle / "photo.png").write_bytes(b"\x00\xff" * 600_000)
        (self.bundle / "notes.txt").write_bytes(b"review")
        self.invoke(
            "create",
            *self.options,
            "--seed=scene=42",
            "--seed=render=1",
            "--tool=Python 3.9",
            "--step=Render frame 1.",
            "--notes=Cycles, 64 samples",
            "--file",
            "source",
            "build.py",
            "--file",
            "image",
            "photo.png",
            "--file",
            "artifact",
            "notes.txt",
        )
        raw = self.manifest.read_bytes()
        data = json.loads(raw)
        self.assertNotIn(str(self.base).encode(), raw)
        self.assertEqual(data["prompt"], PROMPT)
        self.assertEqual(data["tools"], ["Blender 4.5.0", "Python 3.9"])
        self.assertEqual(data["model"], "example")
        self.assertEqual(data["effort"], "high")
        self.assertEqual(data["revision"], "v1")
        self.assertEqual(data["seeds"], ["scene=42", "render=1"])
        self.assertEqual(data["notes"], "Cycles, 64 samples")
        self.assertEqual(data["steps"], ["Open the project.", "Render frame 1."])
        self.assertCountEqual(
            [row["role"] for row in data["files"]],
            ["prompt", "project", "source", "image", "artifact"],
        )
        for row in data["files"]:
            content = (self.bundle / row["path"]).read_bytes()
            self.assertEqual(row["size"], len(content))
            self.assertEqual(row["sha256"], hashlib.sha256(content).hexdigest())
        self.create(bad=True)
        self.assertEqual(self.manifest.read_bytes(), raw)
        (self.bundle / "private.txt").unlink()
        self.bundle = self.bundle.rename(self.base / "Moved")
        self.invoke("verify")

    def test_steps_stay_inert(self):
        self.create("--step=touch ran")
        self.invoke("verify")
        self.assertFalse((self.base / "ran").exists())
        self.assertFalse((self.bundle / "ran").exists())

    def test_corruption_and_missing_files(self):
        self.create()
        self.assertEqual(json.loads(self.manifest.read_bytes())["seeds"], ["unknown"])
        project = self.bundle / "assets/cup–closeup.blend"
        for content in (b"2", b"12"):
            project.write_bytes(content)
            self.invoke("verify", bad=True)
        project.unlink()
        self.invoke("verify", bad=True)
        project.write_bytes(b"1")
        (self.bundle / "prompt.txt").write_bytes(PROMPT.strip().encode())
        self.invoke("verify", bad=True)

    def test_require_seed_and_valid_prompt(self):
        self.invoke("create", *self.options, bad=True)
        (self.bundle / "prompt.txt").write_bytes(b"\xff")
        self.create(bad=True)
        self.assertFalse(self.manifest.exists())

    def test_reject_outside_paths_even_with_matching_contents(self):
        outside = self.base / "outside"
        outside.write_bytes(b"1")
        paths = ["../outside", str(outside), "assets/../../outside"]
        for path in paths:
            self.create("--file", "source", path, bad=True)
            self.assertFalse(self.manifest.exists())
        self.create()
        data = json.loads(self.manifest.read_bytes())
        for path in paths:
            data["files"][1]["path"] = path
            self.manifest.write_text(json.dumps(data), encoding="utf-8")
            self.invoke("verify", bad=True)

    def test_windows_device_names_are_rejected_before_access_on_every_host(self):
        local_file = runpy.run_path(str(SCRIPT))["local_file"]
        for name in ("NUL.exr", "assets/AuX.png", "COM1/project.blend", "lpt2"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "Invalid relative"):
                local_file(self.bundle, name)
        (self.bundle / "auxiliary.txt").touch()
        self.assertTrue(local_file(self.bundle, "auxiliary.txt").is_file())

    def test_reject_symlinks(self):
        try:
            (self.bundle / "alias").symlink_to("assets", target_is_directory=True)
        except OSError as exc:
            self.skipTest(str(exc))
        self.create("--file", "source", "alias/cup–closeup.blend", bad=True)
        self.create()
        original = self.manifest.rename(self.base / "original.json")
        self.manifest.symlink_to(original)
        self.invoke("verify", bad=True)
        self.manifest.unlink()
        original.rename(self.manifest)
        project = self.bundle / "assets/cup–closeup.blend"
        original = project.rename(self.base / "original")
        project.symlink_to(original)
        self.invoke("verify", bad=True)
        project.unlink()
        original.rename(project)
        alias = self.base / "symlink"
        alias.symlink_to(self.bundle, target_is_directory=True)
        self.bundle = alias
        self.invoke("verify", bad=True)

    def test_reject_malformed_manifests(self):
        self.create()
        data = json.loads(self.manifest.read_bytes())
        files = data["files"]
        for changes in (
            {"schema": "other"},
            {"steps": []},
            {"seeds": "unknown"},
            {"prompt": PROMPT.strip()},
            {"files": []},
            {"files": [*files, files[1]]},
            {"files": [files[0], dict(files[1], size=True)]},
            {"files": [files[0], dict(files[1], role="prompt")]},
            {"files": [files[0], dict(files[1], sha256="0" * 64)]},
        ):
            with self.subTest(changes=changes):
                self.manifest.write_bytes(json.dumps({**data, **changes}).encode())
                self.invoke("verify", bad=True)
        self.manifest.write_bytes(b"{")
        self.invoke("verify", bad=True)
        duplicate = '{"effort": "low", ' + json.dumps(data)[1:]
        self.manifest.write_text(duplicate, encoding="utf-8")
        self.invoke("verify", bad=True)
