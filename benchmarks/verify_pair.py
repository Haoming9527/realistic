"""Check recorded Astra Low primary turns offline. Never print session contents."""

import argparse
import hashlib
import json
from pathlib import Path

MODEL, EFFORT = "gpt-6.3-astra", "low"
SIDES = ("without-realistic", "with-realistic")


class Mismatch(Exception):
    pass


def require(condition, field):
    if not condition:
        raise Mismatch(field)


def check_run(folder, prompt, assisted):
    def request(kind, number):
        data = json.loads((folder / f"{kind}.json").read_bytes())
        require(data["id"] == number and data["method"] == kind + "/start", "request")
        return data["params"]

    setup, turn = request("thread", 3), request("turn", 4)
    root, inputs = turn["threadId"], turn["input"]
    require(isinstance(root, str) and root.strip(), "primary thread")
    expected = [{"type": "text", "text": prompt, "text_elements": []}]
    if assisted:
        path = inputs[-1]["path"]
        require(isinstance(path, str) and path.strip(), "skill path")
        expected.append({"type": "skill", "name": "realistic", "path": path})
    require(inputs == expected, "submitted inputs")

    digest = hashlib.sha256()
    replies, history = {}, []
    with (folder / "events.jsonl").open("rb") as events:
        for line in events:
            digest.update(line)
            event = json.loads(line)
            method, params = event.get("method"), event.get("params") or {}
            if not method and event.get("id") in (3, 4):
                require(
                    event["id"] not in replies and "error" not in event, "RPC result"
                )
                replies[event["id"]] = event["result"]
            if params.get("threadId") != root:
                continue
            if method in ("turn/started", "turn/completed"):
                current = params["turn"]
                history.append((method, current["id"], current["status"]))
            elif method == "item/completed" and params["item"]["type"] == "userMessage":
                history.append(("user", params["turnId"], params["item"]["content"]))

    require(3 in replies and 4 in replies, "missing start response")
    info, tid = replies[3], replies[4]["turn"]["id"]
    thread = info["thread"]
    require(
        thread["id"] == root and isinstance(tid, str) and tid.strip(),
        "thread or turn ID",
    )
    require(
        setup["model"] == turn["model"] == info["model"] == thread["model"] == MODEL,
        "model",
    )
    require(
        turn["effort"]
        == info["reasoningEffort"]
        == thread["reasoningEffort"]
        == EFFORT,
        "effort",
    )
    require(
        history
        == [
            ("turn/started", tid, "inProgress"),
            ("user", tid, inputs),
            ("turn/completed", tid, "completed"),
        ],
        "expected one matching completed primary turn",
    )
    access = (
        setup.get("sandbox"),
        setup.get("approvalPolicy"),
        turn.get("sandboxPolicy"),
        turn.get("approvalPolicy"),
    )
    return root, digest.hexdigest(), access


def verify(pair):
    prompt = (pair / "prompt.txt").read_text(encoding="utf-8-sig").removesuffix("\n")
    require(prompt.strip() and prompt.splitlines() == [prompt], "single-line prompt")
    threads, hashes, policies = set(), {}, []
    for side in SIDES:
        root, hashes[side], access = check_run(
            pair / side / "local/capture", prompt, side == SIDES[1]
        )
        threads.add(root)
        policies.append(access)
    require(policies[0] == policies[1], "matching sandbox and approval settings")
    require(len(threads) == 2, "distinct primary sessions")
    record = pair / "run.json"
    if record.exists():
        summary = json.loads(record.read_text(encoding="utf-8"))
        require(summary["prompt"] == prompt, "public prompt")
        require(
            summary["model"] == MODEL and summary["effort"] == EFFORT, "public settings"
        )
        require(set(summary["runs"]) == set(SIDES), "public run labels")
        for side in SIDES:
            run = summary["runs"][side]
            assisted = side == "with-realistic"
            expected = ["text", "skill"] if assisted else ["text"]
            require(run["inputs"] == expected, "public skill selection")
            require(
                bool(run["skill_revision"]) == assisted, "public skill revision label"
            )
            # The earlier station record predated the event digest field.
            if "webp_sha256" in run or "events_sha256" in run:
                require(run["events_sha256"] == hashes[side], "public event digest")
                require(run["status"] == "completed", "public status")
    return {
        "model": MODEL,
        "effort": EFFORT,
        "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
        "events_sha256": hashes,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pair", type=Path)
    try:
        print(json.dumps(verify(parser.parse_args().pair), indent=2))
    except Mismatch as exc:
        parser.error(f"Pair check failed for {exc}")
    except (
        OSError,
        KeyError,
        TypeError,
        ValueError,
        IndexError,
        AttributeError,
        RecursionError,
    ):
        parser.error("Missing or malformed capture data")
