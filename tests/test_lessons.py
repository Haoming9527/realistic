"""Exercise project learning independently of creative approval."""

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
    / "lessons.py"
)


class Lessons(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.book = self.base / "private/book.json"
        self.log = self.base / "judgments.json"

    def write(self, *values):
        rounds = []
        for i, v in enumerate(values):
            row = {"pixels": [v[0] * 64], "packet": "private location"}
            if len(v) > 1:
                verdict = "pass" if v[1] == "+" else "fail"
                row.update(
                    reviewer=f"fresh{i}",
                    overall=verdict,
                    views={"A": verdict},
                    findings=[{"picture": "A", "issue": "private example"}]
                    if verdict == "fail"
                    else [],
                )
            rounds.append(row)
        self.log.write_text(
            json.dumps(
                {"schema": "realistic-review-v1", "frames": {"A": 1}, "rounds": rounds}
            )
        )

    def invoke(self, action, *args, bad=False):
        cmd = [sys.executable, "-S", str(TOOL), action, str(self.book)]
        if action != "list":
            cmd += ["join", "--log", str(self.log)]
        r = subprocess.run(
            cmd + list(args), check=False, text=True, capture_output=True, timeout=5
        )
        self.assertEqual(r.returncode, 2 if bad else 0, r.stderr + r.stdout)
        if not bad:
            return json.loads(r.stdout)

    def propose(self, **kw):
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
            **kw,
        )

    def observe(self, result="improved", **kw):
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
            **kw,
        )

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
        self.write("c+")
        self.assertEqual(self.observe()["status"], "reproduced")
        self.assertNotIn("private location", self.book.read_text())
        self.assertNotIn("private example", self.book.read_text())
        self.write("d-")
        self.assertEqual(self.observe("regressed")["status"], "retire")
        self.write("e+")
        self.assertEqual(self.observe()["status"], "retire")
        self.assertEqual(self.invoke("list")["join"]["status"], "retire")

    def test_pending_and_inconclusive(self):
        self.write("a")
        self.propose(bad=True)
        self.write("a+")
        self.propose(bad=True)
        self.write("a-")
        self.propose()
        saved = self.book.read_bytes()
        self.write("a-", "b")
        self.observe(bad=True)
        self.assertEqual(self.book.read_bytes(), saved)
        self.write("a-", "b-")
        self.assertEqual(self.observe("unclear")["status"], "revise")
        self.write("a-", "b-", "c+")
        self.assertEqual(self.observe()["status"], "revise")


if __name__ == "__main__":
    unittest.main()
