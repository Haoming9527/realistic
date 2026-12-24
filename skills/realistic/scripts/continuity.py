#!/usr/bin/env python3
"""Locate abrupt changes between two nearly coincident, frozen camera views."""

import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

TILE = 32


def token(stream):
    """Read a PPM token, leaving binary pixels (including whitespace) intact."""
    word = b""
    while True:
        c = stream.read(1)
        if c == b"#":
            stream.readline()
            c = b"\n"
        if not c or c.isspace():
            if word or not c:
                if c == b"\r" and stream.peek(1)[:1] == b"\n":
                    stream.read(1)
                return word
        else:
            word += c
            if len(word) > 16:
                raise ValueError("Invalid PPM token")


def read_ppm(stream):
    magic = token(stream)
    if magic not in (b"P3", b"P6"):
        raise ValueError("Expected a P3 or P6 picture")
    width, height, maximum = (int(token(stream)) for _ in range(3))
    if min(width, height) < 1 or width * height > 64_000_000 or maximum != 255:
        raise ValueError("Use an 8-bit picture of at most 64 megapixels")
    count = 3 * width * height
    if magic == b"P6":
        pixels = stream.read(count)
        extra = stream.read(1)
    else:
        pixels = bytes(int(token(stream)) for _ in range(count))
        extra = token(stream)
    if len(pixels) != count or extra:
        raise ValueError("Expected one complete RGB picture")
    return (width, height), pixels


def load(path):
    with open(path, "rb") as stream:
        if stream.peek(2)[:2] in (b"P3", b"P6"):
            return read_ppm(stream)
    # One decoder supplies dimensions and pixels together. Reject a second frame.
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-noautorotate",
        "-protocol_whitelist",
        "file,pipe",
        "-i",
        str(Path(path).resolve()),
        "-map",
        "0:v:0",
        "-frames:v",
        "2",
        "-pix_fmt",
        "rgb24",
        "-c:v",
        "ppm",
        "-f",
        "image2pipe",
        "-",
    ]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as process:
        try:
            image = read_ppm(process.stdout)
            if process.wait():
                raise ValueError(f"Could not decode {path}")
            return image
        finally:
            if process.poll() is None:
                process.kill()


def measure(pair, args):
    size, before = load(pair[0])
    other, after = load(pair[1])
    if size != other:
        raise ValueError("Match image sizes before measuring")
    x, y, w, h = args.region or [0, 0, *size]
    if min(x, y) < 0 or min(w, h) < 1 or x + w > size[0] or y + h > size[1]:
        raise ValueError("Crop outside picture")

    tiles = Counter()
    peak = total = 0
    peak_xy = None
    for row in range(y, y + h):
        start = 3 * (row * size[0] + x)
        a = before[start : start + 3 * w]
        b = after[start : start + 3 * w]
        if a == b:
            continue
        for i in range(0, len(a), 3):
            delta = max(
                abs(a[i] - b[i]),
                abs(a[i + 1] - b[i + 1]),
                abs(a[i + 2] - b[i + 2]),
            )
            total += delta
            if delta > peak:
                peak, peak_xy = delta, [x + i // 3, row]
            if delta > args.threshold:
                tiles[i // (3 * TILE), (row - y) // TILE] += 1

    changed = sum(tiles.values())
    busiest = None
    tile_count = 0
    if tiles:
        (tx, ty), tile_count = tiles.most_common(1)[0]
        left, top = x + tx * TILE, y + ty * TILE
        rect = [left, top, min(TILE, x + w - left), min(TILE, y + h - top)]
        busiest = {"region": rect, "changed_pixels": tile_count}
    result = {
        "size": size,
        "region": [x, y, w, h],
        "mean_delta": total / (w * h),
        "peak_delta": peak,
        "peak_xy": peak_xy,
        "changed_pixels": changed,
        "changed_fraction": changed / (w * h),
        "busiest_tile": busiest,
    }
    if args.max_fraction is not None or args.max_tile_pixels is not None:
        result["passed"] = (
            args.max_fraction is None or result["changed_fraction"] <= args.max_fraction
        ) and (args.max_tile_pixels is None or tile_count <= args.max_tile_pixels)
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("before")
    cli.add_argument("after")
    cli.add_argument(
        "--reverse",
        nargs=2,
        metavar=("BEFORE", "AFTER"),
        help="also check the independently captured return crossing",
    )
    cli.add_argument("--region", type=int, nargs=4, metavar=("X", "Y", "W", "H"))
    cli.add_argument(
        "--threshold",
        type=float,
        default=3,
        help="count pixels whose largest absolute channel delta exceeds this (default 3)",
    )
    cli.add_argument(
        "--max-fraction", type=float, help="limit the changed pixel fraction"
    )
    cli.add_argument(
        "--max-tile-pixels",
        type=int,
        help=f"limit changed pixels in each {TILE} by {TILE} tile",
    )
    args = cli.parse_args()
    if not 0 <= args.threshold <= 255:
        cli.error("Use a threshold from 0 to 255")
    if args.max_fraction is not None and not 0 <= args.max_fraction <= 1:
        cli.error("Use a maximum fraction from 0 to 1")
    if args.max_tile_pixels is not None and not 0 <= args.max_tile_pixels <= TILE**2:
        cli.error(f"Use a maximum tile count from 0 to {TILE**2}")
    try:
        pairs = {"forward": measure((args.before, args.after), args)}
        if args.reverse:
            pairs["reverse"] = measure(args.reverse, args)
            if pairs["reverse"]["size"] != pairs["forward"]["size"]:
                raise ValueError("Use the same viewport for both directions")
        result = {
            "units": "maximum absolute 8-bit RGB channel difference per pixel",
            "threshold": args.threshold,
            "tile_size": TILE,
            "max_fraction": args.max_fraction,
            "max_tile_pixels": args.max_tile_pixels,
            **pairs,
        }
        if "passed" in pairs["forward"]:
            result["passed"] = all(p["passed"] for p in pairs.values())
        print(json.dumps(result, indent=2))
        return 0 if result.get("passed", True) else 1
    except (OSError, ValueError) as error:
        print(f"Check failed. {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
