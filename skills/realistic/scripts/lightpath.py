#!/usr/bin/env python3
"""Check direct light paths to the camera-visible part of a Blender surface."""

import argparse
import json
import math
import re
import struct
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

DEFAULT_PAIR_RADIUS = 64


def check_pair_radius(image, radius):
    if radius is None:
        return DEFAULT_PAIR_RADIUS
    if image is None:
        raise ValueError("--pair-radius needs --image")
    if not isinstance(radius, int) or radius < 1:
        raise ValueError("Use a positive pixel radius")
    return radius


def read_still(path, render):
    """Decode a local, full-frame PNG without scaling or changing its orientation."""
    width = max(1, render.resolution_x * render.resolution_percentage // 100)
    height = max(1, render.resolution_y * render.resolution_percentage // 100)
    area = width * height
    path = Path(path)
    if not path.is_file():
        raise ValueError("Expected an existing local PNG still")
    with path.open("rb", buffering=0) as stream:
        header = stream.read(25)
        if len(header) != 25 or not header.startswith(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR"):
            raise ValueError("Expected a PNG still")
        if struct.unpack_from(">II", header, 16) != (width, height):
            raise ValueError(
                f"Expected a {width}x{height} PNG matching the render dimensions"
            )
        if area > 64_000_000:
            raise ValueError("Use a PNG of at most 64 megapixels")
        deep = header[24] == 16
        pixel = struct.Struct(">4H" if deep else "4B")
        stream.seek(0)
        # Feed a single file descriptor so paths cannot denote protocols or sequences.
        command = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-noautorotate"]
        # FFmpeg checks an aligned work buffer (e.g. 1088 columns for a
        # 1080-wide PNG). Keep the exact header and decoded byte checks.
        padded_area = ((width + 63) // 64) * 64 * height
        command += ["-err_detect", "crccheck+explode", "-max_pixels", str(padded_area)]
        command += ["-f", "png_pipe", "-i", "pipe:0"]
        command += ["-frames:v", "1", "-pix_fmt", "rgba64be" if deep else "rgba"]
        command += ["-f", "rawvideo", "pipe:1"]
        decoded = subprocess.run(
            command, stdin=stream, capture_output=True, timeout=30, check=False
        )
    if decoded.returncode or decoded.stderr or len(decoded.stdout) != area * pixel.size:
        raise ValueError("Could not decode the full PNG with ffmpeg")

    def luma(x, y):
        r, g, b, a = pixel.unpack_from(decoded.stdout, (y * width + x) * pixel.size)
        if a != (65535 if deep else 255):
            raise ValueError(
                "Flatten transparent receiver pixels before measuring contrast"
            )
        return (2126 * r + 7152 * g + 722 * b) / (10000 * (257 if deep else 1))

    return width, height, luma


def surface_key(obj, point):
    """Resolve the evaluated face material only on multi-material receivers."""
    slots = obj.material_slots
    if len(slots) <= 1:
        return obj.name, obj.active_material
    if obj.type != "MESH":
        return None
    hit, _, _, face = obj.closest_point_on_mesh(
        obj.matrix_world.inverted_safe() @ point
    )
    if hit and 0 <= face < len(obj.data.polygons):
        slot = obj.data.polygons[face].material_index
        if 0 <= slot < len(slots):
            return obj.name, slots[slot].material
    return None


def pixel_center(still, camera, cell):
    """Map a sample from a normalized camera region to the full display."""
    width, height, _ = still
    columns, rows = camera["grid"]
    left, top, right, bottom = camera["region"]
    col, row = cell
    x = int(width * (left + (col + 0.5) * (right - left) / columns))
    y = int(height * (top + (row + 0.5) * (bottom - top) / rows))
    return min(width - 1, x), min(height - 1, y)


def paired_contrast(
    still,
    camera,
    samples,
    controls,
    radius,
    *,
    sample_label,
    control_label,
    control_first=False,
):
    """Compare each sample to its nearest control on the same object and material."""
    from mathutils.kdtree import KDTree

    _, _, luma = still

    def pixel(cell):
        return (*pixel_center(still, camera, cell), 0)

    deltas = []
    for surface, cells in samples.items():
        nearby = controls.get(surface)
        if not nearby:
            continue
        tree = KDTree(len(nearby))
        for index, cell in enumerate(nearby):
            tree.insert(pixel(cell), index)
        tree.balance()
        for sample in map(pixel, cells):
            control, _, distance = tree.find(sample)
            if 0 < distance <= radius:
                a = luma(*sample[:2])
                b = luma(int(control.x), int(control.y))
                deltas.append(b - a if control_first else a - b)
    first, second = (
        (control_label, sample_label)
        if control_first
        else (sample_label, control_label)
    )
    report = {
        "pair_radius_px": radius,
        "pairs": len(deltas),
        "units": f"{first} minus {second}, display luma (0-255)",
        "median": None,
        "p10": None,
        "p90": None,
    }
    if not deltas:
        if not samples or not controls:
            missing = control_label if samples else sample_label
            report["note"] = f"No usable {missing} samples."
        elif samples.keys().isdisjoint(controls):
            report["note"] = (
                "Targets and controls fall on different objects or materials."
            )
        else:
            report["note"] = "No distinct target and control pixels within the radius."
        return report
    deltas.sort()
    report["median"] = round(median(deltas), 4)
    for p in (10, 90):
        report[f"p{p}"] = round(deltas[math.ceil(p * len(deltas) / 100) - 1], 4)
    return report


def shadow_contrast(still, camera, blocked, full, radius):
    """Pair each shadow sample with its nearest fully lit control in image space."""
    return paired_contrast(
        still,
        camera,
        blocked,
        full,
        radius,
        sample_label="shadow",
        control_label="lit",
        control_first=True,
    )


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


def sun_directions(axis, angle, size):
    """Map a disk grid to equal solid angles around the direction to a Sun."""
    if not isinstance(size, int) or not 1 <= size <= 15 or size % 2 == 0:
        raise ValueError("Use an odd sun grid width between 1 and 15")
    if size == 1 or angle == 0:
        return [axis]
    if not 0 < angle <= math.tau + 1e-6:
        raise ValueError("Invalid Sun angle")
    u = axis.orthogonal().normalized()
    v = axis.cross(u).normalized()
    # Blender's angle is the full angular diameter. For radius r on
    # the unit disk, 1 - cos(theta) = r² * (1 - cos(angle / 2)).
    cap = 2 * math.sin(angle / 4) ** 2
    coords = [(2 * j + 1 - size) / size for j in range(size)]
    directions = []
    for x in coords:
        for y in coords:
            radius2 = x * x + y * y
            if radius2 >= 1:
                continue
            h = cap * radius2
            tangent = (x * u + y * v) * math.sqrt(cap * (2 - h))
            directions.append((axis * (1 - h) + tangent).normalized())
    return directions


def inspect(
    scene,
    graph,
    receiver,
    light,
    through=None,
    columns=96,
    region=None,
    *,
    area_grid=5,
    sun_grid=1,
    image=None,
    pair_radius=None,
):
    """Classify each first-hit receiver sample by its path to one light."""
    if __package__:
        from . import sightline
    else:
        import sightline

    pair_radius = check_pair_radius(image, pair_radius)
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
    if kind != "SUN" and sun_grid != 1:
        raise ValueError("--sun-grid needs a Sun light")
    if kind == "AREA":
        sources = emitter_grid(lamp, area_grid)
    elif kind == "SUN":
        sources = sun_directions(axis, lamp.data.angle, sun_grid)
    else:
        sources = [center]
    cutoff = None
    if kind == "SPOT":
        cutoff = math.cos(lamp.data.spot_size / 2)
    if kind == "AREA":
        cutoff = max(0, math.cos(lamp.data.spread / 2))
    clear = re.compile(through, re.IGNORECASE) if through else None
    micron = 1e-6 / scene.unit_settings.scale_length
    counts = Counter()
    blockers = Counter()
    still = read_still(image, scene.render) if image is not None else None
    blocked, full = defaultdict(list), defaultdict(list)
    cell = None

    def remember(col, row):
        nonlocal cell
        cell = col, row

    def blocker(name, point, normal, epsilon, source):
        origin = point + normal * epsilon
        direction = source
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
            direction = source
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
        if still and eligible == len(sources) and opened in (0, eligible):
            key = surface_key(scene.objects[name].evaluated_get(graph), point)
            if key is not None:
                (full if opened else blocked)[key].append(cell)

    camera = sightline.inspect(
        scene,
        graph,
        receiver,
        through=through,
        columns=columns,
        region=region,
        on_subject=sample,
        on_subject_cell=remember if still else None,
    )
    result = {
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
    if kind == "SUN" and sun_grid > 1:
        result["sun_diameter_degrees"] = math.degrees(lamp.data.angle)
    if still:
        result["shadow_contrast"] = shadow_contrast(
            still, camera, blocked, full, pair_radius
        )
    return result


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
    parser.add_argument(
        "--sun-grid",
        type=int,
        default=1,
        help="odd grid width from 1 to 15 across the Sun's angle (default center only)",
    )
    parser.add_argument("--min-lit", type=int, default=1)
    parser.add_argument(
        "--image",
        metavar="PNG",
        help="measure lit minus shadow display luma in an existing full-frame PNG aligned with this camera and frame",
    )
    parser.add_argument(
        "--pair-radius",
        type=int,
        metavar="PX",
        help=f"maximum distance to a fully lit sample in image pixels (default {DEFAULT_PAIR_RADIUS}, requires --image)",
    )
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
            sun_grid=args.sun_grid,
            image=args.image,
            pair_radius=args.pair_radius,
        )
    except (
        ImportError,
        OSError,
        ValueError,
        re.error,
        subprocess.TimeoutExpired,
    ) as error:
        parser.error(str(error))
    passed = result["lit"] >= args.min_lit
    print(json.dumps({**result, "passed": passed}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
