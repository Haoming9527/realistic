"""Check verdicts, critique requirements and saved review history."""

import json

from .fixtures import finding, picture, report


class VerdictCases:
    def test_full_confidence_cannot_replace_a_reason_for_passing(self):
        for mode, pictures, votes in (
            ("still", ["--still", "first.png"], ["pass"]),
            ("film", self.frames, ["pass", "pass"]),
        ):
            with self.subTest(mode=mode):
                self.log = self.root / (mode + ".json")
                self.cli("prepare", *pictures)
                initial = self.log.read_bytes()
                reason = "The sill casts a shadow that follows the uneven brickwork."
                # A legacy approval with a reason and maximum confidence is still too weak.
                self.cli(
                    "record", "--reviewer", "r1", "--views", *votes,
                    "--overall", "pass", "--confidence", "100", "--reason", reason, code=2,
                )
                passed = report(*votes, confidence=100)
                passed.pop("reason")
                self.record("r1", passed, code=2)
                self.record("r1", {**passed, "reason": " \t"}, code=2)
                self.assertEqual(self.log.read_bytes(), initial)
                result = self.record("r1", {**passed, "reason": reason})
                self.assertEqual(result["state"], "approved")
                self.assertEqual(self.cli("handoff")["rounds"][0]["reason"], reason)

    def test_invalid_saved_approval_cannot_bypass_still_verification(self):
        still = ["--still", "first.png"]
        self.cli("prepare", *still)
        self.record("r1", report("pass"))
        original = json.loads(self.log.read_text())
        self.assertEqual(original["schema"], "realistic-review-v2")
        self.assertEqual(original["strict_from"], 1)
        verdict = original["rounds"][0]
        damaged = [
            {k: v for k, v in original.items() if k != "mode"},
            {**original, "mode": "unknown"},
            {**original, "mode": "sequence"},
            {**original, "size": [True, 5]},
            {**original, "frames": {"A": 0}},
            {**original, "rounds": [{"views": {"A": "pass"}, "overall": "pass"}]},
        ]
        for key in (
            "reviewer", "reason", "views", "findings", "pixels",
            "pictures", "preserve", "reconsider", "confidence",
        ):
            damaged.append(
                {**original, "rounds": [{k: v for k, v in verdict.items() if k != key}]}
            )
        for bad in (
            {"reviewer": ""},
            {"reason": " "},
            {"views": {"A": "fail"}},
            {"findings": [{"picture": "A", "issue": "floating"}]},
            {"pixels": ["bad"]},
            {"changes": ["Unmotivated change"]},
        ):
            damaged.append({**original, "rounds": [{**verdict, **bad}]})
        for i, invalid in enumerate(damaged):
            with self.subTest(case=i):
                data = json.dumps(invalid)
                self.log.write_text(data)
                self.cli("status", code=2)
                self.cli("status", *still, code=2)
                self.cli("handoff", code=2)
                self.assertEqual(self.log.read_text(), data)

    def test_legacy_sequence_keeps_passing_view_and_rejects_bad_history(self):
        self.cli("prepare", *self.frames)
        doc = json.loads(self.log.read_text())
        doc.pop("mode")  # The first review helper only accepted sequences.
        doc["schema"] = "realistic-review-v1"
        doc.pop("strict_from")
        doc["rounds"][0].update(
            reviewer="r1",
            views={"A": "pass", "B": "fail"},
            overall="fail",
            findings=[{"picture": "B", "issue": "Cardboard window."}],
        )
        self.log.write_text(json.dumps(doc))
        self.assertEqual(self.cli("status", code=1)["state"], "needs_changes")
        picture(self.root / "second.png", seed=42)
        self.cli(
            "prepare", *self.frames, "--change", "Gave B a view through the window."
        )
        passed = report("pass", "pass")
        self.record("r2", {k: v for k, v in passed.items() if k != "pictures"}, code=2)
        self.record("r2", passed)
        self.assertEqual(self.cli("status")["state"], "approved")
        original = json.loads(self.log.read_text())
        self.assertEqual(original["schema"], "realistic-review-v2")
        self.assertEqual(original.pop("strict_from"), 2)
        before, after = original["rounds"]
        self.assertEqual(before, doc["rounds"][0])
        # Older sequences could pass without observations or a recorded reason.
        original["schema"] = "realistic-review-v1"
        for key in ("pictures", "preserve", "reconsider", "continuity", "reason"):
            after.pop(key)
        self.log.write_text(json.dumps(original))
        self.assertEqual(self.cli("status", code=1)["state"], "legacy_pass")
        first, second = self.cli("handoff")["rounds"]
        self.assertEqual(second["overall"], "pass")
        self.assertEqual(first["findings"], before["findings"])
        self.assertNotIn("reason", first)
        self.assertNotIn("reason", second)
        for old, new in [
            ({"reviewer": "R2"}, {}),
            ({"findings": []}, {}),
            ({"views": {"A": "pass"}}, {}),
            ({"inputs": {"stage": "a" * 64}}, {}),
            ({}, {"changes": []}),
            ({}, {"pixels": ["c" * 64, before["pixels"][1]]}),
            ({}, {"pixels": [before["pixels"][1], "c" * 64]}),
            ({}, {"pixels": after["pixels"][:1] * 2}),
        ]:
            with self.subTest(old=old, new=new):
                original["rounds"] = [{**before, **old}, {**after, **new}]
                self.log.write_text(json.dumps(original))
                self.cli("status", code=2)

    def test_set_only_failure_can_be_repaired_in_one_view(self):
        self.cli("prepare", *self.frames)
        failed = report(
            "pass", "pass", overall="fail",
            continuity=["broken", "The wet road in A is suddenly dry in B."],
            reason="The pavement dries between adjacent frames.",
            findings=[finding("A", "Weather changes between A and B.")],
        )
        self.record("r1", failed)
        picture(self.root / "second.png", seed=22)
        self.cli("prepare", *self.frames, "--change", "Matched B to the weather in A.")
        self.assertEqual(self.cli("status", code=1)["state"], "pending")

    def test_failed_picture_decides_set_without_overruling_inconclusive_view(self):
        self.cli("prepare", *self.frames)
        initial = self.log.read_bytes()
        failed = report("fail", "inconclusive")
        failed.pop("reason")
        self.record("r1", failed, code=2)
        self.assertEqual(self.log.read_bytes(), initial)
        reason = "The tire floats in A. Spray hides the contact patch in B."
        result = self.record("r1", {**failed, "reason": reason})
        self.assertEqual(result["state"], "needs_changes")
        entry = self.cli("handoff")["rounds"][0]
        self.assertEqual(entry["views"], {"A": "fail", "B": "inconclusive"})
        self.assertEqual(entry["overall"], "fail")
        self.assertEqual(entry["reason"], reason)
        self.assertEqual(entry["pictures"], failed["pictures"])

    def test_inconclusive_view_blocks_approval_but_allows_continuity_failure(self):
        self.cli("prepare", *self.frames)
        initial = self.log.read_bytes()
        reason = "Glare obscures the surface of the door in B."
        for votes in (["pass", "inconclusive"], ["inconclusive", "inconclusive"]):
            for overall in ("pass", "fail"):
                with self.subTest(votes=votes, overall=overall):
                    response = report(*votes, overall=overall, reason=reason)
                    self.record("r1", response, code=2)
                    self.assertEqual(self.log.read_bytes(), initial)
        failed = report(
            "pass", "inconclusive", overall="fail",
            reason="Glare hides the finish in B, but the hinges change sides.",
            continuity=["broken", "The door opens in the wrong direction in B."],
            findings=[finding("B", "The hinges move from the left jamb to the right.")],
        )
        result = self.record("r1", failed)
        self.assertEqual(result["state"], "needs_changes")

    def test_critique_preserves_order_and_distinguishes_proposals_from_changes(self):
        self.cli("prepare", *self.frames)
        critiques = [
            finding(
                "B",
                "Lower left, daylight shows beneath the rear tire.",
                explanation="The wheel carries weight but its shadow starts across a gap.",
                suggested_repair="Adjust the hub height to meet the paving.",
                verification="Check the close crop for a continuous contact shadow.",
            ),
            finding("A", "Far railing lacks a support."),
            finding(
                "A",
                "Repeated dent by the gate.",
                explanation="A distinct mark repeats.",
                suggested_repair="Vary the source patch.",
                verification="Check the gate in the selected wide frame.",
            ),
            finding("B", "Left mirror shows blank sky."),
            finding("A", "Fence edge glows."),
        ]
        reason = "The missing tire contact makes the car look suspended."
        self.record("r01", report("fail", "fail", reason=reason, findings=critiques))
        failed = self.cli("handoff")["rounds"][0]
        self.assertEqual(failed["reason"], reason)
        self.assertEqual(failed["changes"], [])
        self.assertEqual(failed["findings"], critiques)
        picture(self.root / "second.png", seed=180)
        change = "Corrected the local road height beneath the rear tire."
        self.cli("prepare", *self.frames, "--change", change, code=2)  # A failed too.
        picture(self.root / "first.png", seed=181)
        self.cli("prepare", *self.frames, "--change", change)
        passed = "Both wheels meet the paving and the gate reads as supported."
        self.record("r02", report("pass", "pass", reason=passed))
        handoff = self.cli("handoff")
        self.assertEqual(handoff["state"], "approved")
        before, after = handoff["rounds"]
        self.assertEqual(before, failed)
        self.assertEqual(after["reason"], passed)
        self.assertEqual(after["findings"], [])
        self.assertEqual(after["changes"], [change])

    def test_incomplete_or_excessive_critique_keeps_round_pending(self):
        self.cli("prepare", *self.frames)
        initial = self.log.read_bytes()
        failed = report("pass", "fail")
        critique, = failed["findings"]
        cases = {
            "unknown picture": {**failed, "findings": [{**critique, "picture": "C"}]},
            "too many": {**failed, "findings": [critique] * 6},
            "finding on pass": report("pass", "pass", findings=[critique]),
            "blank pass reason": report("pass", "pass", reason=" "),
            "blank fail reason": {**failed, "reason": ""},
        }
        for key in critique:
            partial = {k: v for k, v in critique.items() if k != key}
            cases["missing " + key] = {**failed, "findings": [partial]}
            cases["blank " + key] = {**failed, "findings": [{**critique, key: " "}]}
        for name, response in cases.items():
            with self.subTest(case=name):
                self.record("r01", response, code=2)
                self.assertEqual(self.log.read_bytes(), initial)

    def test_bad_verdicts_leave_round_open(self):
        self.cli("prepare", *self.frames)
        initial = self.log.read_bytes()
        passed = report("pass", "pass")
        self.record("one", passed, "--reviewer", "another", code=2)
        self.record("one", passed, "--report", "private-report.json", code=2)
        cases = {
            "missing view": report("pass"),
            "failed view": report("fail", "pass", overall="pass", findings=[]),
            "no findings": report("fail", "pass", findings=[]),
            "wrong view": report("fail", "pass", findings=[finding("B", "Floating curb.")]),
        }
        for confidence in (-0.1, 100.1, float("nan"), float("inf")):
            cases[f"confidence {confidence}"] = {**passed, "confidence": confidence}
        for name, response in cases.items():
            with self.subTest(case=name):
                self.record("one", response, code=2)
                self.assertEqual(self.log.read_bytes(), initial)
