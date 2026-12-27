"""Exercise revision ancestry with synthetic pictures and local file fingerprints."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from .test_review import ReviewCLI, picture, report
else:
    from test_review import ReviewCLI, picture, report


class RevisionCheckpoints(ReviewCLI):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.log = self.root / "private.json"
        for number in range(1, 4):
            picture(self.root / f"{number}.png", seed=number)
        (self.root / "scene").write_bytes(b"original scene")
        (self.root / "light").write_bytes(b"additional lighting")
        self.scene = ["--input", "private-scene", "scene"]
        self.light = ["--input", "private-light", "light"]
        self.cli("prepare", "--still", "1.png", *self.scene)
        self.record("first", report("fail"))

    def keep(self, number, *inputs, code=0):
        return self.cli(
            "keep", "--round", str(number), "--source", f"private-copy-{number}",
            "--protect", "Curb shadow", "--evidence", "The shadow follows the chips.",
            *inputs, code=code,
        )

    def test_pin_a_passing_revision_only_after_a_human_requests_changes(self):
        self.keep(1, *self.scene)
        inputs = [*self.scene, *self.light]
        packet = self.cli(
            "prepare", "--still", "2.png", *inputs, "--base-round", "1",
            "--change", "Restored contact and reflected light.",
        )["packet"]
        self.record("second", report("pass"))
        self.keep(2, *inputs, code=2)
        self.cli("ask", "--packet", packet)
        self.keep(2, *inputs, code=2)
        feedback = "Keep the tire contact and soften the reflection."
        request = self.cli(
            "human", "--round", "2", "--decision", "revise", "--feedback", feedback
        )
        self.assertEqual(request["repair"]["baseline"]["round"], 1)
        self.assertIn("keep", request["repair"]["next"])
        self.keep(2, *self.scene, code=2)
        kept = self.keep(2, *inputs)
        self.assertEqual(kept["repair"]["baseline"]["round"], 2)
        self.assertEqual(kept["blind_verdict"], "pass")
        self.assertEqual(kept["state"], "needs_changes")

        # A saved checkpoint on a pass cannot stand without that explicit decision.
        saved = self.log.read_bytes()
        data = json.loads(saved)
        del data["rounds"][1]["human"]
        self.log.write_text(json.dumps(data))
        self.cli("handoff", code=2)
        self.log.write_bytes(saved)

        change = ["--still", "3.png", "--change", "Softened the reflection."]
        self.cli("prepare", *change, *inputs, "--base-round", "1", code=2)
        self.cli("prepare", *change, *self.scene, "--base-round", "2", code=2)
        self.cli("prepare", *change, *inputs, "--base-round", "2")
        self.record("second", report("pass"), code=2)
        repair = self.record("third", report("fail"))["repair"]
        self.assertEqual(repair["baseline"]["blind_verdict"], "pass")
        self.assertEqual(repair["baseline"]["user_feedback"], feedback)
        self.assertNotIn("verdict_confidence", repair)
        handoff = self.cli("handoff")
        first, second, third = handoff["rounds"]
        self.assertEqual(first["overall"], "fail")
        self.assertEqual(second["base_round"], 1)
        self.assertEqual(second["overall"], "pass")
        self.assertEqual(second["human"], {"decision": "revise", "feedback": feedback})
        self.assertEqual(third["base_round"], 2)
        for private in ("private-copy", "private-scene", "private-light", "checkpoint"):
            self.assertNotIn(private, json.dumps(handoff))

    def test_rollback_keeps_the_selected_inputs_and_drops_discarded_ones(self):
        self.cli(
            "prepare", "--still", "2.png", *self.scene, *self.light,
            "--change", "Added a light to reveal tire contact.",
        )
        self.record("second", report("fail"))
        change = ["--still", "3.png", "--change", "Adjusted the wheel height."]
        self.cli("prepare", *change, *self.scene, code=2)
        self.keep(1, *self.scene)
        base = ["--base-round", "1"]
        self.cli("prepare", *change, *base, *self.light, code=2)
        (self.root / "scene").write_bytes(b"repaired scene")
        self.cli("prepare", *change, *base, *self.scene)
        self.record("third", report("pass"))
        status = self.cli("status", "--still", "3.png", *self.scene)
        self.assertEqual(status["verified_inputs"], ["private-scene"])
        self.assertEqual(self.cli("handoff")["rounds"][2]["base_round"], 1)
        (self.root / "scene").write_bytes(b"original scene")
        self.cli("status", "--still", "3.png", *self.scene, code=2)

        saved = json.loads(self.log.read_bytes())
        self.assertIn("private-light", saved["rounds"][1]["inputs"])
        del saved["rounds"][2]["inputs"]
        self.log.write_text(json.dumps(saved))
        self.cli("handoff", code=2)
        self.cli("status", "--still", "3.png", code=2)
