"""Check the standalone parts module inside a disposable Blender process."""

import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPT = Path(__file__).resolve().parents[1] / "skills/realistic/scripts/parts.py"
BLENDER = shutil.which("blender")


@unittest.skipUnless(BLENDER, "Blender unavailable")
class PartTests(unittest.TestCase):
    def test_parts(self):
        with TemporaryDirectory() as folder:
            shutil.copy2(SCRIPT, folder)
            fixture = shutil.copy2(__file__, folder)
            result = subprocess.run(
                [
                    BLENDER,
                    "-b",
                    "--factory-startup",
                    "--disable-autoexec",
                    "-t",
                    "1",
                    "--python-exit-code",
                    "1",
                    "-P",
                    fixture,
                    "--",
                    "verify",
                ],
                cwd=folder,
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("Verified parts", result.stdout)


def verify_lathe(parts, material):
    import bmesh
    import bpy
    from mathutils import Vector

    # A stone base, level ledge and a smooth taper running into a shaft.
    column = parts.lathe(
        "Column",
        (1, 2, 0),
        [
            (0, 0),
            (0, 0.4),
            (0.2, 0.4),
            (0.2, 0.25),
            (0.4, 0.24),
            (2, 0.22),
            (2, 0),
        ],
        material,
        sides=32,
    )
    m = column.data
    assert len(m.vertices) == 32 * 5 + 2 and len(m.polygons) == 32 * 6
    assert sum(len(face.vertices) == 3 for face in m.polygons) == 64
    assert sum(edge.use_edge_sharp for edge in m.edges) == 4 * 32
    assert all(p.use_smooth for p in m.polygons)
    assert all(p.normal.z < -0.999 for p in m.polygons[:32])
    assert all(p.normal.z > 0.999 for p in m.polygons[64:96])
    if hasattr(m, "calc_normals_split"):
        m.calc_normals_split()

    # At the same vertex, the shoulder and shaft need distinct normals.
    def normals(index):
        return [
            m.corner_normals[loop.index].vector
            for loop in m.loops
            if loop.vertex_index == index
        ]

    assert all(n.z < -0.999 for n in normals(0))
    assert all(n.z > 0.999 for n in normals(len(m.vertices) - 1))
    ledge = normals(1 + 2 * 32)
    assert any(n.z > 0.999 for n in ledge) and any(n.x > 0.99 for n in ledge)
    curve = normals(1 + 3 * 32)
    assert len(curve) == 4 and all(n.dot(curve[0]) > 0.99999 for n in curve)

    # Follow a flared bowl back down its inside to a raised inner floor.
    bowl = parts.lathe(
        "Bowl",
        (0, 0, 0),
        [
            (0, 0),
            (0, 0.042),
            (0.015, 0.076),
            (0.06, 0.095),
            (0.06, 0.09),
            (0.017, 0.072),
            (0.007, 0.04),
            (0.007, 0),
        ],
        material,
        sides=24,
    )
    assert all(p.normal.z > 0.999 for p in bowl.data.polygons[-24:])
    assert all(p.center.xy.dot(p.normal.xy) < 0 for p in bowl.data.polygons[96:120])

    # A bored optical barrel with reversed winding and a tilted axis.
    axis = Vector((3, -2, 1))
    barrel = parts.lathe(
        "Barrel",
        (-1, 0, 1),
        [
            (0, 0.025),
            (0.12, 0.025),
            (0.12, 0.03),
            (0, 0.03),
            (0, 0.025),
        ],
        material,
        sides=36,
        axis=axis,
    )
    bpy.context.view_layer.update()
    assert (barrel.matrix_world.to_quaternion() @ Vector((0, 0, 1))).dot(
        axis.normalized()
    ) > 0.99999
    assert tuple(barrel.location) == (-1, 0, 1)
    assert len(barrel.data.vertices) == len(barrel.data.polygons) == 4 * 36
    assert all(v.co.xy.length > 0.024 for v in barrel.data.vertices)
    for obj in (column, bowl, barrel):
        assert (
            obj.users_collection == (parts.TARGET,) and obj.active_material == material
        )
        assert tuple(obj.scale) == (1, 1, 1)
        assert not obj.data.validate() and all(p.area > 0 for p in obj.data.polygons)
        bm = bmesh.new()
        try:
            bm.from_mesh(obj.data)
            assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
            assert bm.calc_volume(signed=True) > 0
        finally:
            bm.free()


def verify():
    import os

    import bpy
    from mathutils import Vector

    assert bpy.app.background and not bpy.data.filepath

    @bpy.app.handlers.persistent
    def reject_render(*args):
        print("Unexpected render", flush=True)
        os._exit(1)

    bpy.app.handlers.render_init.append(reject_render)
    sys.path.insert(0, str(Path(__file__).parent))
    import parts

    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts.TARGET = bpy.data.collections.new("Group")
    bpy.context.scene.collection.children.link(parts.TARGET)
    rgb = (0.3, 0.1, 0.2)
    material = parts.mat("Paint", rgb, grain=0.12, glow=2)
    assert parts.mat("Paint", rgb, grain=0.12, glow=2) == material
    other = parts.mat("Paint", rgb)
    assert other != material
    bpy.data.materials.remove(other)
    assert parts.mat("Paint", rgb).use_nodes
    shader = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    assert shader.inputs["Emission Strength"].default_value == 2
    assert all(
        shader.inputs[k].is_linked for k in ("Base Color", "Roughness", "Normal")
    )

    a, b = Vector((1, 2, -1)), Vector((-4, 5, 2))
    cube = parts.box("Box", a, (1, 2, 3), material, bevel=0.02)
    batch = parts.boxes("Batch", ((p, (1, 2, 3)) for p in (a, b)), material)
    bar = parts.bar("Bar", a, b, 0.1, 0.2, material)
    rod = parts.cyl("Rod", a, b, 0.5, material, sides=8)
    ball = parts.sphere("Ball", a, (1, 2, 3), material)
    assert len(bpy.data.meshes) == 5
    label = parts.text("Label", "Ag\nxyz", a, 0.215, material)
    bpy.context.view_layer.update()
    assert label.type == "FONT"
    temp = label.to_mesh()
    try:
        heights = [(label.matrix_world @ v.co).z for v in temp.vertices]
        assert abs(max(heights) - min(heights) - 0.215) < 1e-5
    finally:
        label.to_mesh_clear()
    assert len(bpy.data.meshes) == 5
    assert tuple(cube.dimensions) == (1, 2, 3)
    assert [m.type for m in cube.modifiers] == ["BEVEL", "WEIGHTED_NORMAL"]
    assert tuple(ball.dimensions) == (2, 4, 6)
    assert len(batch.data.vertices) == 16 and len(batch.data.polygons) == 12
    for obj in (bar, rod):
        for sign, point in ((-1, a), (1, b)):
            end = obj.matrix_world @ Vector((0, 0, sign * obj.dimensions.z / 2))
            assert (end - point).length < 1e-5
    assert len(rod.data.polygons) == 10
    assert sum(p.use_smooth for p in rod.data.polygons) == 8
    for obj in (cube, batch, bar, rod, ball, label):
        assert obj.users_collection == (parts.TARGET,)
        assert obj.active_material == material
        assert tuple(obj.scale) == (1, 1, 1)
        if obj.type == "MESH":
            assert not obj.data.validate()
            assert all(p.area > 0 for p in obj.data.polygons)
            if obj != batch:
                assert all(p.normal.dot(p.center) > 0 for p in obj.data.polygons)

    for invalid in (
        lambda: parts.box("Bad", a, (1, 2, 0), None),
        lambda: parts.box("Bad", a, (1, 2, float("inf")), None),
        lambda: parts.box("Bad", (0, float("nan"), 0), (1, 2, 3), None),
        lambda: parts.box("Bad", a, (1, 2, 3), None, bevel=-0.2),
        lambda: parts.boxes("Bad", [(a, (1, 2, 3)), (b, (1, 2, -3))], None),
        lambda: parts.boxes("Bad", [], None),
        lambda: parts.cyl("Bad", a, a, 1, None),
        lambda: parts.cyl("Bad", a, (float("inf"), 0, 0), 1, None),
        lambda: parts.cyl("Bad", a, b, -1, None),
        lambda: parts.cyl("Bad", a, b, float("nan"), None),
        lambda: parts.cyl("Bad", a, b, 1, None, sides=2),
        lambda: parts.lathe("Bad", a, [(0, 1), (1, 1)], None, axis=(0, 0, 0)),
        lambda: parts.lathe("Bad", a, [(0, 0), (1, 0)], None),
        lambda: parts.lathe("Bad", a, [(0, 1), (1, 0), (2, 1)], None),
        lambda: parts.lathe("Bad", a, [(0, 1), (1, -1)], None),
        lambda: parts.lathe("Bad", a, [(0, 1), (1, float("nan"))], None),
        lambda: parts.lathe("Bad", a, [(0, 1), (0, 1), (1, 1)], None),
        lambda: parts.bar("Bad", a, a, 1, 1, None),
        lambda: parts.text("Bad", "   ", a, 1, None),
    ):
        with unittest.TestCase().assertRaises(ValueError):
            invalid()
        assert len(bpy.data.objects) == 6 and len(bpy.data.meshes) == 5
        assert len(bpy.data.curves) == 1

    verify_lathe(parts, material)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    paint = parts.mat("Paint", rgb, grain=0.12, glow=2)
    obj = parts.box("New", (0, 0, 0), (1, 1, 1), paint)
    assert obj.active_material == paint
    assert obj.users_collection == (bpy.context.scene.collection,)
    parts.TARGET = bpy.data.collections.new("Temporary")
    bpy.data.collections.remove(parts.TARGET)
    marker = parts.link("Marker", None)
    assert marker.users_collection == (bpy.context.scene.collection,)
    assert parts.orient(marker, a, b) == marker
    assert (marker.location - (a + b) * 0.5).length < 1e-5
    assert (marker.rotation_euler.to_matrix() @ Vector((0, 0, 1))).dot(
        (b - a).normalized()
    ) > 0.99999
    print("Verified parts")


if __name__ == "__main__":
    if sys.argv[-2:] == ["--", "verify"]:
        verify()
    else:
        unittest.main()
