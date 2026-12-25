"""Exercise sidebar cleanup without launching any model turns."""

import contextlib
import io
import json
import runpy
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

RECORDER = Path(__file__).resolve().parents[1] / "benchmarks/record.py"
run = runpy.run_path(str(RECORDER))["run"]


class Archive(unittest.TestCase):
    def record(self, *, archive=True, status="completed", refused=False, network=False):
        child = {"threadId": "helper", "turn": {"id": "child", "status": "completed"}}
        root = {"threadId": "root", "turn": {"id": "job", "status": status}}
        reply = "747 · 1280 × 720 — café"
        rows = [
            {"id": 1, "result": {}},
            {"id": 2, "result": {"data": [{"skills": []}]}},
            {"id": 3, "result": {"model": "test", "thread": {"id": "root"}}},
            {"id": 4, "result": {"turn": {"id": "job"}}},
            {"method": "item/completed", "params": {
                "threadId": "root", "item": {"type": "agentMessage", "text": reply},
            }},
            {"method": "turn/completed", "params": child},
            {"method": "turn/completed", "params": root},
            {"method": "thread/archived", "params": {"threadId": "root"}},
            {"id": 5, ("error" if refused else "result"): {}},
        ]
        server = SimpleNamespace(
            stdin=io.BytesIO(),
            stdout=io.BytesIO("".join(json.dumps(r) + "\n" for r in rows).encode()),
        )
        self.log = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stderr(self.log):
            target = Path(tmp) / "capture"
            try:
                run(
                    server,
                    target,
                    tmp,
                    "Prompt.",
                    "test",
                    False,
                    archive=archive,
                    network=network,
                )
            finally:
                self.requests = [
                    json.loads(line) for line in server.stdin.getvalue().splitlines()
                ]
            self.assertIn(reply, (target / "messages.md").read_text(encoding="utf-8"))
            return (target / "events.jsonl").read_bytes()

    def test_only_the_completed_root_is_archived(self):
        recorded = self.record()
        self.assertEqual(
            self.requests[-1],
            {"id": 5, "method": "thread/archive", "params": {"threadId": "root"}},
        )
        self.assertFalse(self.log.getvalue())
        self.assertEqual(recorded, self.record(archive=False))
        self.assertEqual(self.requests[-1]["method"], "turn/start")

    def test_error_does_not_discard_a_valid_recording(self):
        self.assertEqual(self.record(), self.record(refused=True))
        self.assertIn("Could not confirm", self.log.getvalue())

    def test_network_is_opt_in_for_the_turn(self):
        self.record()
        self.assertNotIn("sandboxPolicy", self.requests[-2]["params"])
        self.record(network=True)
        self.assertEqual(
            self.requests[-2]["params"]["sandboxPolicy"],
            {"type": "workspaceWrite", "networkAccess": True},
        )

    def test_interrupted_root_stays_open(self):
        with self.assertRaisesRegex(RuntimeError, "Incomplete"):
            self.record(status="interrupted")
        self.assertEqual(self.requests[-1]["method"], "turn/start")
