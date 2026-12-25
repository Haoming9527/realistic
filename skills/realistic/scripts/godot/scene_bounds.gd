extends RefCounted

# Read named MeshInstance3D nodes in the tree. Convert Y-up to Z-up metres.
static func measure(parts: Dictionary, metres_per_unit: float = 1.0) -> Dictionary:
    if parts.is_empty() or not is_finite(metres_per_unit) or metres_per_unit <= 0:
        push_error("Expected named meshes and a positive scale")
        return {}
    var objects := []
    for id in parts:
        var node := parts[id] as MeshInstance3D
        if not id is String or id.strip_edges().is_empty() or not is_instance_valid(node) \
                or not node.is_inside_tree() or not node.mesh or node.mesh.get_surface_count() == 0:
            push_error("Expected a named MeshInstance3D with geometry in the tree")
            return {}
        var box: AABB = node.global_transform * node.mesh.get_aabb()
        var lo := box.position * metres_per_unit
        var hi := box.end * metres_per_unit
        if not lo.is_finite() or not hi.is_finite():
            push_error("Invalid world bounds for " + id)
            return {}
        objects.append({"id": id, "min": [lo.x, -hi.z, lo.y], "max": [hi.x, -lo.z, hi.y]})
    return {"objects": objects}
