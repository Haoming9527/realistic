"""Seeded, editable tree limbs and lightning channels for Blender 4+."""

from collections import deque
from math import cos, isfinite, sin, tau
from random import Random


def _side(axis, angle):
    u = axis.orthogonal().normalized()
    return cos(angle) * u + sin(angle) * axis.cross(u)


def _path(start, end, axis, steps, jitter, decay, rng):
    """Displace midpoints across the growth axis, leaving both anchors fixed."""
    from itertools import pairwise

    points = [start, end]
    amplitude = (end - start).length * jitter
    for _ in range(steps):
        finer = [start]
        for a, b in pairwise(points):
            offset = _side(axis, rng.random() * tau) * rng.uniform(0.25, 1.0)
            finer.extend(((a + b) * 0.5 + offset * amplitude, b))
        points = finer
        amplitude *= decay
    return points


def branch(name, start, end, radius, material, *, kind, levels=3, seed=0):
    """Make one 3D curve in metres. The first spline connects start to end.

    Use kind="tree" from root to leader or "lightning" from cloud to strike.
    levels counts lateral generations. Raising it preserves existing splines.
    """
    import bpy
    from mathutils import Vector

    if __package__:
        from . import parts
    else:
        import parts

    if kind not in ("tree", "lightning"):
        raise ValueError("Expected tree or lightning")
    if type(levels) is not int or not 0 <= levels <= 4:
        raise ValueError("Expected 0 to 4 lateral generations")
    if type(seed) is not int:
        raise ValueError("Expected an integer seed")
    origin, target = Vector(start), Vector(end)
    if (
        len(origin) != 3
        or len(target) != 3
        or not all(map(isfinite, (*origin, *target)))
    ):
        raise ValueError("Expected finite 3D endpoints")
    delta = target - origin
    if (
        not isfinite(delta.length)
        or delta.length <= 0
        or isinstance(radius, bool)
        or not isfinite(radius)
        or radius <= 0
    ):
        raise ValueError("Expected a positive finite span and radius")

    # Generate in metres so scene units cannot affect the seeded paths.
    metres_per_unit = bpy.context.scene.unit_settings.scale_length
    tree = kind == "tree"
    jitter, decay = (0.045, 0.35) if tree else (0.17, 0.53)
    forward = delta.normalized()
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius / metres_per_unit
    curve.bevel_resolution = 2 if tree else 0
    curve.use_fill_caps = True

    # Breadth-first generation keeps the silhouette stable when adding twigs.
    pending = deque([(Vector(), delta, 1.0, 0)])
    while pending:
        a, b, width, depth = pending.popleft()
        rng = Random(f"{seed}/{len(curve.splines)}")
        axis = (b - a).normalized() if tree else forward
        steps = 4 if tree else max(3, 6 - depth)
        points = _path(a, b, axis, steps, jitter, decay, rng)
        spline = curve.splines.new("POLY")
        spline.points.add(len(points) - 1)
        taper = 0.90 if tree or depth else 0.12
        for i, (point, xyz) in enumerate(zip(spline.points, points)):
            point.co = (xyz / metres_per_unit).to_4d()
            point.radius = width * (1 - taper * i / (len(points) - 1))
        if depth == levels:
            continue

        angle = rng.random() * tau
        count = rng.randint(4, 5) if tree else rng.randint(2, 4)
        for j in range(count):
            t = (j + rng.uniform(0.2, 0.8)) / count
            k = round((0.25 + 0.65 * t) * (len(points) - 1))
            base = points[k]
            angle += rng.uniform(1.9, 2.9)
            side = _side(axis, angle)
            if tree:
                direction = axis + side * rng.uniform(0.75, 1.7) + 0.4 * forward
                length = (b - a).length * rng.uniform(0.44, 0.64) * (1 - 0.5 * t)
                tip = base + length * direction.normalized()
            else:
                # Stop side channels short of the plane through the strike point.
                reach = (delta - base).dot(forward) * 0.8
                length = min(reach, (b - a).length * rng.uniform(0.15, 0.45))
                tip = base + length * (forward + rng.uniform(0.35, 1.2) * side)
            child = spline.points[k].radius * rng.uniform(0.38, 0.62)
            pending.append((base, tip, child, depth + 1))

    obj = parts.link(name, curve)
    obj.location = origin / metres_per_unit
    if material is not None:
        curve.materials.append(material)
    return obj
