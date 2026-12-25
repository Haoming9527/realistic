"""Exercise private recorder checks with synthetic app-server messages."""

import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPT = Path(__file__).resolve().parents[1] / "benchmarks/verify_pair.py"
MODEL = "gpt-6.3-astra"
PROMPT = "PRIVATE station."


class PairRecords(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "prompt.txt").write_text(PROMPT + "\n")
        self.write(False)

    def write(
        self, assisted=True, *, root=None, model=MODEL, effort="low", change=None
    ):
        side = "with-realistic" if assisted else "without-realistic"
        loc = self.root / side / "local/capture"
        loc.mkdir(parents=True, exist_ok=True)
        root = root or "PRIVATE-" + side
        inputs = [{"type": "text", "text": PROMPT, "text_elements": []}]
        if assisted:
            inputs.append(
                {"type": "skill", "name": "realistic", "path": "PRIVATE/SKILL.md"}
            )
        setup = {"model": MODEL}
        request = {"threadId": root, "input": inputs, "model": MODEL, "effort": "low"}
        info = {"model": model, "reasoningEffort": effort}
        events = [
            {"id": 3, "result": {**info, "thread": {**info, "id": root}}},
            {"id": 4, "result": {"turn": {"id": "PRIVATE-turn"}}},
            {
                "method": "turn/started",
                "params": {
                    "threadId": root,
                    "turn": {"id": "PRIVATE-turn", "status": "inProgress"},
                },
            },
            {
                "method": "item/completed",
                "params": {
                    "threadId": root,
                    "turnId": "PRIVATE-turn",
                    "item": {"type": "userMessage", "content": inputs},
                },
            },
            {
                "method": "turn/completed",
                "params": {
                    "threadId": "child",
                    "turn": {"id": "helper", "status": "completed"},
                },
            },
            {
                "method": "turn/completed",
                "params": {
                    "threadId": root,
                    "turn": {"id": "PRIVATE-turn", "status": "completed"},
                },
            },
        ]
        if change:
            change(request, events)
        for i, (kind, params) in enumerate([("thread", setup), ("turn", request)], 3):
            (loc / (kind + ".json")).write_text(
                json.dumps({"id": i, "method": kind + "/start", "params": params})
            )
        stream = loc / "events.jsonl"
        stream.write_text("".join(json.dumps(e) + "\n" for e in events))
        return stream

    def run_cli(self, ok=False):
        proc = subprocess.run(
            [sys.executable, "-B", SCRIPT, self.root],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotIn("PRIVATE", proc.stdout + proc.stderr)
        self.assertEqual(proc.returncode, 0 if ok else 2, proc.stderr)
        if ok:
            return json.loads(proc.stdout)
        self.assertFalse(proc.stdout)

    def test_public_record_must_match_private_events(self):
        self.write()
        results = self.run_cli(True)
        record = self.root / "run.json"
        runs = {
            side: {
                "inputs": ["text", "skill"] if side == "with-realistic" else ["text"],
                "skill_revision": "recorded" if side == "with-realistic" else None,
                "status": "completed",
                "events_sha256": digest,
                "webp_sha256": "test",
            }
            for side, digest in results["events_sha256"].items()
        }
        data = {"prompt": PROMPT, "model": MODEL, "effort": "low", "runs": runs}
        record.write_text(json.dumps(data))
        self.run_cli(True)
        for key in ("prompt", "effort", "model"):
            record.write_text(json.dumps({**data, key: "PRIVATE wrong"}))
            self.run_cli()
        for key in ("inputs", "skill_revision", "events_sha256", "status"):
            broken = json.loads(json.dumps(data))
            del broken["runs"]["with-realistic"][key]
            record.write_text(json.dumps(broken))
            self.run_cli()

    def test_hashes_and_no_private_data(self):
        path = self.write()
        result = self.run_cli(True)
        self.assertEqual(
            result["prompt_sha256"], hashlib.sha256(PROMPT.encode()).hexdigest()
        )
        self.assertEqual(
            result["events_sha256"]["with-realistic"],
            hashlib.sha256(path.read_bytes()).hexdigest(),
        )

    def test_model_and_inputs(self):
        for kwargs in [
            {"model": "other"},
            {"effort": "high"},
            {"root": "PRIVATE-without-realistic"},
            {"change": lambda q, e: q.update(effort="high")},
            {"change": lambda q, e: q["input"].pop()},
            {
                "change": lambda q, e: q["input"][0].update(
                    text="PRIVATE extra instructions"
                )
            },
            {"change": lambda q, e: q["input"][1].update(name="other")},
            {
                "change": lambda q, e: e[0]["result"]["thread"].update(
                    reasoningEffort="high"
                )
            },
        ]:
            self.write(**kwargs)
            self.run_cli()

    def test_browser_access_must_match(self):
        def allow(request, _events):
            request["sandboxPolicy"] = {"type": "workspaceWrite", "networkAccess": True}

        self.write(change=allow)
        self.run_cli()
        self.write(False, change=allow)
        self.run_cli(True)

    def test_only_primary_completion_counts(self):
        for change in [
            lambda q, e: e.pop(),
            lambda q, e: e.insert(4, e[3]),
            lambda q, e: e[-1]["params"]["turn"].update(status="failed"),
            lambda q, e: e[3]["params"]["item"].update(content=[]),
            lambda q, e: e[1]["result"]["turn"].update(id="different"),
            lambda q, e: e.pop(0),
        ]:
            self.write(change=change)
            self.run_cli()
        self.write().write_text("PRIVATE malformed data")
        self.run_cli()

    def test_windows_prompt_matches_recorded_input(self):
        self.write()
        (self.root / "prompt.txt").write_bytes((PROMPT + "\r\n").encode("utf-8-sig"))
        self.assertEqual(self.run_cli(True)["prompt_sha256"], hashlib.sha256(PROMPT.encode()).hexdigest())

    def test_prompt_newline(self):
        self.write()
        (self.root / "prompt.txt").write_text(PROMPT + "\n\n")
        self.run_cli()
