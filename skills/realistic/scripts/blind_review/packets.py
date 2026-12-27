"""Prepare anonymous pictures, verify the copies and read the matching brief."""

import re
import shutil
import tempfile
from pathlib import Path

from .history import (
    LEGACY,
    SCHEMA,
    baseline,
    check_revision_inputs,
    fingerprint,
    minimum_id,
    picture_sizes,
    save,
    state,
)
from .png import picture
from .validation import note, require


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
    check_revision_inputs(log["rounds"], args.base_round or len(log["rounds"]), inputs)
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
        if log["schema"] == LEGACY:
            log.update(schema=SCHEMA, strict_from=len(log["rounds"]))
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


def checked_brief(packet, log, report_format=False):
    """Return the matching question and labels without any production context."""
    require(state(log) == "pending", "Only a pending round needs a reviewer")
    pictures = check_copies(packet, log)
    # Use the same physical standard for manual and scripted reviews.
    guide = (
        Path(__file__).resolve().parents[2]
        / "references"
        / "review"
        / "blind-review.md"
    )
    text = guide.read_text(encoding="utf-8")
    # Keep the independent first impression free of report fields and scoring.
    start, stop = (
        ("### Optional report format", "## Ask for human review")
        if report_format else ("### Neutral reviewer brief", "**Review format.**")
    )
    _, heading, tail = text.partition(start)
    section, end, _ = tail.partition(stop)
    require(heading and end, "Missing review brief boundaries")
    # The first two quotes are alternative questions. In the optional follow-up
    # the second quote instead adds continuity fields for sets.
    paragraphs = re.split(r"\n(?:[ \t]*\n)+", section.strip())
    # Inspect even a misplaced quote. Dropping a partial block could remove
    # a required check while still returning two apparently valid blocks.
    blocks = [p.splitlines() for p in paragraphs if re.search(r"(?m)^[ \t]*>", p)]
    require(
        len(blocks) == 2
        and all(
            line.startswith("> ") and line[2:].strip()
            for block in blocks
            for line in block
        ),
        "Expected two complete reviewer instructions",
    )
    brief, sequence = ("\n".join(line[2:] for line in block) for block in blocks)
    if len(pictures) > 1:
        brief = brief + "\n\n" + sequence if report_format else sequence
    return {"pictures": pictures, "brief": brief}
