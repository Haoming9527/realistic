"""Check revisions, retained inputs, baselines and human decisions."""

import json
from pathlib import Path

from .fixtures import finding, picture, report


class RevisionCases:
    def test_photograph_needs_a_new_review_after_correction(self):
        original = ["--still", "first.png"]
        updated = ["--still", "second.png"]
        self.cli("prepare", *original, *self.frames, code=2)
        self.cli("prepare", *original, *updated, code=2)
        packet = self.cli("prepare", *original)
        self.assertEqual(packet["pictures"], ["A.png"])
        neutral = self.cli("brief", "--packet", packet["packet"])
        copy = Path(packet["packet"]) / "A.png"
        self.assertNotIn(b"private", copy.read_bytes())
        self.assertEqual(self.cli("status", code=1)["state"], "pending")
        fault = finding(
            "A",
            "Bright line at bottom left.",
            explanation="Daylight under the tire breaks ground contact.",
            suggested_repair="Check the gap between pavement and wheel.",
            verification="Expect a dark contact patch at the load point.",
        )
        failed = report("fail", findings=[fault])
        failed.pop("reason")
        self.record("fresh", failed, code=2)
        failed["reason"] = "The wheel appears to float."
        short = {"picture": "A", "issue": "Gap"}
        self.record("fresh", {**failed, "findings": [short]}, code=2)
        result = self.record("fresh", failed)
        status = self.cli("status", *original, code=1)
        self.assertEqual(status["state"], "needs_changes")
        self.assertEqual(result["repair"], status["repair"])
        self.assertEqual(status["repair"]["findings"], [fault])
        change = ["--change", "Restored tire contact on the time machine."]
        self.cli("prepare", *self.frames, *change, code=2)
        self.cli("prepare", *original, *change, code=2)
        packet = self.cli("prepare", *updated, *change, "--brief")
        directory = packet.pop("packet")
        self.assertEqual(packet, neutral)
        self.assertEqual(self.cli("brief", "--packet", directory), neutral)
        for private in (
            fault["suggested_repair"], failed["preserve"], failed["reconsider"],
        ):
            self.assertNotIn(private, packet["brief"])
        passed = report("pass")
        self.record("FRESH", passed, code=2)
        self.record("another", passed)
        self.cli("status", code=2)
        self.cli("status", *original, code=2)
        self.assertTrue(self.cli("status", *updated)["verified_pixels"])
        picture(self.root / "identical.png", seed=9, filtered=False)
        verified = self.cli("status", "--still", "identical.png")
        self.assertEqual(verified["state"], "approved")
        self.assertEqual(verified["mode"], "still")
        self.cli("prepare", *original, *change, code=2)
        handoff = json.dumps(self.cli("handoff"))
        self.assertNotIn("second.png", handoff)
        self.assertNotIn("private-report.json", handoff)
        self.assertIn("pavement", handoff)

    def test_human_acceptance_preserves_failure_and_checks_delivery(self):
        still = ["--still", "first.png"]
        stage = self.root / "scene.blend"
        stage.write_bytes(b"original")
        source = ["--input", "stage", stage.name]
        folder = self.cli("prepare", *still, *source)["packet"]
        accept = ["--round", "1", "--decision", "accept"]
        self.cli("ask", "--packet", folder, code=2)
        self.cli("human", *accept, code=2)
        self.record("r1", report("fail"))
        request = self.cli("ask", "--packet", folder)
        self.assertEqual(request["pictures"], ["A.png"])
        self.assertEqual(request["round"], 1)
        self.assertTrue(request["question"])
        self.cli("ask", "--packet", folder, code=2)
        self.assertEqual(self.cli("status", *source, code=1)["state"], "awaiting_human")
        change = ["--still", "second.png", *source, "--change", "Lowered the wheel."]
        self.cli("prepare", *change, code=2)
        self.cli("human", *accept)
        self.cli("human", "--round", "1", "--decision", "revise", code=2)
        self.cli("prepare", *change, code=2)
        entry = self.cli("handoff")["rounds"][0]
        self.assertEqual(entry["overall"], "fail")
        self.assertEqual(entry["human"]["decision"], "accept")
        self.cli("status", *source, code=2)
        self.cli("status", "--still", "second.png", *source, code=2)
        self.cli("status", *still, code=2)
        verified = self.cli("status", *still, *source)
        self.assertEqual(verified["state"], "accepted")
        self.assertEqual(verified["blind_verdict"], "fail")
        self.assertTrue(verified["verified_pixels"])
        self.assertEqual(verified["verified_inputs"], ["stage"])
        stage.write_bytes(b"changed")
        self.cli("status", *still, *source, code=2)

    def test_human_revision_after_pass_needs_new_pixels_and_reviewer(self):
        folder = self.cli("prepare", *self.frames)["packet"]
        passed = report(
            "pass", "pass",
            reason="The window light falls across the same boards in both frames.",
        )
        self.record("r1", passed)
        photo = Path(folder) / "A.png"
        clean = photo.read_bytes()
        photo.write_bytes((self.root / "first.png").read_bytes())
        self.cli("ask", "--packet", folder, code=2)
        self.assertEqual(self.cli("status")["state"], "approved")
        photo.write_bytes(clean)
        self.cli("ask", "--packet", folder)
        self.assertEqual(self.cli("status", code=1)["state"], "awaiting_human")
        feedback = "Warm the window light."
        revise = ["--round", "1", "--decision", "revise", "--feedback", feedback]
        result = self.cli("human", *revise)
        self.assertEqual(result["repair"]["user_feedback"], feedback)
        self.assertEqual(result["repair"]["findings"], [])
        self.cli("human", *revise, code=2)
        self.assertEqual(self.cli("status", code=1)["state"], "needs_changes")
        change = ["--change", "Warmed the window light."]
        self.cli("prepare", *self.frames, *change, code=2)
        picture(self.root / "first.png", seed=42)
        self.cli("prepare", *self.frames, *change)
        self.record("r1", passed, code=2)
        self.record("r2", passed)
        self.cli("ask", "--packet", folder, code=2)
        self.cli("human", "--round", "1", "--decision", "accept", code=2)
        self.cli("human", "--round", "2", "--decision", "accept")
        self.assertEqual(self.cli("status")["state"], "accepted")
        first, second = self.cli("handoff")["rounds"]
        self.assertEqual(first["overall"], "pass")
        self.assertEqual(first["human"]["decision"], "revise")
        self.assertEqual(first["human"]["feedback"], feedback)
        self.assertEqual(second["human"]["decision"], "accept")

    def test_reviewed_inputs_must_match_before_render(self):
        stage = self.root / "sensitive location.blend"
        stage.write_bytes(b"original")
        grade = self.root / "look.py"
        grade.write_bytes(b"grade")
        sources = [
            "--input",
            "stage",
            stage.name,
            "--input",
            "private-grade",
            grade.name,
        ]
        self.cli("prepare", *self.frames, *sources, *sources, code=2)
        self.cli("prepare", *self.frames, "--input", "empty", "missing", code=2)
        self.cli("prepare", *self.frames, *sources)
        self.cli("status", *sources, code=1)
        self.assertNotIn(stage.name, self.log.read_text())
        self.record("one", report("pass", "pass"))
        self.cli("status", code=2)
        self.cli("status", *sources[:3], code=2)
        self.assertEqual(
            self.cli("status", *sources)["verified_inputs"], ["private-grade", "stage"]
        )
        self.assertNotIn("private-grade", json.dumps(self.cli("handoff")))
        grade.write_bytes(b"later")
        self.cli("status", *sources, code=2)
        grade.write_bytes(b"grade")
        self.assertEqual(self.cli("status", *sources)["state"], "approved")

    def keep(self, number, *inputs, code=0):
        return self.cli(
            "keep", "--round", str(number), "--source", f"private-snapshot-{number}",
            "--protect", "Stone relief", "--evidence", "Chips cast fine shadows.",
            *inputs, code=code,
        )

    def test_higher_confidence_failure_does_not_replace_the_baseline(self):
        original = self.cli("prepare", *self.frames, "--brief")
        floating = finding("A", "Floating curb.")
        first = self.record(
            "r1", report("fail", "pass", findings=[floating], confidence=68)
        )
        self.assertNotIn("baseline", first["repair"])
        kept = self.keep(1)
        self.assertEqual(kept["state"], "needs_changes")
        baseline = kept["repair"]["baseline"]
        self.assertEqual(baseline["round"], 1)
        self.assertEqual(baseline["source"], "private-snapshot-1")
        self.assertEqual(baseline["protect"], "Stone relief")
        self.assertEqual(baseline["evidence"], "Chips cast fine shadows.")

        picture(self.root / "first.png", seed=2)
        base = ["--base-round", "1"]
        change = ["--change", "Lowered the curb."]
        self.cli("prepare", *self.frames, *change, code=2)
        self.cli("prepare", *self.frames, *base, code=2)
        revised = self.cli("prepare", *self.frames, *base, *change, "--brief")
        self.assertEqual(set(revised), set(original))
        self.assertEqual(revised["brief"], original["brief"])
        self.keep(1, code=2)
        flat = finding(
            "A", "Flat stone.",
            explanation="The stone chips lose their relief in raking light.",
            suggested_repair="Restore the depth of the stone chips.",
            verification="Check their shadows against the first version.",
        )
        second = self.record(
            "r2", report("fail", "pass", findings=[flat], confidence=90)
        )
        self.assertEqual(second["state"], "needs_changes")
        repair = second["repair"]
        self.assertEqual(repair, self.cli("status", code=1)["repair"])
        self.assertEqual(repair["verdict_confidence"], {"baseline": 68, "latest": 90})
        self.assertEqual(
            repair["baseline"], {**baseline, "findings": first["repair"]["findings"]}
        )
        self.assertEqual(repair["findings"][0]["issue"], "Flat stone.")

        change = ["--change", "Raised the road under the original curb."]
        picture(self.root / "first.png", seed=0, depth=16)
        picture(self.root / "second.png", seed=4)
        self.cli("prepare", *self.frames, *base, *change, code=2)
        picture(self.root / "first.png", seed=3)
        self.cli("prepare", *self.frames, "--base-round", "2", *change, code=2)
        self.cli("prepare", *self.frames, *base, *change)
        passed = report(
            "pass", "pass", confidence=82.5,
            reason="The curb meets the road and the stone retains its relief.",
        )
        self.record("r3", passed)
        self.assertEqual(self.cli("status")["state"], "approved")
        self.keep(1, code=2)
        rounds = json.loads(self.log.read_text())["rounds"]
        self.assertEqual([r["confidence"] for r in rounds], [68, 90, 82.5])
        self.assertEqual([r["base_round"] for r in rounds[1:]], [1, 1])
        handoff = json.dumps(self.cli("handoff"))
        for key in ("source", "protect", "evidence"):
            self.assertNotIn(baseline[key], handoff)

    def test_keep_checks_inputs_of_the_selected_round(self):
        stage = self.root / "private-stage.blend"
        inputs = ["--input", "stage", stage.name]
        still = ["--still", "first.png", *inputs]
        for n, confidence in enumerate((0, 100), 1):
            stage.write_text(f"revision {n}")
            picture(self.root / "first.png", seed=n)
            change = ["--change", "Lowered the wheel."] if n == 2 else []
            self.cli("prepare", *still, *change)
            self.record(f"r{n}", report("fail", confidence=confidence))
        self.keep(2, *inputs)
        saved = self.log.read_bytes()
        self.keep(1, code=2)
        self.keep(1, *inputs, code=2)
        self.keep(3, *inputs, code=2)
        self.assertEqual(self.log.read_bytes(), saved)
        copy = self.root / "private-archive.blend"
        copy.write_text("revision 1")
        archived = ["--input", "stage", copy.name]
        kept = self.keep(1, *archived)
        self.assertEqual(kept["repair"]["baseline"]["round"], 1)
        self.cli("human", "--round", "2", "--decision", "accept")
        self.keep(2, *inputs, code=2)
        self.assertEqual(self.cli("status", *still)["state"], "accepted")
        handoff = json.dumps(self.cli("handoff"))
        for name in (stage.name, copy.name, "private-snapshot"):
            self.assertNotIn(name, handoff)

    def test_failure_and_retry(self):
        self.cli("prepare", *self.frames)
        self.cli("prepare", *self.frames, "--change", "test", code=2)
        failed = report("pass", "fail")
        self.record("M1", failed)
        self.assertEqual(self.cli("status", code=1)["state"], "needs_changes")
        self.record("M1", failed, code=2)
        change = ["--change", "Lowered the wheel in B into contact with the road."]
        # Same visible content after changing filters, bit depth and opacity layout.
        picture(self.root / "first.png", depth=16, filtered=False)
        self.cli("prepare", *self.frames, *change, code=2)
        swapped = ["--frame", "24", "second.png", "--frame", "81", "first.png"]
        self.cli("prepare", *swapped, *change, code=2)
        picture(self.root / "first.png", seed=3)
        self.cli("prepare", *self.frames, code=2)
        self.cli("prepare", *self.frames[:4], "82", "second.png", *change, code=2)
        saved = self.log.read_bytes()
        self.cli("prepare", *self.frames, *change, code=2)  # Only passing A changed.
        self.cli("prepare", *swapped, *change, code=2)  # Failed B relabeled as A.
        self.assertEqual(self.log.read_bytes(), saved)
        picture(self.root / "second.png", seed=20)
        self.cli("prepare", *self.frames, *change)
        success = report("pass", "pass")
        self.record("m1", success, code=2)
        self.record("M2", success)
        history = self.cli("handoff")
        self.assertEqual(history["state"], "approved")
        self.assertEqual(history["round"], 2)
        self.assertEqual(history["frames"], {"A": 24, "B": 81})
        for entry, response in zip(history["rounds"], (failed, success)):
            for key, value in response.items():
                self.assertEqual(entry[key], value)
        self.assertEqual(history["rounds"][1]["changes"], [change[-1]])
        self.assertNotIn("packet", json.dumps(history))
        self.assertNotIn("pixels", json.dumps(history))

    def test_frame_zero_survives_preparation_and_locked_revisions(self):
        frames = ["--frame", "0", *self.frames[2:]]
        self.cli("prepare", *frames)
        self.assertEqual(self.cli("status", code=1)["state"], "pending")
        self.assertEqual(json.loads(self.log.read_text())["frames"], {"A": 0, "B": 81})
        self.record("first", report("pass", "fail"))
        picture(self.root / "second.png", seed=45)
        change = ["--change", "Restored tire contact."]
        self.cli("prepare", *self.frames, *change, code=2)
        self.cli("prepare", *frames, *change)
        self.assertEqual(self.cli("status", code=1)["state"], "pending")

    def test_repeated_failures_keep_original_constraints(self):
        change = ["--change", "Adjusted the support height"]
        for attempt in range(8):
            picture(self.root / "first.png", seed=attempt)
            self.cli("prepare", *self.frames, *(change if attempt else []))
            self.record(f"r{attempt}", report("fail", "pass"))
        picture(self.root / "first.png", seed=0)
        self.cli("prepare", *self.frames, *change, code=2)
        for file in ["first.png", "second.png"]:
            picture(self.root / file, width=4)
        self.cli("prepare", *self.frames, *change, code=2)
        self.assertEqual(self.cli("status", code=1)["round"], 8)
