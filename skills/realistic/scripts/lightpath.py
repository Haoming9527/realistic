#!/usr/bin/env python3
"""Check direct light paths to the camera-visible part of a Blender surface."""

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path


def emitter_grid(lamp, size):
    """World positions for an equal-area grid cut to the actual lamp shape."""
    if size < 3 or size > 15 or size % 2 == 0:
        raise ValueError("Use an odd area grid width between 3 and 15")
    shape = lamp.data.shape
    width = lamp.data.size
    height = lamp.data.size_y if shape in {"RECTANGLE", "ELLIPSE"} else width
    axes = lamp.matrix_world.col
    u = axes[0].xyz * width
    v = axes[1].xyz * height
    if not u.cross(v).length_squared:
        raise ValueError("The area light needs a nonzero emitting area")
    center = lamp.matrix_world.translation
    coords = [(j + 0.5) / size - 0.5 for j in range(size)]
    return [
        center + x * u + y * v
        for x in coords
        for y in coords
        if shape not in {"DISK", "ELLIPSE"} or x * x + y * y < 0.25
    ]


def inspect(
    scene, graph, receiver, light, through=None, columns=96, region=None, *, area_grid=5
):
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
    if kind not in {"SUN", "POINT", "SPOT", "AREA"}:
        raise ValueError("Use a sun, point, spot or area light")
    if lamp.hide_render:
        raise ValueError("Light is hidden from rendering")
    # Blender lights shine along local -Z. Trace back toward the source.
    axis = lamp.matrix_world.col[2].xyz.normalized()
    if kind != "POINT" and not axis.length_squared:
        raise ValueError("The light's Z axis has zero length")
    center = lamp.matrix_world.translation
    sources = emitter_grid(lamp, area_grid) if kind == "AREA" else [center]
    cutoff = None
    if kind == "SPOT":
        cutoff = math.cos(lamp.data.spot_size / 2)
    if kind == "AREA":
        cutoff = max(0, math.cos(lamp.data.spread / 2))
    clear = re.compile(through, re.IGNORECASE) if through else None
    micron = 1e-6 / scene.unit_settings.scale_length
    counts = Counter()
    blockers = Counter()

    def blocker(name, point, normal, epsilon, source):
        origin = point + normal * epsilon
        direction = axis
        limit = math.inf
        if kind != "SUN":
            direction = source - origin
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
        facing = eligible = opened = 0
        normal = normal.normalized()
        for source in sources:
            direction = axis
            if kind != "SUN":
                direction = source - point
                if direction.length <= 2 * epsilon:
                    raise ValueError("Light sample coincides with a receiver sample")
                direction.normalize()
            if normal.dot(direction) <= 0:
                continue
            facing += 1
            if cutoff is not None and axis.dot(direction) < cutoff:
                continue
            eligible += 1
            obstacle = blocker(name, point, normal, epsilon, source)
            if obstacle is None:
                opened += 1
            else:
                blockers[obstacle] += 1
        if not facing:
            counts["backfacing"] += 1
        elif not eligible:
            counts["outside_cone"] += 1
        elif not opened:
            counts["blocked"] += 1
        else:
            counts["lit"] += 1
            counts["partial" if opened < len(sources) else "full"] += 1
        counts["eligible_rays"] += eligible
        counts["open_rays"] += opened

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
        "blocked": counts["blocked"],
        "full": counts["full"],
        "partial": counts["partial"],
        "source_samples": len(sources),
        "eligible_rays": counts["eligible_rays"],
        "open_rays": counts["open_rays"],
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
    parser.add_argument(
        "--area-grid",
        type=int,
        default=5,
        help="odd grid width from 3 to 15 for an area lamp",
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
            area_grid=args.area_grid,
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
