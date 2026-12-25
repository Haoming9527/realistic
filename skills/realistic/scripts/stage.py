"""Place a reflection or sun shadow at a chosen point in a Blender camera."""

import math


def pixel_uv(scene, x, y):
    """Convert a zero-based output pixel to its center, measured from the top left."""
    render = scene.render
    width, height = (
        max(1, n * render.resolution_percentage // 100)
        for n in (render.resolution_x, render.resolution_y)
    )
    if not all(type(i) is int and 0 <= i < n for i, n in ((x, width), (y, height))):
        raise ValueError(f"Choose a zero-based pixel inside {width} by {height}")
    return (x + 0.5) / width, (y + 0.5) / height


def _coords(values, count, label):
    try:
        values = tuple(values)
        if len(values) == count and all(
            type(v) in (int, float) and math.isfinite(v) for v in values
        ):
            return values
    except (TypeError, OverflowError):
        pass
    raise ValueError(f"Supply {count} finite coordinates for {label}")


def _vector(values, label):
    from mathutils import Vector

    return Vector(_coords(values, 3, label))


def _unit(vector, label):
    if not math.isfinite(vector.length) or vector.length < 1e-8:
        raise ValueError(f"Supply a finite, nonzero {label}")
    return vector.normalized()


def _cross(origin, direction, plane, *, camera=False):
    try:
        point, normal = plane
    except (TypeError, ValueError) as exc:
        raise ValueError("Supply a plane as (world point, world normal)") from exc
    point = _vector(point, "plane point")
    normal = _unit(_vector(normal, "plane normal"), "plane normal")
    cosine = direction.dot(normal)
    if abs(cosine) < 1e-6:
        raise ValueError("Ray grazes the plane. Change the angle or target")
    distance = (point - origin).dot(normal) / cosine
    if distance <= 0:
        if camera:
            raise ValueError("Hit at or behind the camera. Pick a visible target")
        raise ValueError("Plane at or behind the hit. Move it along the ray")
    if camera and cosine > 0:
        raise ValueError("Turn the surface normal toward the camera")
    hit = origin + direction * distance
    if not all(map(math.isfinite, hit)):
        raise ValueError("Intersection out of range. Check the set scale and angle")
    return hit, normal


class Path:
    """World-space surface hit and unit vector from there toward the source."""

    def __init__(self, hit, direction):
        self.hit = hit
        self.direction = direction

    def at(self, plane):
        """Cross a plane farther along this path, in Blender units."""
        return _cross(self.hit, self.direction, plane)[0]


def _target(scene, graph, uv, plane):
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    u, v = _coords(uv, 2, "uv")
    if not (0 <= u <= 1 and 0 <= v <= 1):
        raise ValueError("Choose uv inside the full frame, from (0, 0) to (1, 1)")
    if scene.camera is None:
        raise ValueError("Select the active camera")
    camera = scene.camera.evaluated_get(graph)
    data = camera.data
    if data.type not in ("PERSP", "ORTHO") or scene.render.use_border:
        raise ValueError("Use an uncropped perspective or orthographic camera")
    frame = data.view_frame(scene=scene)
    xs, ys, _ = zip(*frame)
    x = min(xs) + u * (max(xs) - min(xs))
    y = max(ys) - v * (max(ys) - min(ys))
    origin = camera.matrix_world.translation
    rotation = camera.matrix_world.to_quaternion()
    if data.type == "ORTHO":
        origin = origin + rotation @ Vector((x, y, 0))
        ray = rotation @ Vector((0, 0, -1))
    else:
        ray = rotation @ Vector((x, y, frame[0].z)).normalized()
    hit, normal = _cross(origin, ray, plane, camera=True)
    a, b, depth = world_to_camera_view(scene, camera, hit)
    if not data.clip_start <= depth <= data.clip_end:
        raise ValueError("Hit outside the camera clip range. Check depth and clipping")
    if not math.hypot(a - u, 1 - b - v) <= 1e-5:
        raise ValueError("Hit missed the chosen uv. Check camera shear and world scale")
    return hit, ray, normal


def reflection(scene, graph, uv, mirror):
    """Trace a single ideal bounce at the requested mirror position."""
    hit, ray, normal = _target(scene, graph, uv, mirror)
    return Path(hit, ray.reflect(normal))


def sunlight(scene, graph, uv, receiver, *, through=None, toward_sun=None):
    """Aim the sun through a fixed world point or follow a fixed sun direction."""
    if (through is None) == (toward_sun is None):
        raise ValueError("Supply exactly one of through or toward_sun")
    hit, _, normal = _target(scene, graph, uv, receiver)
    if through is not None:
        direction = _vector(through, "through") - hit
    else:
        direction = _vector(toward_sun, "toward_sun")
    direction = _unit(direction, "direction from the hit to the sun")
    if direction.dot(normal) <= 1e-6:
        raise ValueError("Place the gap, caster or sun above the receiving face")
    return Path(hit, direction)
