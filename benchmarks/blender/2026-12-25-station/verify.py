"""Check the recorded station pair with Python 3.9+ and no renderer."""

import hashlib
import json
import struct
from datetime import datetime
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read_logs():
    manifest = load(ROOT / "gist.json")
    revision = manifest["revision"]
    gist_id = manifest["url"].split("/")[-1]
    cache = ROOT / "local" / f"{revision}.json"
    if cache.exists():
        raw = cache.read_bytes()
    else:
        with urlopen(
            f"https://api.github.com/gists/{gist_id}/{revision}", timeout=30
        ) as response:
            raw = response.read()
    files = json.loads(raw)["files"]
    logs = {}
    for name, digest in manifest["sha256"].items():
        content = files[name]["content"]
        check(
            hashlib.sha256(content.encode()).hexdigest() == digest,
            f"Gist mismatch for {name}",
        )
        logs[name] = content
    if not cache.exists():
        cache.parent.mkdir(exist_ok=True)
        cache.write_bytes(raw)
    return logs


def verify_side(key, entry, prompt, logs):
    folder = ROOT / (key + "-realistic")
    request = load(folder / "input.json")
    result = load(folder / "result.json")
    settings = load(folder / "settings.json")
    events = [
        json.loads(line) for line in logs[folder.name + "-events.jsonl"].splitlines()
    ]
    from diagnostics import extract

    records = list(
        map(json.loads, logs[folder.name + "-codex-diagnostics.jsonl"].splitlines())
    )
    private = folder / "local/native/codex-diagnostics.jsonl"
    if private.exists():
        check(records == list(extract(private)), f"{key} private export differs")
    samples = [
        r["feedback_log_body"]
        for r in records
        if r["target"] == "codex_core::session::turn"
    ]
    check(
        len({s.split("}")[0] for s in samples}) == (9 if key == "with" else 1),
        f"{key} thread count",
    )
    check(
        all(
            "model=gpt-6.3-astra codex.turn.reasoning_effort=low" in s for s in samples
        ),
        f"{key} model or effort",
    )
    last = records[-1]
    check("turn/completed" in last["feedback_log_body"], f"{key} completion")
    check(
        abs(
            last["ts"]
            + last["ts_nanos"] / 1e9
            - datetime.fromisoformat(events[-1]["utc"]).timestamp()
        )
        < 1,
        f"{key} completion time",
    )
    text_hash = hashlib.sha256(prompt.encode()).hexdigest()
    items = [{"type": "text", "text": prompt, "text_elements": []}]
    if key == "with":
        items.append(
            {
                "type": "skill",
                "name": "realistic",
                "path": ".agents/skills/realistic/SKILL.md",
            }
        )
    check(request["input"] == items, f"{key} input differs")
    check(entry["inputs"] == [i["type"] for i in items], f"{key} input types")
    check(entry["skill"] == result["realistic_revision"], f"{key} skill version")
    check(bool(entry["skill"]) == (key == "with"), f"{key} skill selection")
    for field in ("model", "effort"):
        check(request[field] == result[field] == entry[field], f"{key} {field}")
    check(
        result["prompt_sha256"] == text_hash == entry["input_sha256"], f"{key} prompt"
    )
    messages = [e for e in events if e["event"] == "userMessage"]
    check(
        len(messages) == 1 and messages[0]["same_text"], f"{key} message count or text"
    )
    check(messages[0]["inputs"] == entry["inputs"], f"{key} server input")
    submits = [e for e in events if e["event"] == "submit"]
    check(len(submits) == 1 and submits[0]["sha256"] == text_hash, f"{key} submission")
    check(submits[0]["utc"] == result["submitted_utc"], f"{key} start time")
    done = [e for e in events if e["event"] == "end" and e["actor"] == "builder"]
    check(len(done) == 1 and done[0]["state"] == result["status"] == "completed", key)
    start = datetime.fromisoformat(result["submitted_utc"])
    finish = datetime.fromisoformat(result["finished_utc"])
    elapsed = (finish - start).total_seconds()
    check(
        abs((finish - datetime.fromisoformat(done[0]["utc"])).total_seconds()) < 0.01,
        f"{key} end time",
    )
    check(
        round(elapsed, 3) == result["elapsed_seconds"] == entry["elapsed_seconds"],
        f"{key} duration",
    )
    reviews = [
        e for e in events if e["event"] == "end" and e["actor"].startswith("review-")
    ]
    check(
        len(reviews)
        == len({e["actor"] for e in reviews})
        == result["production_reviewers"]
        == entry["production_reviews"],
        f"{key} reviewers",
    )
    helpers = [
        e
        for e in events
        if e["event"] == "end"
        and e["actor"] in {"locomotive", "clock", "coaches", "luggage"}
    ]
    check(
        len(helpers) == result["helpers"] == entry["construction_helpers"],
        f"{key} helpers",
    )
    check(
        settings["lens"] == entry["lens_mm"]
        and settings["samples"] == entry["samples_max"],
        f"{key} render settings",
    )
    png = (folder / "Departure.png").read_bytes()
    check(entry["png"] == folder.name + "/Departure.png", f"{key} file path")
    check(
        hashlib.sha256(png).hexdigest() == result["png"]["sha256"] == entry["sha256"],
        f"{key} PNG hash",
    )
    check(
        png[:8] == b"\x89PNG\r\n\x1a\n" and len(png) == result["png"]["size_bytes"],
        f"{key} PNG header or length",
    )
    size = list(struct.unpack(">II", png[16:24]))
    check(size == entry["size"] == settings["dimensions"][:2], f"{key} dimensions")
    print(f"{folder.name} passed, {size[0]} × {size[1]}, {len(events)} recorded events")
    return result


def main():
    prompt = (ROOT / "prompt.txt").read_text(encoding="utf-8").removesuffix("\n")
    run = load(ROOT / "run.json")
    check(
        len(prompt.splitlines()) == 1 and prompt == run["prompt"],
        "Shared prompt differs",
    )
    logs = read_logs()
    left, right = [
        verify_side(key, run["runs"][key], prompt, logs) for key in ("without", "with")
    ]
    for field in (
        "model",
        "effort",
        "sandbox",
        "shell_network",
        "instructions_from_files",
    ):
        check(left[field] == right[field], f"Session {field} mismatch")
    check(
        right["enabled_skills"] == left["enabled_skills"] + 1, "Unexpected skill count"
    )
    print("Both sessions match the recorded one-line comparison.")


if __name__ == "__main__":
    main()
