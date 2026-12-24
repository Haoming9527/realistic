#!/usr/bin/env python3
"""Keep project-local hypotheses tied to real review rounds. Never issue a verdict."""

import argparse
import json
import re
import sys
from pathlib import Path

from review import SCHEMA, note, require, save, state

VERSION = "realistic-lessons-v1"


def reference(path, index=None, view=None, finding=None):
    log = json.loads(path.read_text(encoding="utf-8"))
    require(log["schema"] == SCHEMA, "Use a private review log")
    state(log)
    rounds = log["rounds"]
    if index is None:
        index = len(rounds)
    require(1 <= index <= len(rounds), "Choose an existing round")
    row = rounds[index - 1]
    require(row.get("overall") in ("pass", "fail"), "Wait for the reviewer")
    if finding is not None:
        require(
            row["overall"] == "fail" and 1 <= finding <= len(row["findings"]),
            "Choose a ranked finding from a failed review",
        )
        view = row["findings"][finding - 1]["picture"]
    labels = list(log["frames"])
    require(view in labels, "Choose an existing view")
    pixel = row["pixels"][labels.index(view)]
    require(re.fullmatch("[0-9a-f]{64}", pixel), "Invalid image identity")
    return {
        "case": min(rounds[0]["pixels"]),
        "round": index,
        "view": view,
        "pixels": pixel,
        "reviewer": row["reviewer"],
        "overall": row["overall"],
    }


def decision(item):
    results = item["checks"]
    if not results:
        return "untested"
    if any(q["result"] == "regressed" for q in results):
        return "retire"
    if any(q["result"] == "unclear" for q in results):
        return "revise"
    source = item["source"]["case"]
    cases = {x["case"] for x in results}
    if source in cases and len(cases) > 1:
        return "reproduced"
    return "provisional"


def run(args):
    if args.book.exists():
        data = json.loads(args.book.read_text(encoding="utf-8"))
        require(data["schema"] == VERSION, "Choose a lessons file")
    else:
        data = {"schema": VERSION, "lessons": {}}
    items = data["lessons"]
    if args.action == "list":
        return {
            k: {
                "status": decision(v),
                "hypothesis": v["hypothesis"],
                "expected": v["expected"],
                "protect": v["protect"],
            }
            for k, v in items.items()
        }
    require(
        re.fullmatch("[a-z0-9][a-z0-9_-]{0,63}", args.key), "Use a short lowercase key"
    )
    if args.action == "propose":
        require(
            args.key not in items,
            "Keep the original, use a new key for a changed hypothesis",
        )
        origin = reference(args.log, args.round, finding=args.finding)
        items[args.key] = {
            "source": origin,
            "finding": args.finding,
            "hypothesis": note(args.hypothesis),
            "expected": note(args.expected),
            "protect": note(args.protect),
            "checks": [],
        }
    else:
        require(args.key in items, "Unknown hypothesis")
        item = items[args.key]
        origin = item["source"]
        check = reference(args.log, args.round, view=args.view or origin["view"])
        history = [origin] + item["checks"]
        require(
            all(check["pixels"] != v["pixels"] for v in history),
            "Test on a different reviewed image",
        )
        if check["case"] == origin["case"]:
            require(check["view"] == origin["view"], "Recheck the same view first")
            require(
                check["round"]
                > max(c["round"] for c in history if c["case"] == origin["case"]),
                "Use a later reviewed round",
            )
        else:
            require(
                any(
                    c["case"] == origin["case"] and c["result"] == "improved"
                    for c in item["checks"]
                ),
                "Verify a local improvement before testing transfer",
            )
        item["checks"].append(
            {
                **check,
                "result": args.result,
                "change": note(args.change),
                "evidence": note(args.evidence),
                "control": note(args.control),
            }
        )
    save(args.book, data)
    return {"key": args.key, "status": decision(items[args.key])}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    for action in ("propose", "test", "list"):
        s = sub.add_parser(action)
        s.add_argument("book", type=Path)
        if action == "list":
            continue
        s.add_argument("key")
        s.add_argument("--log", required=True, type=Path)
        s.add_argument("--round", type=int)
        if action == "propose":
            s.add_argument("--finding", required=True, type=int)
            for k in ("hypothesis", "expected", "protect"):
                s.add_argument("--" + k, required=True)
        else:
            s.add_argument("--view", choices=["A", "B", "C"])
            s.add_argument(
                "--result", required=True, choices=["improved", "regressed", "unclear"]
            )
            for k in ("change", "evidence", "control"):
                s.add_argument("--" + k, required=True)
    try:
        print(json.dumps(run(p.parse_args()), indent=2, ensure_ascii=False))
    except (OSError, TypeError, KeyError, IndexError, ValueError) as e:
        print("Cannot update lessons:", e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
