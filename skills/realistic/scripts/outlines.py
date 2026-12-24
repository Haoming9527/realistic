#!/usr/bin/env python3
"""Look for a repeated or mirrored upper edge in two Blender camera regions."""

import argparse
import json
import math
import re
import sys
from pathlib import Path
from statistics import fmean, median


def compare(first, second):
    """Fit out each region's offset and linear tilt on the same valid columns."""
    if len(first) != len(second):
        raise ValueError("Use the same column count for both outlines")
    pairs = [
        (i, a, b)
        for i, (a, b) in enumerate(zip(first, second))
        if a is not None and b is not None
    ]
    n = len(pairs)
    result = {"paired_columns": n, "correlation": None}
    if n < max(8, len(first) / 2):
        return {**result, "note": "Too few shared columns. Check coverage and crops."}
    x, u, v = zip(*pairs)
    mid = fmean(x)
    t = [i - mid for i in x]
    xx = sum(i * i for i in t)

    def residuals(values):
        slope = sum(i * h for i, h in zip(t, values)) / xx
        mean = fmean(values)
        return [h - mean - slope * i for h, i in zip(values, t)]

    a, b = residuals(u), residuals(v)
    rms = [math.sqrt(fmean(h * h for h in y)) for y in (a, b)]
    result["relief_rms_px"] = rms
    if min(rms) < 1e-8:
        return {**result, "note": "At least one edge is flat after removing tilt."}
    r = fmean(i * j for i, j in zip(a, b)) / (rms[0] * rms[1])
    result["correlation"] = min(1.0, max(-1.0, r))
    return result


def measure(scene, graph, subject, region, columns, through):
    if __package__:
        from . import sightline
    else:
        import sightline

    if not 8 <= columns <= 512:
        raise ValueError("Use 8 to 512 columns")
    # Require two vertically adjacent hits to reject a few isolated tips.
    last = [-2] * columns
    top = [None] * columns

    def hit(x, y):
        if top[x] is None and last[x] == y - 1:
            top[x] = y - 1
        last[x] = y

    report = sightline.inspect(
        scene,
        graph,
        subject,
        through=through,
        columns=columns,
        region=region,
        on_subject_cell=hit,
    )
    rows = report["grid"][1]
    if rows < 3:
        raise ValueError("Make the region taller or increase the column count")
    height = scene.render.resolution_y * scene.render.resolution_percentage / 100
    step = height * (region[3] - region[1]) / rows
    # Exclude a cropped top and missing columns before smoothing. Keep gaps.
    edge = [step * y if y else None for y in top]
    smooth = [
        median(h for h in edge[max(i - 2, 0) : i + 3] if h is not None)
        if value is not None
        else None
        for i, value in enumerate(edge)
    ]
    return smooth, {
        "region": list(region),
        "grid": report["grid"],
        "missing": top.count(None),
        "touching_top": top.count(0),
        "row_spacing_px": step,
    }


def inspect(scene, graph, subject, first, second, columns=96, through=None):
    if tuple(first) == tuple(second):
        raise ValueError("Use two different camera regions")
    a, left = measure(scene, graph, subject, first, columns, through)
    b, right = measure(scene, graph, subject, second, columns, through)
    return {
        "camera": scene.camera.name,
        "frame": scene.frame_current,
        "regions": [left, right],
        "same_direction": compare(a, b),
        "mirrored": compare(a, b[::-1]),
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--subject", required=True, help="object name regex for both groups"
    )
    cli.add_argument("--through", help="object name regex for an optically clear layer")
    cli.add_argument("--frame", type=int)
    cli.add_argument("--columns", type=int, default=96)
    for name in ("first", "second"):
        cli.add_argument(
            "--" + name,
            type=float,
            nargs=4,
            required=True,
            metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"),
            help="normalized camera rectangle with space above the edge",
        )
    args = cli.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else None
    )
    try:
        import bpy

        scene = bpy.context.scene
        if args.frame is not None:
            scene.frame_set(args.frame)
        report = inspect(
            scene,
            bpy.context.evaluated_depsgraph_get(),
            args.subject,
            args.first,
            args.second,
            args.columns,
            args.through,
        )
        print(json.dumps(report, indent=2, allow_nan=False))
    except (ImportError, ValueError, re.error) as error:
        cli.error(str(error))


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
