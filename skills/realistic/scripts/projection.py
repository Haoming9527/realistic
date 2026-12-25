#!/usr/bin/env python3
"""Project metric landmarks through sampled pinhole cameras without rendering."""

import argparse
import json
import math
import sys


def unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return result


def fields(obj, required, optional=()):
    if not isinstance(obj, dict):
        raise ValueError("Expected a JSON object")  # noqa: TRY004 - formatted input error
    missing = set(required) - obj.keys()
    unknown = obj.keys() - set(required) - set(optional)
    if missing or unknown:
        raise ValueError(
            f"Missing fields {sorted(missing)}, unknown fields {sorted(unknown)}"
        )


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def vector(value, name):
    if not isinstance(value, list) or len(value) != 3 or not all(map(number, value)):
        raise ValueError(f"{name} needs three finite coordinates")
    return value


def subtract(a, b):
    return [x - y for x, y in zip(a, b)]


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return [y * w - z * v, z * u - x * w, x * v - y * u]


def unit(v, label):
    length = math.hypot(*v)
    if not math.isfinite(length) or length < 1e-12:
        raise ValueError(f"Degenerate {label}")
    return [x / length for x in v]


def project(pose, size, sensor, anchors):
    """Right-handed camera, horizontal gate, square pixels and a top-left origin."""
    width, height = size
    eye = vector(pose["eye"], "eye")
    target = vector(pose["target"], "target")
    up = vector(pose.get("up", [0, 0, 1]), "up")
    forward = unit(subtract(target, eye), "eye to target direction")
    right = unit(cross(forward, unit(up, "up")), "up parallel to sight line")
    vertical = cross(right, forward)
    lens = pose["lens_mm"]
    if not number(lens) or lens <= 0:
        raise ValueError("Expected positive lens_mm")
    focal_px = width * lens / sensor
    overrides = pose.get("anchors", {})
    if not isinstance(overrides, dict) or overrides.keys() - anchors.keys():
        raise ValueError("Frame anchors may only override declared names")

    points = {}
    for name, point in {**anchors, **overrides}.items():
        if point is None:
            points[name] = {"state": "missing"}
            continue
        offset = subtract(vector(point, name), eye)
        x, y, z = (
            sum(a * b for a, b in zip(offset, axis))
            for axis in (right, vertical, forward)
        )
        if z <= 0:
            points[name] = {"state": "behind_or_at_eye", "depth_m": z}
            continue
        u = width / 2 + focal_px * x / z
        v = height / 2 - focal_px * y / z
        state = "in_frame" if 0 <= u < width and 0 <= v < height else "offscreen"
        points[name] = {"state": state, "depth_m": z, "xy_px": [u, v]}
    return points


def load(path, *, portable=False):
    if path == "-":
        data = json.load(sys.stdin, object_pairs_hook=unique_keys)
    else:
        with open(path, encoding="utf-8") as stream:
            data = json.load(stream, object_pairs_hook=unique_keys)
    result = validate(data)
    if portable:
        check_portable(data)
    return result


def check_portable(track):
    """Check the common subset of the four adapters after normal validation."""
    width, height = track["size"]
    sensor = track["sensor_width_mm"]
    if sensor < 1:
        raise ValueError("Blender needs at least 1 mm of sensor width")
    first = track["frames"][0]["frame"]
    for i, pose in enumerate(track["frames"]):
        frame = pose["frame"]
        if frame != first + i or (i and pose.get("cut")):
            raise ValueError(f"Frame {frame}. Use consecutive frames and split shots at cuts")
        if pose.get("up", [0, 0, 1]) != [0, 0, 1]:
            raise ValueError(f"Frame {frame}. Godot and Unreal require an unrolled Z-up pose")
        lens = pose["lens_mm"]
        if lens < 1:
            raise ValueError(f"Frame {frame}. Blender needs at least 1 mm focal length")
        fov = math.degrees(2 * math.atan(sensor * height / width / (2 * lens)))
        if not 1 <= fov <= 179:
            raise ValueError(f"Frame {frame}. Godot needs a vertical FOV of 1 to 179 degrees")
        if math.dist(pose["eye"], pose["target"]) <= 0.0001:
            raise ValueError(f"Frame {frame}. Move the target farther from the eye for Godot")


def validate(data):
    """Validate a camera track and project its landmarks."""
    fields(data, ("size", "sensor_width_mm", "anchors", "frames"))
    size, sensor = data["size"], data["sensor_width_mm"]
    if (
        not isinstance(size, list)
        or len(size) != 2
        or not all(type(n) is int and n > 0 for n in size)
    ):
        raise ValueError("size needs positive integer width and height")
    if not number(sensor) or sensor <= 0:
        raise ValueError("Expected positive sensor_width_mm")
    anchors = data["anchors"]
    if (
        not isinstance(anchors, dict)
        or not anchors
        or not all(k.strip() for k in anchors)
    ):
        raise ValueError("Declare named anchors")
    for name, point in anchors.items():
        if point is not None:
            vector(point, name)
    if not isinstance(data["frames"], list) or not data["frames"]:
        raise ValueError("Expected at least one camera frame")
    frames = {}
    last = -1
    for pose in data["frames"]:
        fields(pose, ("frame", "eye", "target", "lens_mm"), ("cut", "up", "anchors"))
        frame = pose["frame"]
        if type(frame) is not int or frame <= last:
            raise ValueError("Use increasing nonnegative integer frame numbers")
        cut = pose.get("cut", False)
        if type(cut) is not bool:
            raise ValueError("cut must be true or false")
        try:
            points = project(pose, size, sensor, anchors)
        except ValueError as error:
            raise ValueError(f"Frame {frame}. {error}") from error
        frames[frame] = {"frame": frame, "cut": cut, "points": points}
        last = frame
    return size, frames


def acceleration_issue(frame, name, incoming, outgoing, accel, limit):
    """Describe the first offending turn or speed change at its middle frame."""
    if not any(incoming):
        diagnosis = "motion starts from a hold"
    elif not any(outgoing):
        diagnosis = "motion stops"
    elif incoming[0] * outgoing[1] != incoming[1] * outgoing[0]:
        diagnosis = "direction changes"
    elif sum(x * y for x, y in zip(incoming, outgoing)) < 0:
        diagnosis = "direction reverses"
    elif math.hypot(*outgoing) > math.hypot(*incoming):
        diagnosis = "motion speeds up"
    else:
        diagnosis = "motion slows down"
    return {
        "anchor": name,
        "frame": frame,
        "triplet": [frame - 1, frame, frame + 1],
        "diagnosis": diagnosis,
        "incoming_px_per_frame": incoming,
        "outgoing_px_per_frame": outgoing,
        "accel_px_per_frame2": accel,
        "limit_px_per_frame2": limit,
    }


def measure(args):
    size, frames = load(args.track, portable=getattr(args, "portable", False))
    baseline = {}
    if args.baseline:
        original_size, baseline = load(args.baseline)
        if original_size != size or baseline.keys() != frames.keys():
            raise ValueError("Match baseline size and frame numbers")
        if any(baseline[f]["cut"] != frames[f]["cut"] for f in frames):
            raise ValueError("Match baseline cuts")

    issues = []
    first_accel_issue = None
    require_dense = args.max_step_px is not None or args.max_accel_px is not None
    previous = None
    for frame, sample in frames.items():
        if sample["cut"]:
            previous = None
        gap = frame - previous["frame"] if previous else None
        if require_dense and gap not in (None, 1):
            raise ValueError(
                f"Frame {frame}. Motion limits require consecutive samples within each shot"
            )
        sample["gap_frames"] = gap
        following = frames.get(frame + 1) if args.max_accel_px is not None else None
        if following and (gap != 1 or following["cut"]):
            following = None
        points = sample["points"]
        original = baseline[frame]["points"] if baseline else {}
        for name in original:
            points.setdefault(name, {"state": "missing"})
        for name, point in points.items():
            xy = point.get("xy_px")
            prior = previous["points"][name].get("xy_px") if previous else None
            ref = original.get(name, {"state": "missing"})
            if not xy:
                issues.append([frame, name, point["state"]])
            if baseline and "xy_px" not in ref:
                issues.append([frame, name, "baseline_" + ref["state"]])
            if xy and prior:
                step = math.dist(xy, prior)
                point["travel_px"] = step
                point["px_per_frame"] = step / gap
                if args.max_step_px is not None and step > args.max_step_px:
                    issues.append([frame, name, "step"])
            after = (
                following["points"].get(name, {}).get("xy_px") if following else None
            )
            if prior and xy and after:
                incoming = subtract(xy, prior)
                outgoing = subtract(after, xy)
                accel = math.dist(incoming, outgoing)
                point["accel_px_per_frame2"] = accel
                if accel > args.max_accel_px:
                    issues.append([frame, name, "accel"])
                    if first_accel_issue is None:
                        first_accel_issue = acceleration_issue(
                            frame, name, incoming, outgoing, accel, args.max_accel_px
                        )
            if xy and "xy_px" in ref:
                drift = math.dist(xy, ref["xy_px"])
                point["drift_px"] = drift
                if args.max_drift_px is not None and drift > args.max_drift_px:
                    issues.append([frame, name, "drift"])
        previous = sample
    report = {"size": size}
    if args.max_accel_px is not None:
        report["first_accel_issue"] = first_accel_issue
    report.update(frames=list(frames.values()), issues=issues, passed=not issues)
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("track", help="JSON camera samples, or - for stdin")
    cli.add_argument(
        "--portable", action="store_true",
        help="check the shared Blender, Three.js, Godot and Unreal camera constraints",
    )
    cli.add_argument("--baseline", help="original camera samples in the same format")
    cli.add_argument("--max-step-px", type=float, help="limit travel per uncut frame")
    cli.add_argument(
        "--max-accel-px",
        type=float,
        help="limit change in screen velocity over three uncut frames (px/frame^2)",
    )
    cli.add_argument("--max-drift-px", type=float, help="limit distance from baseline")
    args = cli.parse_args()
    if args.max_drift_px is not None and not args.baseline:
        cli.error("--max-drift-px requires --baseline")
    for limit in (args.max_step_px, args.max_accel_px, args.max_drift_px):
        if limit is not None and (not math.isfinite(limit) or limit < 0):
            cli.error("Use finite nonnegative limits")
    try:
        report = measure(args)
        print(json.dumps(report, indent=2, allow_nan=False))
        return 0 if report["passed"] else 1
    except (OSError, ValueError, OverflowError) as error:
        print(f"Projection failed. {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
