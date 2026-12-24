#!/usr/bin/env python3
"""Check direct light paths to the camera-visible part of a Blender surface."""

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path


def inspect(scene, graph, receiver, light, through=None, columns=96, region=None):
    """Classify each first-hit receiver sample by its path to one light."""
    if __package__:
        from . import sightline
    else:
        import sightline

    lamp = scene.objects.get(light)
    if lamp is None or lamp.type != "LIGHT":
        raise ValueError("Expected the exact name of a light object in this scene")
    lamp = lamp.evaluated_get(graph)
    kind = lamp.data.type
    if kind not in {"SUN", "POINT", "SPOT"}:
        raise ValueError("Use a sun, point or spot light")
    if lamp.hide_render:
        raise ValueError("Light is hidden from rendering")
    # Blender lights shine along local -Z. Trace back toward the source.
    axis = lamp.matrix_world.col[2].xyz.normalized()
    if kind != "POINT" and not axis.length_squared:
        raise ValueError("The light's Z axis has zero length")
    center = lamp.matrix_world.translation
    cutoff = math.cos(lamp.data.spot_size / 2) if kind == "SPOT" else None
    clear = re.compile(through, re.IGNORECASE) if through else None
    micron = 1e-6 / scene.unit_settings.scale_length
    counts = Counter()
    blockers = Counter()

    def blocker(name, point, normal, epsilon):
        origin = point + normal * epsilon
        direction = axis
        limit = math.inf
        if kind != "SUN":
            direction = center - origin
            limit = direction.length - epsilon
            direction.normalize()
        for _ in range(48):
            if limit <= 0:
                return None
            hit, pos, _, _, obj, _ = scene.ray_cast(
                graph, origin, direction, distance=limit
            )
            if not hit:
                return None
            # A different part of this same object can cast a real shadow.
            near_self = obj.name == name and (pos - point).length <= 4 * epsilon
            if (
                not near_self
                and not obj.hide_render
                and obj.visible_shadow
                and not (clear and clear.search(obj.name))
            ):
                return obj.name
            step = max(epsilon, pos.length * 1e-6)
            limit -= (pos - origin).length + step
            origin = pos + direction * step
        raise ValueError("Too many ignored intersections on one shadow ray")

    def sample(name, point, normal):
        # Keep the offset representable at single-precision world coordinates.
        epsilon = max(micron, point.length * 1e-6)
        direction = axis
        if kind != "SUN":
            direction = center - point
            if direction.length <= 2 * epsilon:
                raise ValueError("Light center coincides with a receiver sample")
            direction.normalize()
        if normal.dot(direction) <= 0:
            counts["backfacing"] += 1
        elif cutoff is not None and axis.dot(direction) < cutoff:
            counts["outside_cone"] += 1
        else:
            obstacle = blocker(name, point, normal.normalized(), epsilon)
            if obstacle is None:
                counts["lit"] += 1
            else:
                blockers[obstacle] += 1

    camera = sightline.inspect(
        scene,
        graph,
        receiver,
        through=through,
        columns=columns,
        region=region,
        on_subject=sample,
    )
    return {
        **{
            key: camera[key]
            for key in ("camera", "frame", "region", "grid", "rays", "main_surfaces")
        },
        "receiver": receiver,
        "receiver_hits": camera["direct_hits"],
        "light": lamp.name,
        "light_type": kind,
        "lit": counts["lit"],
        "backfacing": counts["backfacing"],
        "outside_cone": counts["outside_cone"],
        "blocked": sum(blockers.values()),
        "blockers": blockers.most_common(6),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receiver", required=True, help="object name regex")
    parser.add_argument("--light", required=True, help="exact light object name")
    parser.add_argument("--through", help="optically clear object name regex")
    parser.add_argument("--frame", type=int, help="defaults to the current frame")
    parser.add_argument("--columns", type=int, default=96)
    parser.add_argument(
        "--region",
        type=float,
        nargs=4,
        metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"),
        help="Normalized rectangle measured from the upper left",
    )
    parser.add_argument("--min-lit", type=int, default=1)
    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else None
    )
    if args.min_lit < 0:
        parser.error("Minimum lit count must be nonnegative")
    try:
        import bpy

        scene = bpy.context.scene
        if args.frame is not None:
            scene.frame_set(args.frame)
        result = inspect(
            scene,
            bpy.context.evaluated_depsgraph_get(),
            args.receiver,
            args.light,
            args.through,
            args.columns,
            args.region,
        )
    except (ImportError, ValueError, re.error) as error:
        parser.error(str(error))
    passed = result["lit"] >= args.min_lit
    print(json.dumps({**result, "passed": passed}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
