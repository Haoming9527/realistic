#!/usr/bin/env python3
"""Locate tagged lookalikes in a camera track, without rendering a frame."""

import argparse
import json
import math
import sys
from collections import defaultdict
from itertools import combinations

from projection import load, unique_keys


def find(frames, tags, within, depth_ratio=None):
    if not isinstance(tags, dict) or len(tags) < 2:
        raise ValueError("Supply at least two tagged anchors")
    known = next(iter(frames.values()))["points"]
    if set(tags) - known.keys():
        raise ValueError("Tag names must match the camera track's anchors")
    for key, names in tags.items():
        if (
            not isinstance(names, list)
            or not names
            or not all(isinstance(x, str) and x.strip() == x and x for x in names)
            or len(set(names)) != len(names)
        ):
            raise ValueError(f"Use a list of distinct nonempty labels for {key}")
    if not math.isfinite(within) or within <= 0:
        raise ValueError("Choose a positive radius in pixels")
    if depth_ratio is not None and (not math.isfinite(depth_ratio) or depth_ratio < 1):
        raise ValueError("Depth ratio must be at least one")
    pairs = {}
    checked = 0
    for t, frame in frames.items():
        pts = frame["points"]
        groups = defaultdict(list)
        for name, labels in tags.items():
            if pts[name]["state"] != "in_frame":
                continue
            checked += 1
            for label in labels:
                groups[label].append(name)
        for label, keys in groups.items():
            for a, b in combinations(sorted(keys), 2):
                p, q = pts[a], pts[b]
                ratio = max(p["depth_m"], q["depth_m"]) / min(
                    p["depth_m"], q["depth_m"]
                )
                if depth_ratio is not None and ratio > depth_ratio:
                    continue
                distance = math.dist(p["xy_px"], q["xy_px"])
                if distance > within:
                    continue
                pair = pairs.setdefault(
                    (a, b),
                    {
                        "names": [a, b],
                        "labels": sorted(set(tags[a]) & set(tags[b])),
                        "frames": set(),
                        "closest_px": math.inf,
                    },
                )
                pair["frames"].add(t)
                if distance < pair["closest_px"]:
                    pair.update(
                        frame=t,
                        closest_px=distance,
                        depth_ratio=ratio,
                        centers_px=[p["xy_px"], q["xy_px"]],
                    )
    hits = sorted(pairs.values(), key=lambda p: (p["closest_px"], p["names"]))
    for record in hits:
        record["matching_samples"] = len(record.pop("frames"))
    return {"visible_anchor_samples": checked, "pair_count": len(hits), "pairs": hits}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("track", help="projection.py input track")
    cli.add_argument("tags", help="JSON object of labels for each named anchor")
    cli.add_argument(
        "--within-px",
        type=float,
        required=True,
        help="distance between projected centers",
    )
    cli.add_argument("--max-depth-ratio", type=float)
    cli.add_argument("--limit", type=int, default=10, help="maximum pairs to show")
    cli.add_argument("--fail-on-hit", action="store_true")
    args = cli.parse_args()
    if args.limit < 1:
        cli.error("Choose a positive limit")
    try:
        _, frames = load(args.track)
        with open(args.tags, encoding="utf-8") as stream:
            tags = json.load(stream, object_pairs_hook=unique_keys)
        result = find(frames, tags, args.within_px, args.max_depth_ratio)
        result["pairs"] = result["pairs"][: args.limit]
        print(json.dumps(result, indent=2, allow_nan=False))
        return int(args.fail_on_hit and result["pair_count"] > 0)
    except (OSError, ValueError, OverflowError) as error:
        print(f"Repeat check failed. {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
