"""Check the saved scene in a fresh Blender process without rendering it."""

import sys
from math import asin, degrees, isclose

import bmesh
import bpy

scripts, mode = sys.argv[-2:]
sys.path.insert(0, scripts)
import lightpath


def check_solid(obj, graph):
    # Separate editable objects are intentional. Each mesh should be one solid.
    mesh = bmesh.new()
    mesh.from_object(obj, graph)
    assert mesh.calc_volume(signed=True) > 0, obj.name
    assert all(e.is_manifold and e.is_contiguous for e in mesh.edges), obj.name
    first = next(iter(mesh.verts))
    first.tag = True
    pending = [first]
    while pending:
        vertex = pending.pop()
        for edge in vertex.link_edges:
            neighbor = edge.other_vert(vertex)
            if not neighbor.tag:
                neighbor.tag = True
                pending.append(neighbor)
    assert all(v.tag and v.is_manifold for v in mesh.verts), obj.name
    mesh.free()


scene = bpy.context.scene
graph = bpy.context.evaluated_depsgraph_get()
assert scene.camera and scene.render.engine == "CYCLES"
assert not bpy.utils.blend_paths(absolute=True, packed=False)
(sun,) = (o for o in scene.objects if o.type == "LIGHT")
assert sun.data.type == "SUN" and sun.data.energy > 0
elevation = degrees(asin(sun.matrix_world.col[2].xyz.normalized().z))
assert isclose(elevation, 32 if mode == "empty" else 17, abs_tol=0.01), elevation
for obj in scene.objects:
    if obj.type == "MESH":
        check_solid(obj, graph)
        assert obj.active_material, obj.name

paths = lightpath.inspect(scene, graph, "^Back wall|^Stone ledge", sun.name, columns=32)
assert paths["lit"] > 0 and paths["blocked"] > 0, paths
assert any(name.startswith("Jamb") for name, _ in paths["blockers"]), paths
for part in ("Vase", "Olive"):
    if mode == "empty":
        assert not any(obj.name.startswith(part) for obj in scene.objects), part
    else:
        subject = lightpath.inspect(scene, graph, "^" + part, sun.name, columns=32)
        assert subject["lit"] > 0, subject
print(f"Verified {mode}")
