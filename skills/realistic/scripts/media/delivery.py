#!/usr/bin/env python3
"""Scan a local export for black frames and optionally compare it with a master."""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from fractions import Fraction
from pathlib import Path


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def run(*command):
    result = subprocess.run(command, check=False, capture_output=True, text=True)
    require(
        not result.returncode and not result.stderr.strip(),
        result.stderr.strip() or f"{command[0]} failed",
    )
    return result.stdout


def decode(path, stream, *options):
    return run(
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-copyts",
        "-noautorotate",
        "-protocol_whitelist",
        "file",
        "-i",
        path,
        "-map",
        f"0:{stream['index']}",
        *options,
        "-",
    )


def inspect(path, select, fields):
    return json.loads(
        run(
            "ffprobe",
            "-v",
            "error",
            "-protocol_whitelist",
            "file",
            "-select_streams",
            select,
            "-show_entries",
            fields,
            "-show_data_hash",
            "sha256",
            "-of",
            "json",
            path,
        )
    )


def check_times(times):
    require(
        times and all(a < b for a, b in zip(times, times[1:])),
        "Expected pictures with increasing presentation times",
    )


def video_stream(info):
    # Uppercase V excludes embedded cover artwork.
    require(len(info["streams"]) == 1, "Expected exactly one video stream")
    return info["streams"][0]


def duration(video):
    if "duration_ts" in video:
        return int(video["duration_ts"]) * Fraction(video["time_base"])
    return None


def scan(path, args):
    # Emit metadata even for bright frames. A single black frame must be visible.
    video = video_stream(inspect(path, "V", "stream=index,time_base,duration_ts"))
    base = video["time_base"]
    tick = Fraction(base)
    lines = decode(
        path,
        video,
        "-vf",
        f"settb={base},format=gray,blackframe=amount=0:threshold={args.threshold},"
        "metadata=mode=print:key=lavfi.blackframe.pblack:file=-",
        "-vsync",
        "0",
        "-enc_time_base",
        base,
        "-f",
        "null",
    ).splitlines()
    require(len(lines) % 2 == 0, "Incomplete black-frame metadata")
    times, ranges = [], []
    unexpected = 0
    for head, value in zip(lines[::2], lines[1::2]):
        header = re.match(r"frame:(\d+)\s+pts:(-?\d+)\s", head)
        percent = re.fullmatch(r"lavfi\.blackframe\.pblack=(\d+)", value)
        require(
            header and int(header[1]) == len(times) and percent,
            "Missing frame number, timestamp or black-frame measurement",
        )
        times.append(int(header[2]) * tick)
        if int(percent[1]) < args.percent:
            continue
        n = len(times)
        allowed = any(a <= n <= b for a, b in args.allow_black)
        unexpected += int(not allowed)
        if (
            not ranges
            or ranges[-1]["last"] != n - 1
            or ranges[-1]["allowed"] != allowed
        ):
            ranges.append(
                {"first": n, "first_time_s": float(times[-1]), "allowed": allowed}
            )
        ranges[-1].update(last=n, last_time_s=float(times[-1]))
    check_times(times)
    require(
        all(1 <= a <= b <= len(times) for a, b in args.allow_black),
        "Use inclusive --allow-black ranges inside the decoded frame count",
    )
    return (
        times,
        duration(video),
        {
            "frames": len(times),
            "threshold": args.threshold,
            "percent": args.percent,
            "black_ranges": ranges,
            "unexpected_black_frames": unexpected,
            "passed": not unexpected,
        },
    )


def timing(master, times, length, tolerance):
    fields = "stream=time_base,duration_ts:frame=best_effort_timestamp"
    info = inspect(master, "V", fields)
    video = video_stream(info)
    base = Fraction(video["time_base"])
    expected = [int(f["best_effort_timestamp"]) * base for f in info["frames"]]
    check_times(expected)
    drift = [abs(a - b) for a, b in zip(times, expected)]
    first = next((i for i, d in enumerate(drift, 1) if d > tolerance), None)
    if first is None and len(times) != len(expected):
        first = len(drift) + 1
    # A short final frame can leave every start time intact.
    original = duration(video)
    delta = None if length is None or original is None else length - original
    return {
        "master_frames": len(expected),
        "tolerance_s": float(tolerance),
        "max_paired_drift_s": float(max(drift)),
        "first_mismatch_frame": first,
        "duration_delta_s": None if delta is None else float(delta),
        "passed": first is None and (delta is None or abs(delta) <= tolerance),
    }


def audio(path):
    info = inspect(
        path,
        "a",
        "packet=pts,duration,data_hash:stream=index,time_base,codec_name,"
        "sample_rate,channels,channel_layout,extradata_hash",
    )
    streams = info["streams"]
    require(len(streams) == 1, f"Expected exactly one audio stream in {path.name}")
    stream = streams[0]
    packets = info["packets"]
    require(packets, "No audio packets")
    # The ordered digest list retains packet boundaries even across container changes.
    digest = hashlib.sha256()
    clock = []
    base = Fraction(stream["time_base"])
    for packet in packets:
        digest.update(bytes.fromhex(packet["data_hash"].removeprefix("SHA256:")))
        clock.append((packet["pts"] * base, packet.get("duration", 0) * base))
    pcm = decode(path, stream, "-c:a", "pcm_f64le", "-f", "hash", "-hash", "sha256")
    require(re.fullmatch(r"SHA256=[0-9a-f]{64}", pcm.strip()), "Missing PCM hash")
    require(pcm.strip()[7:] != hashlib.sha256().hexdigest(), "No decoded samples")
    channels = int(stream["channels"])
    layout = stream.get("channel_layout") or {1: "mono", 2: "stereo"}.get(channels)
    return {
        "codec": stream["codec_name"],
        "rate": int(stream["sample_rate"]),
        "channels": channels,
        "layout": layout,
        "packets": len(packets),
        "packet_list_sha256": digest.hexdigest(),
        "config_hash": stream.get("extradata_hash"),
        "pcm_sha256": pcm.strip()[7:],
    }, clock


def compare_audio(master, delivery, mode):
    a, clock_a = audio(master)
    b, clock_b = audio(delivery)
    pcm = all(a[k] == b[k] for k in ("rate", "channels", "layout", "pcm_sha256"))
    packets = all(a[k] == b[k] for k in ("codec", "config_hash", "packet_list_sha256"))
    return {
        "mode": mode,
        "master": a,
        "delivery": b,
        "packets_match": packets,
        "packet_timing_match": clock_a == clock_b,
        "pcm_match": pcm,
        "passed": pcm and (mode == "pcm" or (packets and clock_a == clock_b)),
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("file", type=Path)
    cli.add_argument(
        "--allow-black",
        type=int,
        nargs=2,
        action="append",
        default=[],
        metavar=("FIRST", "LAST"),
        help="1-based inclusive range, repeatable",
    )
    cli.add_argument(
        "--threshold",
        type=int,
        default=16,
        help="8-bit gray below this value counts as black",
    )
    cli.add_argument(
        "--percent", type=int, default=98, help="Minimum percentage of black pixels"
    )
    cli.add_argument(
        "--master", type=Path, help="Compare decoded frame count and presentation times"
    )
    cli.add_argument(
        "--pts-tolerance",
        default="0",
        help="Allowed picture drift in seconds, default 0",
    )
    cli.add_argument(
        "--audio",
        choices=("copy", "pcm"),
        help="Require copied packets and decoded samples, or samples alone",
    )
    args = cli.parse_args()
    try:
        tolerance = Fraction(args.pts_tolerance)
        require(tolerance >= 0, "Use a nonnegative picture tolerance")
        require(
            args.master or not (args.audio or tolerance),
            "Audio and drift checks need --master",
        )
        require(1 <= args.threshold <= 255, "Use a gray threshold of 1 to 255")
        require(1 <= args.percent <= 100, "Use a percentage of 1 to 100")
        path = args.file.resolve(strict=True)
        times, length, report = scan(path, args)
        if args.master:
            master = args.master.resolve(strict=True)
            report["timing"] = timing(master, times, length, tolerance)
            report["passed"] &= report["timing"]["passed"]
            if args.audio:
                report["audio"] = compare_audio(master, path, args.audio)
                report["passed"] &= report["audio"]["passed"]
        print(json.dumps(report, indent=2))
        return 0 if report["passed"] else 1
    except (ValueError, KeyError, OSError, ZeroDivisionError, OverflowError) as exc:
        print(f"Check failed. {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
