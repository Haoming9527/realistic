#!/usr/bin/env python3
"""Trace a visible defect and check a proposed repair against reviewed views."""

import argparse
import json
import re
import sys
from pathlib import Path

if __package__:
    from .review import note, require, save, state, unique_keys
else:
    if __name__ == "__main__" and sys.flags.isolated:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
    from review import note, require, save, state, unique_keys

VERSION = "realistic-repairs-v1"
LEGACY = "realistic-lessons-v1"


def reference(log, index=None, view=None, finding=None):
    """Identify a particular view within a validated history, without paths."""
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
    return {
        # A shared establishing view must not merge two different sets.
        "case": ".".join(sorted(rounds[0]["pixels"])),
        "round": index,
        "view": view,
        "frame": log["frames"][view],
        "pixels": row["pixels"][labels.index(view)],
        "reviewer": row["reviewer"],
        "overall": row["overall"],
    }


def pair_views(log, check):
    """Use the version the repair started from, even after a rollback."""
    current = check["round"]
    row = log["rounds"][current - 1]
    base = row.get("base_round", current - 1)
    before = reference(log, base, check["view"])
    require(
        before["pixels"] != check["pixels"],
        "The tested view must change from its baseline",
    )
    if base != current - 1:
        check["base_round"] = base
    check["before"] = before


def local_improvement(origin, check):
    # Older local checks omitted the baseline. Only the second round has
    # exactly one possible starting point, even with checkpoints.
    return (
        check["case"] == origin["case"]
        and check["result"] == "improved"
        and check["view"] == origin["view"]
        and check["pixels"] != origin["pixels"]
        and ("before" in check or (origin["round"] == 1 and check["round"] == 2))
    )


def observation(item, log, index, view):
    origin = item["source"]
    history = [origin, *item["checks"]]
    check = reference(log, index, view or origin["view"])
    first = log["rounds"][0]["pixels"]
    # Old v1 references used only the smallest hash. Upgrade local records
    # when the original reviewed view is available, never from that hash alone.
    if (
        "frame" not in origin
        and origin["case"] == min(first)
        and origin["view"] in log["frames"]
        and origin["round"] < check["round"]
        and reference(log, origin["round"], origin["view"])["pixels"]
        == origin["pixels"]
    ):
        old = origin["case"]
        for prior in history:
            if prior["case"] == old:
                prior["case"] = check["case"]

    local = check["case"] == origin["case"]
    if local:
        require(check["view"] == origin["view"], "Recheck the same view first")
    else:
        require(
            any(local_improvement(origin, c) for c in item["checks"]),
            "Verify a local improvement before testing transfer",
        )
    if check["round"] > 1:
        pair_views(log, check)

    selected = first[list(log["frames"]).index(check["view"])]
    for prior in history:
        require(
            check["pixels"] != prior["pixels"], "Test on a different reviewed image"
        )
        if prior["case"] == check["case"]:
            require(check["round"] > prior["round"], "Use a later reviewed round")
            actual = reference(log, prior["round"], prior["view"])
            if "before" in prior:
                pair_views(log, actual)
            require(
                all(
                    prior[k] == v
                    for k, v in actual.items()
                    if k != "frame" or k in prior
                ),
                "The earlier review for this case has changed",
            )
            prior.update(actual)
        else:
            used = {
                *prior["case"].split("."),
                prior["pixels"],
                prior.get("before", prior)["pixels"],
            }
            require(
                used.isdisjoint(
                    {selected, check["pixels"], check.get("before", check)["pixels"]}
                ),
                "Use a new case with a distinct baseline and result",
            )
    return check


def conditions(applies, exception):
    """Keep the boundary of a repair with the repair, even on a later project."""
    if applies is None and exception is None:
        return {}
    require(
        applies is not None and exception is not None,
        "Give both --applies-when and --exception, or omit both",
    )
    applies, exception = note(applies), note(exception)
    require(applies.casefold() != exception.casefold(), "Give a distinct counterexample")
    return {"applies_when": applies, "exception": exception}


def decision(item):
    results = item["checks"]
    if not results:
        return "untested"
    if any(q["result"] == "regressed" for q in results):
        return "retire"
    if any(q["result"] == "unclear" for q in results):
        return "revise"
    source = item["source"]
    local = paired = False
    for check in results:
        require(check["result"] == "improved", "Unknown observation result")
        if "before" in check:
            # A missing pair is normal for older records. A broken pair is not.
            before = check["before"]
            base = check.get("base_round", check["round"] - 1)
            require(
                all(before[k] == check[k] for k in ("case", "view", "frame"))
                and type(base) is int
                and type(before["round"]) is int
                and type(check["round"]) is int
                and 1 <= base < check["round"]
                and before["round"] == base
                and before["pixels"] != check["pixels"],
                "Invalid repair baseline",
            )
        else:
            require("base_round" not in check, "Missing repair baseline")
        if local_improvement(source, check):
            local = True
        elif check["case"] != source["case"] and "before" in check:
            paired = True
    if local and paired:
        return "reproduced"
    return "provisional"


def trace(log, view, terms, limit):
    """Pair earlier observations with the next actual change to a locked view."""
    state(log)
    require(view in log["frames"], "Choose an existing view")
    require(limit > 0, "Choose a positive number of entries to display")
    words = {word.strip().casefold() for word in terms}
    require(all(re.fullmatch(r"\w+", w) for w in words), "Use individual words")
    rows = log["rounds"]
    hits = []
    for i, row in enumerate(rows):
        issues = [
            f["issue"]
            for f in row.get("findings", [])
            if f["picture"] == view
            and words.intersection(re.findall(r"\w+", f["issue"].casefold()))
        ]
        if not issues:
            continue
        entry = {"round": i + 1, "observations": issues}
        if i + 1 < len(rows):
            after = rows[i + 1]
            entry.update(
                next_changes=after["changes"],
                next_view=after.get("views", {}).get(view, "pending"),
            )
            if "base_round" in after:
                entry["next_base_round"] = after["base_round"]
        hits.append(entry)
    return {
        "view": view,
        "frame": log["frames"][view],
        "matching_rounds": len(hits),
        "history": hits[-limit:],
    }


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)


def run(args):
    if args.action == "trace":
        return trace(read_json(args.log), args.view, args.terms, args.limit)
    if args.records.exists():
        data = read_json(args.records)
        if data["schema"] == LEGACY:
            # Change only the envelope. A successful update saves it atomically.
            require("repairs" not in data, "Conflicting lessons and repairs")
            data["repairs"] = data.pop("lessons")
            data["schema"] = VERSION
        require(
            data["schema"] == VERSION and "lessons" not in data,
            "Choose a repair file",
        )
    else:
        data = {"schema": VERSION, "repairs": {}}
    items = data["repairs"]
    require(isinstance(items, dict), "Expected a map of repairs")
    if args.action == "list":
        return {
            k: {
                "status": decision(v),
                "hypothesis": v["hypothesis"],
                "expected": v["expected"],
                "protect": v["protect"],
                **conditions(v.get("applies_when"), v.get("exception")),
            }
            for k, v in items.items()
        }
    require(
        re.fullmatch("[a-z0-9][a-z0-9_-]{0,63}", args.key), "Use a short lowercase key"
    )
    log = read_json(args.log)
    state(log)
    if args.action == "propose":
        require(
            args.key not in items,
            "Keep the original, use a new key for a changed hypothesis",
        )
        origin = reference(log, args.round, finding=args.finding)
        items[args.key] = {
            "source": origin,
            "finding": args.finding,
            "hypothesis": note(args.hypothesis),
            "expected": note(args.expected),
            "protect": note(args.protect),
            **conditions(args.applies_when, args.exception),
            "checks": [],
        }
    else:
        require(args.key in items, "Unknown hypothesis")
        item = items[args.key]
        decision(item)
        check = observation(item, log, args.round, args.view)
        item["checks"].append(
            {
                **check,
                "result": args.result,
                "change": note(args.change),
                "evidence": note(args.evidence),
                "control": note(args.control),
            }
        )
    status = decision(items[args.key])
    save(args.records, data)
    return {"key": args.key, "status": status}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    history = sub.add_parser(
        "trace", help="Find recurring observations before revising a view"
    )
    history.add_argument("log", type=Path)
    history.add_argument("--view", required=True, choices=["A", "B", "C"])
    history.add_argument(
        "--terms",
        nargs="+",
        required=True,
        help="Any of these whole words in the observed issue",
    )
    history.add_argument(
        "--limit", type=int, default=3, help="Display this many recent matches"
    )
    for action in ("propose", "test", "list"):
        s = sub.add_parser(action)
        s.add_argument("records", type=Path)
        if action == "list":
            continue
        s.add_argument("key")
        s.add_argument("--log", required=True, type=Path)
        s.add_argument(
            "--round",
            type=int,
            help="review round (default last). Tests compare the same view "
            "in the selected base round or, by default, the preceding round",
        )
        if action == "propose":
            s.add_argument("--finding", required=True, type=int)
            s.add_argument("--applies-when", help="observable case where this repair should work")
            s.add_argument("--exception", help="counterexample where this repair would be wrong")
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
        print(json.dumps(run(p.parse_args()), indent=2))
    except (OSError, TypeError, KeyError, IndexError, ValueError) as e:
        print("Cannot update repairs:", e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
