#!/usr/bin/env python3
"""Keep blind judgments and optional user decisions separate in a private review log."""

import argparse
import json
import struct
import sys
import zlib
from pathlib import Path

# Keep helpers available to callers of review.py in both script and package mode.
if __package__:
    from .blind_review.history import (
        LEGACY, READY, SCHEMA, baseline, check_revision_inputs, fingerprint,
        minimum_id, picture_sizes, round_state, save, state, verify_inputs,
    )
    from .blind_review.packets import check_copies, checked_brief, prepare
    from .blind_review.png import PNG, chunk, picture, unfilter
    from .blind_review.reports import (
        CHECKS, DETAILS, NEW_FIELDS, PLACEHOLDERS, REPORT, assessment,
        decision, evidence, validate_report, validate_verdict,
    )
    from .blind_review.validation import (
        DIGEST, LABEL, note, require, review_text, unique_keys,
    )
else:
    if __name__ == "__main__" and sys.flags.isolated:
        # Isolated Python omits the entry point's directory from the import path.
        sys.path.insert(0, str(Path(__file__).resolve().parent))
    from blind_review.history import (
        LEGACY, READY, SCHEMA, baseline, check_revision_inputs, fingerprint,
        minimum_id, picture_sizes, round_state, save, state, verify_inputs,
    )
    from blind_review.packets import check_copies, checked_brief, prepare
    from blind_review.png import PNG, chunk, picture, unfilter
    from blind_review.reports import (
        CHECKS, DETAILS, NEW_FIELDS, PLACEHOLDERS, REPORT, assessment,
        decision, evidence, validate_report, validate_verdict,
    )
    from blind_review.validation import (
        DIGEST, LABEL, note, require, review_text, unique_keys,
    )


def keep(args, log):
    """Pin an editable starting point, never a verdict or an approval."""
    require(state(log) == "needs_changes", "Only select a base during repairs")
    rounds = log["rounds"]
    require(1 <= args.round <= len(rounds), "Choose an existing round")
    original = rounds[args.round - 1]
    verify_inputs(original.get("inputs", {}), args.input)
    rounds[-1]["checkpoint"] = {
        "round": args.round,
        "source": note(args.source),
        "protect": note(args.protect),
        "evidence": note(args.evidence),
    }


def record(args, log):
    require(
        state(log) == "pending", "Prepare a round before recording its single verdict"
    )
    check_copies(args.packet, log)
    require(len(args.reviewer) == 1, "Use exactly one fresh independent reviewer")
    require(len(args.report) == 1, "Supply exactly one reviewer report")
    report = json.loads(
        args.report[0].read_text(encoding="utf-8"), object_pairs_hook=unique_keys
    )
    views = validate_report(report, log["frames"])
    if log["schema"] == LEGACY:
        log.update(schema=SCHEMA, strict_from=len(log["rounds"]))
    log["rounds"][-1].update(report, reviewer=args.reviewer[0], views=views)


def human_review(args, log):
    """Log a request or an explicit reply. The host shows the pictures and asks."""
    current = state(log)
    require(current != "pending", "Record the blind review first")
    entry = log["rounds"][-1]
    if args.action == "ask":
        require("human" not in entry, "This round already has a human review")
        check_copies(args.packet, log)
        entry["human"] = {"decision": "pending"}
        return
    require(args.round == len(log["rounds"]), "The reply is for a different round")
    require(
        "human" not in entry or current == "awaiting_human",
        "A user decision is already recorded for this round",
    )
    response = {"decision": args.decision}
    if args.feedback is not None:
        response["feedback"] = note(args.feedback)
    entry["human"] = response


def run(args):
    if args.log.exists():
        log = json.loads(
            args.log.read_text(encoding="utf-8"), object_pairs_hook=unique_keys
        )
        require(
            isinstance(log, dict)
            and log.get("schema") in (SCHEMA, LEGACY)
            and log.get("rounds"),
            "Invalid review log",
        )
    else:
        require(args.action == "prepare", "Review log does not exist")
        log = {"schema": SCHEMA, "strict_from": 1, "rounds": []}
    if args.action == "prepare":
        return prepare(args, log)
    if args.action == "brief":
        return checked_brief(args.packet, log, args.report_format)
    if args.action == "record":
        record(args, log)
    if args.action == "keep":
        keep(args, log)
    if args.action in ("ask", "human"):
        human_review(args, log)
    current = state(log)
    if args.action in ("record", "ask", "human", "keep"):
        save(args.log, log)
    mode = log.get("mode", "sequence")
    dimensions = "sizes" if mode == "views" else "size"
    status = {
        "state": current,
        "round": len(log["rounds"]),
        "frames": log["frames"],
        dimensions: log[dimensions],
    }
    if mode != "sequence":
        status["mode"] = mode
    last = log["rounds"][-1]
    if current == "needs_changes" and args.action in (
        "record",
        "status",
        "human",
        "keep",
    ):
        # Builder guidance only. Never include prior findings in an anonymous packet.
        status["repair"] = {
            "findings": last["findings"],
            "next": "Repair the cause, check the same view and a protected detail, "
            "then submit changed pixels to one fresh reviewer.",
        }
        feedback = last.get("human", {}).get("feedback")
        if feedback:
            status["repair"]["user_feedback"] = feedback
        choice = baseline(log["rounds"])
        if choice:
            original = log["rounds"][choice["round"] - 1]
            repair = status["repair"]
            repair["baseline"] = dict(choice)
            if original["overall"] == "pass":
                repair["baseline"]["blind_verdict"] = "pass"
                if "feedback" in original["human"]:
                    repair["baseline"]["user_feedback"] = original["human"]["feedback"]
            if original is not last:
                repair["baseline"]["findings"] = original["findings"]
                if last["overall"] == "pass":
                    repair["next"] = (
                        "To build on the passing version the user saw, select this "
                        "round with keep and use its number for --base-round."
                    )
                else:
                    repair["next"] = (
                        "Compare the same views with the saved base. Keep this candidate "
                        "only if it fixes the fault and preserves the protected cue. "
                        "Otherwise restore the base and try a different repair."
                    )
                if (
                    original["overall"] == last["overall"] == "fail"
                    and "confidence" in original
                    and "confidence" in last
                ):
                    repair["verdict_confidence"] = {
                        "baseline": original["confidence"],
                        "latest": last["confidence"],
                    }
    if "human" in last:
        status["blind_verdict"] = last["overall"]
        status["human_decision"] = last["human"]["decision"]
    if args.action == "ask":
        status["pictures"] = [f"{label}.png" for label in log["frames"]]
        status["question"] = "Use this version or make changes?"
    if args.action == "handoff":
        status["rounds"] = [
            {
                k: v
                for k, v in entry.items()
                if k not in ("packet", "pixels", "inputs", "checkpoint")
            }
            for entry in log["rounds"]
        ]
    elif current == "pending":
        status["packet"] = log["rounds"][-1]["packet"]
    if args.action == "status":
        if mode == "still":
            if args.still is not None or current in READY:
                require(
                    args.still and len(args.still) == 1,
                    "Use --still PNG to verify the exact photograph for delivery",
                )
                size, digest, _ = picture(args.still[0])
                require(
                    size == log["size"] and [digest] == log["rounds"][-1]["pixels"],
                    "The photograph differs from the reviewed pixels",
                )
                status["verified_pixels"] = True
        else:
            require(args.still is None, "Use --still only for a single photograph")
        expected = log["rounds"][-1].get("inputs", {})
        if expected or args.input:
            status["verified_inputs"] = verify_inputs(expected, args.input)
    return status


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="action", required=True)
    for action in (
        "prepare",
        "brief",
        "record",
        "keep",
        "ask",
        "human",
        "status",
        "handoff",
    ):
        parser = commands.add_parser(action)
        parser.add_argument("log", type=Path)
        if action == "brief":
            parser.add_argument(
                "--report-format",
                action="store_true",
                help="after the verdict, ask the same reviewer to format their answer",
            )
        if action in ("brief", "record", "ask"):
            parser.add_argument(
                "--packet",
                type=Path,
                required=True,
                help="check the anonymous folder returned by prepare",
            )
        if action in ("prepare", "status", "keep"):
            parser.add_argument(
                "--input",
                nargs=2,
                action="append",
                default=[],
                metavar=("LABEL", "FILE"),
                help="match a stage, grade or settings file before production",
            )
        if action == "prepare":
            choices = parser.add_mutually_exclusive_group(required=True)
            choices.add_argument(
                "--frame",
                nargs=2,
                action="append",
                metavar=("NUMBER", "PNG"),
                help="two or three sequence frames with identical dimensions",
            )
            choices.add_argument(
                "--view",
                nargs=2,
                action="append",
                metavar=("NUMBER", "PNG"),
                help="two or three interactive views, each with its own fixed size",
            )
            choices.add_argument(
                "--still",
                action="append",
                metavar="PNG",
                help="one finished photograph",
            )
            parser.add_argument("--change", action="append", default=[])
            parser.add_argument(
                "--base-round", type=int, help="round selected with keep"
            )
            parser.add_argument(
                "--brief",
                action="store_true",
                help="verify the anonymous copies and include the neutral reviewer question",
            )
        elif action == "keep":
            parser.add_argument("--round", type=int, required=True)
            parser.add_argument(
                "--source", required=True, help="saved editable version or recipe"
            )
            parser.add_argument(
                "--protect", required=True, help="visible cue to preserve"
            )
            parser.add_argument(
                "--evidence", required=True, help="what makes this version stronger"
            )
        elif action == "human":
            parser.add_argument(
                "--round", type=int, required=True, help="reviewed round the user saw"
            )
            parser.add_argument(
                "--decision",
                choices=("accept", "revise"),
                required=True,
                help="only record an explicit user reply",
            )
            parser.add_argument(
                "--feedback", help="short description of the requested changes"
            )
        elif action == "status":
            parser.add_argument(
                "--still",
                action="append",
                metavar="PNG",
                help="check the delivery image",
            )
        elif action == "record":
            parser.add_argument(
                "--reviewer", action="append", required=True, metavar="ALIAS"
            )
            parser.add_argument(
                "--report",
                type=Path,
                action="append",
                required=True,
                metavar="FILE",
                help="the independent reviewer's full JSON reply",
            )
    args = cli.parse_args()
    try:
        result = run(args)
        print(json.dumps(result, indent=2))
        return int(args.action == "status" and result["state"] not in READY)
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        struct.error,
        zlib.error,
    ) as error:
        print(f"Review check failed. {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
