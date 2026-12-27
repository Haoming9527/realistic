"""Exercise review bookkeeping with small synthetic pixel arrays only."""

import json
import os
import struct
import subprocess
import sys
import unittest
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPT = Path(__file__).resolve().parents[1] / "skills/realistic/scripts/review.py"
PNG = b"\x89PNG\r\n\x1a\n"


def chunk(tag, data):
    return (
        struct.pack(">I", len(data))
        + tag
        + data
        + struct.pack(">I", zlib.crc32(tag + data))
    )


def picture(path, seed=0, width=3, depth=8, alpha=None, filtered=True):
    """Encode five rows using each prediction filter and a private text chunk."""
    channels = 3 if alpha is None else 4
    stride = channels * (depth // 8)
    expected = bytearray()
    encoded = bytearray()
    above = bytes(width * stride)
    for y in range(5):
        row = bytearray()
        for x in range(width):
            for c in range(channels):
                byte = (x * 133 + y * 67 + c * 39 + seed) % 256 if c < 3 else alpha
                row.extend(bytes([byte]) * (depth // 8))
                if c < 3:
                    expected.extend(bytes([byte]) * (depth // 8))
        encoded.append(y if filtered else 0)
        for i, value in enumerate(row):
            a = row[i - stride] if i >= stride else 0
            b = above[i]
            c = above[i - stride] if i >= stride else 0
            paeth = min((a, b, c), key=lambda v: abs(a + b - c - v))
            prediction = [0, a, b, (a + b) // 2, paeth][y] if filtered else 0
            encoded.append((value - prediction) % 256)
        above = row
    header = struct.pack(
        ">IIBBBBB", width, 5, depth, 2 if alpha is None else 6, 0, 0, 0
    )
    path.write_bytes(
        PNG
        + chunk(b"IHDR", header)
        + chunk(b"tEXt", b"Title\0private")
        + chunk(b"IDAT", zlib.compress(encoded, 1))
        + chunk(b"IEND", b"")
    )
    return expected


def finding(label, issue, **details):
    return {
        "picture": label,
        "issue": issue,
        "explanation": "The shadow starts too far from the load point.",
        "suggested_repair": "Align the wheel with the height of the paving.",
        "verification": "Check for a continuous contact shadow under the tire.",
        **details,
    }


def report(*verdicts, **overrides):
    """Build a synthetic reviewer response, independent of the review tool."""
    subjects = {
        "pass": ("photographic", "The tread flattens against the uneven paving."),
        "fail": ("rendered", "A strip of daylight separates the tire from the road."),
        "inconclusive": ("inconclusive", "Spray hides the tire where it meets the road."),
    }
    observations = {
        "A": (
            "Low sunlight picks out the near lane.",
            "The car and railing cast long shadows in the same direction.",
            "Chips in the far curb have short shadows on their right edges.",
        ),
        "B": (
            "The car fills the bend in the road.",
            "The far wall loses contrast behind the spray.",
            "A puddle catches a broken reflection of the railing.",
        ),
        "C": (
            "A rim of sunlight runs along the roof.",
            "The light falls off across the car as it enters the shade.",
            "Distant fence posts soften toward the edge of the frame.",
        ),
    }
    pictures = {}
    for label, verdict in zip("ABC", verdicts):
        first, frame, elsewhere = observations[label]
        pictures[label] = {
            "first": first,
            "frame": ["photographic", frame],
            "subject": list(subjects[verdict]),
            "elsewhere": ["photographic", elsewhere],
            "verdict": verdict,
        }
    faults = [
        finding(label, "Daylight under the loaded tire.")
        for label, verdict in zip("ABC", verdicts)
        if verdict == "fail"
    ]
    result = {
        "pictures": pictures,
        "preserve": "Keep the soft shadow from the railing across the road.",
        "reconsider": (
            "A continuous shadow under the tread could resolve the gap."
            if faults
            else "A gap under the loaded wheel would change my assessment."
        ),
        "reason": (
            "The wheel appears suspended above the paving."
            if faults
            else "The tire contact and the direction of the shadows agree."
        ),
        "confidence": 86,
        "overall": "fail" if faults else "pass",
        "findings": faults,
    }
    if len(verdicts) > 1:
        result["continuity"] = ["consistent", "The sun stays on the driver's side."]
    return {**result, **overrides}


class ReviewCLI(unittest.TestCase):
    def cli(self, action, *args, code=0, script=SCRIPT):
        result = subprocess.run(
            [sys.executable, "-B", "-S", script, action, self.log, *args],
            env={
                **os.environ,
                "TMPDIR": str(self.root),
                "TEMP": str(self.root),
                "TMP": str(self.root),
            },
            cwd=self.root,
            text=True,
            capture_output=True,
            check=False,
            timeout=10,
        )
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        if code == 2:
            self.assertFalse(result.stdout)
            self.assertNotIn("Traceback", result.stderr)
            return None
        return json.loads(result.stdout)

    def record(self, reviewer, response, *args, code=0):
        path = self.root / "private-report.json"
        path.write_text(json.dumps(response), encoding="utf-8")
        if "--packet" not in args:
            args = (*args, "--packet", json.loads(self.log.read_text())["rounds"][-1]["packet"])
        return self.cli(
            "record", "--reviewer", reviewer, "--report", path, *args, code=code
        )


class Review(ReviewCLI):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.log = self.root / "private" / "review.json"
        self.first = picture(self.root / "first.png", alpha=255)
        self.second = picture(self.root / "second.png", seed=9, depth=16)
        self.frames = ["--frame", "24", "first.png", "--frame", "81", "second.png"]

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

    def test_single_frame_is_never_a_sequence_review(self):
        self.cli("prepare", *self.frames[:3], code=2)
        self.cli("prepare", *self.frames)
        self.cli("status", "--still", "first.png", code=2)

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

    def test_distinct_views_use_pixels_not_names_or_bit_depth(self):
        picture(self.root / "copy.png", depth=16, filtered=False)
        self.cli("prepare", *self.frames[:-1], "copy.png", code=2)
        self.assertFalse(self.log.exists())
        self.assertFalse(list(self.root.glob("pictures-*")))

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

    def assert_shared_review_standard(self, brief):
        for term in (
            "premise as given, even if impossible", "photographed together",
            "artificial CGI", "highly critical", "contact", "native",
            "visible evidence", "subjective confidence", "change your mind",
            "physical", "first", "verdict", "other files",
        ):
            self.assertIn(term.casefold(), brief.casefold())
        self.assertNotIn("JSON", brief)
        self.assertNotIn("physically convincing in its own world", brief)

    def test_one_standard_for_all_subjects_and_media(self):
        def brief(name, *args):
            self.log = self.root / (name + ".json")
            return self.cli("prepare", *args, "--brief")["brief"]

        # The picture and its filename cannot select a different review standard.
        (self.root / "dragon.png").write_bytes((self.root / "second.png").read_bytes())
        still = brief("one", "--still", "first.png")
        self.assertEqual(still, brief("two", "--still", "dragon.png"))
        film = brief("film", *self.frames)
        views = brief("views", "--view", "1", "first.png", "--view", "2", "dragon.png")
        self.assertEqual(film, views)
        for question in (still, film):
            self.assert_shared_review_standard(question)
        self.assertIn("genuine camera photograph or artificial CGI", still)
        self.assertNotIn("continuity", still)
        self.assertIn("genuine live-action footage", film)
        self.assertIn("continuity across views", film)
        self.assertNotIn("genuine camera photograph", film)

    def test_report_format_is_a_separate_follow_up_for_the_same_reviewer(self):
        for name, args in (("photo", ("--still", "first.png")), ("set", self.frames)):
            self.log = self.root / (name + ".json")
            packet = self.cli("prepare", *args, "--brief")
            original = self.log.read_bytes()
            follow_up = self.cli(
                "brief", "--packet", packet["packet"], "--report-format"
            )
            self.assertEqual(follow_up["pictures"], packet["pictures"])
            for field in ("JSON", "existing review", "frame", "subject", "elsewhere",
                          "confidence", "findings", "reconsider", "verification"):
                self.assertIn(field, follow_up["brief"])
            self.assertEqual("continuity" in follow_up["brief"], name == "set")
            self.assertNotIn("JSON", packet["brief"])
            self.assertEqual(original, self.log.read_bytes())

    def test_standalone_brief_keeps_local_checks_and_excludes_builder_notes(self):
        script = self.root / "scripts" / SCRIPT.name
        script.parent.mkdir()
        script.write_bytes(SCRIPT.read_bytes())
        guide = self.root / "references" / "review" / "blind-review.md"
        guide.parent.mkdir(parents=True)
        sample = (
            "### Neutral reviewer brief\n\n"
            "> First impression\n> Subject detail\n> Independent comparison\n\n"
            "Private set notes\n\n> Check continuity\n> State limits\n\n"
            "**Review format.**\n\n> Private verdict\n"
        )
        guide.write_text(sample, encoding="utf-8")
        common = "First impression\nSubject detail\nIndependent comparison"
        photo = self.cli("prepare", "--still", "first.png", "--brief", script=script)
        self.assertEqual(photo["brief"], common)
        self.log = self.root / "film.json"
        film = self.cli("prepare", *self.frames, "--brief", script=script)
        self.assertEqual(film["brief"], "Check continuity\nState limits")
        # Blank lines in Markdown can contain whitespace.
        check = ("brief", "--packet", film["packet"])
        guide.write_text(sample.replace("\n\n", "\n \t\n\n"), encoding="utf-8")
        self.assertEqual(
            self.cli(*check, script=script),
            {"brief": film["brief"], "pictures": film["pictures"]},
        )
        # Reject ambiguous boundaries instead of leaking a builder instruction.
        for old, new in (
            ("> Subject detail", "Private note"),
            ("**Review format.**\n\n> Private verdict", "Private verdict"),
            ("Private set notes", "> Private set notes"),
            ("Private set notes", "  > Private set notes"),
            ("Private set notes", "Private set notes\n> Extra instruction"),
        ):
            with self.subTest(old=old, new=new):
                guide.write_text(sample.replace(old, new), encoding="utf-8")
                self.cli(*check, script=script, code=2)
                self.assertEqual(self.cli("status", code=1)["state"], "pending")

    def test_prepare_with_brief_is_one_unjudged_round(self):
        packet = self.cli("prepare", "--still", "first.png", "--brief")
        self.assertEqual(set(packet), {"packet", "pictures", "brief"})
        self.assert_shared_review_standard(packet["brief"])
        self.assertNotIn("first.png", packet["brief"])
        self.assertEqual(packet["pictures"], ["A.png"])
        image = Path(packet["packet"]) / "A.png"
        self.assertNotIn(b"private", image.read_bytes())
        self.assertEqual(self.cli("status", code=1)["state"], "pending")
        self.cli("prepare", "--brief", "--still", "second.png", code=2)
        self.assertEqual(self.cli("status", code=1)["round"], 1)

    def test_prepare_with_brief_matches_an_independent_packet_check(self):
        packet = self.cli("prepare", "--brief", *self.frames)
        folder = packet.pop("packet")
        self.assertEqual(packet, self.cli("brief", "--packet", folder))
        self.assertEqual(packet["pictures"], ["A.png", "B.png"])
        self.assert_shared_review_standard(packet["brief"])
        self.assertIn("continuity", packet["brief"])
        self.assertNotIn(str(self.log), json.dumps(packet))
        self.assertNotIn("24", packet["brief"])

    def test_blind_brief_never_contains_project_context(self):
        directory = self.cli("prepare", *self.frames)["packet"]
        packet = ["--packet", directory]
        result = self.cli("brief", *packet)
        self.assertEqual(set(result), {"pictures", "brief"})
        self.assertEqual(result["pictures"], ["A.png", "B.png"])
        self.assert_shared_review_standard(result["brief"])
        self.assertNotRegex(result["brief"], r"(?i)\bround\b")
        for word in (
            "first.png",
            "second.png",
            directory,
            str(self.log),
            "previous reviewer",
        ):
            self.assertNotIn(word, json.dumps(result))
        self.record("anon01", report("pass", "pass"), *packet)
        self.cli("brief", *packet, code=2)

    def test_copies_must_stay_anonymous_and_unchanged(self):
        folder = Path(self.cli("prepare", "--still", "first.png")["packet"])
        packet = ["--packet", str(folder)]
        first = self.cli("brief", *packet)
        self.assertEqual(first["pictures"], ["A.png"])
        self.assert_shared_review_standard(first["brief"])
        photo = folder / "A.png"
        original = photo.read_bytes()
        notes = folder / "notes.txt"
        notes.write_text("prior verdict")
        self.cli("brief", *packet, code=2)
        notes.unlink()
        for source in ("first.png", "second.png"):
            photo.write_bytes((self.root / source).read_bytes())
            self.cli("brief", *packet, code=2)
            self.record("anon", report("pass"), *packet, code=2)
        photo.write_bytes(original)
        self.assertEqual(self.cli("brief", *packet), first)
        self.assertEqual(self.cli("status", code=1)["state"], "pending")

    def test_packet_and_first_pass(self):
        picture(self.root / "third.png", seed=37)
        result = self.cli("prepare", *self.frames, "--frame", "127", "third.png")
        packet = Path(result["packet"])
        self.assertEqual(
            sorted(p.name for p in packet.iterdir()), ["A.png", "B.png", "C.png"]
        )
        self.assertNotIn(str(self.log), json.dumps(result))
        if os.name == "posix":
            self.assertEqual(self.log.stat().st_mode & 0o077, 0)
            self.assertEqual(packet.stat().st_mode & 0o077, 0)
        for name, expected in [("A.png", self.first), ("B.png", self.second)]:
            data = (packet / name).read_bytes()
            self.assertEqual(data[:8], PNG)
            self.assertNotIn(b"private", data)
            offset = len(PNG)
            for tag in [b"IHDR", b"IDAT", b"IEND"]:
                n, kind = struct.unpack_from(">I4s", data, offset)
                self.assertEqual(tag, kind)
                if tag == b"IDAT":
                    raw = zlib.decompress(data[offset + 8 : offset + 8 + n])
                    pitch = len(raw) // 5
                    self.assertEqual(raw[::pitch], bytes(5))
                    self.assertEqual(
                        b"".join(
                            raw[i + 1 : i + pitch] for i in range(0, len(raw), pitch)
                        ),
                        expected,
                    )
                offset += n + 12
            self.assertEqual(offset, len(data))
        self.assertEqual(self.cli("status", code=1)["packet"], str(packet))
        self.record("one", report("pass", "pass", "pass"))
        self.assertEqual(self.cli("status")["state"], "approved")
        self.cli(
            "prepare",
            *self.frames,
            "--frame",
            "127",
            "third.png",
            "--change",
            "test",
            code=2,
        )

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

    def test_bad_packets(self):
        self.cli("status", code=2)
        self.cli("prepare", *self.frames[:3], code=2)
        self.cli("prepare", *self.frames, *self.frames, code=2)
        self.cli("prepare", *self.frames[:-1], "./first.png", code=2)
        for number in ["-1", "-4", "81"]:
            self.cli("prepare", "--frame", number, *self.frames[2:], code=2)
        for options in [{"width": 1}, {"alpha": 254}]:
            picture(self.root / "first.png", **options)
            self.cli("prepare", *self.frames, code=2)
        damaged = (self.root / "second.png").read_bytes()
        for data in [b"file", damaged[:-1], damaged[:-1] + b"x", damaged + damaged]:
            (self.root / "first.png").write_bytes(data)
            self.cli("prepare", *self.frames, code=2)
        self.assertFalse(self.log.exists())
        self.assertFalse(list(self.root.glob("pictures-*")))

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


if __name__ == "__main__":
    unittest.main()
