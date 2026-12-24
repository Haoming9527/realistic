"""Trace reflections of finite lights in a disposable Blender scene."""

import json
import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/realistic/scripts"
FIXTURE = Path(__file__).resolve().parent / "fixtures/blender_glints.py"
BLENDER = shutil.which("blender")


@unittest.skipUnless(BLENDER, "Blender unavailable")
class GlintTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            shutil.copytree(
                SCRIPTS, root / "scripts", ignore=shutil.ignore_patterns("__pycache__")
            )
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
                    shutil.copy2(FIXTURE, root),
                ],
                cwd=root,
                check=False,
                capture_output=True,
                text=True,
                timeout=60,
            )
            if result.returncode or "GLINTS " not in result.stdout:
                raise RuntimeError(result.stdout + result.stderr)
            cls.reports = json.loads(result.stdout.split("GLINTS ")[1].splitlines()[0])

    def test_finite_lamp_footprints_and_distance_limit(self):
        # The 4-unit square grid reflects at 1:1 scale onto the lamp plane.
        # A 2-by-1 strip spans 8 by 4 samples. A 2-unit disk contains 52.
        for mode, count in (("clear", 32), ("disk", 52), ("through", 32)):
            with self.subTest(mode=mode):
                report = self.reports[mode]
                self.assertEqual(report["surface_hits"], 256)
                self.assertEqual(report["aligned"], count)
                self.assertEqual(report["open_paths"], count)
                self.assertEqual(report["blockers"], [])
                self.assertTrue(report["enabled"])
                self.assertTrue(report["ready"])

    def test_disabling_lamp_preserves_geometry(self):
        for mode in ("no_glossy", "hidden", "unpowered"):
            with self.subTest(mode=mode):
                report = self.reports[mode]
                for key in ("surface_hits", "aligned", "open_paths", "blockers"):
                    self.assertEqual(report[key], self.reports["clear"][key])
                self.assertFalse(report["enabled"])
                self.assertFalse(report["ready"])
                self.assertTrue(report["next_steps"])
        self.assertIn(
            "glossy", " ".join(self.reports["no_glossy"]["next_steps"]).lower()
        )

    def test_off_camera_shield_only_blocks_aligned_rays(self):
        report = self.reports["blocked"]
        self.assertEqual(report["surface_hits"], 256)
        self.assertEqual(report["aligned"], 32)
        self.assertEqual(report["open_paths"], 0)
        self.assertEqual(report["blockers"], [["Shield", 32]])
        self.assertTrue(report["enabled"])
        self.assertFalse(report["ready"])
        self.assertIn("Shield", " ".join(report["next_steps"]))

    def test_partial_cover_keeps_remaining_paths_open(self):
        report = self.reports["half"]
        self.assertEqual(report["aligned"], 32)
        self.assertEqual(report["blockers"], [["Shield", 16]])
        self.assertEqual(report["open_paths"], 16)
        self.assertTrue(report["ready"])

    def test_misaligned_lamp_cannot_be_blocked(self):
        for mode in ("reversed", "displaced"):
            with self.subTest(mode=mode):
                report = self.reports[mode]
                self.assertTrue(report["enabled"])
                self.assertFalse(report["ready"])
                self.assertEqual(report["surface_hits"], 256)
                self.assertEqual(report["aligned"], 0)
                self.assertEqual(report["open_paths"], 0)
                self.assertEqual(report["blockers"], [])
                self.assertTrue(report["next_steps"])

    def test_place_the_lamp_on_the_proposed_path(self):
        self.assertIsNone(self.reports["reversed"]["placement"])
        self.assertIsNone(self.reports["clear"]["placement"])
        blocked = self.reports["displaced"]["placement"]
        self.assertEqual(blocked["blocker"], "Shield")
        available = self.reports["available"]["placement"]
        self.assertIsNone(available["blocker"])
        self.assertEqual(available["center_world"], blocked["center_world"])
        self.assertAlmostEqual(available["center_world"][1], 1.875, places=4)
        self.assertAlmostEqual(available["travel_m"], 2.1287, places=3)
        self.assertFalse(self.reports["available"]["ready"])
        self.assertTrue(self.reports["moved"]["ready"])
        self.assertGreater(self.reports["moved"]["open_paths"], 0)


if __name__ == "__main__":
    unittest.main()
