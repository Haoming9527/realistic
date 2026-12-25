"""Select terminal sampling and completion records from private Codex SQLite exports."""

import hashlib
import json
import re
from pathlib import Path


def extract(source):
    for line in source.read_bytes().splitlines(keepends=True):
        row = json.loads(line)
        body = row["feedback_log_body"]
        if row["target"] == "codex_core::session::turn" and body.endswith(
            " needs_follow_up=false"
        ):
            body = body.replace(
                row["thread_id"],
                "thread-" + hashlib.sha256(row["thread_id"].encode()).hexdigest()[:12],
            )
            body = re.sub(
                r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", "[redacted]", body
            )
        elif (
            row["target"] != "codex_app_server::outgoing_message"
            or body != "app-server event: turn/completed targeted_connections=1"
        ):
            continue
        public = {k: row[k] for k in ("id", "ts", "ts_nanos", "level", "target")}
        public["feedback_log_body"] = body
        public["source_line_sha256"] = hashlib.sha256(line).hexdigest()
        yield public


if __name__ == "__main__":
    for folder in Path(__file__).parent.glob("*-realistic"):
        source = folder / "local/native/codex-diagnostics.jsonl"
        if not source.exists():
            raise SystemExit("Private Codex export required")
        rows = list(extract(source))
        print(folder.name, len(rows))
        with (folder / "codex-diagnostics.jsonl").open("x") as out:
            for row in rows:
                out.write(json.dumps(row) + "\n")
