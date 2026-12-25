"""Offline checks for a standalone installation of the skill."""

import os
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit

SOURCE = Path(__file__).resolve().parents[1] / "skills" / "realistic"
LINK = re.compile(r"(?:\]\(\s*|^ {0,3}\[[^\]\n]+\]:\s*)<?([^\s>)]+)", re.MULTILINE)
PRIVATE_PATH = re.compile(
    r"file://|/(?:home|Users|root|tmp|private/var|mnt/data)/"
    r"|[a-z]:[\\/]Users[\\/]|(?:^|[^\w])\.work[\\/]",
    re.IGNORECASE,
)


class InstalledSkill(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.root = shutil.copytree(
            SOURCE,
            Path(folder.name).resolve() / SOURCE.name,
            symlinks=True,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )

    def test_entry_point(self):
        text = (self.root / "SKILL.md").read_text(encoding="utf-8")
        header = re.match(r"---\n(.+?)\n---\n", text, re.DOTALL)
        self.assertIsNotNone(header)
        self.assertRegex(header[1], rf"""(?m)^name: *['"]?{self.root.name}['"]? *$""")
        description = re.search(r"(?m)^description: *(.+)$", header[1])
        self.assertIsNotNone(description)
        self.assertLessEqual(len(description[1]), 1024)
        self.assertLessEqual(len(text.splitlines()), 500)

    def test_direct_reference_access(self):
        text = (self.root / "SKILL.md").read_text(encoding="utf-8")
        links = {urlsplit(link).path for link in LINK.findall(text)}
        guides = {
            path.relative_to(self.root).as_posix()
            for path in (self.root / "references").rglob("*.md")
        }
        self.assertFalse(guides - links, guides - links)
        self.assertIn("scripts/project.py", links)

    def test_local_links_and_paths(self):
        for path in self.root.rglob("*"):
            with self.subTest(path=path.relative_to(self.root)):
                self.assertTrue(path.resolve(strict=True).is_relative_to(self.root))
                if path.suffix not in {
                    ".md",
                    ".py",
                    ".cpp",
                    ".mjs",
                    ".mts",
                    ".yaml",
                    ".yml",
                    ".json",
                    ".txt",
                    ".tsv",
                }:
                    continue
                text = path.read_text(encoding="utf-8")
                self.assertNotRegex(text, PRIVATE_PATH)
                self.assertNotRegex(text, r"[\u3400-\u4dbf\u4e00-\u9fff]")
                self.assertNotRegex(
                    text,
                    r"(?i)\b(?:x|twitter|t|fxtwitter|vxtwitter)\.(?:com|co)/|/i/article/|/status/\d{10,}",
                )
                if path.suffix != ".md":
                    continue
                self.assertNotIn("--python3 ", text, path)
                # Examples run in the project, even if the installation path has spaces.
                for command, script in re.findall(
                    r'(\bpython3?|--python|-P)\s+(\S*scripts/[\w./-]+\.py"?)', text
                ):
                    self.assertNotEqual(command, "python")
                    self.assertRegex(script, r'^"\$R/scripts/[\w./-]+\.py"$')
                    target = self.root / script.removeprefix('"$R/').removesuffix('"')
                    self.assertTrue(target.is_file(), script)
                for href in LINK.findall(text):
                    url = urlsplit(href)
                    if url.scheme == "https":
                        self.assertIn(
                            url.hostname,
                            {
                                "registry.khronos.org",
                                "docs.blender.org",
                                "www.openimagedenoise.org",
                                "threejs.org",
                                "pbr-book.org",
                                "www.openstreetmap.org",
                                "www.mlit.go.jp",
                                "www.usgs.gov",
                            },
                        )
                        continue
                    self.assertFalse(url.scheme or url.netloc, href)
                    local = Path(unquote(url.path))
                    self.assertFalse(local.is_absolute(), href)
                    target = (path.parent / local).resolve() if url.path else path
                    self.assertTrue(target.is_relative_to(self.root), href)
                    self.assertTrue(target.is_file(), href)
                    if url.fragment:
                        body = target.read_text(encoding="utf-8")
                        prose = re.sub(r"```.*?```", "", body, flags=re.DOTALL)
                        headings = re.findall(r"^#{1,6} +(.+)$", prose, re.MULTILINE)
                        anchors = {
                            re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-")
                            for h in headings
                        }
                        self.assertIn(unquote(url.fragment), anchors, href)

    def test_repository_language(self):
        root = SOURCE.parents[1]
        if not (root / ".git").exists() or not shutil.which("git"):
            self.skipTest("Needs a Git checkout")
        files = subprocess.check_output(["git", "ls-files", "-z"], cwd=root)
        han = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\U00020000-\U000323af]")
        for name in os.fsdecode(files).split("\0"):
            if not name or name == "README_zh-CN.md":
                continue
            self.assertNotRegex(name, han)
            path = root / name
            if not path.is_file() or path.is_symlink():
                continue
            data = path.read_bytes()
            if b"\0" not in data:
                self.assertIsNone(han.search(data.decode("utf-8")), name)

    def test_import_keeps_project_modules_available(self):
        # A shoot can have its own blocking.py for the performers.
        with TemporaryDirectory() as folder:
            Path(folder, "blocking.py").write_text("actor = 42", encoding="utf-8")
            how = """
import sys
sys.path.insert(0, sys.argv[1])
try:
    from realistic.scripts import blocking as checker, surfaces
finally:
    sys.path.pop(0)
import blocking
assert hasattr(surfaces, 'scan')
assert hasattr(checker, 'inspect')
assert blocking.actor == 42
"""
            proc = subprocess.run(
                [sys.executable, "-EBS", "-c", how, self.root.parent],
                cwd=folder,
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_helpers_without_checkout_or_site_packages(self):
        for script, *args in (
            ("world.py", "plan", "--seconds", "1", "--fps", "24"),
            ("preflight.py", "--help"),
            ("media/continuity.py", "--help"),
            ("receipts.py",),
            ("projection.py", "--help"),
            ("reference_fit.py", "--help"),
            ("reconstruct.py", "--help"),
            ("geometry_check.py", "--help"),
            ("scene_look.py", "--help"),
            ("art_direction.py", "--help"),
            ("progress.py", "--help"),
            ("lessons.py", "--help"),
            ("review.py", "--help"),
            ("media/delivery.py", "--help"),
            ("rail.py", "--help"),
            ("repeats.py", "--help"),
            ("outlines.py", "--help"),
            ("blocking.py", "--help"),
            ("stage.py",),
            ("starter.py", "--help"),
            ("sightline.py", "--help"),
            ("surfaces.py",),
            ("patches.py", "--help"),
            ("lightpath.py", "--help"),
            ("glints.py", "--help"),
            ("detail.py", "--help"),
            ("fabric.py", "--help"),
            ("techniques.py", "--list"),
        ):
            with self.subTest(script=script):
                result = subprocess.run(
                    [sys.executable, "-EBS", self.root / "scripts" / script, *args],
                    cwd=self.root.parent,
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(shutil.which("blender"), "Blender unavailable")
    def test_copyable_shot_and_material_examples(self):
        """A builder can copy both examples into one project without rendering."""

        builder = Path(__file__).resolve().parent / "fixtures/blender_examples.py"
        with TemporaryDirectory() as folder:
            result = subprocess.run(
                [
                    shutil.which("blender"),
                    "-b",
                    "--factory-startup",
                    "--disable-autoexec",
                    "-t",
                    "1",
                    "--python-exit-code",
                    "2",
                    "-P",
                    builder,
                ],
                cwd=folder,
                env=dict(os.environ, R=str(self.root)),
                capture_output=True,
                text=True,
                timeout=45,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("Installed examples passed", result.stdout)


if __name__ == "__main__":
    unittest.main()
