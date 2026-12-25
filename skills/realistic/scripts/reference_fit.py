#!/usr/bin/env python3
"""Compare reference landmarks with a camera track or screen measurements."""

import argparse
import json
import math
import sys

if __package__:
    from . import projection
else:
    import projection


def read(path):
    if path == "-":
        return json.load(sys.stdin, object_pairs_hook=projection.unique_keys)
    with open(path, encoding="utf-8") as stream:
        return json.load(stream, object_pairs_hook=projection.unique_keys)


def screen(data, *, target=False):
    projection.fields(data, ("size", "anchors"))
    size, anchors = data["size"], data["anchors"]
    if (
        not isinstance(size, list)
        or len(size) != 2
        or not all(type(n) is int and n > 0 for n in size)
    ):
        raise ValueError("size needs positive integer width and height")
    if not isinstance(anchors, dict) or (target and not anchors):
        raise ValueError("Declare named anchors")
    points = {}
    for name, xy in anchors.items():
        if not name.strip():
            raise ValueError("Use nonempty anchor names")
        if xy is None and not target:
            continue
        if (
            not isinstance(xy, list)
            or len(xy) != 2
            or not all(map(projection.number, xy))
        ):
            raise ValueError(f"{name} needs two finite screen fractions")
        inside = all(0 <= x < 1 for x in xy)
        if target and not inside:
            raise ValueError(f"Target {name} must be inside the crop")
        points[name] = {
            "state": "in_frame" if inside else "offscreen",
            "xy_px": [x * n for x, n in zip(xy, size)],
        }
    return size, points


def compare(target, actual, limit, frame=None):
    """Measure in target pixels, preserving offscreen coordinates for repair."""
    if not projection.number(limit) or limit < 0:
        raise ValueError("Use a finite nonnegative pixel limit")
    size, wanted = screen(target, target=True)
    if isinstance(actual, dict) and "frames" in actual:
        source_size, frames = projection.validate(actual)
        if frame is None and len(frames) == 1:
            frame = next(iter(frames))
        if frame not in frames:
            raise ValueError("Select an existing track sample with --frame")
        observed = frames[frame]["points"]
    else:
        if frame is not None:
            raise ValueError("--frame needs a camera track")
        source_size, observed = screen(actual)
    if size[0] * source_size[1] != size[1] * source_size[0]:
        raise ValueError("Match the target crop aspect ratio")

    scale = size[0] / source_size[0]
    points, issues = {}, []
    for name, ref in wanted.items():
        sample = observed.get(name, {"state": "missing"})
        state = sample["state"]
        goal = ref["xy_px"]
        point = {"state": state, "target_px": goal}
        if "xy_px" in sample:
            xy = [v * scale for v in sample["xy_px"]]
            error = math.dist(xy, goal)
            point.update(
                actual_px=xy, delta_px=projection.subtract(xy, goal), error_px=error
            )
            # Scaling a preview can add roundoff even to identical fractions.
            if state == "in_frame" and error > limit + 1e-9:
                issues.append([name, "drift"])
        if state != "in_frame":
            issues.append([name, state])
        points[name] = point
    return {
        "size": size,
        "frame": frame,
        "limit_px": limit,
        "points": points,
        "issues": issues,
        "passed": not issues,
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("target", help="JSON size and named normalized screen anchors")
    cli.add_argument(
        "actual", help="screen JSON or projection.py input track, or - for stdin"
    )
    cli.add_argument("--frame", type=int, help="sample number for a multi-frame track")
    cli.add_argument(
        "--max-error-px",
        type=float,
        required=True,
        help="allowed distance in target pixels",
    )
    args = cli.parse_args()
    try:
        report = compare(
            read(args.target), read(args.actual), args.max_error_px, args.frame
        )
        print(json.dumps(report, indent=2, allow_nan=False))
        return 0 if report["passed"] else 1
    except (OSError, ValueError, OverflowError) as error:
        print(f"Reference comparison failed. {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
