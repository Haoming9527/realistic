"""Exercise the standalone project helper in an isolated working directory."""

import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPT = Path(__file__).resolve().parents[1] / "skills/realistic/scripts/project.py"
NAMES = ("source", "assets", "previews", "reviews", "deliverables")


class ProjectTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)

    def invoke(self, *args, success=True):
        result = subprocess.run(
            [sys.executable, "-EBS", SCRIPT, *args],
            cwd=self.work,
            text=True,
            capture_output=True,
            check=False,
            timeout=10,
        )
        self.assertEqual(result.returncode, 0 if success else 2, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        if success:
            self.assertEqual(result.stdout.splitlines(), [f"{name}/" for name in NAMES])
        else:
            self.assertFalse(result.stdout)
        return result.stderr

    def test_create_then_resume(self):
        name = Path("shots") / "Empty pier"
        project = self.work / name
        self.invoke(name)
        self.assertEqual(set(project.rglob("*")), {project / n for n in NAMES})
        self.assertTrue(all(p.is_dir() for p in project.iterdir()))
        asset = project / "assets" / "reference.jpg"
        asset.write_bytes(b"original")
        (project / "source").rmdir()
        self.invoke(project)
        self.assertEqual(asset.read_bytes(), b"original")
        self.assertEqual(set(project.iterdir()), {project / n for n in NAMES})

    def test_conflicts_leave_project_untouched(self):
        project = self.work / "film"
        project.mkdir()
        occupied = project / "deliverables"
        occupied.write_bytes(b"keep")
        for path in (project, occupied):
            self.assertIn("Expected a directory", self.invoke(path, success=False))
        self.assertEqual(list(project.iterdir()), [occupied])
        self.assertEqual(occupied.read_bytes(), b"keep")

    def test_links_and_dangling_links(self):
        outside = self.work / "outside"
        outside.mkdir()
        project = self.work / "film"
        project.mkdir()
        for link in (self.work / "alias", project / "reviews"):
            for target in (outside, outside / "missing"):
                try:
                    link.symlink_to(target, target_is_directory=True)
                except (OSError, NotImplementedError) as exc:
                    self.skipTest(str(exc))
                path = project if link.parent == project else link
                self.assertIn("linked directory", self.invoke(path, success=False))
                self.assertTrue(link.is_symlink())
                link.unlink()
                self.assertEqual(list(project.iterdir()), [])
                self.assertEqual(list(outside.iterdir()), [])

    def test_requires_a_destination(self):
        self.invoke(success=False)
        self.invoke("", success=False)
        self.assertEqual(list(self.work.iterdir()), [])
