#!/usr/bin/env python3
"""Recover measured landmarks from calibrated pinhole views or a known plane."""

import argparse
import itertools
import json
import math
import sys

if __package__:
    from . import projection as p
    from . import reference_fit
else:
    import projection as p
    import reference_fit


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def ray(view, xy):
    """Inverse of projection.project using the effective horizontal film gate."""
    width, height = view["size"]
    f = width * view["lens_mm"] / view["sensor_width_mm"]
    forward = p.unit(p.subtract(view["target"], view["eye"]), "aim")
    up = p.unit(view.get("up", [0, 0, 1]), "up")
    right = p.unit(p.cross(forward, up), "up parallel to sight line")
    vertical = p.cross(right, forward)
    return p.unit(
        [
            f * z + (xy[0] - width / 2) * x + (height / 2 - xy[1]) * y
            for x, y, z in zip(right, vertical, forward)
        ],
        "ray",
    )


def parse(data):
    p.fields(data, ("views",), ("planes",))
    views, planes = data["views"], data.get("planes", {})
    if not isinstance(views, dict) or not views or not isinstance(planes, dict):
        raise ValueError("Supply named views and optional named planes")
    observations = {}
    for name, view in views.items():
        p.fields(
            view,
            ("size", "sensor_width_mm", "eye", "target", "lens_mm", "anchors"),
            ("up", "check_only"),
        )
        if not name.strip() or type(view.get("check_only", False)) is not bool:
            raise ValueError("Name each view and use a boolean check_only flag")
        sensor = view["sensor_width_mm"]
        if not p.number(sensor) or sensor <= 0:
            raise ValueError("Use positive sensor_width_mm")
        _, samples = reference_fit.screen(
            {"size": view["size"], "anchors": view["anchors"]}, target=True
        )
        camera = {k: v for k, v in view.items() if k != "anchors"}
        p.project(camera, view["size"], sensor, {})  # Validate even check-only cameras.
        for anchor, sample in samples.items():
            observations.setdefault(anchor, {})[name] = sample["xy_px"]
    if planes.keys() - observations.keys():
        raise ValueError("Each plane must refer to an observed anchor")
    for plane in planes.values():
        p.fields(plane, ("point", "normal"))
        p.vector(plane["point"], "point")
        p.unit(p.vector(plane["normal"], "normal"), "plane normal")
    return views, planes, observations


def along(eye, direction, distance):
    return [x + distance * u for x, u in zip(eye, direction)]


def locate(views, samples, plane, min_angle):
    """Fit the best-conditioned ray pair or the steepest ray into a known plane."""
    rays = {
        k: ray(views[k], xy)
        for k, xy in samples.items()
        if not views[k].get("check_only", False)
    }
    if not rays:
        return {"issue": "no_fit_view"}
    if plane:
        normal = p.unit(plane["normal"], "plane normal")
        sine, a = max((abs(dot(r, normal)), k) for k, r in rays.items())
        fit = [a]
    else:
        candidates = (
            (math.hypot(*p.cross(rays[a], rays[b])), a, b)
            for a, b in itertools.combinations(rays, 2)
            if views[a]["eye"] != views[b]["eye"]
        )
        pair = max(candidates, default=None)
        if pair is None:
            return {"issue": "need_baseline_or_plane"}
        sine, a, b = pair
        fit = [a, b]
    angle = math.degrees(math.asin(min(1.0, sine)))
    result = {"fit_views": fit, "angle_deg": angle}
    if angle < min_angle or sine < 1e-9:
        return dict(result, issue="weak_angle")

    eye, u = views[a]["eye"], rays[a]
    if plane:
        t = dot(p.subtract(plane["point"], eye), normal) / dot(u, normal)
        if t <= 0:
            return dict(result, issue="plane_behind_or_at_eye")
        point = along(eye, u, t)
    else:
        other, v = views[b]["eye"], rays[b]
        baseline = p.subtract(other, eye)
        # Midpoint of the shortest segment connecting two infinite sight lines.
        axis = p.cross(u, v)
        t = dot(p.cross(baseline, v), axis) / sine**2
        s = dot(p.cross(baseline, u), axis) / sine**2
        if min(t, s) <= 0:
            return dict(result, issue="rays_diverge")
        start, end = along(eye, u, t), along(other, v, s)
        result["ray_gap_m"] = math.dist(start, end)
        point = [(x + y) / 2 for x, y in zip(start, end)]
    result["candidate_m"] = point
    return result


def sensitivity(views, samples, plane, result):
    """Largest shift when moving one fit observation one pixel on one axis."""
    selected = {k: samples[k] for k in result["fit_views"]}
    shifts = []
    for name, xy in selected.items():
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            perturbed = {**selected, name: [xy[0] + dx, xy[1] + dy]}
            alternative = locate(views, perturbed, plane, 0.0)
            if "issue" in alternative:
                return None
            shifts.append(math.dist(result["candidate_m"], alternative["candidate_m"]))
    return max(shifts)


def reconstruct(data, max_error_px, min_angle_deg=2.0):
    if not p.number(max_error_px) or max_error_px < 0:
        raise ValueError("Use a finite nonnegative pixel tolerance")
    if not p.number(min_angle_deg) or not 0 < min_angle_deg <= 90:
        raise ValueError("Use an angle in (0, 90] degrees")
    views, planes, observations = parse(data)
    accepted, details = {}, {}
    for anchor, samples in observations.items():
        result = locate(views, samples, planes.get(anchor), min_angle_deg)
        details[anchor] = result
        if "issue" in result:
            continue
        point = result["candidate_m"]
        result["one_px_shift_m"] = sensitivity(
            views, samples, planes.get(anchor), result
        )
        if result["one_px_shift_m"] is None:
            result["issue"] = "unstable_at_one_pixel"
        checked = result["reprojection"] = {}
        for name, observed in samples.items():
            camera = {k: v for k, v in views[name].items() if k != "anchors"}
            projected = p.project(
                camera, camera["size"], camera["sensor_width_mm"], {anchor: point}
            )[anchor]
            checked[name] = projected
            if "xy_px" in projected:
                projected["error_px"] = math.dist(projected["xy_px"], observed)
            if (
                projected["state"] != "in_frame"
                or projected["error_px"] > max_error_px + 1e-9
            ):
                result["issue"] = "reprojection"
        if "issue" not in result:
            accepted[anchor] = point
    return {
        "passed": len(accepted) == len(details),
        "anchors": accepted,
        "details": details,
        "max_error_px": max_error_px,
        "min_angle_deg": min_angle_deg,
    }


def native_positions(anchors, engine):
    """Map accepted world positions once, before importing into the destination."""
    if engine == "blender":
        positions = anchors
    elif engine in ("threejs", "godot"):
        positions = {k: [x, z, -y] for k, (x, y, z) in anchors.items()}
    elif engine == "unreal":
        positions = {k: [100 * y, 100 * x, 100 * z] for k, (x, y, z) in anchors.items()}
    else:
        raise ValueError("Unknown destination engine")
    return {
        "engine": engine,
        "units": "cm" if engine == "unreal" else "m",
        "positions": positions,
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("observations", help="JSON file or - for stdin")
    cli.add_argument("--max-error-px", type=float, required=True)
    cli.add_argument("--min-angle-deg", type=float, default=2.0)
    cli.add_argument(
        "--engine",
        choices=("blender", "threejs", "godot", "unreal"),
        help="also emit native positions in metre-scale worlds or Unreal cm",
    )
    args = cli.parse_args()
    try:
        report = reconstruct(
            reference_fit.read(args.observations), args.max_error_px, args.min_angle_deg
        )
        if args.engine:
            report["native"] = native_positions(report["anchors"], args.engine)
        print(json.dumps(report, indent=2, allow_nan=False))
        return 0 if report["passed"] else 1
    except (OSError, ValueError, ArithmeticError) as error:
        print(f"Reconstruction failed. {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
