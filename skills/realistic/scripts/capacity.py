"""Estimate concurrent jobs from measured peaks and free output space. Never starts a job."""

import argparse
import json
import shutil
from pathlib import Path


def count(value):
    number = int(value)
    if number < 0:
        raise argparse.ArgumentTypeError("expected a nonnegative integer")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="existing destination directory")
    parser.add_argument("--jobs", type=count, required=True, help="requested simultaneous jobs")
    parser.add_argument("--remaining", type=count, required=True, help="total new persistent bytes across all jobs")
    parser.add_argument("--reserve", type=count, required=True, help="bytes to keep free")
    parser.add_argument("--scratch", type=count, required=True, help="temporary bytes per job")
    parser.add_argument("--pool", nargs=3, action="append", metavar=("NAME", "AVAILABLE", "PEAK"),
                        help="one independent memory pool, usable bytes and incremental peak bytes per job")
    parser.add_argument("--metric", nargs=3, action="append", metavar=("NAME", "BEFORE", "AFTER"),
                        help="compare two same-unit counts or byte measurements")
    args = parser.parse_args()
    if not args.jobs or not args.output.is_dir():
        parser.error("supply a positive job count and an existing output directory")
    try:
        free = shutil.disk_usage(args.output).free
    except OSError as exc:
        parser.error(str(exc))
    headroom = free - args.reserve - args.remaining
    limits = {"disk": max(0, headroom // args.scratch) if args.scratch else
              (args.jobs if headroom >= 0 else 0)}
    changes = {}
    try:
        for name, available, peak in args.pool or []:
            if name in limits or count(peak) == 0:
                parser.error("use distinct pool names and positive measured peaks")
            limits[name] = count(available) // count(peak)
        for name, before, after in args.metric or []:
            if name in changes:
                parser.error("use distinct metric names")
            changes[name] = count(after) - count(before)
    except (ValueError, argparse.ArgumentTypeError) as exc:
        parser.error(str(exc))
    cap = min(args.jobs, *limits.values())
    print(json.dumps(dict(requested=args.jobs, max_jobs=cap, memory_checked=bool(args.pool),
                          free_bytes=free, disk_margin_at_requested_bytes=headroom - args.jobs * args.scratch,
                          limits=limits, delta=changes), indent=2))
    return 0 if cap == args.jobs else 1


if __name__ == "__main__":
    raise SystemExit(main())
