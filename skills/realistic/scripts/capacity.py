"""Estimate concurrent jobs from measured peaks and free output space. Never starts a job."""

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
from pathlib import Path


def count(value):
    number = int(value)
    if number < 0:
        raise argparse.ArgumentTypeError("expected a nonnegative integer")
    return number


def available_memory():
    """Best-effort available physical bytes. Never include swap or assume GPU topology."""
    system = platform.system()
    try:
        if system == "Linux":
            mem = Path("/proc/meminfo").read_text()
            match = re.search(r"^MemAvailable:\s+(\d+) kB", mem, re.M)
            if match:
                return int(match[1]) * 1024
        if system == "Windows":
            import ctypes

            class Status(ctypes.Structure):
                _fields_ = [("length", ctypes.c_uint32), ("load", ctypes.c_uint32),
                            ("total", ctypes.c_uint64), ("available", ctypes.c_uint64),
                            ("other", ctypes.c_uint64 * 5)]
            status = Status()
            status.length = ctypes.sizeof(status)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return status.available
        if system == "Darwin":
            stats = subprocess.check_output(["vm_stat"], text=True, timeout=3)
            size = re.search(r"page size of (\d+) bytes", stats)
            pages = re.search(r"Pages free:\s+(\d+)", stats)
            if size and pages:
                return int(size[1]) * int(pages[1])
    except (OSError, subprocess.SubprocessError, ValueError, AttributeError):
        pass
    return None


def machine():
    available = available_memory()
    # Include process affinity and visible cgroup v2 parents where available.
    cpus = os.cpu_count()
    if hasattr(os, "sched_getaffinity"):
        try:
            cpus = len(os.sched_getaffinity(0))
        except OSError:
            pass
    if platform.system() == "Linux":
        root = Path("/sys/fs/cgroup")
        try:
            group = next(line[3:] for line in Path("/proc/self/cgroup").read_text().splitlines()
                         if line.startswith("0::"))
            folder = (root / group.lstrip("/")).resolve()
            folders = [root] + [p for p in (folder, *folder.parents) if root in p.parents]
        except (OSError, StopIteration):
            folders = [root]
        for folder in folders:
            try:
                limit = int((folder / "memory.max").read_text())
                used = int((folder / "memory.current").read_text())
                if available is not None:
                    available = min(available, max(0, limit - used))
            except (OSError, ValueError):
                pass
    return dict(system=platform.system(), cpu_count=cpus, available_bytes=available)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="existing destination directory")
    parser.add_argument("--jobs", type=count, required=True, help="requested simultaneous jobs")
    parser.add_argument("--remaining", type=count, required=True, help="total new persistent bytes across all jobs")
    parser.add_argument("--reserve", type=count, required=True, help="bytes to keep free")
    parser.add_argument("--scratch", type=count, required=True, help="temporary bytes per job")
    parser.add_argument("--pool", nargs=3, action="append", metavar=("NAME", "AVAILABLE", "PEAK"),
                        help="one independent memory pool, usable bytes and incremental peak bytes per job")
    parser.add_argument("--memory-reserve", type=count, help="bytes to hold back from automatic host memory")
    parser.add_argument("--threads", type=count, help="CPU threads per job if bounded by the renderer")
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
    host = machine()
    if args.threads is not None:
        if not args.threads or not host["cpu_count"]:
            parser.error("need detected CPU count and positive threads per job")
        limits["cpu"] = host["cpu_count"] // args.threads
    automatic = False
    changes = {}
    try:
        for name, available, peak in args.pool or []:
            if name in limits or count(peak) == 0:
                parser.error("use distinct pool names and positive measured peaks")
            if available == "auto":
                if automatic or name not in ("ram", "shared") or args.memory_reserve is None:
                    parser.error("use auto once for ram or shared with --memory-reserve")
                if host["available_bytes"] is None:
                    parser.error("host memory unavailable, supply measured usable bytes")
                automatic = True
                available = max(0, host["available_bytes"] - args.memory_reserve)
            limits[name] = count(available) // count(peak)
        if not automatic and args.memory_reserve is not None:
            parser.error("--memory-reserve requires auto")
        if "shared" in limits and ("ram" in limits or "gpu" in limits):
            parser.error("count unified memory once as shared")
        for name, before, after in args.metric or []:
            if name in changes:
                parser.error("use distinct metric names")
            changes[name] = count(after) - count(before)
    except (ValueError, argparse.ArgumentTypeError) as exc:
        parser.error(str(exc))
    if not args.pool:
        limits["unmeasured_memory"] = 1
    cap = min(args.jobs, *limits.values())
    print(json.dumps(dict(host=host, requested=args.jobs, max_jobs=cap, memory_checked=bool(args.pool),
                          free_bytes=free, disk_margin_at_requested_bytes=headroom - args.jobs * args.scratch,
                          limits=limits, delta=changes), indent=2))
    return 0 if cap == args.jobs else 1


if __name__ == "__main__":
    raise SystemExit(main())
