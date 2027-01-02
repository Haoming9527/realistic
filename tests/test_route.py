"""Check selection rules and the handoff to an isolated scene validator."""

import json
import shutil
import subprocess
import sys
import unittest
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from skills.realistic.scripts import route, validate_scene


SKILL = Path(route.__file__).resolve().parents[1]


class RouteTests(unittest.TestCase):
    def test_supported_choices_resolve_to_installed_guides(self):
        for engine, output, issue in product(route.ENGINES, route.LIMITS, route.CHECKS):
            with self.subTest(engine=engine, output=output, issue=issue):
                advice = route.choose(engine, output, issue)
                self.assertTrue(advice["first"] and advice["verify"])
                self.assertNotIn("passed", advice)
                self.assertTrue(advice["guides"])
                for file in advice["guides"]:
                    self.assertTrue((SKILL / file).is_file(), file)
                if output == "film":
                    self.assertIn("locked stills", advice["budget"])

    def test_material_and_sampling_advice_stay_distinct(self):
        for engine, output in product(route.ENGINES, route.LIMITS):
            with self.subTest(engine=engine, output=output):
                surface = route.choose(engine, output, "surface")
                self.assertIn("references/scene/look.md", surface["guides"])
                self.assertIn("references/" + route.ENGINES[engine], surface["guides"])
                self.assertEqual("Kit.surface" in surface["first"], engine == "godot")
                detail = route.choose(engine, output, "detail")
                self.assertIn("references/scene/detail.md", detail["guides"])
                self.assertNotIn("Kit.surface", detail["first"])

    def test_motion_does_not_always_invalidate_a_bake(self):
        for engine, expected in [
            ("threejs", "bakeHybrid"), ("godot", "LightmapGI"), ("unreal", "lightmap"),
        ]:
            with self.subTest(engine=engine):
                fixed = route.choose(engine, "interactive", "bounce", fixed=True)
                changing = route.choose(engine, "interactive", "bounce")
                self.assertIn(expected, fixed["first"])
                self.assertNotIn(expected, changing["first"])
                self.assertIn("live GI", changing["first"])
        self.assertIn("spotlights", route.choose("threejs", "interactive", "bounce", True)["first"])
        for fixed in (True, False):
            self.assertIn("Cycles", route.choose("blender", "photo", "bounce", fixed)["first"])

    def test_picker_uses_engine_and_output(self):
        for engine, adapter in [
            ("blender", "blender_bounds"), ("threejs", "sceneBounds"),
            ("godot", "scene_bounds.gd"), ("unreal", "unreal_bounds"),
        ]:
            with self.subTest(engine=engine):
                self.assertIn(adapter, route.choose(engine, "photo", "contact")["first"])
                photo = route.choose(engine, "photo", "exposure")
                film = route.choose(engine, "film", "exposure")
                self.assertNotEqual(photo["first"], film["first"])
        self.assertIn("check_renderer.gd", route.choose("godot", "interactive", "reflection")["first"])

    def test_locked_film_avoids_extra_captures(self):
        film = route.choose("godot", "film", "reflection")
        self.assertNotIn("check_renderer.gd", film["first"])
        self.assertIn("locked stills", film["first"])
        for engine in route.ENGINES:
            crossing = route.choose(engine, "film", "continuity")
            self.assertIn("four existing captures", crossing["verify"])
            self.assertIn("without extra views", crossing["verify"])

    def test_motion_checks_match_the_medium(self):
        for engine in route.ENGINES:
            self.assertIn("native projection", route.choose(engine, "film", "motion")["first"])
            self.assertIn("constraints", route.choose(engine, "interactive", "motion")["first"])
            self.assertIn("shutter", route.choose(engine, "photo", "motion")["first"])
        self.assertIn("linearLuminance, dt, metres", route.choose("threejs", "interactive", "exposure")["first"])


class InstalledRoute(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory(prefix="route check ")
        self.addCleanup(folder.cleanup)
        self.project = Path(folder.name).resolve()
        self.skill = shutil.copytree(
            SKILL, self.project / "installed skill",
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )

    def invoke(self, name, *args, code=0):
        result = subprocess.run(
            [sys.executable, "-EBS", self.skill / "scripts" / name, *args],
            cwd=self.project, text=True, capture_output=True, timeout=10,
        )
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        return result.stderr if code == 2 else json.loads(result.stdout)

    def test_production_routes(self):
        for engine, tool in zip(route.ENGINES, ("preflight.py", "renderer.info", "Performance", "stat RHI")):
            for output in route.LIMITS:
                advice = route.choose(engine, output, "capacity")
                self.assertIn(tool, advice["first"])
                self.assertIn("capacity.py", advice["first"])
                resume = route.choose(engine, output, "resume")
                self.assertEqual("production.py frames" in resume["first"], output == "film")
                self.assertIn("production.py stage", route.choose(engine, output, "growth")["first"])
                self.assertIn("production.py stage", route.choose(engine, output, "handoff")["first"])

    def test_stage_gate(self):
        args = ("production.py", "stage", "same target")
        base = self.invoke(*args, "--metric", "calls", "8", "--metric", "nodes", "3")
        path = self.project / "baseline.json"
        path.write_text(json.dumps(base))
        current = self.invoke(*args, "--metric", "calls", "10", "--limit", "calls", "10",
                              "--previous", path)
        self.assertEqual(current["delta"], {"calls": 2})
        self.assertEqual(current["no_longer_measured"], ["nodes"])
        self.invoke(*args, "--metric", "calls", "11", "--limit", "calls", "10", code=1)
        self.invoke(*args, "--limit", "calls", "10", code=1)
        self.invoke("production.py", "stage", "other", "--metric", "nodes", "4",
                    "--previous", path, code=2)

    def test_dependencies(self):
        first, other = self.project / "one", self.project / "two"
        args = ("production.py", "stage", "pack", "--require", first, "--require", other, "--duplicates")
        first.write_bytes(b"ab")
        self.invoke(*args, code=1)
        other.write_bytes(b"ab")
        report = self.invoke(*args, "--limit", "file_bytes", "4")
        self.assertEqual(len(report["duplicate_files"]), 1)
        other.write_bytes(b"cd")
        self.assertEqual(self.invoke(*args)["duplicate_files"], [])
        self.invoke(*args, "--limit", "file_bytes", "3", code=1)

    def test_partial_sequence(self):
        args = ("production.py", "frames", self.project, "take-###.exr", "7", "9")
        (self.project / "take-007.exr").write_bytes(b"nonempty")
        (self.project / "take-009.exr").touch()
        report = self.invoke(*args, code=1)
        self.assertEqual(report["missing"], [8])
        self.assertEqual(report["empty"], [9])
        for i in (8, 9):
            (self.project / f"take-{i:03}.exr").write_bytes(b"nonempty")
        self.assertFalse(self.invoke(*args)["decode_checked"])
        self.invoke("production.py", "frames", self.project, "fixed.exr", "7", "9", code=2)

    @unittest.skipUnless(shutil.which("ffmpeg"), "requires ffmpeg")
    def test_decode_distinguishes_nonempty_corruption(self):
        (self.project / "01.ppm").write_bytes(b"P6\n1 1\n255\nabc")
        (self.project / "02.ppm").write_bytes(b"corrupt")
        report = self.invoke("production.py", "frames", self.project, "##.ppm", "1", "2",
                             "--decode", code=1)
        self.assertEqual(report["decode_failed"], [2])

    def test_manifest_protocol(self):
        for behavior in set(validate_scene.CHECKS.values()):
            target = self.project / (behavior + " test.json")
            advice = self.invoke("route.py", "godot", "photo", behavior, "--plan-out", target)
            self.assertIn("pending", advice)
            self.assertEqual(json.loads(target.read_text()), validate_scene.plan([behavior]))

    def test_physical_check_accepts_local_change_and_rejects_shared_drift(self):
        target = self.project / "evidence.json"
        self.invoke("route.py", "threejs", "interactive", "bounce", "--fixed", "--plan-out", target)
        manifest = json.loads(target.read_text())
        spec = manifest["captures"]["bounce"]
        spec.update(
            before="cool.ppm", after="warm.ppm", receiver=[0, 0, 1, 1],
            control=[1, 0, 1, 1], min_signal=20, max_drift=2,
        )
        target.write_text(json.dumps(manifest), encoding="utf-8")
        header = b"P6\n2 1\n255\n"
        cool, warm = bytes([60, 90, 120]), bytes([120, 90, 60])
        (self.project / spec["before"]).write_bytes(header + cool + cool)
        for control, code in [(cool, 0), (warm, 1)]:
            (self.project / spec["after"]).write_bytes(header + warm + control)
            result = self.invoke("validate_scene.py", target, code=code)
            self.assertEqual(result["passed"], code == 0)

    def test_reject_conflicting_requests_and_protect_prior_work(self):
        target = self.project / "protected.json"
        self.invoke("route.py", "unreal", "film", "reflection", "--fixed", code=2)
        self.invoke("route.py", "blender", "photo", "contact", "--plan-out", target, code=2)
        self.assertFalse(target.exists())
        target.write_text("existing evidence", encoding="utf-8")
        self.invoke("route.py", "unreal", "film", "reflection", "--plan-out", target, code=2)
        self.assertEqual(target.read_text(), "existing evidence")
