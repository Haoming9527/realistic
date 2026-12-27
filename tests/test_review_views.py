"""Verify numbered interactive views using only synthetic PNG fixtures."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from .test_review import SCRIPT, ReviewCLI, finding, picture, report
else:
    from test_review import SCRIPT, ReviewCLI, finding, picture, report


class ReviewViews(ReviewCLI):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.log = self.root / "private.json"
        picture(self.root / "wide.png", width=9, alpha=255)
        picture(self.root / "phone.png", width=3, seed=1, depth=16)
        picture(self.root / "other.png", width=9, seed=2)
        self.views = ["--view", "21", "wide.png", "--view", "8", "phone.png"]
        self.frames = ["--frame", "21", "wide.png", "--frame", "8", "other.png"]
        self.sizes = {"A": [9, 5], "B": [3, 5]}

    def test_three_views_share_one_anonymous_review(self):
        result = self.cli("prepare", *self.views, "--view", "5", "other.png", "--brief")
        packet = Path(result.pop("packet"))
        self.assertEqual(result, self.cli("brief", "--packet", packet))
        self.assertEqual(set(result), {"pictures", "brief"})
        self.assertEqual(result["pictures"], ["A.png", "B.png", "C.png"])
        for name in result["pictures"]:
            self.assertNotIn(b"private", (packet / name).read_bytes())
        status = self.cli("status", code=1)
        self.assertEqual(status["mode"], "views")
        self.assertEqual(status["frames"], {"A": 21, "B": 8, "C": 5})
        self.assertEqual(status["sizes"], {**self.sizes, "C": [9, 5]})
        saved = self.log.read_bytes()
        passed = report("pass", "pass", "pass")
        unknown = report("pass", "pass", "pass")
        unknown["pictures"]["B"]["verdict"] = "uncertain"
        self.cli(
            "record", "--reviewer", "one", "--views", "pass", "pass", "pass",
            "--overall", "pass", code=2,
        )
        cases = {
            "missing reason": {k: v for k, v in passed.items() if k != "reason"},
            "missing view": report("pass", "pass"),
            "unknown verdict": unknown,
            "unknown overall": {**passed, "overall": "unavailable"},
            "failed B": report("pass", "fail", "pass", overall="pass", findings=[]),
        }
        for name, response in cases.items():
            with self.subTest(case=name):
                self.record("one", response, code=2)
        for flags in (("--views", "fail", "pass", "pass"), ("--overall", "fail")):
            self.record("one", passed, *flags, code=2)
        self.assertEqual(self.log.read_bytes(), saved)
        self.assertEqual(self.cli("status", code=1)["state"], "pending")
        second = packet / "B.png"
        clean = second.read_bytes()
        second.write_bytes((packet / "A.png").read_bytes())
        self.cli("brief", "--packet", packet, code=2)
        self.record("one", passed, "--packet", packet, code=2)
        second.write_bytes(clean)
        result = self.record("one", passed, "--packet", packet)
        self.assertEqual(result["state"], "approved")
        self.record("one", passed, "--packet", packet, code=2)
        self.assertEqual(self.cli("ask", "--packet", packet)["state"], "awaiting_human")
        self.cli("human", "--round", "1", "--decision", "accept")
        self.assertEqual(self.cli("status")["state"], "accepted")

    def test_only_distinct_numbered_views_can_mix_sizes(self):
        picture(self.root / "copy.png", width=9, depth=16, filtered=False)
        picture(self.root / "fourth.png", width=4, seed=8)
        first = self.views[:3]
        for invalid in (
            first,
            [*self.views, "--view", "3", "other.png", "--view", "4", "fourth.png"],
            [*first, "--view", "0", "phone.png"],
            [*first, "--view", "21", "phone.png"],
            [*first, "--view", "8", "./wide.png"],
            [*first, "--view", "8", "copy.png"],
            [*self.views, "--still", "other.png"],
            [*self.views, *self.frames],
            [*self.frames[:-1], "phone.png"],
        ):
            with self.subTest(invalid=invalid):
                self.cli("prepare", *invalid, code=2)
                self.assertFalse(self.log.exists())
                self.assertFalse(list(self.root.glob("pictures-*")))

    def test_equal_sizes_share_the_sequence_brief_but_cannot_switch_modes(self):
        sequence = self.cli("prepare", *self.frames, "--brief")
        self.record("one", report("pass", "fail"))
        picture(self.root / "other.png", width=9, seed=8)
        views = [*self.views[:-1], "other.png"]
        self.cli("prepare", *views, "--change", "Restored contact.", code=2)
        self.assertEqual(self.cli("status", code=1)["size"], [9, 5])
        self.log = self.root / "interactive.json"
        interactive = self.cli("prepare", *views, "--brief")
        self.assertEqual(interactive["brief"], sequence["brief"])

    def test_revision_preserves_numbers_order_and_each_original_size(self):
        self.cli("prepare", *self.views)
        failed = report(
            "pass", "pass", overall="fail",
            continuity=["broken", "The shadows reverse direction between views."],
            reason="The same wall switches from shade to direct sun.",
            findings=[finding("A", "The light changes sides.")],
        )
        self.record("one", failed)
        saved = self.log.read_bytes()
        change = ["--change", "Matched the light direction."]
        picture(self.root / "new.png", width=4, seed=10)
        for invalid in (
            self.frames,
            ["--still", "other.png"],
            [*self.views, "--view", "3", "other.png"],
            ["--view", "8", "other.png", "--view", "21", "phone.png"],
            ["--view", "21", "other.png", "--view", "7", "phone.png"],
            ["--view", "21", "new.png", *self.views[3:]],
            [*self.views[:-1], "new.png"],
            self.views,
        ):
            with self.subTest(invalid=invalid):
                self.cli("prepare", *invalid, *change, code=2)
                self.assertEqual(self.log.read_bytes(), saved)
        picture(self.root / "wide.png", width=9, seed=11)
        self.cli("prepare", *self.views, *change)
        self.assertEqual(self.cli("status", code=1)["sizes"], self.sizes)

    def test_checkpoint_fresh_review_and_repair_trace(self):
        source = self.root / "private-source"
        source.write_bytes(b"original")
        inputs = ["--input", "source", source]
        first = self.cli("prepare", *self.views, *inputs, "--brief")
        failed = report("pass", "fail", findings=[finding("B", "Floating curb.")])
        self.record("one", failed)
        self.cli(
            "keep", "--round", "1", "--source", "private-base", "--protect",
            "Preserve paving.", "--evidence", "Visible joints.", *inputs,
        )
        source.write_bytes(b"revision")
        change = ["--change", "Lowered curb."]
        base = ["--base-round", "1"]
        picture(self.root / "wide.png", width=9, seed=4)
        self.cli("prepare", *self.views, *inputs, *change, *base, code=2)
        picture(self.root / "phone.png", width=3, seed=5)
        self.cli("prepare", *self.views, *inputs, *change, code=2)
        self.cli("prepare", *self.views, *change, *base, code=2)
        revised = self.cli("prepare", *self.views, *inputs, *change, *base, "--brief")
        self.assertEqual(first["brief"], revised["brief"])
        passed = report(
            "pass", "pass", reason="Curb contact holds as highlights shift across views."
        )
        self.record("ONE", passed, code=2)
        self.record("two", passed)
        self.assertEqual(self.cli("status", *inputs)["verified_inputs"], ["source"])
        handoff = self.cli("handoff")
        self.assertEqual(handoff["sizes"], self.sizes)
        self.assertEqual(handoff["rounds"][1]["base_round"], 1)
        for private in ("private-base", "pixels", "packet", "inputs", "checkpoint"):
            self.assertNotIn(private, json.dumps(handoff))
        trace = self.cli(
            "trace", "--view", "B", "--terms", "curb",
            script=SCRIPT.with_name("repairs.py"),
        )
        self.assertEqual(trace["frame"], 8)
        self.assertEqual(trace["history"][0]["next_view"], "pass")

    def test_saved_dimensions_are_complete_and_checked_against_the_copies(self):
        packet = self.cli("prepare", *self.views)["packet"]
        original = json.loads(self.log.read_text())
        for invalid in (
            {"mode": "sequence"},
            {"size": [9, 5]},
            {"sizes": [9, 5]},
            {"sizes": {"A": [9, 5]}},
            {"sizes": {**self.sizes, "C": [9, 5]}},
            {"sizes": {**self.sizes, "B": [False, 5]}},
            {"sizes": {**self.sizes, "B": [0, 5]}},
            {"sizes": {**self.sizes, "B": [8001, 8000]}},
        ):
            with self.subTest(invalid=invalid):
                self.log.write_text(json.dumps({**original, **invalid}))
                self.cli("status", code=2)
        original["sizes"]["B"] = [5, 3]
        self.log.write_text(json.dumps(original))
        self.cli("brief", "--packet", packet, code=2)


if __name__ == "__main__":
    unittest.main()
