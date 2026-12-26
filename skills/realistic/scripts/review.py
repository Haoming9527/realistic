#!/usr/bin/env python3
"""Keep blind judgments and optional user decisions separate in a private review log."""

import argparse
import hashlib
import json
import os
import re
import shutil
import struct
import sys
import tempfile
import zlib
from pathlib import Path

PNG = b"\x89PNG\r\n\x1a\n"
SCHEMA = "realistic-review-v1"
LABEL = re.compile(r"[A-Za-z0-9_.-]{1,64}")
DIGEST = re.compile("[0-9a-f]{64}")
DETAILS = ("explanation", "suggested_repair", "verification")
READY = ("approved", "accepted")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def chunk(tag, data):
    return (
        struct.pack(">I", len(data))
        + tag
        + data
        + struct.pack(">I", zlib.crc32(tag + data))
    )


def unfilter(row, previous, stride, mode):
    """Undo the PNG row predictor before comparing pixel content."""
    require(0 <= mode <= 4, "Invalid PNG filter")
    if mode == 0:
        return
    for i, value in enumerate(row):
        left = row[i - stride] if i >= stride else 0
        above = previous[i]
        if mode == 1:
            prediction = left
        elif mode == 2:
            prediction = above
        elif mode == 3:
            prediction = (left + above) // 2
        else:
            corner = previous[i - stride] if i >= stride else 0
            p = left + above - corner
            a, b, c = abs(p - left), abs(p - above), abs(p - corner)
            prediction = left if a <= b and a <= c else above if b <= c else corner
        row[i] = (value + prediction) & 255


def picture(path):
    """Repack one flattened, display-ready PNG with only essential chunks."""
    data = Path(path).read_bytes()
    require(data.startswith(PNG) and data[12:16] == b"IHDR", "Expected a PNG still")
    offset, compressed = len(PNG), bytearray()
    while True:
        length, tag = struct.unpack_from(">I4s", data, offset)
        end = offset + 8 + length
        crc = struct.unpack_from(">I", data, end)[0]
        body = data[offset + 8 : end]
        require(crc == zlib.crc32(tag + body), "PNG checksum mismatch")
        if tag == b"IHDR":
            require(offset == len(PNG), "Duplicate PNG header")
            w, h, depth, color, compression, filtering, interlace = struct.unpack(
                ">IIBBBBB", body
            )
            require(
                0 < w * h <= 64_000_000, "Invalid picture size or over 64 megapixels"
            )
            require(
                depth in (8, 16)
                and color in (2, 6)
                and not (compression or filtering or interlace),
                "Export a non-interlaced 8 or 16 bit RGB or opaque RGBA PNG",
            )
        elif tag == b"IDAT":
            compressed.extend(body)
        elif tag == b"IEND":
            require(not body and end + 4 == len(data), "Expected one complete PNG")
            break
        else:
            require(
                tag not in (b"acTL", b"fcTL", b"fdAT", b"tRNS")
                and (tag == b"PLTE" or tag[:1].islower()),
                "Use a flattened, static PNG",
            )
        offset = end + 4

    sample = depth // 8
    stride = (4 if color == 6 else 3) * sample
    pitch = w * stride + 1
    decoder = zlib.decompressobj()
    raw = decoder.decompress(compressed, h * pitch + 1)
    require(
        len(raw) == h * pitch and decoder.eof and not decoder.unused_data,
        "Invalid PNG raster",
    )
    previous = bytes(pitch - 1)
    output, digest = bytearray(), hashlib.sha256()
    for start in range(0, len(raw), pitch):
        row = bytearray(raw[start + 1 : start + pitch])
        unfilter(row, previous, stride, raw[start])
        previous = row
        if color == 6:
            rgb = bytearray(w * sample * 3)
            for i in range(sample * 3):
                rgb[i :: sample * 3] = row[i::stride]
            for i in range(sample * 3, stride):
                require(
                    row[i::stride] == b"\xff" * w, "Flatten transparent pixels first"
                )
            row = rgb
        output.append(0)
        output.extend(row)
        if depth == 8:
            # An 8-bit sample and its exact 16-bit expansion have the same identity.
            expanded = bytearray(len(row) * 2)
            expanded[::2] = expanded[1::2] = row
            row = expanded
        digest.update(row)
    header = struct.pack(">IIBBBBB", w, h, depth, 2, 0, 0, 0)
    clean = (
        PNG
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(output))
        + chunk(b"IEND", b"")
    )
    return [w, h], digest.hexdigest(), clean


def note(text):
    text = review_text(text)
    require(len(text) <= 400, "Each note needs 1 to 400 characters")
    return text


def review_text(value):
    require(isinstance(value, str) and value.strip(), "Supply nonempty review text")
    return value.strip()


def validate_verdict(entry, frames, still):
    """Apply the same rules to a new decision and to a saved one."""
    verdict, views, findings = entry["overall"], entry["views"], entry["findings"]
    require(verdict in ("pass", "fail"), "Invalid overall verdict")
    if "confidence" in entry:
        confidence = entry["confidence"]
        require(
            type(confidence) in (int, float) and 0 <= confidence <= 100,
            "Confidence must be a percentage from 0 to 100",
        )
    require(
        isinstance(views, dict)
        and views.keys() == frames.keys()
        and all(v in ("pass", "fail") for v in views.values()),
        "Supply one verdict per picture",
    )
    require(isinstance(findings, list), "Invalid findings")
    if still or "reason" in entry:
        review_text(entry.get("reason"))
    if still:
        require(views["A"] == verdict, "The single verdict must agree")
    if verdict == "pass":
        require(
            "fail" not in views.values() and not findings,
            "Every picture must pass without findings",
        )
    else:
        # A set can fail on continuity even if every individual picture passed.
        require(1 <= len(findings) <= 5, "Record one to five concrete findings")
    for finding in findings:
        require(
            isinstance(finding, dict) and finding["picture"] in frames,
            "Tie each finding to A, B or C in this set",
        )
        if still or any(k in finding for k in DETAILS):
            for key in ("issue", *DETAILS):
                review_text(finding.get(key))
        else:
            note(finding["issue"])  # Multi-picture reviews allow a short finding.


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
    require(isinstance(log, dict) and log.get("schema") == SCHEMA, "Invalid review log")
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
    reviewers, sets, rejected = set(), set(), set()
    labels = set()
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
        inputs = entry.get("inputs", {})
        require(
            isinstance(inputs, dict)
            and labels <= inputs.keys()
            and all(
                LABEL.fullmatch(k) and DIGEST.fullmatch(v) for k, v in inputs.items()
            ),
            "Invalid or missing input fingerprints",
        )
        labels = inputs.keys()
        if "overall" not in entry:
            require(
                i == len(rounds) - 1
                and not {
                    "views",
                    "reviewer",
                    "reason",
                    "findings",
                    "human",
                    "confidence",
                    "checkpoint",
                }.intersection(entry),
                "Only the last round may be pending and its verdict must be empty",
            )
            review_text(entry["packet"])
            return "pending"
        alias = entry["reviewer"]
        require(LABEL.fullmatch(alias), "Use a short reviewer alias")
        require(alias.casefold() not in reviewers, "Use a fresh independent reviewer")
        reviewers.add(alias.casefold())
        validate_verdict(entry, frames, still)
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
            selected = choice["round"]
            require(
                rounds[selected - 1]["overall"] == "fail",
                "Only a failed blind round can be a repair checkpoint",
            )
            for key in ("source", "protect", "evidence"):
                note(choice[key])
        require(
            i == len(rounds) - 1 or current == "needs_changes",
            "An earlier round is already approved or awaiting the user",
        )
        rejected.update(
            d for k, d in zip(frames, pixels) if entry["views"][k] == "fail"
        )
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


def keep(args, log):
    """Pin an editable starting point, never a verdict or an approval."""
    require(state(log) == "needs_changes", "Only select a base during repairs")
    rounds = log["rounds"]
    require(1 <= args.round <= len(rounds), "Choose an existing round")
    original = rounds[args.round - 1]
    require(original["overall"] == "fail", "Choose a failed blind round")
    verify_inputs(original.get("inputs", {}), args.input)
    rounds[-1]["checkpoint"] = {
        "round": args.round,
        "source": note(args.source),
        "protect": note(args.protect),
        "evidence": note(args.evidence),
    }


def prepare(args, log):
    if args.still is not None:
        require(len(args.still) == 1, "Review one finished photograph at a time")
        candidates = [(1, args.still[0])]
        mode = "still"
    elif args.view is not None:
        mode, candidates = "views", args.view
    else:
        mode, candidates = "sequence", args.frame
    unit = "view" if mode == "views" else "frame"
    if mode != "still":
        require(
            len(candidates) in (2, 3),
            f"Supply exactly two or three --{unit} NUMBER PNG pairs",
        )
    numbers = [int(n) for n, _ in candidates]
    require(
        min(numbers) >= minimum_id(mode) and len(set(numbers)) == len(numbers),
        f"Use distinct {unit} numbers starting at {minimum_id(mode)} or higher",
    )
    require(
        len({Path(path).resolve() for _, path in candidates}) == len(numbers),
        f"Supply a separate PNG for each {unit}",
    )
    frames = dict(zip("ABC", numbers))
    changes = [note(change) for change in args.change]
    inputs = fingerprint(args.input)
    if log["rounds"]:
        require(mode == log.get("mode", "sequence"), "Keep the original review mode")
        require(
            state(log) == "needs_changes",
            "Only a round that needs changes can be followed by another",
        )
        require(frames == log["frames"], f"Keep the original {unit} numbers and order")
        require(changes, "Describe the corrections with --change")
        previous = log["rounds"][-1].get("inputs", {})
        require(previous.keys() <= inputs.keys(), "Keep the previous input labels")
    else:
        require(not changes, "Save changes for a revision")
        log["mode"] = mode
        log["frames"] = frames
        if mode == "views":
            log["sizes"] = {}
    choice = baseline(log["rounds"])
    require(
        args.base_round == (choice["round"] if choice else None),
        "Use keep to select a checkpoint and --base-round to match it",
    )
    hashes = []
    packet = Path(tempfile.mkdtemp(prefix="pictures-"))
    try:
        for label, (_, path) in zip(frames, candidates):
            size, digest, png = picture(path)
            if mode == "views":
                require(
                    log["sizes"].setdefault(label, size) == size,
                    f"Keep the original dimensions of view {label}",
                )
            else:
                require(
                    log.setdefault("size", size) == size,
                    "Keep all picture dimensions identical",
                )
            (packet / f"{label}.png").write_bytes(png)
            hashes.append(digest)
        entry = {"packet": str(packet), "pixels": hashes, "changes": changes}
        if choice:
            entry["base_round"] = choice["round"]
        if inputs:
            entry["inputs"] = inputs
        log["rounds"].append(entry)
        state(log)
        result = {"packet": str(packet), "pictures": [f"{key}.png" for key in frames]}
        if args.brief:
            result.update(checked_brief(packet, log))
        save(args.log, log)
    except BaseException:
        shutil.rmtree(packet)
        raise
    return result


def check_copies(folder, log):
    """Check only a directory explicitly supplied by the builder."""
    labels = [f"{label}.png" for label in log["frames"]]
    require(
        folder.is_dir() and not folder.is_symlink(),
        "Expected a local picture directory",
    )
    require(
        sorted(p.name for p in folder.iterdir()) == labels,
        "Include only the anonymous pictures in this directory",
    )
    sizes = picture_sizes(log)
    for label, expected in zip(log["frames"], log["rounds"][-1]["pixels"]):
        name = f"{label}.png"
        path = folder / name
        require(path.is_file() and not path.is_symlink(), f"Expected a file for {name}")
        size, digest, clean = picture(path)
        require(
            size == sizes[label] and digest == expected,
            f"{name} differs from the prepared pixels",
        )
        require(
            path.read_bytes() == clean,
            f"Use the original anonymous copy of {name} with no added metadata",
        )
    return labels


def checked_brief(packet, log):
    """Return the matching question and labels without any production context."""
    require(state(log) == "pending", "Only a pending round needs a reviewer")
    pictures = check_copies(packet, log)
    # Use the same physical standard for manual and scripted reviews.
    guide = (
        Path(__file__).resolve().parents[1]
        / "references"
        / "review"
        / "blind-review.md"
    )
    text = guide.read_text(encoding="utf-8")
    section = text.partition("### Neutral reviewer brief")[2].partition(
        "**Review format.**"
    )[0]
    parts = [line[2:] for line in section.splitlines() if line.startswith("> ")]
    require(
        len(parts) == 2 and all(parts),
        "Expected the shared brief and set instructions",
    )
    brief, continuity = parts
    if len(pictures) > 1:
        brief += "\n\n" + continuity
    return {"pictures": pictures, "brief": brief}


def record(args, log):
    require(
        state(log) == "pending", "Prepare a round before recording its single verdict"
    )
    if args.packet is not None:
        check_copies(args.packet, log)
    require(len(args.reviewer) == 1, "Use exactly one fresh independent reviewer")
    require(
        len(args.views) == len(args.overall) == 1,
        "Supply --views and --overall exactly once",
    )
    views = args.views[0]
    require(len(views) == len(log["frames"]), "Supply one verdict per picture in order")
    if log.get("mode") == "still":
        require(args.reason is not None, "Record the rationale for this photograph")
        require(
            all(len(issue) == 5 for issue in args.finding),
            "Use --critique for a photograph, with explanation, repair and check",
        )
    findings = []
    # Both flags append to one list so mixed reviews retain the critic's order.
    for label, issue, *details in args.finding:
        finding = {"picture": label, "issue": review_text(issue)}
        finding.update(zip(DETAILS, map(review_text, details)))
        findings.append(finding)
    entry = log["rounds"][-1]
    if args.confidence is not None:
        entry["confidence"] = args.confidence
    if args.reason is not None:
        entry["reason"] = review_text(args.reason)
    entry.update(
        reviewer=args.reviewer[0],
        views=dict(zip(log["frames"], views)),
        overall=args.overall[0],
        findings=findings,
    )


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
        log = json.loads(args.log.read_text(encoding="utf-8"))
        require(
            isinstance(log, dict) and log.get("schema") == SCHEMA and log.get("rounds"),
            "Invalid review log",
        )
    else:
        require(args.action == "prepare", "Review log does not exist")
        log = {"schema": SCHEMA, "rounds": []}
    if args.action == "prepare":
        return prepare(args, log)
    if args.action == "brief":
        return checked_brief(args.packet, log)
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
            if original is not last:
                repair["baseline"]["findings"] = original["findings"]
                repair["next"] = (
                    "Compare the same views with the saved base. Keep this candidate "
                    "only if it fixes the fault and preserves the protected cue. "
                    "Otherwise restore the base and try a different repair."
                )
                if (
                    last["overall"] == "fail"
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
        if action in ("brief", "record", "ask"):
            parser.add_argument(
                "--packet",
                type=Path,
                required=action != "record",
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
                "--views",
                nargs="+",
                action="append",
                choices=("pass", "fail"),
                required=True,
            )
            parser.add_argument(
                "--overall", action="append", choices=("pass", "fail"), required=True
            )
            parser.add_argument(
                "--confidence", type=float, help="reviewer's subjective percentage"
            )
            parser.add_argument(
                "--reason",
                "--rationale",
                help="reviewer's explanation of the overall decision",
            )
            parser.add_argument(
                "--critique",
                nargs=5,
                action="append",
                dest="finding",
                default=[],
                metavar=("PICTURE", "OBSERVATION", "EXPLANATION", "REPAIR", "CHECK"),
                help="record a located observation, consequence, suggested repair and verification",
            )
            parser.add_argument(
                "--finding",
                nargs=2,
                action="append",
                metavar=("PICTURE", "ISSUE"),
                help="record a short finding from an earlier or abbreviated review",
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
