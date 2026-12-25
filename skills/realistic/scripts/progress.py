#!/usr/bin/env python3
"""Compare measured costs and protected details in two existing capture sets."""

import argparse
import json
import subprocess
from decimal import Decimal
from pathlib import Path

if __package__:
    from .art_direction import rectangle
    from .media.continuity import load
    from .projection import fields, number, unique_keys
    from .review import require
else:
    from art_direction import rectangle
    from media.continuity import load
    from projection import fields, number, unique_keys
    from review import require


def named(data):
    return isinstance(data, dict) and all(k.strip() for k in data)


def validate_metrics(record, key):
    values, limits = record.get(key, {}), record.get("tolerances", {})
    require(named(values) and all(map(number, values.values())), f"Invalid {key}")
    if key == "resources":
        require(all(v >= 0 for v in values.values()), "Negative resource use")
    require(
        named(limits) and limits.keys() <= values.keys(), f"Unknown {key} tolerance"
    )
    for limit in limits.values():
        fields(limit, [], ["rise", "drop"])
        require(
            limit and all(number(v) and v >= 0 for v in limit.values()),
            "Use nonnegative rise or drop",
        )


def read(path):
    path = Path(path)
    data = json.loads(
        path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys
    )
    fields(data, ["settings", "views"], ["resources", "tolerances"])
    settings, views = data["settings"], data["views"]
    require(
        named(settings) and {"engine", "size"} <= settings.keys(),
        "Supply engine and size under settings",
    )
    json.dumps(settings, allow_nan=False)
    require(
        isinstance(settings["engine"], str) and settings["engine"].strip(),
        "Name the engine",
    )
    size = settings["size"]
    require(
        isinstance(size, list)
        and len(size) == 2
        and all(type(n) is int and n > 0 for n in size),
        "Use [width, height]",
    )
    validate_metrics(data, "resources")
    require(named(views) and views, "Name the locked views")
    for view in views.values():
        fields(view, ["camera"], ["measurements", "tolerances", "image", "regions"])
        require(
            isinstance(view["camera"], str) and view["camera"].strip(),
            "Name or fingerprint the locked camera",
        )
        validate_metrics(view, "measurements")
        if "image" in view:
            require(
                isinstance(view["image"], str) and view["image"].strip(),
                "Supply the image path",
            )
            view["image"] = path.parent / view["image"]
        regions = view.get("regions", {})
        require(named(regions), "Name each region")
        for region in regions.values():
            fields(region, ["box"], ["max_rgb_mae"])
            require(isinstance(region["box"], list), "Supply one locked box")
            rectangle(region["box"], "reference", size)
            limit = region.get("max_rgb_mae", 0)
            require(number(limit) and 0 <= limit <= 255, "Invalid RGB tolerance")
    return data


def changes(a, b, key, label, issues):
    before, after = a.get(key, {}), b.get(key, {})
    output = {}
    for name in sorted(before.keys() | after.keys()):
        if name not in before or name not in after:
            issues.append(f"{label} / {name} missing from one capture")
            continue
        # Avoid triggering a user-set decimal boundary from float subtraction.
        delta = float(Decimal(str(after[name])) - Decimal(str(before[name])))
        row = {"before": before[name], "after": after[name], "delta": delta}
        limit = a.get("tolerances", {}).get(name)
        if limit:
            row["tolerance"] = limit
            row["inspect"] = any(
                value > limit[k]
                for k, value in (("rise", delta), ("drop", -delta))
                if k in limit
            )
        output[name] = row
    return output


def protected(before, after, size, regions):
    """Mean absolute difference over RGB samples in each locked box."""
    width = size[0]
    output = {}
    for name, spec in regions.items():
        left, top, right, bottom = rectangle(spec["box"], "reference", size)
        indices = (
            i
            for y in range(top, bottom)
            for i in range(3 * (width * y + left), 3 * (width * y + right))
        )
        error = sum(abs(before[i] - after[i]) for i in indices)
        mae = error / (3 * (right - left) * (bottom - top))
        row = {"box": spec["box"], "rgb_mae": mae}
        if "max_rgb_mae" in spec:
            row.update(
                max_rgb_mae=spec["max_rgb_mae"], inspect=mae > spec["max_rgb_mae"]
            )
        output[name] = row
    return output


def compare(baseline, current):
    a, b = read(baseline), read(current)
    issues = []
    result = {"incomparable": issues, "views": {}, "resources": {}}
    settings, other = a["settings"], b["settings"]
    for name in sorted(settings.keys() | other.keys()):
        if (
            name not in settings
            or name not in other
            or (
                json.dumps(settings[name], sort_keys=True)
                != json.dumps(other[name], sort_keys=True)
            )
        ):
            issues.append(f"Changed capture setting / {name}")
    if issues:
        return result

    first, second = a["views"], b["views"]
    same_coverage = True
    for name in sorted(first.keys() | second.keys()):
        if name not in first or name not in second:
            issues.append(f"{name} missing from one capture")
            same_coverage = False
            continue
        old, new = first[name], second[name]
        if old["camera"] != new["camera"]:
            issues.append(f"{name} camera changed")
            same_coverage = False
            continue
        regions = old.get("regions", {})
        row = {}
        if regions or "regions" in new or "image" in old or "image" in new:
            paths = [v.get("image") for v in (old, new)]
            if not all(p and p.is_file() for p in paths) or paths[0].samefile(paths[1]):
                issues.append(f"{name} needs distinct existing images")
                same_coverage = False
                continue
            (size, left), (actual, right) = map(load, paths)
            if size != actual or list(size) != settings["size"]:
                issues.append(f"{name} image size differs from the locked size")
                same_coverage = False
                continue
            if "regions" in new and regions != new["regions"]:
                issues.append(f"{name} region definitions changed")
            elif regions:
                row["regions"] = protected(left, right, size, regions)
        row["measurements"] = changes(old, new, "measurements", name, issues)
        if (
            not row["measurements"]
            and not row.get("regions")
            and not (a.get("resources") or b.get("resources"))
        ):
            issues.append(f"{name} has no shared measurements or protected areas")
        result["views"][name] = row
    if same_coverage:
        result["resources"] = changes(a, b, "resources", "resources", issues)
    elif "resources" in a or "resources" in b:
        issues.append("Resource comparison omitted because view coverage changed")
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "baseline", help="JSON with optional protected regions and tolerances"
    )
    cli.add_argument("current", help="JSON for the same views under the same settings")
    args = cli.parse_args()
    try:
        print(
            json.dumps(compare(args.baseline, args.current), indent=2, allow_nan=False)
        )
    except (OSError, ValueError, OverflowError, subprocess.CalledProcessError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
