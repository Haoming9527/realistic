"""Validate review rounds, save private logs and verify tracked inputs."""

import hashlib
import json
import os
import tempfile
from pathlib import Path

from .reports import NEW_FIELDS, REPORT, validate_report, validate_verdict
from .validation import DIGEST, LABEL, note, require, review_text

LEGACY = "realistic-review-v1"
SCHEMA = "realistic-review-v2"
READY = ("approved", "accepted")


def round_state(entry):
    """A user may accept a failed preview or request changes to a passing one."""
    if "human" not in entry:
        return "approved" if entry["overall"] == "pass" else "needs_changes"
    human = entry["human"]
    require(
        isinstance(human, dict) and human.keys() <= {"decision", "feedback"},
        "Invalid human review",
    )
    decision = human.get("decision")
    require(decision in ("pending", "accept", "revise"), "Invalid user decision")
    if "feedback" in human:
        require(decision != "pending", "Feedback requires a user decision")
        note(human["feedback"])
    if decision == "pending":
        return "awaiting_human"
    return "accepted" if decision == "accept" else "needs_changes"


def baseline(rounds):
    """The last explicit choice persists until the builder replaces it."""
    return next((r["checkpoint"] for r in reversed(rounds) if "checkpoint" in r), None)


def check_revision_inputs(rounds, base, inputs):
    """Inherit tracked labels from the actual base, excluding discarded attempts."""
    previous = rounds[base - 1].get("inputs", {}) if base else {}
    require(
        isinstance(inputs, dict)
        and previous.keys() <= inputs.keys()
        and all(LABEL.fullmatch(k) and DIGEST.fullmatch(v) for k, v in inputs.items()),
        "Invalid or missing input fingerprints",
    )


def picture_sizes(log):
    """Map every label to its locked dimensions, including fixed-size v1 logs."""
    if log.get("mode") == "views":
        sizes = log["sizes"]
        require(
            "size" not in log
            and isinstance(sizes, dict)
            and sizes.keys() == log["frames"].keys(),
            "Expected one size per numbered view",
        )
        return sizes
    require("sizes" not in log, "A photograph or sequence has one fixed size")
    return dict.fromkeys(log["frames"], log["size"])


def minimum_id(mode):
    """Film frames may start at zero. Number interactive views from one."""
    return 0 if mode == "sequence" else 1


def state(log):
    """Validate the private history, without opening any path stored in it."""
    require(
        isinstance(log, dict) and log.get("schema") in (SCHEMA, LEGACY),
        "Invalid review log",
    )
    frames = log["frames"]
    # Before stills were supported, two- and three-frame logs had no mode.
    mode = log.get("mode", "sequence")
    still = mode == "still"
    require(
        isinstance(frames, dict)
        and list(frames) == list("ABC"[: len(frames)])
        and all(type(v) is int and v >= minimum_id(mode) for v in frames.values())
        and len(set(frames.values())) == len(frames)
        and (
            frames == {"A": 1}
            if still
            else mode in ("sequence", "views") and len(frames) in (2, 3)
        ),
        "Expected one photograph or two or three numbered frames or views",
    )
    for size in picture_sizes(log).values():
        require(
            isinstance(size, list)
            and len(size) == 2
            and all(type(v) is int and v > 0 for v in size)
            and size[0] * size[1] <= 64_000_000,
            "Invalid review dimensions",
        )
    rounds = log["rounds"]
    require(
        isinstance(rounds, list)
        and rounds
        and all(isinstance(r, dict) for r in rounds),
        "Invalid review history",
    )
    if log["schema"] == SCHEMA:
        strict_from = log.get("strict_from")
        require(
            type(strict_from) is int and 1 <= strict_from <= len(rounds),
            "Invalid first strict review round",
        )
    else:
        require("strict_from" not in log, "Invalid legacy log")
        strict_from = len(rounds) + 1
    reviewers, sets, rejected = set(), set(), set()
    selected = None
    for i, entry in enumerate(rounds):
        if selected is not None or "base_round" in entry:
            require(
                type(entry.get("base_round")) is int
                and entry["base_round"] == selected,
                "Use --base-round with the saved checkpoint number",
            )
        pixels, changes = entry["pixels"], entry["changes"]
        require(
            isinstance(pixels, list)
            and len(pixels) == len(frames)
            and all(DIGEST.fullmatch(d) for d in pixels),
            "Expected a pixel digest per view",
        )
        group = frozenset(pixels)
        require(len(group) == len(frames), "Choose distinct pictures for each view")
        require(group not in sets, "This entire picture set has already been reviewed")
        sets.add(group)
        for label, digest in zip(frames, pixels):
            require(digest not in rejected, f"View {label} repeats a failed picture")
        require(
            isinstance(changes, list) and bool(changes) == bool(i),
            "Describe changes for each revision after the first round",
        )
        for change in changes:
            note(change)
        check_revision_inputs(rounds, selected or i, entry.get("inputs", {}))
        if "overall" not in entry:
            require(
                i == len(rounds) - 1
                and not (
                    REPORT | {"continuity", "views", "reviewer", "human", "checkpoint"}
                ).intersection(entry),
                "Only the last round may be pending and its verdict must be empty",
            )
            review_text(entry["packet"])
            return "pending"
        alias = entry["reviewer"]
        require(LABEL.fullmatch(alias), "Use a short reviewer alias")
        require(alias.casefold() not in reviewers, "Use a fresh independent reviewer")
        reviewers.add(alias.casefold())
        validate_verdict(entry, frames, still)
        if i + 1 >= strict_from:
            report = {
                k: v for k, v in entry.items() if k in REPORT or k == "continuity"
            }
            require(
                validate_report(report, frames) == entry["views"],
                "Saved votes disagree with the report",
            )
        else:
            require(
                NEW_FIELDS.isdisjoint(entry),
                "Unexpected strict fields in legacy history",
            )
        current = round_state(entry)
        if "checkpoint" in entry:
            choice = entry["checkpoint"]
            require(
                isinstance(choice, dict)
                and choice.keys() == {"round", "source", "protect", "evidence"}
                and type(choice["round"]) is int
                and 1 <= choice["round"] <= i + 1,
                "Choose a reviewed checkpoint from this history",
            )
            # Earlier rounds already required changes. A pass can enter repairs
            # only on an explicit user request, even when it pins an older base.
            require(
                entry["overall"] == "fail" or current == "needs_changes",
                "A passing round requires a user revision request before keep",
            )
            selected = choice["round"]
            for key in ("source", "protect", "evidence"):
                note(choice[key])
        require(
            i == len(rounds) - 1 or current == "needs_changes",
            "An earlier round is already approved or awaiting the user",
        )
        rejected.update(
            d for k, d in zip(frames, pixels) if entry["views"][k] == "fail"
        )
    # Keep prior decisions available for inspection. Their evidence cannot establish
    # a new blind pass. An explicit user acceptance remains a separate decision.
    if current == "approved" and log["schema"] == LEGACY:
        return "legacy_pass"
    return current


def save(path, log):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        temp = Path(folder) / "log"
        temp.write_text(
            json.dumps(log, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        temp.chmod(0o600)
        os.replace(temp, path)


def fingerprint(files):
    """Hash explicitly supplied local files. Never open a path taken from a log."""
    result = {}
    for label, filename in files:
        require(LABEL.fullmatch(label), "Use a short input label")
        require(label not in result, "Use distinct input labels")
        path = Path(filename)
        require(
            path.is_file() and path.stat().st_size > 0,
            f"Missing or empty input {label}",
        )
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for part in iter(lambda: stream.read(2**20), b""):
                digest.update(part)
        result[label] = digest.hexdigest()
    return result


def verify_inputs(expected, files):
    require(
        expected.keys() == {k for k, _ in files},
        "Supply the same --input labels used to prepare this set",
    )
    found = fingerprint(files)
    changed = [k for k in expected if expected[k] != found[k]]
    require(not changed, "Changed since review preparation: " + ", ".join(changed))
    return sorted(found)
