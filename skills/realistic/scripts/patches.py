#!/usr/bin/env python3
"""Check edges or repeated detail in one PNG, or compare regions in two stills."""

import argparse
import json
import math
import struct
import sys
import zlib
from array import array
from bisect import bisect_left, bisect_right
from itertools import accumulate, chain
from operator import add, sub
from statistics import fmean

from review import picture, require


def raster(path):
    size, _, png = picture(path)
    # picture() emits a 33-byte signature + IHDR, one unfiltered RGB IDAT and IEND.
    length, tag = struct.unpack_from(">I4s", png, 33)
    require(tag == b"IDAT", "Expected normalized RGB data")
    data = zlib.decompress(memoryview(png)[41 : 41 + length])
    return size, (png[24], memoryview(data))


def samples(image, width, rect, step):
    depth, data = image
    pixel = struct.Struct(">BBB" if depth == 8 else ">HHH")
    pitch = width * pixel.size + 1
    left, top, right, bottom = rect
    widths = [min(step, right - x) for x in range(left, right, step)]
    for y in range(top, bottom, step):
        stop = min(y + step, bottom)
        sums = [0] * len(widths)
        for j in range(y, stop):
            start = j * pitch + 1 + left * pixel.size
            row = data[start : start + (right - left) * pixel.size]
            for x, (r, g, b) in enumerate(pixel.iter_unpack(row)):
                sums[x // step] += 2126 * r + 7152 * g + 722 * b
        divisor = 10000 * (1 if depth == 8 else 257) * (stop - y)
        yield array("d", (s / (divisor * w) for s, w in zip(sums, widths)))


def residuals(rows, radius):
    """Clip the box to the patch. Keep running column sums for its vertical span."""
    width = len(rows[0])
    bounds = [(max(0, x - radius), min(width, x + radius + 1)) for x in range(width)]
    columns = [0.0] * width
    top = bottom = 0
    for y, row in enumerate(rows):
        while bottom < min(len(rows), y + radius + 1):
            columns = list(map(add, columns, rows[bottom]))
            bottom += 1
        if top < y - radius:
            columns = list(map(sub, columns, rows[top]))
            top += 1
        prefix = list(accumulate(columns, initial=0.0))
        for value, (left, right) in zip(row, bounds):
            mean = (prefix[right] - prefix[left]) / ((bottom - top) * (right - left))
            yield value - mean


def metrics(rows, radius):
    values = sorted(chain.from_iterable(rows))
    n = len(values)
    p05, p95 = math.ceil(0.05 * n) - 1, math.ceil(0.95 * n) - 1
    result = {
        "mean": fmean(values),
        "p05": values[p05],
        "p95": values[p95],
        "shadows_pct": 100 * bisect_right(values, 16) / n,
        "highlights_pct": 100 * (n - bisect_left(values, 240)) / n,
    }
    del values
    detail = sorted(map(abs, residuals(rows, radius)))
    result["residual_rms"] = math.sqrt(fmean(d * d for d in detail))
    result["abs_residual_p95"] = detail[p95]
    return result


def inspect_edges(args):
    """Measure the same feature at native and reduced size without new renders."""
    size, first = raster(args.before)
    width, height = size
    step = args.downsample
    require(1 <= step <= min(size), "Choose a downsample factor that fits the image")
    images = {"before": first}
    if args.after:
        other, images["after"] = raster(args.after)
        require(size == other, "Use identical PNG dimensions")

    def block(x, y, scale):
        require(0 <= x < width and 0 <= y < height, "Keep both points in the picture")
        left, top = x - x % scale, y - y % scale
        return left, top, min(left + scale, width), min(top + scale, height)

    def measure(image, scale):
        a, b = block(x1, y1, scale), block(x2, y2, scale)
        left, right = (next(samples(image, width, box, scale))[0] for box in (a, b))
        return {
            "same_pixel": a == b,
            "luma": [round(left, 3), round(right, 3)],
            "difference": round(left - right, 3),
        }

    edges = {}
    for name, *coords in args.edge:
        name = name.strip()
        require(name and name not in edges, "Use distinct nonempty edge names")
        x1, y1, x2, y2 = map(int, coords)
        require((x1, y1) != (x2, y2), "Use distinct points on opposite sides")
        edges[name] = {
            label: {"native": measure(img, 1), "display": measure(img, step)}
            for label, img in images.items()
        }
    return {"size": size, "downsample": step, "edges": edges}


def check_rect(name, rect, size, step):
    left, top, right, bottom = rect
    width, height = size
    require(
        0 <= left < right <= width and 0 <= top < bottom <= height,
        f"Keep {name} inside the picture with positive width and height",
    )
    require(
        1 <= step <= min(right - left, bottom - top),
        f"Choose a positive downsample factor that fits {name}",
    )


def inspect_repeat(args):
    """Compare signed local detail at corresponding positions in two patches."""
    size, image = raster(args.before)
    x, y, w, h, x2, y2 = args.repeat
    require((x, y) != (x2, y2), "Choose distinct patch origins")
    rects = [[x, y, x + w, y + h], [x2, y2, x2 + w, y2 + h]]
    step = args.downsample
    for name, rect in zip(("first patch", "second patch"), rects):
        check_rect(name, rect, size, step)
    a, b = (list(samples(image, size[0], rect, step)) for rect in rects)
    aa = bb = ab = 0.0
    for u, v in zip(residuals(a, args.radius), residuals(b, args.radius)):
        aa += u * u
        bb += v * v
        ab += u * v
    count = len(a[0]) * len(a)
    rms = [round(math.sqrt(total / count), 4) for total in (aa, bb)]
    # Ignore floating-point noise in flat patches at the reported precision.
    correlation = round(ab / math.sqrt(aa * bb), 4) if all(rms) else None
    return {
        "size": size,
        "radius": args.radius,
        "downsample": step,
        "repeat": {
            "rects": rects,
            "sample_size": [len(a[0]), len(a)],
            "residual_rms": rms,
            "residual_correlation": correlation,
        },
    }


def compare(args):
    step = args.downsample
    size, first = raster(args.before)
    other, second = raster(args.after)
    require(size == other, "Use identical PNG dimensions")
    patches = {}
    for name, *coords in args.patch:
        name = name.strip()
        require(name and name not in patches, "Use distinct nonempty patch names")
        rect = list(map(int, coords))
        check_rect(name, rect, size, step)
        a = list(samples(first, size[0], rect, step))
        b = list(samples(second, size[0], rect, step))
        before, after = metrics(a, args.radius), metrics(b, args.radius)
        delta = {key: after[key] - before[key] for key in before}
        mae = fmean(abs(x - y) for ra, rb in zip(a, b) for x, y in zip(ra, rb))
        patch = {
            "rect": rect,
            "sample_size": [len(a[0]), len(a)],
            "luma_mae": round(mae, 4),
        }
        for label, data in (("before", before), ("after", after), ("delta", delta)):
            patch[label] = {key: round(value, 4) for key, value in data.items()}
        patches[name] = patch
    return {"size": size, "radius": args.radius, "downsample": step, "patches": patches}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("before", metavar="BEFORE.png")
    cli.add_argument("after", nargs="?", metavar="AFTER.png")
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--edge",
        action="append",
        nargs=5,
        metavar=("NAME", "X1", "Y1", "X2", "Y2"),
        help="measure foreground and adjacent background at native and reduced size",
    )
    mode.add_argument(
        "--repeat",
        type=int,
        nargs=6,
        metavar=("X", "Y", "W", "H", "X2", "Y2"),
        help="compare local detail in two W by H patches of one PNG",
    )
    mode.add_argument(
        "--patch",
        action="append",
        nargs=5,
        metavar=("NAME", "LEFT", "TOP", "RIGHT", "BOTTOM"),
        help="source pixels from top left, excluding right and bottom. Repeat for a control",
    )
    cli.add_argument(
        "--radius",
        type=int,
        default=4,
        help="box radius in sampled pixels, 2 to 32 (default 4)",
    )
    cli.add_argument(
        "--downsample",
        type=int,
        default=1,
        metavar="N",
        help="average N by N blocks first (default 1)",
    )
    args = cli.parse_args()
    try:
        if args.edge:
            report = inspect_edges(args)
        else:
            require(2 <= args.radius <= 32, "Choose a radius from 2 to 32")
            if args.repeat:
                require(not args.after, "Use only one PNG with --repeat")
                report = inspect_repeat(args)
            else:
                require(args.after, "Use a second PNG with --patch")
                report = compare(args)
        print(json.dumps(report, indent=2, allow_nan=False))
        return 0
    except (OSError, ValueError, struct.error, zlib.error) as error:
        print(f"Patch comparison failed. {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
