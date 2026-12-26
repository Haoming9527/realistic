"""Exercise defect checks independently of creative approval."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = (
    Path(__file__).resolve().parents[1]
    / "skills"
    / "realistic"
    / "scripts"
    / "repairs.py"
)


class Repairs(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.records = self.base / "private/records.json"
        self.log = self.base / "judgments.json"

    def write(self, *values, base_round=None):
        """A v1 photograph log or a two-view sequence whose finding is in B."""
        sequence = len(values[0].rstrip("+-")) == 2
        frames = {"A": 24, "B": 81} if sequence else {"A": 1}
        rounds = []
        for i, v in enumerate(values):
            row = {
                "pixels": [d * 64 for d in v.rstrip("+-")],
                "packet": "private location",
                "changes": ["Updated seam"] if i else [],
            }
            if v[-1] in "+-":
                verdict = "pass" if v[-1] == "+" else "fail"
                finding = {
                    "picture": "B" if sequence else "A",
                    "issue": "private example",
                    "explanation": "Fused.",
                    "suggested_repair": "Separate.",
                    "verification": "Look for a gap.",
                }
                row.update(
                    reviewer=f"fresh{i}",
                    overall=verdict,
                    views={"A": "pass", "B": verdict} if sequence else {"A": verdict},
                    findings=[finding] if verdict == "fail" else [],
                    reason="A private review.",
                )
            rounds.append(row)
        if base_round is not None:
            rounds[-2]["checkpoint"] = {
                "round": base_round,
                "source": f"r{base_round}",
                "protect": "visible cue",
                "evidence": "what improved",
            }
            rounds[-1]["base_round"] = base_round
        self.log.write_text(
            json.dumps(
                {
                    "schema": "realistic-review-v1",
                    "mode": "sequence" if sequence else "still",
                    "size": [3, 5],
                    "frames": frames,
                    "rounds": rounds,
                }
            )
        )

    def invoke(self, action, *args, bad=False):
        cmd = [sys.executable, "-S", str(TOOL), action, str(self.records)]
        if action != "list":
            cmd += ["join", "--log", str(self.log)]
        r = subprocess.run(
            cmd + list(args), check=False, text=True, capture_output=True, timeout=5
        )
        self.assertEqual(r.returncode, 2 if bad else 0, r.stderr + r.stdout)
        self.assertNotIn("Traceback", r.stderr)
        if not bad:
            return json.loads(r.stdout)

    def propose(self, *args, **kw):
        return self.invoke(
            "propose",
            "--finding",
            "1",
            "--hypothesis",
            "A fused cuff",
            "--expected",
            "free wrist",
            "--protect",
            "closed seam",
            *args,
            **kw,
        )

    def observe(self, result="improved", *args, **kw):
        return self.invoke(
            "test",
            "--result",
            result,
            "--change",
            "separate parts",
            "--control",
            "closed",
            "--evidence",
            "gap at hand",
            *args,
            **kw,
        )

    def test_scope_is_private_paired_and_does_not_prove_transfer(self):
        self.write("a-")
        original = self.log.read_bytes()
        condition = "Separate moving panels share a boundary by accident."
        exception = "The design specifies a continuous membrane."
        self.propose("--applies-when", condition, bad=True)
        self.propose("--exception", exception, bad=True)
        self.propose("--applies-when", condition, "--exception", condition, bad=True)
        self.propose("--applies-when", condition, "--exception", exception)
        row = self.invoke("list")["join"]
        self.assertEqual(row["applies_when"], condition)
        self.assertEqual(row["exception"], exception)
        self.assertEqual(row["status"], "untested")
        self.assertEqual(self.log.read_bytes(), original)
        self.write("a-", "b+")
        self.assertEqual(self.observe()["status"], "provisional")
        self.assertEqual(self.invoke("list")["join"]["exception"], exception)

    def test_independent_evidence(self):
        self.assertEqual(self.invoke("list"), {})
        self.write("a-")
        self.assertEqual(self.propose()["status"], "untested")
        self.propose(bad=True)
        self.observe(bad=True)
        self.write("c+")
        self.observe(bad=True)
        self.write("a-", "b-")
        original = self.log.read_bytes()
        self.assertEqual(self.observe()["status"], "provisional")
        self.assertEqual(self.log.read_bytes(), original)
        self.observe(bad=True)
        self.write("c-")
        self.assertEqual(
            self.observe()["status"], "provisional"
        )  # No before/after pair.
        self.write("c-", "f+")
        self.assertEqual(self.observe()["status"], "reproduced")
        after = self.read_item()["checks"][-1]
        self.assertEqual(after["before"]["pixels"], "c" * 64)
        self.assertEqual(after["pixels"], "f" * 64)
        self.assertEqual(after["before"]["view"], after["view"])
        self.assertNotIn("private location", self.records.read_text())
        self.assertNotIn("private example", self.records.read_text())
        self.write("d-")
        self.assertEqual(self.observe("regressed")["status"], "retire")
        self.write("e+")
        self.assertEqual(self.observe()["status"], "retire")
        self.assertEqual(self.invoke("list")["join"]["status"], "retire")

    def read_item(self):
        return json.loads(self.records.read_text())["repairs"]["join"]

    def trace(self, *args, bad=False):
        original = self.log.read_bytes()
        run = subprocess.run(
            [sys.executable, "-S", str(TOOL), "trace", str(self.log), *args],
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
        self.assertEqual(run.returncode, 2 if bad else 0, run.stderr)
        self.assertNotIn("Traceback", run.stderr)
        self.assertEqual(original, self.log.read_bytes())
        self.assertFalse(self.records.exists())
        self.assertNotIn("private location", run.stdout)
        if not bad:
            return json.loads(run.stdout)

    def test_trace_pairs_actual_next_change_with_correct_view(self):
        self.write("0a-", "0b-", "0c-")
        q = self.trace("--view", "B", "--terms", "EXAMPLE", "missing")
        self.assertEqual((q["matching_rounds"], q["frame"]), (3, 81))
        first, second, last = q["history"]
        self.assertEqual(first["next_view"], "fail")
        self.assertEqual(first["next_changes"], ["Updated seam"])
        self.assertEqual(second["round"], 2)
        self.assertNotIn("next_changes", last)
        self.assertNotIn("next_view", last)
        self.assertFalse(self.trace("--view", "A", "--terms", "example")["history"])

    def test_trace_limits_output_without_erasing_previous_failure_or_pending(self):
        self.write("a-", "b-", "c")
        q = self.trace("--view", "A", "--terms", "example", "--limit", "1")
        self.assertEqual(q["matching_rounds"], 2)
        self.assertEqual(len(q["history"]), 1)
        self.assertEqual(q["history"][0]["next_view"], "pending")
        self.assertFalse(
            self.trace("--view", "A", "--terms", "exam", "seam", "fused")["history"]
        )
        self.trace("--view", "A", "--terms", "example", "--limit", "0", bad=True)
        self.trace("--view", "B", "--terms", "example", bad=True)
        self.trace("--view", "A", "--terms", ".*", bad=True)

    def test_trace_respects_approved_and_invalid_review_history(self):
        self.write("0a-", "0b+")
        q = self.trace("--view", "B", "--terms", "example")
        self.assertEqual(q["history"][0]["next_view"], "pass")
        self.write("0a-", "1a-")
        self.trace("--view", "B", "--terms", "example", bad=True)

    def test_trace_identifies_the_base_of_the_next_repair(self):
        self.write("a-", "b-", "c+", base_round=1)
        first, second = self.trace("--view", "A", "--terms", "example")["history"]
        self.assertNotIn("next_base_round", first)
        self.assertEqual(second["next_base_round"], 1)
        self.assertEqual(second["next_view"], "pass")

    def test_shared_establishing_view_is_not_the_target(self):
        self.write("0a-")
        self.propose()
        self.write("0a-", "0b+")
        self.observe("improved", "--view", "A", bad=True)
        self.assertEqual(self.observe()["status"], "provisional")
        saved = self.records.read_bytes()
        self.write("1a-", "1c+")  # Changed only A at baseline. B is the same failure.
        self.observe(bad=True)
        self.write("1a-", "1d-", "1c+")  # An extra round cannot hide that reuse.
        self.observe(bad=True)
        self.write("1b-", "1c+")  # Old result repackaged as another baseline.
        self.observe(bad=True)
        self.assertEqual(self.records.read_bytes(), saved)
        self.write("0d-", "0e+")  # Same A, independent B.
        self.assertEqual(self.observe()["status"], "reproduced")
        before = self.read_item()["checks"][-1]["before"]
        self.assertEqual((before["view"], before["frame"]), ("B", 81))

    def test_transfer_uses_the_selected_view(self):
        self.write("a-")
        self.propose()
        self.write("a-", "b+")
        self.observe()
        self.write("0c-", "0d+")
        self.observe(bad=True)  # A did not change in the new set.
        self.assertEqual(
            self.observe("improved", "--view", "B")["status"], "reproduced"
        )
        self.assertEqual(self.read_item()["checks"][-1]["before"]["pixels"], "c" * 64)

    def test_transfer_compares_the_selected_view_to_the_checkpoint(self):
        self.write("a-")
        self.propose()
        self.write("a-", "b+")
        self.observe()
        self.write("0c-", "1d-", "0e-", base_round=1)
        original = self.records.read_bytes()
        self.observe(bad=True)  # A only changed relative to the discarded round.
        self.assertEqual(self.records.read_bytes(), original)
        self.assertEqual(
            self.observe("improved", "--view", "B")["status"], "reproduced"
        )
        check = self.read_item()["checks"][-1]
        self.assertEqual(check["base_round"], 1)
        self.assertEqual(check["before"]["round"], 1)
        self.assertEqual(check["before"]["pixels"], "c" * 64)
        self.assertEqual(self.invoke("list")["join"]["status"], "reproduced")
        self.assertNotIn("visible cue", self.records.read_text())

        # Rechecking the same case must preserve the recorded baseline.
        self.write("0c-", "1d-", "0e-", "0f+")
        self.observe("improved", "--view", "B", bad=True)

        data = json.loads(self.records.read_text())
        saved = data["repairs"]["join"]["checks"][-1]
        saved["before"]["round"] = 2
        self.records.write_text(json.dumps(data))
        self.invoke("list", bad=True)
        saved["before"]["round"] = 1
        del saved["base_round"]
        self.records.write_text(json.dumps(data))
        self.invoke("list", bad=True)

    def test_checkpoint_cannot_hide_reused_evidence(self):
        self.write("a-")
        self.propose()
        self.write("a-", "b+")
        self.observe()
        original = self.records.read_bytes()
        self.write("c-", "b-", "d-", "e+", base_round=2)
        self.observe(bad=True)  # The actual baseline repeats the local result.
        self.assertEqual(self.records.read_bytes(), original)

    def test_legacy_local_history_can_continue_without_losing_evidence(self):
        self.write("0a-")
        self.propose()
        self.write("0a-", "0b-")
        self.observe()
        data = json.loads(self.records.read_text())
        item = data["repairs"]["join"]
        for entry in (item["source"], *item["checks"]):
            del entry["frame"]
            entry["case"] = "0" * 64
        self.records.write_text(json.dumps(data))
        saved = self.records.read_bytes()
        self.write("0a-", "0f-", "0d+")  # A different local review history.
        self.observe(bad=True)
        self.assertEqual(self.records.read_bytes(), saved)
        self.write("0a-", "0b-", "0d+")
        self.assertEqual(self.observe()["status"], "provisional")
        current = self.read_item()
        self.assertEqual(current["source"]["frame"], 81)
        self.assertEqual(current["checks"][0]["evidence"], "gap at hand")
        self.write("0c-", "0e+")
        self.assertEqual(self.observe()["status"], "reproduced")

    def test_older_transfer_without_a_baseline_stays_provisional(self):
        self.write("a-")
        self.propose()
        self.write("a-", "b+")
        self.observe()
        self.write("c-", "d+")
        self.observe()
        data = json.loads(self.records.read_text())
        item = data["repairs"]["join"]
        del item["checks"][-1]["before"]
        for entry in (item["source"], *item["checks"]):
            del entry["frame"]
        self.records.write_text(json.dumps(data))
        saved = self.records.read_bytes()
        self.assertEqual(self.invoke("list")["join"]["status"], "provisional")
        self.assertEqual(self.records.read_bytes(), saved)

    def test_damaged_review_cannot_be_used_as_evidence(self):
        self.write("a-")
        self.propose()
        saved = self.records.read_bytes()
        self.write("a-", "b+")
        data = json.loads(self.log.read_text())
        del data["rounds"][0]["reason"]
        self.log.write_text(json.dumps(data))
        self.observe(bad=True)
        self.assertEqual(self.records.read_bytes(), saved)

    def test_inconsistent_saved_transfer_is_never_reproduced(self):
        self.write("a-")
        self.propose()
        self.write("a-", "b+")
        self.observe()
        self.write("c-", "d+")
        self.assertEqual(self.observe()["status"], "reproduced")
        original = self.records.read_text()
        self.write("e+")
        for bad in ({"pixels": "d" * 64}, {"view": "B"}, {"frame": 4}, {"round": 2}):
            with self.subTest(bad=bad):
                data = json.loads(original)
                data["repairs"]["join"]["checks"][-1]["before"].update(bad)
                invalid = json.dumps(data)
                self.records.write_text(invalid)
                self.invoke("list", bad=True)
                self.observe(bad=True)
                self.assertEqual(self.records.read_text(), invalid)

    def test_pending_and_inconclusive(self):
        self.write("a")
        self.propose(bad=True)
        self.write("a+")
        self.propose(bad=True)
        self.write("a-")
        self.propose()
        saved = self.records.read_bytes()
        self.write("a-", "b")
        self.observe(bad=True)
        self.assertEqual(self.records.read_bytes(), saved)
        self.write("a-", "b-")
        self.assertEqual(self.observe("unclear")["status"], "revise")
        self.write("a-", "b-", "c+")
        self.assertEqual(self.observe()["status"], "revise")


if __name__ == "__main__":
    unittest.main()
