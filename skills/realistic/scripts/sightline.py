#!/usr/bin/env python3
"""Count geometric sightlines from a Blender camera, directly and in reflection."""

import argparse
import json
import math
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median


def joint_window(scene, camera, point, size):
    """Center a pixel grid on a proposed contact, without moving the lens."""
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    if len(point) != 3 or not all(math.isfinite(x) for x in point):
        raise ValueError("Use three finite world coordinates for --joint")
    u, v, depth = world_to_camera_view(scene, camera, Vector(point))
    if not camera.data.clip_start <= depth <= camera.data.clip_end:
        raise ValueError("Joint is behind the camera or outside its clipping range")
    if not (0 <= u <= 1 and 0 <= v <= 1):
        raise ValueError("Joint is outside the frame. Check its world coordinates.")
    render = scene.render
    w = max(1, render.resolution_x * render.resolution_percentage // 100)
    h = max(1, render.resolution_y * render.resolution_percentage // 100)
    x, y = u * w, (1 - v) * h
    left, top = round(x - size / 2), round(y - size / 2)
    right, bottom = min(w, left + size), min(h, top + size)
    left, top = max(0, left), max(0, top)
    return (
        (left / w, top / h, right / w, bottom / h),
        right - left,
        bottom - top,
        {
            "world": list(point),
            "center_px": [x, y],
            "clipped": size > min(right - left, bottom - top),
        },
    )


def joint_surface(scene, graph, names, joint, visible):
    """Find a nearby point on the evaluated mesh and report its visibility in the patch."""
    from mathutils import Vector

    target = Vector(joint)
    best = None
    for name in sorted(names):
        obj = scene.objects[name].evaluated_get(graph)
        if obj.type != "MESH" or obj.hide_render or not obj.data.polygons:
            continue
        matrix = obj.matrix_world
        try:
            local = matrix.inverted() @ target
        except ValueError:
            continue
        found, position, _, _ = obj.closest_point_on_mesh(local)
        if not found:
            continue
        world = matrix @ position
        distance = (target - world).length
        if best is None or distance < best["offset_bu"]:
            best = {
                "object": name,
                "point": list(world),
                "offset_bu": distance,
                "visible_samples": visible[name],
            }
    if best is None:
        raise ValueError("Each side of --joint needs an evaluable, render-enabled mesh")
    best["others_in_view"] = [
        [name, count]
        for name, count in visible.most_common()
        if name in names and name != best["object"]
    ][:6]
    return best


def boundary(camera, cells, neighbor, still=None):
    """Compare adjacent AA|BB samples with the two same-side steps."""
    if __package__:
        from . import lightpath
    else:
        import lightpath

    contacts = 0
    spans = 0
    gaps, inside, outside, excess = [], [], [], []
    for x, y in cells:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in neighbor:
                continue
            contacts += 1
            if (x - dx, y - dy) not in cells or (
                x + 2 * dx,
                y + 2 * dy,
            ) not in neighbor:
                continue
            spans += 1
            if still is None:
                continue
            points = [
                lightpath.pixel_center(still, camera, (x + k * dx, y + k * dy))
                for k in (-1, 0, 1, 2)
            ]
            if len(set(points)) != 4:
                continue
            a, b, c, d = (still[2](*p) for p in points)
            gaps.append(abs(b - c))
            inside.append(abs(a - b))
            outside.append(abs(c - d))
            excess.append(gaps[-1] - (inside[-1] + outside[-1]) / 2)

    result = {"neighbor_hits": len(neighbor), "contacts": contacts, "spans": spans}
    if not contacts:
        result["note"] = (
            "No selected surfaces meet on this grid. Check the view and obstacles."
        )
    elif not spans:
        result["note"] = (
            "Need two cells on each side. Inspect narrow strips at finer spacing."
        )
    if still is None:
        return result
    if spans and not gaps:
        result["note"] = "Grid too fine for four distinct pixels. Use fewer columns."

    def summary(values):
        return round(median(values), 4) if values else None

    result.update(
        measured=len(gaps),
        units="Median absolute display luma steps (0-255). Excess is signed.",
        across=summary(gaps),
        within_subject=summary(inside),
        within_neighbor=summary(outside),
        excess=summary(excess),
        limits="Image adjacency only. Texture, color, blur and lighting affect visibility.",
    )
    return result


def inspect(
    scene,
    graph,
    subject,
    reflector=None,
    through=None,
    columns=96,
    region=None,
    on_subject=None,
    trace_blockers=False,
    on_reflection=None,
    on_subject_cell=None,
    *,
    image=None,
    pair_radius=None,
    beside=None,
    joint=None,
):
    """Trace a sparse grid and optionally check reflections or a visible boundary."""
    if not 8 <= columns <= 512:
        raise ValueError("Use 8 to 512 columns")
    if joint is not None and (region is not None or not beside):
        raise ValueError("--joint needs --beside and replaces --region")
    if region is None:
        region = (0.0, 0.0, 1.0, 1.0)
    u0, v0, u1, v1 = region
    if not (0 <= u0 < u1 <= 1 and 0 <= v0 < v1 <= 1):
        raise ValueError(
            "Expected a nonempty normalized rectangle, left top right bottom"
        )
    camera = scene.camera
    if camera is None:
        raise ValueError("Select the active camera")
    camera = camera.evaluated_get(graph)
    data = camera.data
    if data.type not in ("PERSP", "ORTHO") or scene.render.use_border:
        raise ValueError("Requires an uncropped perspective or orthographic camera")
    patterns = {}
    for label, pattern in (
        ("subject", subject),
        ("reflector", reflector),
        ("beside", beside),
        ("through", through),
    ):
        if pattern is None:
            continue
        if not pattern.strip():
            raise ValueError(f"Empty selector for {label}")
        exp = re.compile(pattern, re.IGNORECASE)
        matched = {ob.name for ob in scene.objects if exp.search(ob.name)}
        if not matched:
            raise ValueError(f"No matching {label} objects")
        if any(matched & group for group in patterns.values()):
            raise ValueError("Selectors overlap")
        patterns[label] = matched
    render = scene.render
    if joint is not None:
        selected = patterns["subject"] | patterns["beside"]
        if any(
            item.is_instance and item.object.name in selected
            for item in graph.object_instances
        ):
            raise ValueError(
                "Use uninstanced meshes for --joint to identify each occurrence"
            )
        region, columns, rows, contact = joint_window(scene, camera, joint, columns)
        u0, v0, u1, v1 = region
    else:
        aspect = (
            render.resolution_x
            * render.pixel_aspect_x
            / (render.resolution_y * render.pixel_aspect_y)
        )
        cell_rows = columns * (v1 - v0) / (aspect * (u1 - u0))
        if cell_rows > 500000:
            raise ValueError("Region too narrow for that grid")
        rows = max(1, round(cell_rows))
    if rows * columns > 500000:
        raise ValueError("Choose fewer columns")
    still = None
    if image is not None or pair_radius is not None:
        if __package__:
            from . import lightpath
        else:
            import lightpath

        if pair_radius is not None and reflector is None and beside is not None:
            raise ValueError("--pair-radius needs --reflector")
        pair_radius = lightpath.check_pair_radius(image, pair_radius)
        if reflector is None and beside is None:
            raise ValueError("--image needs --reflector or --beside")
        still = lightpath.read_still(image, render)
        samples, controls = defaultdict(list), defaultdict(list)
    rotation = camera.matrix_world.to_quaternion()
    eye = camera.matrix_world.translation
    frame = data.view_frame(scene=scene)
    xs, ys, _ = zip(*frame)
    left, right = min(xs), max(xs)
    bottom, top = min(ys), max(ys)
    left, right = left + u0 * (right - left), left + u1 * (right - left)
    top, bottom = top - v0 * (top - bottom), top - v1 * (top - bottom)
    epsilon = max(1.0e-6, data.clip_start * 0.0001)
    targets = patterns["subject"]
    if beside is not None:
        neighbors = patterns["beside"]
        cells, adjacent = set(), set()
    mirrors = patterns.get("reflector", set())
    ignore = patterns.get("through", set())
    primary = Counter()
    secondary = Counter()
    blockers = Counter()
    direct_uv = []
    reflected_uv = []
    unresolved = 0

    def first(origin, direction, limit, kind, find_target=False):
        nonlocal unresolved
        for _ in range(48):
            if limit <= epsilon:
                return None
            hit, point, normal, _, obj, _ = scene.ray_cast(
                graph, origin, direction, distance=limit
            )
            if not hit:
                return None
            if (
                not obj.hide_render
                and getattr(obj, kind, True)
                and obj.name not in ignore
                and (not find_target or obj.name in targets)
            ):
                return obj.name, point, normal
            limit -= (point - origin).length + epsilon
            origin = point + direction * epsilon
        if find_target:
            unresolved += 1
            return None
        raise ValueError("Too many ignored intersections on one ray")

    for i in range(rows):
        y = top - (top - bottom) * (i + 0.5) / rows
        for j in range(columns):
            x = left + (right - left) * (j + 0.5) / columns
            ray = frame[0].copy()
            ray.x = x
            ray.y = y
            if data.type == "PERSP":
                ray.normalize()
                fac = 1 / abs(ray.z)
                origin = eye
            else:
                fac = 1.0
                ray.z = 0.0
                origin = eye + rotation @ ray
                ray.xyz = (0.0, 0.0, -1.0)
            direction = rotation @ ray
            start = origin + direction * (fac * data.clip_start)
            hit = first(
                start,
                direction,
                fac * (data.clip_end - data.clip_start),
                "visible_camera",
            )
            if hit is None:
                continue
            name, point, normal = hit
            primary[name] += 1
            if beside is not None:
                if name in neighbors:
                    adjacent.add((j, i))
                elif name in targets:
                    cells.add((j, i))
            if name in targets:
                direct_uv.append(
                    (
                        u0 + (j + 0.5) * (u1 - u0) / columns,
                        v0 + (i + 0.5) * (v1 - v0) / rows,
                    )
                )
                if on_subject_cell is not None:
                    on_subject_cell(j, i)
                if on_subject is not None:
                    on_subject(name, point, normal)
                if on_reflection is not None:
                    bounce = direction.reflect(normal.normalized())
                    on_reflection(name, point, bounce, first)
            elif trace_blockers:
                # Count the foreground only if this same line reaches the
                # subject behind it, within the camera's far clip plane.
                step = max(epsilon, point.length * 1e-6)
                remaining = fac * data.clip_end - (point - origin).length - step
                if (
                    first(
                        point + direction * step,
                        direction,
                        remaining,
                        "visible_camera",
                        find_target=True,
                    )
                    is not None
                ):
                    blockers[name] += 1
            if name in mirrors:
                bounce = direction.reflect(normal.normalized())
                follow = first(
                    point + bounce * epsilon, bounce, 1.0e9, "visible_glossy"
                )
                sees_subject = follow is not None and follow[0] in targets
                if follow is not None:
                    secondary[follow[0]] += 1
                if sees_subject:
                    reflected_uv.append(
                        (
                            u0 + (j + 0.5) * (u1 - u0) / columns,
                            v0 + (i + 0.5) * (v1 - v0) / rows,
                        )
                    )
                if image is not None:
                    key = lightpath.surface_key(
                        scene.objects[name].evaluated_get(graph), point
                    )
                    if key is not None:
                        (samples if sees_subject else controls)[key].append((j, i))
    direct = sum(primary[key] for key in targets)
    via = sum(primary[key] for key in mirrors)
    reflected = sum(secondary[key] for key in targets)

    def bounds(samples):
        if not samples:
            return None
        u, v = zip(*samples)
        return [min(u), min(v), max(u), max(v)]

    result = {
        "camera": camera.name,
        "frame": scene.frame_current,
        "region": list(region),
        "reflected_sample_bounds": bounds(reflected_uv),
        "direct_sample_bounds": bounds(direct_uv),
        **(
            {
                "subject_blockers": blockers.most_common(6),
                "blocked_subject_hits": sum(blockers.values()),
                "unresolved_rays": unresolved,
            }
            if trace_blockers
            else {}
        ),
        "grid": [columns, rows],
        "rays": columns * rows,
        "direct_hits": direct,
        "reflector_hits": via,
        "reflected_subject_hits": reflected,
        "main_surfaces": primary.most_common(6),
        "in_reflection": secondary.most_common(6),
    }
    if beside is not None:
        result["boundary"] = boundary(result, cells, adjacent, still)
    if joint is not None:
        contact["subject"] = joint_surface(scene, graph, targets, joint, primary)
        contact["support"] = joint_surface(scene, graph, neighbors, joint, primary)
        contact["limits"] = (
            "Offsets run from the chosen point to each mesh in Blender units. "
            "Local closest points give upper bounds under nonuniform scaling. "
            "Visible samples count each named object inside the crop, not the exact point. "
            "These checks cannot certify a joint or a visible attachment."
        )
        result["joint"] = contact
    if image is not None and reflector is not None:
        result["reflection_contrast"] = lightpath.paired_contrast(
            still,
            result,
            samples,
            controls,
            pair_radius,
            sample_label="reflected subject",
            control_label="nearby control",
        )
        result["reflection_contrast"]["limits"] = (
            "An ideal reflection selects the pixels. Surface texture, other light "
            "and blur also affect their displayed luma."
        )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--subject", required=True, help="regular expression for object names"
    )
    parser.add_argument("--reflector")
    parser.add_argument(
        "--beside", help="trace where the subject meets these objects in the image"
    )
    parser.add_argument(
        "--joint",
        type=float,
        nargs=3,
        metavar=("X", "Y", "Z"),
        help="with --beside, center a --columns pixel square on a world-space contact",
    )
    parser.add_argument("--through", help="treat these names as optically clear")
    parser.add_argument("--frame", type=int, help="defaults to the current frame")
    parser.add_argument(
        "--image",
        metavar="PNG",
        help="measure an aligned full-frame PNG (requires --reflector or --beside)",
    )
    parser.add_argument(
        "--pair-radius",
        type=int,
        metavar="PX",
        help="maximum distance to a control on the same reflector in pixels (requires --image)",
    )
    parser.add_argument("--columns", type=int, default=96)
    parser.add_argument(
        "--region",
        type=float,
        nargs=4,
        metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"),
        help="Normalized rectangle from the upper left. Sample the grid inside it.",
    )
    parser.add_argument("--min-direct", type=int, default=1)
    parser.add_argument("--min-reflected", type=int)
    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else None
    )
    if args.min_reflected is not None and not args.reflector:
        parser.error("--min-reflected needs --reflector")
    if args.min_direct < 0 or (
        args.min_reflected is not None and args.min_reflected < 0
    ):
        parser.error("Counts must be nonnegative")
    try:
        import bpy

        scene = bpy.context.scene
        if args.frame is not None:
            scene.frame_set(args.frame)
        result = inspect(
            scene,
            bpy.context.evaluated_depsgraph_get(),
            args.subject,
            args.reflector,
            args.through,
            args.columns,
            args.region,
            image=args.image,
            pair_radius=args.pair_radius,
            beside=args.beside,
            joint=args.joint,
        )
        minimum = (
            args.min_reflected
            if args.min_reflected is not None
            else int(bool(args.reflector))
        )
        passed = (
            result["direct_hits"] >= args.min_direct
            and result["reflected_subject_hits"] >= minimum
        )
        print(json.dumps({**result, "passed": passed}, indent=2))
        if not passed:
            raise SystemExit(1)
    except (
        ImportError,
        OSError,
        ValueError,
        re.error,
        subprocess.TimeoutExpired,
    ) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
