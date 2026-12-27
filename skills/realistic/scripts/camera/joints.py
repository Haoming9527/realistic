"""Locate editable mesh contacts in the active Blender camera frame."""

import math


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
