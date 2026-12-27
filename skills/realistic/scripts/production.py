"""Read-only checks for a production stage or an interrupted numbered image sequence."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess


def measurements(pairs, *, limits=False):
    result = {}
    for name, raw in pairs or []:
        value = int(raw)
        if not name.strip() or name in result or value < 0 or (not limits and name == "file_bytes"):
            raise ValueError("Use distinct metric names, nonnegative integers and reserve file_bytes.")
        result[name] = value
    return result


def audit(args):
    metrics = measurements(args.metric)
    errors, duplicates, sizes = [], [], {}
    paths = {path.resolve() for path in args.require or []}
    if not paths and not metrics and not args.limit:
        raise ValueError("Supply measurements or required files.")
    for path in sorted(paths):
        if not path.is_file() or not path.stat().st_size:
            errors.append(str(path))
            continue
        sizes.setdefault(path.stat().st_size, []).append(path)
    if paths:
        metrics["file_bytes"] = sum(size * len(group) for size, group in sizes.items())
    if args.duplicates:
        for group in sizes.values():
            if len(group) < 2:
                continue
            hashes = {}
            for path in group:
                digest = hashlib.sha256()
                with path.open("rb") as source:
                    for chunk in iter(lambda: source.read(1024 * 1024), b""):
                        digest.update(chunk)
                hashes.setdefault(digest.hexdigest(), []).append(str(path))
            duplicates.extend(files for files in hashes.values() if len(files) > 1)
    limits = measurements(args.limit, limits=True)
    for name, maximum in limits.items():
        if name not in metrics:
            errors.append(f"{name}: required measurement missing")
        elif metrics[name] > maximum:
            errors.append(f"{name}: {metrics[name]} exceeds {maximum}")
    baseline = {}
    if args.previous:
        prior = json.loads(args.previous.read_text(encoding="utf-8"))
        if (not isinstance(prior, dict) or prior.get("scope") != args.scope or
                prior.get("errors") != [] or not isinstance(prior.get("metrics"), dict)):
            raise ValueError("Use a valid stage report with the same scope and no errors.")
        baseline = prior["metrics"]
        if not baseline or any(type(v) is not int or v < 0 for v in baseline.values()):
            raise ValueError("Invalid previous measurements.")
    delta = {k: v - baseline[k] for k, v in metrics.items() if k in baseline}
    return dict(scope=args.scope, metrics=metrics, limits=limits, delta=delta,
                no_longer_measured=sorted(baseline.keys() - metrics.keys()),
                duplicate_files=duplicates if args.duplicates else None, errors=errors)


def has_jpeg_end(data, size):
    # FFmpeg can silently supply a missing JPEG end marker. Allow trailing metadata.
    while size > 1:
        start = data.seek(max(0, size - 65536))
        if b"\xff\xd9" in data.read(size - start):
            return True
        size = start + 1  # Overlap by one byte for markers spanning two blocks.
    return False


def decodes_still(path):
    # Hand FFmpeg only the open file, never a filename pattern or a playlist.
    with path.open("rb", buffering=0) as data:
        header = data.read(12)
        size = data.seek(0, 2)
        if header.startswith(b"\xff\xd8") and not has_jpeg_end(data, size):
            return False
        if header[4:] == b"ftypavif":
            demuxer = ["-f", "mov"]
        else:
            # Without a packet size the pipe reader can split EXR and TIFF data.
            demuxer = ["-f", "image2pipe", "-frame_size", str(size)]
        data.seek(0)
        result = subprocess.run(
            ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist", "pipe",
             *demuxer, "-i", "pipe:0", "-map", "0:v:0", "-frames:v", "2",
             "-progress", "pipe:1", "-f", "null", "-"],
            stdin=data, capture_output=True,
        )
    # A decoder can log an error but return success after concealing damaged pixels.
    counts = [line for line in result.stdout.splitlines() if line.startswith(b"frame=")]
    return result.returncode == 0 and not result.stderr.strip() and counts[-1:] == [b"frame=1"]


def sequence(args):
    marks = list(re.finditer(r"#+", args.pattern))
    if len(marks) != 1 or args.last < args.first or Path(args.pattern).name != args.pattern:
        raise ValueError("Use one run of # in a filename and an ascending inclusive range.")
    if not args.directory.is_dir():
        raise ValueError("Expected an existing sequence directory.")
    mark = marks[0].group()
    missing, empty, failed = [], [], []
    for frame in range(args.first, args.last + 1):
        path = args.directory / args.pattern.replace(mark, str(frame).zfill(len(mark)))
        if not path.is_file():
            missing.append(frame)
        elif path.stat().st_size == 0:
            empty.append(frame)
        elif args.decode and not decodes_still(path):
            failed.append(frame)
    return dict(missing=missing, empty=empty, decode_checked=args.decode, decode_failed=failed,
                errors=sorted(missing + empty + failed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    stage = commands.add_parser("stage", help="compare matching measured workloads")
    stage.add_argument("scope", help="stable engine, scene, view and settings identifier")
    stage.add_argument("--metric", action="append", nargs=2, metavar=("NAME", "COUNT"))
    stage.add_argument("--limit", action="append", nargs=2, metavar=("NAME", "MAXIMUM"),
                       help="require this measurement and enforce an inclusive project maximum")
    stage.add_argument("--require", action="append", type=Path, help="required nonempty file")
    stage.add_argument("--duplicates", action="store_true", help="hash same-size required files")
    stage.add_argument("--previous", type=Path)
    stage.set_defaults(check=audit)
    frames = commands.add_parser("frames", help="find missing and empty numbered files")
    frames.add_argument("directory", type=Path)
    frames.add_argument("pattern", help="filename with # placeholders for padded frame number")
    frames.add_argument("first", type=int)
    frames.add_argument("last", type=int)
    frames.add_argument("--decode", action="store_true", help="try decoding each nonempty image with FFmpeg")
    frames.set_defaults(check=sequence)
    args = parser.parse_args()
    try:
        report = args.check(args)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    return int(bool(report["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
