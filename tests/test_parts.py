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
        lambda: parts.bar("Bad", a, a, 1, 1, None),
        lambda: parts.text("Bad", "   ", a, 1, None),
    ):
        with unittest.TestCase().assertRaises(ValueError):
            invalid()
        assert len(bpy.data.objects) == 6 and len(bpy.data.meshes) == 5
        assert len(bpy.data.curves) == 1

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
