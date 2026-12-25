"""Place reflections and Sun shadows in a Blender camera without rendering."""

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

    vector = Vector(_coords(values, 3, label))
    if not all(map(math.isfinite, vector)):
        raise ValueError(f"Coordinates out of Blender range for {label}")
    return vector


def _unit(vector, label):
    if not math.isfinite(vector.length) or vector.length < 1e-8:
        raise ValueError(f"Supply a finite, nonzero {label}")
    return vector.normalized()


def _plane(plane):
    try:
        point, normal = plane
    except (TypeError, ValueError) as exc:
        raise ValueError("Supply a plane as (world point, world normal)") from exc
    point = _vector(point, "plane point")
    return point, _unit(_vector(normal, "plane normal"), "plane normal")


def _height(position, point, normal):
    # Subtract in Python precision. A float32 difference can erase small
    # heights when the defining point lies far along the same plane.
    return math.fsum(n * (a - b) for n, a, b in zip(normal, position, point))


def _cross(origin, direction, plane, *, camera=False):
    point, normal = _plane(plane)
    cosine = direction.dot(normal)
    if abs(cosine) < 1e-6:
        raise ValueError("Ray grazes the plane. Change the angle or target")
    distance = -_height(origin, point, normal) / cosine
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


def _camera(scene, graph):
    if scene.camera is None:
        raise ValueError("Select the active camera")
    camera = scene.camera.evaluated_get(graph)
    if camera.data.type not in ("PERSP", "ORTHO") or scene.render.use_border:
        raise ValueError("Use an uncropped perspective or orthographic camera")
    return camera


def _target(scene, graph, uv, plane):
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    u, v = _coords(uv, 2, "uv")
    if not (0 <= u <= 1 and 0 <= v <= 1):
        raise ValueError("Choose uv inside the full frame, from (0, 0) to (1, 1)")
    camera = _camera(scene, graph)
    data = camera.data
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


def _sun_direction(direction, normal):
    direction = _unit(direction, "direction from the hit to the sun")
    cosine = direction.dot(normal)
    if abs(cosine) <= 1e-6:
        raise ValueError("Sun grazes the plane. Change the angle")
    if cosine < 0:
        raise ValueError("Place the gap, caster or sun above the receiving face")
    return direction


def sunlight(scene, graph, uv, receiver, *, through=None, toward_sun=None):
    """Aim the sun through a fixed world point or follow a fixed sun direction."""
    if (through is None) == (toward_sun is None):
        raise ValueError("Supply exactly one of through or toward_sun")
    hit, _, normal = _target(scene, graph, uv, receiver)
    if through is not None:
        direction = _vector(through, "through") - hit
    else:
        direction = _vector(toward_sun, "toward_sun")
    return Path(hit, _sun_direction(direction, normal))


def _render_collections(graph):
    """A directly linked object can have more than one path to the view layer."""
    active = set()
    # The evaluated scene's master collection can identify itself as its
    # own original. Object.users_collection always refers to source collections.
    pending = [graph.view_layer.layer_collection]
    while pending:
        layer = pending.pop()
        if layer.exclude or layer.collection.hide_render or layer.indirect_only:
            continue
        active.add(layer.collection)
        pending.extend(layer.children)
    return active


def _sight(scene, graph, camera, hit, depth, normal, collections, visible):
    # Advance by axial depth, including for oblique rays through a shifted lens.
    if camera.data.type == "ORTHO":
        step = -camera.matrix_world.col[2].xyz.normalized()
    else:
        step = (hit - camera.matrix_world.translation) / depth
    if step.dot(normal) >= 0:
        return "backface", None
    origin = hit - step * (depth - camera.data.clip_start)
    ray = step.normalized()
    distance = (hit - origin).length
    # A long east/west translation must not widen the tolerance on depth.
    epsilon = 1e-6 * max(1 / scene.unit_settings.scale_length, distance)
    for _ in range(48):
        found, pos, _, _, obj, _ = scene.ray_cast(
            graph, origin, ray, distance=distance + epsilon
        )
        if not found:
            return "no_surface", None
        if obj not in visible:
            view = obj.evaluated_get(graph)
            visible[obj] = (
                not view.hide_render
                and view.visible_camera
                and not collections.isdisjoint(obj.original.users_collection)
            )
        remaining = (hit - pos).dot(ray)
        if visible[obj]:
            state = "clear" if abs(remaining) <= epsilon else "occluded"
            return state, obj.name
        if remaining <= 0:
            return "no_surface", None
        origin = pos + ray * min(epsilon, remaining / 2)
        distance = (hit - origin).length
    raise ValueError("Too many ignored intersections on one camera ray")


def shadow(scene, graph, anchors, receiver, sun):
    """Cast named world points onto a plane along the evaluated Sun's local -Z.

    Bounds cover all depth-valid anchors in upper-left UV, even offscreen or
    occluded. A clear point has a mesh at the predicted hit. Check its name.
    A ray to the infinite plane can miss the physical receiver (no_surface).
    """
    from bpy_extras.object_utils import world_to_camera_view

    camera = _camera(scene, graph)
    point, normal = _plane(receiver)
    if getattr(sun, "type", None) != "LIGHT" or sun.data.type != "SUN":
        raise ValueError("Supply a Blender Sun light object")
    axis = _sun_direction(sun.evaluated_get(graph).matrix_world.col[2].xyz, normal)
    cosine = axis.dot(normal)
    if not isinstance(anchors, dict) or not anchors:
        raise ValueError("Supply named world points in a nonempty dictionary")
    points, projected = {}, []
    collections, visible = _render_collections(graph), {}
    for name, anchor in anchors.items():
        start = _vector(anchor, name)
        height = _height(start, point, normal)
        # Allow for float32 rounding of a transformed contact, independently
        # of which point along the surface was used to define the plane.
        scale = math.fsum(abs(n * a) for n, a in zip(normal, start))
        if abs(height) <= 1e-6 * scale:
            height = 0
        if height < 0:
            points[name] = {
                "world": None,
                "uv": None,
                "state": "below_plane",
                "object": None,
            }
            continue
        hit = start - axis * (height / cosine)
        u, y, depth = world_to_camera_view(scene, camera, hit)
        if not all(map(math.isfinite, (*hit, u, y, depth))):
            raise ValueError(f"Projection out of range for {name}")
        uv = (u, 1 - y) if depth > 0 else None
        obj = None
        if depth <= 0:
            state = "behind_camera"
        elif depth < camera.data.clip_start:
            state = "near_clip"
        elif depth > camera.data.clip_end:
            state = "far_clip"
        else:
            projected.append(uv)
            if not (0 <= u <= 1 and 0 <= y <= 1):
                state = "offscreen"
            else:
                state, obj = _sight(
                    scene, graph, camera, hit, depth, normal, collections, visible
                )
        points[name] = {"world": tuple(hit), "uv": uv, "state": state, "object": obj}
    bounds = None
    if projected:
        u, v = zip(*projected)
        bounds = min(u), min(v), max(u), max(v)
    return {"frame": scene.frame_current, "points": points, "bounds": bounds}
