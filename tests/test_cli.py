"""Exercise the packaged CLI offline with an isolated home and project."""

import json
import os
import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "skills/realistic"
CLI = ROOT / "tools/install.mjs"


@unittest.skipUnless(shutil.which("node"), "Requires Node.js")
class InstallCLI(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.home = self.root / "home"
        self.home.mkdir()
        self.project = self.root / "new project"
        self.project.mkdir()
        self.target = self.project / ".agents/skills/realistic"

    def command(self, *args, cwd=None, status=0):
        result = subprocess.run(
            args,
            cwd=cwd or self.project,
            check=False,
            env={
                "HOME": str(self.home),
                "PATH": os.environ["PATH"],
                "npm_config_offline": "true",
                "npm_config_update_notifier": "false",
            },
            stdin=subprocess.DEVNULL,
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return result.stdout

    @unittest.skipUnless(shutil.which("npm") and shutil.which("npx"), "Requires npm")
    def test_local_package(self):
        output = self.command(
            "npm", "pack", "--json", "--pack-destination", self.root, cwd=ROOT
        )
        (package,) = json.loads(output)
        paths = (p.relative_to(SOURCE) for p in SOURCE.rglob("*") if p.is_file())
        files = {
            p
            for p in paths
            if not any(s.startswith(".") or s == "__pycache__" for s in p.parts)
            and p.suffix not in {".pyc", ".pyo"}
        }
        self.assertEqual(
            {f["path"] for f in package["files"]},
            {"package.json", "README.md", "tools/install.mjs"}
            | {f"skills/realistic/{p.as_posix()}" for p in files},
        )
        tarball = (self.root / package["filename"]).as_uri()
        self.command("npx", "--yes", tarball, "install")
        for path in files:
            self.assertEqual(
                (self.target / path).read_bytes(), (SOURCE / path).read_bytes(), path
            )
        self.assertFalse((self.home / ".agents").exists())

        entry = self.target / "SKILL.md"
        entry.write_text("my changes")
        self.command("npx", "--yes", tarball, "install", status=1)
        self.assertEqual(entry.read_text(), "my changes")

    def test_no_writes_for_help_or_unknown_options(self):
        self.assertIn("install", self.command("node", CLI, "--help"))
        self.command("node", CLI, "install", "--force", status=2)
        self.assertFalse((self.project / ".agents").exists())

    def test_no_symlink_traversal(self):
        for path in [self.project / ".agents", self.target.parent, self.target]:
            with self.subTest(path=path):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.symlink_to(self.home, target_is_directory=True)
                self.command("node", CLI, "install", status=1)
                self.assertEqual(list(self.home.iterdir()), [])
                self.assertTrue(path.is_symlink())
                path.unlink()


if __name__ == "__main__":
    unittest.main()
