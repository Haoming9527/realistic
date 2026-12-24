#!/usr/bin/env python3
"""Estimate a fine stroke's projected width, shutter motion and defocus in pixels."""

import argparse
import json
import math
import sys

import projection


def measure(
    data, width_mm, normal=(0, 0, 1), focus_m=None, f_stop=None, line=("start", "end")
):
    size, _ = projection.validate(data)
    poses = data["frames"]
    if len(poses) not in (1, 3) or any(p.get("cut") for p in poses[1:]):
        raise ValueError(
            "Use one pose or shutter open, middle and close within one shot"
        )
    if len(line) != 2 or any(name not in data["anchors"] for name in line):
        raise ValueError("Declare the two stroke anchors")
    if not projection.number(width_mm) or width_mm <= 0:
        raise ValueError("Use a positive width in millimetres")
    normal = projection.vector(list(normal), "surface normal")
    middle = poses[len(poses) // 2]
    sensor = data["sensor_width_mm"]

    def sample(pose):
        anchors = {**data["anchors"], **pose.get("anchors", {})}
        a, b = (anchors[key] for key in line)
        if a is None or b is None:
            raise ValueError("Both stroke anchors must exist at every sample")
        # Project the physical midpoint. A screen-space average fails at unequal depths.
        center = [(x + y) / 2 for x, y in zip(a, b)]
        points = {"center": center}
        if pose is middle:
            tangent = projection.subtract(b, a)
            side = projection.unit(
                projection.cross(normal, tangent), "stroke width axis"
            )
            points.update(start=a, end=b)
            for sign, key in [(-1, "left"), (1, "right")]:
                points[key] = [
                    x + sign * width_mm * u / 2000 for x, u in zip(center, side)
                ]
        result = projection.project({**pose, "anchors": {}}, size, sensor, points)
        if any("xy_px" not in p for p in result.values()):
            raise ValueError("A measured point is at or behind the camera")
        return result

    points = sample(middle)
    center = points["center"]
    depth = center["depth_m"]
    stroke = projection.subtract(points["end"]["xy_px"], points["start"]["xy_px"])
    tx, ty = projection.unit(stroke, "projected stroke")

    def across(point):
        x, y = projection.subtract(point["xy_px"], center["xy_px"])
        return tx * y - ty * x

    motion = cross_motion = span = None
    if len(poses) == 3:
        first, last = (sample(p)["center"] for p in (poses[0], poses[2]))
        motion = math.dist(first["xy_px"], last["xy_px"])
        offsets = [across(first), 0, across(last)]
        cross_motion = abs(offsets[2] - offsets[0])
        span = max(offsets) - min(offsets)

    coc = None
    if focus_m is not None or f_stop is not None:
        f = middle["lens_mm"]
        if not projection.number(focus_m) or focus_m * 1000 <= f:
            raise ValueError("Focus distance must exceed the focal length")
        if not projection.number(f_stop) or f_stop <= 0:
            raise ValueError("Use a positive f-stop with focus distance")
        # Thin-lens blur diameter on the sensor in mm, then in output pixels.
        blur_mm = f * f * abs(depth - focus_m) / (f_stop * depth * (1000 * focus_m - f))
        coc = blur_mm * size[0] / sensor
    return {
        "center_px": center["xy_px"],
        "center_state": center["state"],
        "depth_m": depth,
        "length_px": math.hypot(*stroke),
        "width_px": abs(across(points["right"]) - across(points["left"])),
        "motion_px": motion,
        "cross_motion_px": cross_motion,
        "cross_span_px": span,
        "coc_px": coc,
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("track", help="Projection JSON file or - for stdin")
    cli.add_argument("--width-mm", required=True, type=float)
    cli.add_argument("--line", nargs=2, default=("start", "end"), metavar=("A", "B"))
    cli.add_argument(
        "--normal",
        nargs=3,
        type=float,
        default=(0, 0, 1),
        help="World-space surface normal",
    )
    cli.add_argument("--focus-m", type=float, help="Axial focus distance in metres")
    cli.add_argument("--f-stop", type=float, help="Lens f-number")
    args = vars(cli.parse_args())
    track = args.pop("track")
    try:
        if track == "-":
            data = json.load(sys.stdin, object_pairs_hook=projection.unique_keys)
        else:
            with open(track, encoding="utf-8") as stream:
                data = json.load(stream, object_pairs_hook=projection.unique_keys)
        print(json.dumps(measure(data, **args), indent=2, allow_nan=False))
        return 0
    except (OSError, ValueError, OverflowError, ZeroDivisionError) as error:
        print(f"Detail check failed. {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
