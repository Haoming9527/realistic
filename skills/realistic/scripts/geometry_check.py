#!/usr/bin/env python3
"""Measure declared spatial relationships using world-space boxes, in metres."""

import argparse
import json
import math
import sys

if __package__:
    from .projection import fields, number, unique_keys, vector
else:
    from projection import fields, number, unique_keys, vector

AXES = ("x", "y", "z")
# Required and optional fields beyond kind and a.
RULES = {
    "contact": (("b", "axis", "tolerance"), ("min_coverage",)),
    "dimension": (("axis", "target", "tolerance"), ()),
    "alignment": (("b", "axis", "tolerance"), ("edge",)),
    "clearance": (("b", "minimum"), ()),
}


def _index(bounds):
    fields(bounds, ("objects",))
    if not isinstance(bounds["objects"], list) or not bounds["objects"]:
        raise ValueError("Supply world bounds for at least one object")
    boxes = {}
    for obj in bounds["objects"]:
        fields(obj, ("id", "min", "max"))
        key = obj["id"]
        if not isinstance(key, str) or not key.strip() or key in boxes:
            raise ValueError(f"Expected a unique nonempty object id, got {key!r}")
        lo = vector(obj["min"], key)
        hi = vector(obj["max"], key)
        if any(low > high or not number(high - low) for low, high in zip(lo, hi)):
            raise ValueError(f"Invalid bounds for {key}")
        boxes[key] = (lo, hi)
    return boxes


def _measure(rule, boxes):
    if not isinstance(rule, dict) or rule.get("kind") not in tuple(RULES):
        raise ValueError(f"Choose a kind from {', '.join(RULES)}")
    kind = rule["kind"]
    required, optional = RULES[kind]
    fields(rule, ("kind", "a", *required), optional)
    for field in ("a", "b"):
        if field in rule:
            key = rule[field]
            if not isinstance(key, str) or key not in boxes:
                raise ValueError(f"Missing object {key!r}")
    if rule["a"] == rule.get("b"):
        raise ValueError("Select two distinct objects")
    for field in ("target", "minimum", "tolerance", "min_coverage"):
        if field in rule and (not number(rule[field]) or rule[field] < 0):
            raise ValueError(f"{field} must be finite and nonnegative")
    lo, hi = boxes[rule["a"]]
    if "b" in rule:
        left, right = boxes[rule["b"]]
    if kind == "clearance":
        minimum = rule["minimum"]
        if not minimum:
            raise ValueError("Use a positive minimum clearance")
        gaps = [max(lo[j] - right[j], left[j] - hi[j], 0) for j in range(3)]
        distance = math.hypot(*gaps)
        return {
            "distance_m": distance,
            "shortfall_m": max(0, minimum - distance),
            "passed": distance >= minimum
            or math.isclose(distance, minimum, rel_tol=1e-12),
        }

    if rule["axis"] not in AXES:
        raise ValueError("axis must be x, y or z")
    i = AXES.index(rule["axis"])
    tol = rule["tolerance"]
    if kind == "dimension":
        size = hi[i] - lo[i]
        delta = rule["target"] - size
        return {
            "size_m": size,
            "resize_by_m": delta,
            "passed": abs(delta) <= tol + 1e-12,
        }

    if kind == "alignment":
        edge = rule.get("edge", "center")
        if edge not in ("min", "center", "max"):
            raise ValueError("Choose min, center or max for edge")
        if edge == "center":
            delta = (left[i] - lo[i]) / 2 + (right[i] - hi[i]) / 2
        else:
            delta = left[i] - lo[i] if edge == "min" else right[i] - hi[i]
        return {"shift_a_m": delta, "passed": abs(delta) <= tol + 1e-12}

    # A's low face should rest against B's high face, with a real footprint.
    coverage = rule.get("min_coverage", 0)
    if coverage > 1:
        raise ValueError("min_coverage cannot exceed 1")
    gap = lo[i] - right[i]
    overlaps = {}
    fraction = 1.0
    for j, axis in enumerate(AXES):
        if j == i:
            continue
        width = hi[j] - lo[j]
        if width == 0 or right[j] == left[j]:
            raise ValueError("Contact requires nondegenerate bearing faces")
        overlap = min(hi[j], right[j]) - max(lo[j], left[j])
        if not number(overlap):
            raise ValueError("Measurement overflow, work in local coordinates")
        overlaps[axis] = overlap
        fraction *= max(0, overlap) / width
    return {
        "gap_m": gap,
        "overlap_m": overlaps,
        "coverage": fraction,
        "passed": abs(gap) <= tol + 1e-12
        and fraction > 0
        and fraction + 1e-12 >= coverage,
    }


def check_geometry(bounds, plan):
    """Return evidence per requested check. No implicit object relationships."""
    boxes = _index(bounds)
    fields(plan, ("checks",))
    if not isinstance(plan["checks"], list) or not plan["checks"]:
        raise ValueError("Specify at least one geometry check")
    results = []
    for index, rule in enumerate(plan["checks"]):
        try:
            result = _measure(rule, boxes)
            if any(
                isinstance(v, float) and not math.isfinite(v) for v in result.values()
            ):
                raise ValueError("Measurement overflow, work in local coordinates")
        except ValueError as exc:
            raise ValueError(f"checks[{index}] {exc}") from exc
        results.append(dict(rule, **result))
    return {"passed": all(r["passed"] for r in results), "results": results}


def _read(path):
    if path == "-":
        return json.load(sys.stdin, object_pairs_hook=unique_keys)
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f, object_pairs_hook=unique_keys)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bounds", help="Object bounds JSON (or - for stdin)")
    parser.add_argument("plan", help="Checks JSON (or - for stdin)")
    args = parser.parse_args()
    try:
        report = check_geometry(_read(args.bounds), _read(args.plan))
        print(json.dumps(report, allow_nan=False, indent=2))
    except (OSError, ValueError, OverflowError) as exc:
        parser.error(str(exc))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
