"""Exercise the packaged CLI offline with an isolated home and project."""

import json
import os
import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

if __package__:
    from .integration.install_env import npm_cache, npm_command, offline_env
else:
    from integration.install_env import npm_cache, npm_command, offline_env

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "skills/realistic"
CLI = ROOT / "tools/install.mjs"
SHORTCUT = ROOT / "tools/npm"


class InstallEnvironment(unittest.TestCase):
    def test_windows_launchers_and_cache(self):
        with patch.object(shutil, "which", side_effect=lambda name: name):
            self.assertEqual(npm_command("npx", windows=True), "npx.cmd")
            self.assertEqual(npm_command("npm", windows=False), "npm")
        home = Path("test user")
        local = home / "Local cache"
        env = {"LOCALAPPDATA": str(local)}
        self.assertEqual(npm_cache(env, home, windows=True), local / "npm-cache")
        self.assertEqual(npm_cache(env, home, windows=False), home / ".npm")
        env["NPM_CONFIG_CACHE"] = "override"
        self.assertEqual(npm_cache(env, home, windows=True), Path("override"))

    def test_windows_profile_is_isolated(self):
        root = Path("scratch")
        home = root / "test user"
        with patch.dict(os.environ, SYSTEMROOT="system", USERPROFILE="real user"):
            env = offline_env(root, home, windows=True)
        self.assertEqual(env["SYSTEMROOT"], "system")
        self.assertEqual(env["USERPROFILE"], str(home))
        for key in ("APPDATA", "LOCALAPPDATA", "TMP", "TEMP", "npm_config_cache"):
            self.assertTrue(Path(env[key]).is_relative_to(root))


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
            env=offline_env(self.root, self.home),
            stdin=subprocess.DEVNULL,
            encoding="utf-8",
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return result.stdout

    @unittest.skipUnless(npm_command("npm") and npm_command("npx"), "Requires npm")
    def test_local_package(self):
        output = self.command(
            npm_command("npm"), "pack", "--json", "--pack-destination", self.root, cwd=ROOT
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
            {"package.json", "README.md", "tools/install.mjs", "LICENSE"}
            | {f"skills/realistic/{p.as_posix()}" for p in files},
        )
        tarball = (self.root / package["filename"]).as_uri()
        self.command(npm_command("npx"), "--yes", tarball, "install")
        for path in files:
            self.assertEqual(
                (self.target / path).read_bytes(), (SOURCE / path).read_bytes(), path
            )
        self.assertFalse((self.home / ".agents").exists())

        entry = self.target / "SKILL.md"
        entry.write_text("my changes")
        self.command(npm_command("npx"), "--yes", tarball, "install", status=1)
        self.assertEqual(entry.read_text(), "my changes")

    def test_no_writes_for_help_or_unknown_options(self):
        self.assertIn("install", self.command("node", CLI, "--help"))
        self.command("node", CLI, "install", "--force", status=2)
        self.assertFalse((self.project / ".agents").exists())

    @unittest.skipUnless(npm_command("npm") and npm_command("npx"), "Requires npm")
    def test_published_shortcut(self):
        # Use the actual npm launchers and a local stand-in for the interactive Skills CLI.
        npm, npx = npm_command("npm"), npm_command("npx")
        (package,) = json.loads(self.command(
            npm, "pack", "--json", "--pack-destination", self.root, cwd=SHORTCUT
        ))
        self.assertEqual(package["name"], "realistic")
        # npx resolves local names and bin entries ahead of the registry.
        checkout = json.loads((ROOT / "package.json").read_text())
        self.assertTrue(checkout["private"])
        self.assertNotEqual(checkout["name"], package["name"])
        self.assertNotIn(package["name"], checkout["bin"])
        self.assertEqual({f["path"] for f in package["files"]},
                         {"package.json", "README.md", "cli.mjs", "LICENSE"})
        for directory in (SOURCE, SHORTCUT):
            self.assertEqual((directory / "LICENSE").read_bytes(), (ROOT / "LICENSE").read_bytes())
        self.assertEqual(json.loads((SHORTCUT / "package.json").read_text())["license"], "MIT")
        fixture = self.root / "skills"
        fixture.mkdir()
        (fixture / "package.json").write_text(json.dumps({
            "name": "skills", "version": "1.0.0", "bin": {"skills": "skills.cjs"},
        }))
        (fixture / "skills.cjs").write_text(
            "#!/usr/bin/env node\n"
            "console.log(JSON.stringify([process.cwd(), ...process.argv.slice(2)]));\n"
            "if (process.argv.includes('--cancel')) process.exitCode = 7;\n"
        )
        self.command(npm, "install", "--ignore-scripts", "--no-audit", "--no-fund",
                     self.root / package["filename"], fixture)
        self.assertIn("npx realistic install", self.command(npx, "realistic", "--help"))
        self.assertEqual(self.command(npx, "realistic", "--version").strip(), package["version"])
        self.command(npx, "realistic", "unknown", status=2)
        for flags in ([], ["--skill", "realistic", "-a", "codex", "-y"],
                      ["--agent", "claude-code", "a name with spaces"]):
            with self.subTest(flags=flags):
                cwd, *args = json.loads(self.command(npx, "realistic", "install", *flags))
                self.assertTrue(self.project.samefile(cwd))
                self.assertEqual(args, ["add", "Haoming9527/realistic", *flags])
        self.command(npx, "realistic", "install", "--cancel", status=7)
        self.assertFalse((self.project / ".agents").exists())

    def test_no_symlink_traversal(self):
        for path in [self.project / ".agents", self.target.parent, self.target]:
            with self.subTest(path=path):
                path.parent.mkdir(parents=True, exist_ok=True)
                if os.name == "nt":
                    # NTFS junctions work without Developer Mode or elevation.
                    self.command(
                        "node", "-e",
                        "require('node:fs').symlinkSync(process.argv[1], process.argv[2], 'junction')",
                        self.home, path,
                    )
                else:
                    path.symlink_to(self.home, target_is_directory=True)
                self.command("node", CLI, "install", status=1)
                self.assertEqual(list(self.home.iterdir()), [])
                if os.name == "nt":
                    self.assertTrue(path.samefile(self.home))
                    path.rmdir()
                else:
                    self.assertTrue(path.is_symlink())
                    path.unlink()


if __name__ == "__main__":
    unittest.main()
