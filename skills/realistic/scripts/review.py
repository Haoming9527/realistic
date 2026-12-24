#!/usr/bin/env python3
"""Prepare anonymous stills and keep a private, single-writer blind review log."""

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
    text = text.strip()
    require(0 < len(text) <= 400, "Each note needs 1 to 400 characters")
    return text


def review_text(value):
    text = value.strip()
    require(text, "Supply nonempty text for each part of the review")
    return text


def state(log):
    rounds = log["rounds"]
    require(
        isinstance(rounds, list) and all(isinstance(r, dict) for r in rounds),
        "Invalid review history",
    )
    require(
        all(r.get("overall") == "fail" for r in rounds[:-1]),
        "An earlier round is pending or already approved",
    )
    verdict = rounds[-1].get("overall")
    if verdict == "pass":
        require(
            rounds[-1]["views"] == dict.fromkeys(log["frames"], "pass"),
            "The stored verdict is not unanimous",
        )
    return {None: "pending", "fail": "needs_changes", "pass": "approved"}[verdict]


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
        require(re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", label), "Use a short input label")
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


def prepare(args, log):
    if args.still is not None:
        require(len(args.still) == 1, "Review one finished photograph at a time")
        candidates = [(1, args.still[0])]
        mode = "still"
    else:
        require(
            len(args.frame) in (2, 3),
            "Supply exactly two or three --frame NUMBER PNG pairs",
        )
        candidates = args.frame
        mode = "sequence"
    numbers = [int(n) for n, _ in candidates]
    require(
        min(numbers) > 0 and len(set(numbers)) == len(numbers),
        "Use distinct positive frame numbers",
    )
    require(
        len({Path(path).resolve() for _, path in candidates}) == len(numbers),
        "Supply a separate PNG for each frame",
    )
    frames = dict(zip("ABC", numbers))
    changes = [note(change) for change in args.change]
    inputs = fingerprint(args.input)
    if log["rounds"]:
        require(mode == log.get("mode", "sequence"), "Keep the original review mode")
        require(
            state(log) == "needs_changes",
            "Only a failed round can be followed by another",
        )
        require(frames == log["frames"], "Keep the original frame numbers and order")
        require(changes, "Describe the corrections with --change")
        previous = log["rounds"][-1].get("inputs", {})
        require(previous.keys() <= inputs.keys(), "Keep the previous input labels")
    else:
        require(not changes, "Save changes for the round after a failure")
        log["mode"] = mode
        log["frames"] = frames
    hashes = []
    packet = Path(tempfile.mkdtemp(prefix="pictures-"))
    try:
        for label, (_, path) in zip(frames, candidates):
            size, digest, png = picture(path)
            require(
                log.setdefault("size", size) == size,
                "Keep all picture dimensions identical",
            )
            (packet / f"{label}.png").write_bytes(png)
            hashes.append(digest)
        require(
            all(sorted(hashes) != sorted(r["pixels"]) for r in log["rounds"]),
            "This entire picture set has already been reviewed",
        )
        entry = {"packet": str(packet), "pixels": hashes, "changes": changes}
        if inputs:
            entry["inputs"] = inputs
        log["rounds"].append(entry)
        save(args.log, log)
    except BaseException:
        shutil.rmtree(packet)
        raise
    return {"packet": str(packet), "pictures": [f"{key}.png" for key in frames]}


def record(args, log):
    require(
        state(log) == "pending", "Prepare a round before recording its single verdict"
    )
    require(len(args.reviewer) == 1, "Use exactly one fresh independent reviewer")
    alias = args.reviewer[0]
    require(re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", alias), "Use a short reviewer alias")
    require(
        all(
            r.get("reviewer", "").casefold() != alias.casefold() for r in log["rounds"]
        ),
        "Use a fresh independent reviewer",
    )
    require(
        len(args.views) == len(log["frames"]), "Supply one verdict per picture in order"
    )
    if log.get("mode") == "still":
        require(args.reason is not None, "Record the rationale for this photograph")
        require(
            all(len(issue) == 5 for issue in args.finding),
            "Use --critique for a photograph, with explanation, repair and check",
        )
        require(args.views == [args.overall], "The single verdict must agree")
    if args.overall == "pass":
        require(
            "fail" not in args.views and not args.finding,
            "Every picture must pass without findings",
        )
    else:
        require(1 <= len(args.finding) <= 5, "Record one to five concrete findings")
    findings = []
    # Both flags append to one list so mixed reviews retain the critic's order.
    for label, issue, *details in args.finding:
        require(label in log["frames"], "Tie each finding to A, B or C in this set")
        finding = {
            "picture": label,
            "issue": review_text(issue) if details else note(issue),
        }
        if details:
            explanation, repair, verification = map(review_text, details)
            finding.update(
                explanation=explanation,
                suggested_repair=repair,
                verification=verification,
            )
        findings.append(finding)
    entry = log["rounds"][-1]
    if args.reason is not None:
        entry["reason"] = review_text(args.reason)
    entry.update(
        reviewer=alias,
        views=dict(zip(log["frames"], args.views)),
        overall=args.overall,
        findings=findings,
    )
    save(args.log, log)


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
    if args.action == "record":
        record(args, log)
    status = {
        "state": state(log),
        "round": len(log["rounds"]),
        "frames": log["frames"],
        "size": log["size"],
    }
    if log.get("mode") == "still":
        status["mode"] = "still"
    if args.action == "handoff":
        status["rounds"] = [
            {k: v for k, v in entry.items() if k not in ("packet", "pixels", "inputs")}
            for entry in log["rounds"]
        ]
    elif state(log) == "pending":
        status["packet"] = log["rounds"][-1]["packet"]
    if args.action == "status":
        if log.get("mode") == "still":
            if args.still is not None or status["state"] == "approved":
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
            require(
                expected.keys() == {k for k, _ in args.input},
                "Supply the same --input labels used to prepare this set",
            )
            found = fingerprint(args.input)
            changed = [k for k in expected if expected[k] != found[k]]
            require(
                not changed, "Changed since review preparation: " + ", ".join(changed)
            )
            status["verified_inputs"] = sorted(found)
    return status


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="action", required=True)
    for action in ("prepare", "record", "status", "handoff"):
        parser = commands.add_parser(action)
        parser.add_argument("log", type=Path)
        if action in ("prepare", "status"):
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
            )
            choices.add_argument(
                "--still",
                action="append",
                metavar="PNG",
                help="one finished photograph",
            )
            parser.add_argument("--change", action="append", default=[])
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
                "--views", nargs="+", choices=("pass", "fail"), required=True
            )
            parser.add_argument("--overall", choices=("pass", "fail"), required=True)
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
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return int(args.action == "status" and result["state"] != "approved")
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
