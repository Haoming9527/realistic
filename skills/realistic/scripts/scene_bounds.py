"""Read selected Blender meshes or Unreal actors as world boxes in Z-up metres."""

from math import isfinite


def _box(name, low, high):
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Give each part a nonempty string ID")
    if not all(isfinite(a) and isfinite(b) and a <= b for a, b in zip(low, high)):
        raise ValueError(f"Invalid world bounds for {name}")
    return {"id": name, "min": low, "max": high}


def blender_bounds(parts, *, metres_per_unit=None):
    """Read evaluated meshes at the current frame. Use explicit scale for unitless work."""
    import bpy
    from mathutils import Vector

    if not parts:
        raise ValueError("Select the parts to measure")
    units = bpy.context.scene.unit_settings
    if metres_per_unit is None:
        if units.system == "NONE":
            raise ValueError("Specify metres_per_unit for a unitless scene")
        metres_per_unit = units.scale_length
    if not isfinite(metres_per_unit) or metres_per_unit <= 0:
        raise ValueError("Expected a positive scale")
    graph = bpy.context.evaluated_depsgraph_get()
    boxes = []
    for name, obj in parts.items():
        mesh = obj.evaluated_get(graph)
        if mesh.type != "MESH" or not len(mesh.data.vertices):
            raise ValueError(f"Expected a nonempty evaluated mesh for {name}")
        corners = [mesh.matrix_world @ Vector(v) for v in mesh.bound_box]
        low = [min(axis) * metres_per_unit for axis in zip(*corners)]
        high = [max(axis) * metres_per_unit for axis in zip(*corners)]
        boxes.append(_box(name, low, high))
    return {"objects": boxes}


def unreal_bounds(parts):
    """UE actor bounds include non-colliding components. Convert cm and swap X/Y."""
    if not parts:
        raise ValueError("Select the actors to measure")
    boxes = []
    for name, actor in parts.items():
        center, extent = actor.get_actor_bounds(False)
        offsets = [(getattr(center, axis), getattr(extent, axis)) for axis in "yxz"]
        if not any(e > 0 for _, e in offsets):
            raise ValueError(f"No measurable components for {name}")
        low = [(c - e) / 100 for c, e in offsets]
        high = [(c + e) / 100 for c, e in offsets]
        boxes.append(_box(name, low, high))
    return {"objects": boxes}
