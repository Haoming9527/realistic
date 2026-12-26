"""Run the installed scene checker against small controlled image pairs."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

CHECK = (
    Path(__file__).resolve().parents[1] / "skills/realistic/scripts/validate_scene.py"
)


class SceneChecks(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def image(self, name, *values):
        rgb = bytes(
            v
            for value in values
            for v in (value if isinstance(value, tuple) else (value,) * 3)
        )
        (self.root / name).write_bytes(f"P6\n{len(values)} 1\n255\n".encode() + rgb)
        return name

    def invoke(self, *args, code=0):
        result = subprocess.run(
            [sys.executable, "-EBS", CHECK, *args],
            cwd=self.root,
            check=False,
            capture_output=True,
            text=True,
            timeout=12,
        )
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return json.loads(result.stdout) if code != 2 else result.stderr

    def evaluate(self, data, code=0):
        (self.root / "scene.json").write_text(json.dumps(data))
        return self.invoke("scene.json", code=code)

    def pair(self, start, end):
        return {
            "before": self.image("a", *start),
            "after": self.image("b", *end),
            "receiver": [0, 0, 1, 1],
            "control": [1, 0, 1, 1],
            "min_signal": 8,
            "max_drift": 2,
        }

    def test_propose_checks_from_different_locations(self):
        street = self.invoke(
            "--brief", "Streetlights over rain-slick asphalt cast long shadows."
        )
        self.assertEqual(set(street["captures"]), {"lighting", "reflection", "shadow"})
        (self.root / "brief.txt").write_text(
            "A walk through the doorway. Bounced light in a room without any mirrors.",
            encoding="utf-8",
        )
        room = self.invoke("--prompt-file", "brief.txt")
        self.assertEqual(set(room["captures"]), {"bounce", "continuity"})
        self.assertIn(
            "No supported cues", self.invoke("--brief", "A bare hill.", code=2)
        )
        self.assertIn("No supported cues", self.invoke("--brief", "No lamps.", code=2))

    def test_behaviors_do_not_require_a_known_object(self):
        names = ["lighting", "reflection", "shadow", "continuity", "bounce"]
        direct = self.invoke("--plan", *names)
        mixed = self.invoke(
            "--plan", "window", "lighting", "mirror", "shadow", "doorway", "indirect"
        )
        self.assertEqual(list(direct["captures"]), names)
        self.assertEqual(direct["captures"], mixed["captures"])
        self.assertIn("invalid choice", self.invoke("--plan", "anything", code=2))
        self.assertIn("Missing fields", self.evaluate({"cues": names, "captures": {}}, code=2))

    def test_visible_response_governs_the_result_for_any_source(self):
        pair = self.pair([20, 30], [90, 31])
        for subject in ("A welding arc", "A floating rune"):
            brief = f"{subject} illuminates the surface below."
            self.assertEqual(self.invoke("--brief", brief)["cues"], ["lighting"])
            self.assertTrue(self.evaluate({"brief": brief, "captures": {"lighting": pair}})["passed"])
        self.assertIn("No supported cues", self.invoke("--brief", "It emits no light.", code=2))
        self.assertIn("No supported cues", self.invoke("--brief", "It does not emit light.", code=2))
        direct = self.invoke("--plan", "lighting")
        direct["captures"]["lighting"] = pair
        self.image("b", 20, 30)
        result = self.evaluate(direct, code=1)["checks"]["lighting"]
        self.assertFalse(result["passed"])
        self.assertIn("source", result["inspect"])

    def test_run_from_brief_with_controlled_evidence(self):
        data = {
            "brief": "A lantern on a desk.",
            "captures": {"lighting": self.pair([20, 30], [90, 31])},
        }
        self.assertEqual(self.evaluate(data)["cues"], ["lamp"])
        data["brief"] += " Its reflection in a mirror."
        self.assertIn("Missing fields", self.evaluate(data, code=2))
        data["cues"] = ["lamp"]
        self.assertIn("either cues or brief", self.evaluate(data, code=2))

    def test_colored_donor_and_shadow(self):
        scene = self.invoke("--plan", "indirect", "color-bleeding", "occluder")
        captures = scene["captures"]
        self.assertEqual(set(captures), {"shadow", "bounce"})
        captures["bounce"] = self.pair([(30, 40, 50), 100], [(60, 40, 30), 101])
        captures["shadow"].update(
            before=self.image("empty", 210, 180),
            after=self.image("caster", 170, 180),
            control=[1, 0, 1, 1],
            receiver=[0, 0, 1, 1],
            min_signal=20,
            max_drift=1,
        )
        self.assertTrue(self.evaluate(scene)["passed"])
        self.image("b", (60, 40, 50), 101)  # red increase alone
        checks = self.evaluate(scene, code=1)["checks"]
        self.assertFalse(checks["bounce"]["passed"])
        self.assertTrue(checks["shadow"]["passed"])

    def test_lamp_drift_and_noise(self):
        scene = self.invoke("--plan", "lamp")
        scene["captures"]["lighting"] = self.pair([20, 30], [90, 40])
        report = self.evaluate(scene, code=1)["checks"]["lighting"]
        self.assertIn("Control", report["inspect"])
        self.image("b", 28, 31)  # adjusted change is only seven
        self.assertFalse(self.evaluate(scene, code=1)["passed"])
        self.image("b", 60, 31)
        self.assertTrue(self.evaluate(scene)["passed"])

    def test_reflection_must_move_to_destination(self):
        scene = self.invoke("--plan", "wet-floor")
        scene["captures"]["reflection"] = dict(
            self.pair([160, 40, 30], [30, 40, 30]), arrival=[2, 0, 1, 1]
        )
        self.assertFalse(self.evaluate(scene, code=1)["passed"])
        self.image("b", 30, 40, 160)
        self.assertTrue(self.evaluate(scene)["passed"])

    def test_reverse_direction_flash(self):
        scene = self.invoke("--plan", "doorway")
        scene["captures"]["continuity"].update(
            before=self.image("enter1", 40, 41),
            after=self.image("enter2", 40, 42),
            reverse=[self.image("exit1", 80, 81), self.image("exit2", 80, 200)],
            threshold=3,
            max_fraction=0.1,
            max_tile_pixels=0,
        )
        report = self.evaluate(scene, code=1)["checks"]["continuity"]
        self.assertTrue(report["forward"]["passed"])
        self.assertEqual(report["reverse"]["peak_xy"], [1, 0])
        self.image("exit2", 80, 81)
        self.assertTrue(self.evaluate(scene)["passed"])

    def test_utf8_bom_manifest(self):
        plan = self.invoke("--plan", "window")
        (self.root / "plan.json").write_bytes(json.dumps(plan).encode("utf-8-sig"))
        self.assertIn("Missing capture: lighting-a.png", self.invoke("plan.json", code=2))

    def test_invalid_or_missing_data_never_pass(self):
        scene = self.invoke("--plan", "window", "mirror")
        self.assertIn("Missing capture: lighting-a.png", self.evaluate(scene, code=2))
        del scene["captures"]["reflection"]
        self.assertIn("Missing fields", self.evaluate(scene, code=2))
        scene["cues"] = ["window"]
        pair = self.pair([10, 12], [20])
        scene["captures"]["lighting"] = pair
        self.assertIn("outside", self.evaluate(scene, code=2))
        pair["receiver"] = pair["control"]
        self.assertIn("overlapping", self.evaluate(scene, code=2))
        pair["receiver"] = [0, 0, 1, 1]
        pair["min_signal"] = 0
        self.assertIn("min_signal", self.evaluate(scene, code=2))
