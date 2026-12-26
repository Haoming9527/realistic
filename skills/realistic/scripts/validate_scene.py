#!/usr/bin/env python3
"""Plan physical checks from scene cues or run the plan on existing SDR captures."""

import argparse
import json
import re
from itertools import combinations
from pathlib import Path
from types import SimpleNamespace

if __package__:
    from .media import continuity
    from .projection import fields, number, unique_keys
else:
    from media import continuity
    from projection import fields, number, unique_keys


CUES = {
    "indirect": "bounce",
    "color-bleeding": "bounce",
    "window": "lighting",
    "lamp": "lighting",
    "occluder": "shadow",
    "mirror": "reflection",
    "wet-floor": "reflection",
    "doorway": "continuity",
    "lod-boundary": "continuity",
}
# Behaviors are first-class inputs. Keep object cues as convenient aliases.
CHECKS = {**CUES, **{name: name for name in CUES.values()}}
# Proposal only. Never infer which pixels to measure or how much change is real.
PATTERNS = {
    "lighting": r"illuminat(?:e|es|ing)|(?:emit|cast)s? light|lights up|emissive",
    "indirect": r"indirect (?:light(?:ing)?|illumination)|bounc(?:e|ed|ing) light|light bounces?",
    "color-bleeding": r"colou?r bleed(?:ing)?",
    "window": r"windows?|skylights?|clerestories|clerestory",
    "lamp": r"lamps?|lanterns?|streetlights?|headlights?|spotlights?|light bulbs?",
    "occluder": r"(?:cast |contact |long |soft |hard )?shadows?|occluders?",
    "mirror": r"mirrors?|reflections?|reflects?|reflecting",
    "wet-floor": r"puddles?|(?:rain slick|wet|polished) (?:paving|asphalt|tiles?|floors?|roads?|streets?|pavement|ground|platforms?)",
    "doorway": r"doorways?|thresholds?|(?:through|across) (?:a |the )?doors?",
    "lod-boundary": r"(?:lod|level of detail) (?:changes?|boundar(?:y|ies)|transitions?|switch(?:es|ing)?)",
}
REPAIR = {
    "bounce": "Check light reaching the donor and receiver. Refresh any cached bounce.",
    "lighting": "Trace the changed source to the receiver. Check emission, blockers and exposure.",
    "shadow": "Check caster visibility and the light path. For shadow maps, inspect coverage and bias.",
    "reflection": "Check reflected sightlines, roughness and stale or missing captures.",
    "continuity": "Inspect the peak and busiest tile for culling, LOD or probe switches.",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def infer(brief):
    require(isinstance(brief, str) and brief.strip(), "Supply a nonempty brief")
    text = re.sub(r"[\s_-]+", " ", brief.casefold())
    cues = []
    for cue, pattern in PATTERNS.items():
        for match in re.finditer(rf"\b(?:{pattern})\b", text):
            preceding = text[max(0, match.start() - 40) : match.start()]
            if not re.search(
                r"\b(?:no|not|never|without|avoid|omit) (?:any |a |the )?$", preceding
            ):
                cues.append(cue)
                break
    require(cues, "No supported cues recognized. Use --plan with a behavior such as lighting or shadow.")
    return cues


def plan(cues):
    require(isinstance(cues, list) and cues, "Supply at least one scene cue")
    captures = {}
    for cue in cues:
        require(isinstance(cue, str) and cue in CHECKS, f"Unknown cue {cue}")
        test = CHECKS[cue]
        pair = {"before": f"{test}-a.png", "after": f"{test}-b.png"}
        if test == "continuity":
            pair.update(
                reverse=["return-a.png", "return-b.png"],
                threshold=None,
                max_fraction=None,
                max_tile_pixels=None,
            )
        else:
            pair.update(receiver=None, control=None, min_signal=None, max_drift=None)
            if test == "reflection":
                pair["arrival"] = None
        captures[test] = pair
    return {"cues": cues, "captures": captures}


def path(root, name):
    require(isinstance(name, str) and name.strip(), "Supply a capture path")
    try:
        return (root / name).resolve(strict=True)
    except FileNotFoundError as exc:
        raise ValueError(f"Missing capture: {name}") from exc


def check_rect(rect):
    require(
        isinstance(rect, list)
        and len(rect) == 4
        and all(type(v) is int for v in rect)
        and min(rect[:2]) >= 0
        and min(rect[2:]) > 0,
        "Use [left, top, width, height] in whole pixels",
    )


def averages(file, regions):
    (w, h), pixels = continuity.load(file)
    means = {}
    for name, (x, y, width, height) in regions.items():
        require(x + width <= w and y + height <= h, f"{name} extends outside capture")
        starts = range(3 * (y * w + x), 3 * ((y + height) * w + x), 3 * w)
        means[name] = [
            sum(sum(pixels[i + c : i + 3 * width : 3]) for i in starts)
            / (width * height)
            for c in range(3)
        ]
    return (w, h), means


def changes(test, files, spec):
    names = ["receiver", "control"] + (["arrival"] if test == "reflection" else [])
    regions = {key: spec[key] for key in names}
    for rect in regions.values():
        check_rect(rect)
    for a, b in combinations(regions.values(), 2):
        require(
            any(a[i] + a[i + 2] <= b[i] or b[i] + b[i + 2] <= a[i] for i in (0, 1)),
            "Use separate, non-overlapping patches",
        )
    minimum, cap = spec["min_signal"], spec["max_drift"]
    require(
        number(minimum) and number(cap) and 0 <= cap < minimum <= 255,
        "Set 0 <= max_drift < min_signal <= 255 above measured noise",
    )
    (size, before), (other, after) = (averages(f, regions) for f in files)
    require(size == other, "Match capture sizes")
    delta = {key: [y - x for x, y in zip(before[key], after[key])] for key in names}
    drift = max(map(abs, delta["control"]))

    def signals(values):
        r, g, b = values
        if test == "bounce":  # Blue donor replaced by a matched-luminance red donor.
            return [r, -b]
        direction = -1 if test in ("shadow", "reflection") else 1
        return [direction * (0.2126 * r + 0.7152 * g + 0.0722 * b)]

    # Require both raw and control-subtracted responses. An unstable control
    # or a missing response at either reflection endpoint must never pass.
    raw, net = [], []
    for key in names:
        if key == "control":
            continue
        sign = -1 if key == "arrival" else 1
        raw.extend(signals([sign * v for v in delta[key]]))
        net.extend(
            signals([sign * (v - c) for v, c in zip(delta[key], delta["control"])])
        )
    passed = drift <= cap and min(raw + net) >= minimum
    result = {
        "passed": passed,
        "delta_rgb": delta,
        "raw_signal": raw,
        "adjusted_signal": net,
        "control_drift": drift,
    }
    if drift > cap:
        result["inspect"] = "Control moved. Lock exposure, freeze time and check spill."
    return result


def crossing(root, files, spec):
    rev = spec["reverse"]
    require(isinstance(rev, list) and len(rev) == 2, "Supply both return views")
    reverse = [path(root, name) for name in rev]
    require(len(set(files + reverse)) == 4, "Capture four distinct poses")
    t, f, n = spec["threshold"], spec["max_fraction"], spec["max_tile_pixels"]
    require(
        number(t)
        and 0 <= t < 255
        and number(f)
        and 0 <= f < 1
        and type(n) is int
        and 0 <= n <= continuity.TILE**2,
        "Calibrate threshold [0,255), max_fraction [0,1) and max_tile_pixels [0,1024]",
    )
    args = SimpleNamespace(region=None, threshold=t, max_fraction=f, max_tile_pixels=n)
    forward = continuity.measure(files, args)
    backward = continuity.measure(reverse, args)
    require(forward["size"] == backward["size"], "Match both viewport sizes")
    return {
        "forward": forward,
        "reverse": backward,
        "passed": forward["passed"] and backward["passed"],
    }


def run(data, root):
    fields(data, ["captures"], ["cues", "brief"])
    require(("cues" in data) != ("brief" in data), "Specify either cues or brief")
    cues = data["cues"] if "cues" in data else infer(data["brief"])
    wanted = plan(cues)["captures"]
    captures = data["captures"]
    fields(captures, wanted)
    results = {}
    for test, template in wanted.items():
        spec = captures[test]
        fields(spec, template)
        files = [path(root, spec[name]) for name in ("before", "after")]
        require(files[0] != files[1], "Supply distinct before and after captures")
        if test == "continuity":
            result = crossing(root, files, spec)
        else:
            result = changes(test, files, spec)
        if not result["passed"]:
            result.setdefault("inspect", REPAIR[test])
        results[test] = result
    return {
        "passed": all(v["passed"] for v in results.values()),
        "cues": cues,
        "checks": results,
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    group = cli.add_mutually_exclusive_group()
    group.add_argument(
        "--plan", choices=sorted(CHECKS), nargs="+",
        help="Choose behaviors directly or use scene cues as aliases",
    )
    group.add_argument(
        "--brief", help="Suggest checks from an English scene description"
    )
    group.add_argument(
        "--prompt-file", type=Path, help="Suggest checks from a UTF-8 brief"
    )
    cli.add_argument("manifest", nargs="?", type=Path)
    args = cli.parse_args()
    planning = any(
        value is not None for value in (args.plan, args.brief, args.prompt_file)
    )
    if planning == bool(args.manifest):
        cli.error("Supply a planning option or a filled manifest")
    try:
        if planning:
            brief = (
                args.prompt_file.read_text(encoding="utf-8-sig")
                if args.prompt_file
                else args.brief
            )
            print(json.dumps(plan(args.plan or infer(brief)), indent=2))
            return 0
        spec = json.loads(
            args.manifest.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys
        )
        result = run(spec, args.manifest.parent)
        print(json.dumps(result, indent=2))
        return 0 if result["passed"] else 1
    except (OSError, ValueError, OverflowError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
