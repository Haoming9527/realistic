"""Verify numbered interactive views using only synthetic PNG fixtures."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from .test_review import SCRIPT, picture
else:
    from test_review import SCRIPT, picture


class ReviewViews(unittest.TestCase):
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
        self.passed = ["--views", "pass", "pass", "--overall", "pass"]

    def cli(self, action, *args, code=0, script=SCRIPT):
        temp = str(self.root)
        result = subprocess.run(
            [sys.executable, "-B", "-S", script, action, self.log, *args],
            cwd=self.root,
            env=dict(os.environ, TMPDIR=temp, TEMP=temp, TMP=temp),
            text=True,
            capture_output=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        if code == 2:
            self.assertNotIn("Traceback", result.stderr)
            self.assertFalse(result.stdout)
            return
        return json.loads(result.stdout)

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
        passed = ["--views", "pass", "pass", "pass", "--overall", "pass"]
        for verdict in (
            self.passed,
            ["--views", "fail", "pass", "pass", *passed],
            ["--overall", "fail", *passed],
            ["--views", "pass", "uncertain", "pass", "--overall", "pass"],
            ["--views", "pass", "pass", "pass", "--overall", "unavailable"],
            ["--views", "pass", "fail", "pass", "--overall", "pass"],
        ):
            self.cli("record", "--reviewer", "one", *verdict, code=2)
        self.assertEqual(self.log.read_bytes(), saved)
        self.assertEqual(self.cli("status", code=1)["state"], "pending")
        record = ["record", "--packet", packet, "--reviewer", "one", *passed]
        second = packet / "B.png"
        clean = second.read_bytes()
        second.write_bytes((packet / "A.png").read_bytes())
        self.cli("brief", "--packet", packet, code=2)
        self.cli(*record, code=2)
        second.write_bytes(clean)
        self.assertEqual(self.cli(*record)["state"], "approved")
        self.cli(*record, code=2)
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
        self.cli(
            "record", "--reviewer", "one", "--views", "pass", "fail",
            "--overall", "fail", "--finding", "B", "No contact shadow.",
        )
        picture(self.root / "other.png", width=9, seed=8)
        views = [*self.views[:-1], "other.png"]
        self.cli("prepare", *views, "--change", "Restored contact.", code=2)
        self.assertEqual(self.cli("status", code=1)["size"], [9, 5])
        self.log = self.root / "interactive.json"
        interactive = self.cli("prepare", *views, "--brief")
        self.assertEqual(interactive["brief"], sequence["brief"])

    def test_revision_preserves_numbers_order_and_each_original_size(self):
        self.cli("prepare", *self.views)
        self.cli(
            "record", "--reviewer", "one", "--views", "pass", "pass",
            "--overall", "fail", "--finding", "A", "The light changes sides.",
        )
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
        self.cli(
            "record", "--reviewer", "one", "--views", "pass", "fail",
            "--overall", "fail", "--finding", "B", "Floating curb.",
        )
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
        self.cli("record", "--reviewer", "ONE", *self.passed, code=2)
        self.cli("record", "--reviewer", "two", *self.passed)
        self.assertEqual(self.cli("status", *inputs)["verified_inputs"], ["source"])
        report = self.cli("handoff")
        self.assertEqual(report["sizes"], self.sizes)
        self.assertEqual(report["rounds"][1]["base_round"], 1)
        for private in ("private-base", "pixels", "packet", "inputs", "checkpoint"):
            self.assertNotIn(private, json.dumps(report))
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
