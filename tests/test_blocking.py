"""Diagnose camera and shadow obstructions by tracing a small Blender scene."""

import json
import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/realistic/scripts"
FIXTURE = Path(__file__).resolve().parent / "fixtures/blender_blocking.py"
BLENDER = shutil.which("blender")


@unittest.skipUnless(BLENDER, "Blender unavailable")
class BlockingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            shutil.copytree(
                SCRIPTS, root / "scripts", ignore=shutil.ignore_patterns("__pycache__")
            )
            script = shutil.copy2(FIXTURE, root)
            result = subprocess.run(
                [
                    BLENDER,
                    "-b",
                    "--factory-startup",
                    "--disable-autoexec",
                    "--threads",
                    "1",
                    "--python-exit-code",
                    "1",
                    "-P",
                    script,
                ],
                cwd=root,
                check=False,
                capture_output=True,
                text=True,
                timeout=60,
            )
            if result.returncode or "BLOCKING " not in result.stdout:
                raise RuntimeError(result.stdout + result.stderr)
            cls.reports = json.loads(
                result.stdout.split("BLOCKING ")[1].splitlines()[0]
            )

    def assert_guidance(self, report, blocker):
        self.assertIsInstance(report["next_steps"], list)
        advice = " ".join(report["next_steps"])
        self.assertIn(blocker, advice)
        for unrelated in ("Backdrop", "Near corner", "Behind portrait"):
            self.assertNotIn(unrelated, advice)

    def test_counts_only_rays_that_would_reach_the_subject(self):
        hidden = self.reports["hidden"]
        self.assertFalse(hidden["ready"])
        self.assertEqual(hidden["subject_hits"], 0)
        # The front screen covers 144 rays, but only 64 continue to the portrait.
        self.assertEqual(hidden["subject_blockers"], [["Front screen", 64]])
        self.assert_guidance(hidden, "Front screen")
        self.assertEqual(hidden["lit"], 0)
        self.assertEqual(hidden["light_blockers"], [["Sun flag", 64]])

    def test_foreground_is_not_to_blame_for_a_clipped_subject(self):
        clipped = self.reports["clipped"]
        self.assertFalse(clipped["ready"])
        self.assertEqual(clipped["subject_hits"], 0)
        self.assertEqual(clipped["subject_blockers"], [])

    def test_uncovering_subject_leaves_independent_shadow(self):
        for mode in ("transparent", "shadowed"):
            with self.subTest(mode=mode):
                report = self.reports[mode]
                self.assertFalse(report["ready"])
                self.assertEqual(report["subject_hits"], 64)
                self.assertEqual(report["subject_blockers"], [])
                self.assertEqual(report["lit"], 0)
                self.assertEqual(report["light_blockers"], [["Sun flag", 64]])
                self.assert_guidance(report, "Sun flag")

    def test_moving_off_camera_flag_solves_both_paths(self):
        clear = self.reports["clear"]
        self.assertTrue(clear["ready"])
        self.assertEqual(clear["subject_hits"], 64)
        self.assertEqual(clear["lit"], 64)
        self.assertEqual(clear["subject_blockers"], [])
        self.assertEqual(clear["light_blockers"], [])

    def test_partial_cover_respects_minimum(self):
        self.assertTrue(self.reports["half"]["ready"])
        short = self.reports["short"]
        self.assertFalse(short["ready"])
        self.assertEqual(short["subject_hits"], 32)
        self.assertEqual(short["subject_blockers"], [["Front screen", 32]])

    def test_source_motion_cannot_fix_insufficient_coverage(self):
        small = self.reports["too_small"]
        self.assertFalse(small["ready"])
        self.assertEqual(small["lit"], 64)
        self.assertIn("64", " ".join(small["next_steps"]))

    def test_direct_visibility_is_not_a_reflection(self):
        report = self.reports["miss"]
        self.assertFalse(report["ready"])
        self.assertGreater(report["reflector_hits"], 0)
        self.assertEqual(report["reflected_subject_hits"], 0)
        self.assertIn("reflection", " ".join(report["next_steps"]))

    def test_unpowered_light_is_not_a_shadow(self):
        dark = self.reports["unpowered"]
        self.assertFalse(dark["ready"])
        self.assertEqual(dark["subject_hits"], 64)
        self.assertEqual(dark["light_blockers"], [])
        self.assert_guidance(dark, "Key")


if __name__ == "__main__":
    unittest.main()
