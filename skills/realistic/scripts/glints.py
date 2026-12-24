"""Check whether an ideal reflection in the active camera can see a Blender area light."""

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path


def inspect(scene, graph, surface, light, *, through=None, columns=64, region=None):
    """Trace to the actual emitter plane, even while glossy visibility is off."""
    if __package__:
        from . import sightline
    else:
        import sightline
    ob = scene.objects.get(light)
    if ob is None or ob.type != "LIGHT" or ob.data.type != "AREA":
        raise ValueError("Pass the exact object name of an area light")
    lamp = ob.evaluated_get(graph)
    data = lamp.data
    ellipse = data.shape in {"DISK", "ELLIPSE"}
    w = data.size * 0.5
    h = data.size_y * 0.5 if data.shape in {"RECTANGLE", "ELLIPSE"} else w
    if min(w, h) <= 0:
        raise ValueError("The emitter needs a positive width and height")
    local = lamp.matrix_world.inverted()
    inverse = local.to_3x3()
    axis = lamp.matrix_world.col[2].xyz.normalized()
    cosine = math.cos(data.spread * 0.5)
    counts = Counter()
    blockers = Counter()
    aligned_surfaces = Counter()
    nearest = None

    def obstruction(point, ray, length, trace):
        step = max(1e-6 / scene.unit_settings.scale_length, point.length * 1e-6)
        return trace(point + ray * step, ray, length - 2 * step, "visible_glossy")

    def probe(name, point, ray, trace):
        nonlocal nearest
        p = local @ point
        d = inverse @ ray
        if p.z >= 0 or d.z <= 0:
            return
        length = -p.z / d.z
        hit = p + d * length
        x, y = abs(hit.x / w), abs(hit.y / h)
        if max(x, y) > 1 or (ellipse and x * x + y * y > 1):
            if not counts["aligned"] and axis.dot(ray) >= cosine:
                # Intersect the infinite lamp plane. A lateral move preserves
                # the emitter's normal and the ray's angle to its beam.
                center = point + ray * length
                offset = center - lamp.matrix_world.translation
                if nearest is None or offset.length < nearest[0]:
                    nearest = (offset.length, center, name, point, ray, length, trace)
            return
        if axis.dot(ray) < cosine:
            counts["outside_spread"] += 1
            return
        counts["aligned"] += 1
        obstacle = obstruction(point, ray, length, trace)
        if obstacle:
            blockers[obstacle[0]] += 1
        else:
            aligned_surfaces[name] += 1

    view = sightline.inspect(
        scene,
        graph,
        surface,
        columns=columns,
        region=region,
        through=through,
        on_reflection=probe,
    )
    open_count = sum(aligned_surfaces.values())
    powered = data.energy > 0 and any(c > 0 for c in data.color)
    enabled = powered and lamp.visible_glossy and not lamp.hide_render
    guidance = []
    placement = None
    if not lamp.visible_glossy:
        guidance.append(
            f"{light} is hidden from glossy rays. Check the reason for this exclusion before changing the surface."
        )
    if lamp.hide_render:
        guidance.append(f"{light} is hidden from the render.")
    if not powered:
        guidance.append(f"{light} has zero power or black color.")
    if not view["direct_hits"]:
        guidance.append(
            "Find the surface in the camera first. Check framing, occlusion and grid density."
        )
    elif not counts["aligned"]:
        if nearest is not None:
            distance, center, name, point, ray, length, trace = nearest
            obstacle = obstruction(point, ray, length, trace)
            placement = {
                "surface": name,
                "reflection_point_world": list(point),
                "center_world": list(center),
                "travel_m": distance * scene.unit_settings.scale_length,
                "blocker": obstacle[0] if obstacle else None,
            }
            if obstacle:
                guidance.append(
                    f"{obstacle[0]} would block the nearest candidate. Check the sightline before moving the lamp."
                )
            else:
                guidance.append(
                    "If the fixture is movable, try center_world at its current orientation. Confirm the new footprint and shadows."
                )
        elif counts["outside_spread"]:
            guidance.append(
                "The reflection crosses the emitter outside its spread. Check the beam and its aim."
            )
        else:
            guidance.append(
                "No reflected sample hits the front of the emitter. Check the angle, surface normal and size of the sampled region."
            )
    elif not open_count:
        guidance.append(
            f"{blockers.most_common(1)[0][0]} blocks the most aligned paths. Check the first obstruction from the surface toward the lamp."
        )
    link = getattr(getattr(lamp, "light_linking", None), "receiver_collection", None)
    if link is not None:
        guidance.append(
            f"Confirm which receivers are included in {link.name}. This test does not evaluate light linking."
        )
    return {
        "camera": view["camera"],
        "frame": view["frame"],
        "grid": view["grid"],
        "region": view["region"],
        "light": lamp.name,
        "shape": data.shape,
        "surface_hits": view["direct_hits"],
        "aligned": counts["aligned"],
        "outside_spread": counts["outside_spread"],
        "open_paths": open_count,
        "placement": placement,
        "surfaces": aligned_surfaces.most_common(6),
        "blockers": blockers.most_common(6),
        "visible_glossy": lamp.visible_glossy,
        "enabled": enabled,
        "ready": enabled and open_count > 0,
        "next_steps": guidance,
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--surface", required=True, help="object name regex for the reflecting surface"
    )
    cli.add_argument("--light", required=True, help="exact area light object name")
    cli.add_argument("--through", help="optically clear object name regex")
    cli.add_argument("--frame", type=int)
    cli.add_argument("--columns", type=int, default=64)
    cli.add_argument(
        "--region", type=float, nargs=4, metavar=("LEFT", "TOP", "RIGHT", "BOTTOM")
    )
    args = vars(
        cli.parse_args(
            sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else None
        )
    )
    frame = args.pop("frame")
    try:
        import bpy

        s = bpy.context.scene
        if frame is not None:
            s.frame_set(frame)
        result = inspect(s, bpy.context.evaluated_depsgraph_get(), **args)
    except (ImportError, re.error, ValueError) as exc:
        cli.error(str(exc))
    print(json.dumps(result, indent=2))
    if not result["ready"]:
        raise SystemExit(1)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
