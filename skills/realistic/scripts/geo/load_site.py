"""Load a survey JSON as editable meshes, edge guides and loose vertices."""
import json
import math
from pathlib import Path


def load_site(path):
    import bpy
    data = json.loads(Path(path).read_text(encoding="utf8"))
    if data["units"] != "ENU metres":
        raise ValueError("Expected ENU metres")
    if not math.isclose(bpy.context.scene.unit_settings.scale_length, 1.0):
        raise ValueError("Use a scene with one metre per Blender unit")
    collection = bpy.data.collections.new("Survey")
    bpy.context.scene.collection.children.link(collection)
    collection["origin"] = data["origin"]
    for item in data["objects"]:
        mesh = bpy.data.meshes.new(item["name"])
        verts = item["vertices"]
        edges = [(i, i+1) for i in range(len(verts)-1)] if item["kind"] == "line" else []
        mesh.from_pydata(verts, edges, item["faces"])
        mesh.update()
        obj = bpy.data.objects.new(item["name"], mesh)
        collection.objects.link(obj)
    return collection


def check_control(obj, vertex, expected_enu, tolerance):
    """Check an imported point against an independently surveyed ENU coordinate."""
    import bpy
    if vertex < 0 or vertex >= len(obj.data.vertices):
        raise ValueError("Missing control vertex")
    if not (math.isfinite(tolerance) and tolerance >= 0):
        raise ValueError("Expected a nonnegative finite tolerance in metres")
    bpy.context.view_layer.update()
    actual = obj.matrix_world @ obj.data.vertices[vertex].co
    error = math.dist(actual, expected_enu)
    if not error <= tolerance:
        raise ValueError(f"Control error {error:.5f} m exceeds {tolerance} m")
    return error


if __name__ == "__main__":
    import sys
    load_site(sys.argv[sys.argv.index("--") + 1])
