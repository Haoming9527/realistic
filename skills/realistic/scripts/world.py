#!/usr/bin/env python3
"""Tools for camera planning, controlled comparisons and decoded movie checks."""

import argparse
import hashlib
import json
import math
import subprocess
import sys
from fractions import Fraction
from pathlib import Path


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def fingerprint(path):
    h = hashlib.sha256()
    with open(path, "rb") as stream:
        for part in iter(lambda: stream.read(1048576), b""):
            h.update(part)
    return h.hexdigest()


def positive(s):
    f = Fraction(s)
    require(f > 0, "Use a positive rate or duration")
    return f


def clock(seconds, fps, rate):
    n = positive(seconds) * positive(fps)
    require(
        n.denominator == 1,
        f"{n} frames is fractional. Choose an integer frame count divided by the frame rate.",
    )
    require(rate > 0, "Use a positive sample rate")
    return int(n), positive(fps)


def plan(args):
    n, fps = clock(args.seconds, args.fps, args.rate)

    def boundary(frame):
        return round(frame * args.rate / fps)

    ends = args.ends or [n]
    require(ends[-1] == n, f"The last shot must end at frame {n}")
    start = 0
    shots = []
    for end in ends:
        require(start < end <= n, "Shot ends must be increasing positive integers")
        shots.append(
            {
                "first": start + 1,
                "last": end,
                "frames": end - start,
                "start_sample": boundary(start),
                "samples": boundary(end) - boundary(start),
            }
        )
        start = end
    data = {
        "frames": n,
        "fps": str(fps),
        "seconds": str(n / fps),
        "sample_rate": args.rate,
        "samples_per_channel": boundary(n),
        "shots": shots,
    }
    if args.cold is not None or args.warm:
        timings = [args.cold] + (args.warm or [])
        require(
            args.cold is not None
            and args.warm
            and args.batch >= 1
            and all(math.isfinite(t) and t > 0 for t in timings),
            "Supply positive --cold, --warm and --batch",
        )
        batches = math.ceil(n / args.batch)
        estimate = [
            round(batches * args.cold + (n - batches) * v, 3)
            for v in (min(args.warm), max(args.warm))
        ]
        data.update(
            batches=batches,
            warm_samples=len(args.warm),
            observed_range_projection_s=estimate,
        )
    return data


def probe(path):
    return json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_streams",
                "-of",
                "json",
                str(Path(path).resolve()),
            ]
        )
    )["streams"]


def single_video(path):
    streams = probe(path)
    videos = [
        s
        for s in streams
        if s["codec_type"] == "video"
        and not s.get("disposition", {}).get("attached_pic")
    ]
    require(len(videos) == 1, "Expected a single video stream")
    return videos[0], [s for s in streams if s["codec_type"] == "audio"]


def read_crop(path, rect, shape):
    x, y, w, h = rect
    require(
        min(x, y) >= 0 and min(w, h) >= 1 and x + w <= shape[0] and y + h <= shape[1],
        "Crop outside picture",
    )
    rgb = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-noautorotate",
            "-i",
            str(Path(path).resolve()),
            "-frames:v",
            "1",
            "-vf",
            f"format=rgb24,crop={w}:{h}:{x}:{y}",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    require(len(rgb) == 3 * w * h, "Incomplete RGB crop")
    return [sum(rgb[i::3]) / (w * h) for i in range(3)]


def compare(args):
    files = [args.before, args.after]
    streams = [single_video(p)[0] for p in files]
    sizes = [(s["width"], s["height"]) for s in streams]
    require(sizes[0] == sizes[1], "Match image sizes before measuring")

    def change(roi):
        a, b = [read_crop(p, roi, sizes[0]) for p in files]
        return {
            "rect": roi,
            "before": a,
            "after": b,
            "delta": [y - x for x, y in zip(a, b)],
        }

    receiver, control = change(args.receiver), change(args.control)
    diff = [r - c for r, c in zip(receiver["delta"], control["delta"])]
    data = {
        "size": sizes[0],
        "units": "8-bit RGB mean",
        "receiver": receiver,
        "control": control,
        "receiver_minus_control": diff,
    }
    if args.expect:
        if args.expect in ("brighter", "darker"):
            sign = 1 if args.expect == "brighter" else -1
            signal = sign * sum(v * w for v, w in zip(diff, (0.2126, 0.7152, 0.0722)))
        else:
            i = ["red", "green", "blue"].index(args.expect)
            signal = diff[i] - (sum(diff) - diff[i]) / 2
        require(
            math.isfinite(args.threshold) and args.threshold >= 0, "Invalid threshold"
        )
        data.update(
            expected=args.expect,
            signal=signal,
            threshold=args.threshold,
            passed=signal > args.threshold,
        )
    return data


def cadence(args):
    """Find contiguous low-change intervals in a shot or in one fixed region."""
    path = str(Path(args.file).resolve())
    stream = single_video(path)[0]
    x, y, w, h = args.region or (0, 0, stream["width"], stream["height"])
    require(
        min(x, y) >= 0
        and min(w, h) > 0
        and x + w <= stream["width"]
        and y + h <= stream["height"],
        "Crop outside picture",
    )
    require(
        math.isfinite(args.threshold) and 0 <= args.threshold <= 255,
        "Use a finite threshold from 0 to 255",
    )
    require(args.minimum >= 2, "A hold needs at least two frames")
    scale = min(1.0, 64 / max(w, h))
    dw, dh = max(1, round(w * scale)), max(1, round(h * scale))
    # Count decoded pictures, preserving presentation order and any variable frame times.
    timing = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            str(stream["index"]),
            "-show_frames",
            "-show_entries",
            "frame=best_effort_timestamp_time",
            "-of",
            "json",
            path,
        ],
        check=True,
        capture_output=True,
    )
    require(not timing.stderr, "Video decoder reported an error")
    pts = [
        float(f["best_effort_timestamp_time"])
        for f in json.loads(timing.stdout)["frames"]
    ]
    require(
        len(pts) > 1 and all(t1 > t0 for t0, t1 in zip(pts, pts[1:])),
        "Expected increasing presentation timestamps",
    )
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-noautorotate",
        "-i",
        path,
        "-map",
        f"0:{stream['index']}",
        "-vf",
        f"crop={w}:{h}:{x}:{y}:exact=1,scale={dw}:{dh}:flags=area,format=gray",
        "-vsync",
        "0",
        "-f",
        "rawvideo",
        "-",
    ]
    cuts = []
    changes = []
    start = None
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        try:
            last = proc.stdout.read(dw * dh)
            require(len(last) == dw * dh, "Missing initial picture")
            for i in range(1, len(pts)):
                current = proc.stdout.read(dw * dh)
                require(len(current) == dw * dh, f"Incomplete picture {i + 1}")
                changes.append(
                    sum(abs(a - b) for a, b in zip(last, current)) / (dw * dh)
                )
                last = current
            require(
                not proc.stdout.read(1), "More pictures than presentation timestamps"
            )
            require(proc.wait() == 0, "Video decode failed")
        finally:
            if proc.poll() is None:
                proc.kill()
    # A hold includes the first picture of the run and the matching pictures after it.
    for i, change in enumerate([*changes, math.inf], 1):
        if change <= args.threshold:
            if start is None:
                start = i - 1
        elif start is not None:
            if i - start >= args.minimum:
                cuts.append(
                    {
                        "first": start + 1,
                        "last": i,
                        "frames": i - start,
                        "first_time_s": pts[start],
                        "last_time_s": pts[i - 1],
                        "max_change": round(max(changes[start : i - 1]), 5),
                    }
                )
            start = None
    return {
        "region": [x, y, w, h],
        "sample_grid": [dw, dh],
        "frames": len(pts),
        "units": "mean absolute difference in 8-bit luma",
        "threshold": args.threshold,
        "minimum_frames": args.minimum,
        "mean_change": round(sum(changes) / len(changes), 5),
        "holds": cuts,
    }


def verify(args):
    n, fps = clock(args.seconds, args.fps, args.rate)
    path = str(Path(args.file).resolve())
    video, audios = single_video(path)
    size = [video["width"], video["height"]]
    if args.size:
        require(size == args.size, f"Wrong size {size}")
    timebase = Fraction(video["time_base"])
    require(0 < timebase <= 1 / fps, "Time base too coarse for frame checks")
    require(Fraction(video["avg_frame_rate"]) == fps, "Unexpected frame rate")
    check = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            str(video["index"]),
            "-show_frames",
            "-show_entries",
            "frame=best_effort_timestamp,width,height",
            "-of",
            "json",
            path,
        ],
        capture_output=True,
        check=True,
    )
    require(not check.stderr, "Video decoder reported an error")
    frames = json.loads(check.stdout)["frames"]
    require(len(frames) == n, f"Decoded {len(frames)} frames, expected {n}")
    for index, frame in enumerate(frames):
        pts = int(frame["best_effort_timestamp"]) * timebase
        require(
            abs(pts - index / fps) <= timebase / 2,
            f"Unexpected time at frame {index + 1}",
        )
        require(
            [frame["width"], frame["height"]] == size, f"Size changed at {index + 1}"
        )
    data = {
        "size": size,
        "frames": n,
        "fps": str(fps),
        "seconds": str(n / fps),
        "sha256": fingerprint(path),
    }
    require(len(audios) <= 1, "Expected a single mix")
    if args.audio:
        require(audios, "Missing expected audio")
    if audios:
        stream = audios[0]
        rate = int(stream["sample_rate"])
        channels = int(stream["channels"])
        require(
            rate == args.rate and (not args.channels or channels == args.channels),
            "Unexpected mix format",
        )
        require(
            abs(int(stream["start_pts"]) * Fraction(stream["time_base"]))
            <= Fraction(1, rate),
            "Audio should start at zero",
        )
        target = round(n * rate / fps)
        declared = round(
            int(stream["duration_ts"]) * Fraction(stream["time_base"]) * rate
        )
        require(
            declared == target,
            f"Audio timeline is {declared} samples, expected {target}",
        )
        decoder = subprocess.Popen(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-xerror",
                "-i",
                path,
                "-map",
                "0:a:0",
                "-f",
                "s16le",
                "-",
            ],
            stdout=subprocess.PIPE,
        )
        total = sum(map(len, iter(lambda: decoder.stdout.read(1048576), b"")))
        require(decoder.wait() == 0, "Audio decode failed")
        samples, rem = divmod(total, channels * 2)
        pad = samples - target
        limit = 1023 if stream["codec_name"] == "aac" else 0
        require(
            rem == 0 and 0 <= pad <= limit, f"Unexpected decoded audio length {samples}"
        )
        data.update(
            sample_rate=rate,
            channels=channels,
            timeline_samples=target,
            decoded_tail_padding=pad,
        )
    return data


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(required=True)
    for name, handler in (("plan", plan), ("verify", verify)):
        p = sub.add_parser(name)
        p.set_defaults(run=handler)
        p.add_argument("--fps", required=True)
        p.add_argument("--seconds", required=True)
        p.add_argument("--rate", type=int, default=48000)
        if name == "plan":
            p.add_argument("--ends", type=int, nargs="+")
            p.add_argument("--cold", type=float)
            p.add_argument("--warm", type=float, nargs="+")
            p.add_argument("--batch", type=int, default=100000000)
        else:
            p.add_argument("file")
            p.add_argument("--size", type=int, nargs=2)
            p.add_argument("--audio", action="store_true")
            p.add_argument("--channels", type=int)
    p = sub.add_parser("cadence", help="Locate runs of very similar decoded images")
    p.set_defaults(run=cadence)
    p.add_argument("file")
    p.add_argument("--region", type=int, nargs=4, metavar=("X", "Y", "W", "H"))
    p.add_argument("--threshold", type=float, default=0.15)
    p.add_argument("--minimum", type=int, default=2)
    p = sub.add_parser("compare")
    p.set_defaults(run=compare)
    p.add_argument("before")
    p.add_argument("after")
    for field in ("receiver", "control"):
        p.add_argument(
            "--" + field, type=int, nargs=4, metavar=("X", "Y", "W", "H"), required=True
        )
    p.add_argument("--expect", choices=["red", "green", "blue", "brighter", "darker"])
    p.add_argument("--threshold", type=float, default=0)
    args = cli.parse_args()
    try:
        result = args.run(args)
        print(json.dumps(result, indent=2))
        return 0 if result.get("passed", True) else 1
    except (
        ValueError,
        OSError,
        KeyError,
        ZeroDivisionError,
        subprocess.CalledProcessError,
    ) as e:
        print(f"Check failed: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
