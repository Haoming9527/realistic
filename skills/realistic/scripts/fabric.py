#!/usr/bin/env python3
"""Measure principal cloth stretch, compression and pin drift from JSON or Blender."""

import argparse
import json
import math
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def points(values, count, label):
    require(
        isinstance(values, (list, tuple))
        and len(values) == count
        and all(len(p) == 3 and all(map(number, p)) for p in values),
        f"{label} must contain {count} finite XYZ triples",
    )
    return values


def triangle(face, size):
    return (
        isinstance(face, (list, tuple))
        and len(face) == 3
        and all(type(k) is int and 0 <= k < size for k in face)
        and len(set(face)) == 3
    )


def metric(coords, face, label):
    """Two edges in an orthonormal basis on their own triangle plane."""
    a, b, c = (coords[i] for i in face)
    length = math.dist(a, b)
    scale = max(length, math.dist(a, c), math.dist(b, c))
    require(length > 0 and math.isfinite(scale), f"Invalid edge at {label}")
    x, y, z = ((b[i] - a[i]) / length for i in range(3))
    u, v, w = (c[i] - a[i] for i in range(3))
    along = x * u + y * v + z * w
    height = math.hypot(y * w - z * v, z * u - x * w, x * v - y * u)
    require(
        (length / scale) * (height / scale) > 1e-12, f"Collapsed triangle at {label}"
    )
    return length, along, height


def stretches(rest, sample):
    # The local deformation is sample @ inverse(rest), a triangular 2x2 matrix.
    a = sample[0] / rest[0]
    b = (sample[1] - a * rest[1]) / rest[2]
    d = sample[2] / rest[2]
    large = (math.hypot(a + d, b) + math.hypot(a - d, b)) / 2
    require(0 < large < math.inf, "Invalid deformation")
    small = min(a, d) * (max(a, d) / large)
    require(small > 0, "Collapsed deformation")
    return large, small


def measure(rest, triangles, samples, pins=()):
    """Use fixed zero-based indices. Samples may be a streaming iterable."""
    size = len(rest)
    points(rest, size, "Rest mesh")
    require(size >= 3 and triangles, "Supply a triangulated rest mesh")
    require(
        isinstance(pins, (list, tuple))
        and all(type(p) is int and 0 <= p < size for p in pins)
        and len(set(pins)) == len(pins),
        "Invalid pin indices",
    )
    seen, edges, basis = set(), {}, []
    for i, face in enumerate(triangles):
        require(triangle(face, size), f"Invalid triangle {i}")
        key = tuple(sorted(face))
        require(key not in seen, f"Duplicate triangle {i}")
        seen.add(key)
        for a, b in ((0, 1), (1, 2), (0, 2)):
            edge = key[a], key[b]
            edges[edge] = edges.get(edge, 0) + 1
            require(edges[edge] <= 2, f"Nonmanifold edge {edge}")
        basis.append(metric(rest, face, f"rest triangle {i}"))

    worst = {}
    frames = set()
    fixed = [rest[i] for i in pins]
    for sample in samples:
        frame = sample["frame"]
        require(
            number(frame) and frame not in frames, "Use distinct finite frame numbers"
        )
        frames.add(frame)
        if "triangles" in sample:
            require(
                sample["triangles"] == triangles
                and all(triangle(t, size) for t in sample["triangles"]),
                f"Topology changed at frame {frame}",
            )
        coords = points(sample["vertices"], size, f"Frame {frame}")
        for i, face in enumerate(triangles):
            large, small = stretches(
                basis[i], metric(coords, face, f"frame {frame}, triangle {i}")
            )
            for key, ratio in (
                ("stretch_pct", large - 1),
                ("compression_pct", 1 - small),
            ):
                value = 100 * ratio if ratio > 1e-12 else 0.0
                if key not in worst or value > worst[key]["value"]:
                    worst[key] = {
                        "value": value,
                        "frame": frame,
                        "triangle": i,
                        "indices": face,
                    }
        targets = points(sample.get("pin_targets", fixed), len(pins), "Pin targets")
        for i, target in zip(pins, targets):
            value = math.dist(coords[i], target)
            if "pin_drift" not in worst or value > worst["pin_drift"]["value"]:
                worst["pin_drift"] = {"value": value, "frame": frame, "vertex": i}
    require(frames, "Supply at least one sample")
    return {
        "vertices": size,
        "triangles": len(triangles),
        "samples": len(frames),
        "pins": len(pins),
        **worst,
    }


def blender(args):
    import bpy
    from mathutils import Vector

    scene = bpy.context.scene
    obj = scene.objects.get(args.object)
    require(obj and obj.type == "MESH", "Choose a mesh in the active scene")
    require(args.frames and number(args.rest_frame), "Supply --rest-frame and --frames")
    anchor = scene.objects.get(args.anchor) if args.anchor else None
    if args.anchor:
        require(anchor and args.pin_group, "Choose an existing anchor and a pin group")
    original = scene.frame_current, scene.frame_subframe

    def at(frame):
        require(number(frame), "Invalid frame")
        whole = math.floor(frame)
        scene.frame_set(whole, subframe=frame - whole)
        require(
            abs(scene.frame_current + scene.frame_subframe - frame) < 1e-5,
            f"Could not evaluate frame {frame}",
        )
        graph = bpy.context.evaluated_depsgraph_get()
        evaluated = obj.evaluated_get(graph)
        mesh = evaluated.data
        matrix = evaluated.matrix_world
        xyz = [tuple(matrix @ v.co) for v in mesh.vertices]
        faces = [tuple(p.vertices) for p in mesh.polygons]
        mount = anchor.evaluated_get(graph).matrix_world.copy() if anchor else None
        return xyz, faces, mesh, mount

    try:
        rest, faces, mesh, mount = at(args.rest_frame)
        mesh.calc_loop_triangles()
        triangles = [tuple(t.vertices) for t in mesh.loop_triangles]
        pins = []
        if args.pin_group:
            group = obj.vertex_groups.get(args.pin_group)
            require(group, "Unknown pin group")
            pins = [
                v.index
                for v in mesh.vertices
                if any(g.group == group.index and g.weight == 1 for g in v.groups)
            ]
            require(pins, "Pin group has no fully weighted vertices")
        if anchor:
            inverse = mount.inverted()
            local = [inverse @ Vector(rest[i]) for i in pins]

        def samples():
            for frame in args.frames:
                xyz, current, _, transform = at(frame)
                require(faces == current, f"Topology changed at frame {frame}")
                sample = {"frame": frame, "vertices": xyz}
                if anchor:
                    sample["pin_targets"] = [tuple(transform @ p) for p in local]
                yield sample

        return measure(rest, triangles, samples(), pins)
    finally:
        scene.frame_set(original[0], subframe=original[1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("mesh", nargs="?", help="JSON mesh path")
    source.add_argument("--object", help="Blender mesh name")
    parser.add_argument("--rest-frame", type=float)
    parser.add_argument("--frames", nargs="+", type=float)
    parser.add_argument("--pin-group", help="Blender vertex group with weight 1 pins")
    parser.add_argument("--anchor", help="Blender object carrying the pins")
    parser.add_argument("--max-stretch-pct", type=float)
    parser.add_argument("--max-compression-pct", type=float)
    parser.add_argument("--max-pin", type=float, help="maximum drift in mesh units")
    args = parser.parse_args(
        sys.argv[sys.argv.index("--") + 1 :]
        if "bpy" in sys.modules and "--" in sys.argv
        else None
    )
    try:
        limits = {
            "stretch_pct": args.max_stretch_pct,
            "compression_pct": args.max_compression_pct,
            "pin_drift": args.max_pin,
        }
        limits = {k: v for k, v in limits.items() if v is not None}
        require(
            all(number(v) and v >= 0 for v in limits.values()),
            "Use finite nonnegative limits",
        )
        require(
            limits.get("compression_pct", 0) <= 100,
            "Compression cannot exceed 100 percent",
        )
        if args.mesh:
            require(
                all(
                    arg is None
                    for arg in (
                        args.frames,
                        args.rest_frame,
                        args.pin_group,
                        args.anchor,
                    )
                ),
                "Blender options require --object",
            )
            with open(args.mesh, encoding="utf-8") as stream:
                report = measure(**json.load(stream))
        else:
            report = blender(args)
        require(args.max_pin is None or report["pins"], "A pin limit requires pins")
        if limits:
            report["limits"] = limits
            report["passed"] = all(
                report[k]["value"] <= v
                or math.isclose(report[k]["value"], v, rel_tol=1e-12)
                for k, v in limits.items()
            )
        print(json.dumps(report, indent=2, allow_nan=False))
        return 0 if report.get("passed", True) else 1
    except (
        ValueError,
        TypeError,
        KeyError,
        OSError,
        ImportError,
        OverflowError,
        RuntimeError,
    ) as error:
        print(f"Fabric check failed. {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
