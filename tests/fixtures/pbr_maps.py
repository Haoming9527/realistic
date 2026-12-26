"""Inspect tiny synthetic maps on an evaluated mesh. Never render."""

import os
import unittest
from pathlib import Path

import bpy

check = unittest.TestCase()
maps = Path("assets/panel").resolve()
maps.mkdir(parents=True)
image = bpy.data.images.new("Test", 2, 2, alpha=True)
image.pixels[:] = [0.5, 0.6, 0.7, 0.8] * 4
image.file_format = "PNG"
for name in ("color", "normal", "grain", "orm", "lit", "mask", "rough", "new"):
    image.filepath_raw = str(maps / f"{name}.png")
    image.save()
bpy.data.images.remove(image)


def source(node, key):
    (link,) = node.inputs[key].links
    assert link.is_valid
    return link.from_socket


def evaluated_shader(obj):
    graph = bpy.context.evaluated_depsgraph_get()
    tree = obj.evaluated_get(graph).active_material.node_tree
    return source(tree.get_output_node("ALL"), "Surface").node


bpy.context.scene.unit_settings.scale_length = 0.01
obj = bpy.context.object
obj.active_material = None
guide = Path(os.environ["R"]) / "references/blender/pbr-maps.md"
examples = [block.split("```")[0] for block in guide.read_text(encoding="utf-8").split("```python\n")[1:]]
state = {}
for code in examples:
    exec(compile(code, str(guide), "exec"), state)  # noqa: S102
material = state["pbr_maps"].material
shader = evaluated_shader(obj)
roughness = source(shader, "Roughness")
metallic = source(shader, "Metallic")
assert roughness.node == metallic.node and not roughness.node.outputs["Red"].is_linked
assert (roughness.name, metallic.name) == ("Green", "Blue")
assert source(shader, "Emission Color").node.image.colorspace_settings.name == "sRGB"
assert shader.inputs["Emission Strength"].default_value == 2
bump = source(shader, "Normal").node
check.assertAlmostEqual(bump.inputs["Distance"].default_value, 0.006)
check.assertAlmostEqual(bump.inputs["Strength"].default_value, 0.6)
normal = source(bump, "Normal").node
assert normal.space == "TANGENT" and normal.uv_map == "UVMap"
check.assertAlmostEqual(normal.inputs["Strength"].default_value, 0.8)
assert source(normal, "Color").node.image.colorspace_settings.name == "Non-Color"

color = maps / "color.png"
mask = maps / "mask.png"
original = bpy.data.images["color.png"]
stone = state["stone"]
method = stone if hasattr(stone, "displacement_method") else stone.cycles
assert method.displacement_method == "DISPLACEMENT"
obj.active_material = stone
shader = evaluated_shader(obj)
assert not shader.inputs["Normal"].is_linked
output = shader.id_data.get_output_node("ALL")
displace = source(output, "Displacement").node
assert displace.space == "WORLD"
assert source(displace, "Height").node.image.colorspace_settings.name == "Non-Color"
check.assertAlmostEqual(displace.inputs["Midlevel"].default_value, 0.5)
check.assertAlmostEqual(displace.inputs["Scale"].default_value, 0.8)
obj.active_material = state["leaf"]
cut = source(evaluated_shader(obj), "Alpha").node
assert cut.operation == "GREATER_THAN"
assert source(cut, 0).node.image.colorspace_settings.name == "Non-Color"
check.assertAlmostEqual(cut.inputs[1].default_value, 0.5)

box = material(
    "Box", color=color, meters=0.4, roughness=maps / "rough.png",
    metallic=color, transmission=mask, opacity=mask, ior=1.4,
)
assert not box.users
obj.active_material = box
shader = evaluated_shader(obj)
base = source(shader, "Base Color").node
assert base.image.original == original and original.colorspace_settings.name == "sRGB"
assert source(shader, "Metallic").node.image.colorspace_settings.name == "Non-Color"
assert source(shader, "Alpha") == source(shader, "Transmission Weight")
check.assertAlmostEqual(shader.inputs["IOR"].default_value, 1.4)
for key in ("Roughness", "Metallic", "Alpha"):
    texture = source(shader, key).node
    assert texture.projection == "BOX"
    assert source(texture, "Vector") == source(base, "Vector")

obj.active_material = material(
    "Cutout", color=color, uv="UVMap", use_color_alpha=True,
    transmission=0.8, roughness=0.3, metallic=0.2,
)
shader = evaluated_shader(obj)
alpha = source(shader, "Alpha")
assert alpha.name == "Alpha" and alpha.node == source(shader, "Base Color").node
check.assertAlmostEqual(shader.inputs["Transmission Weight"].default_value, 0.8)
check.assertAlmostEqual(shader.inputs["Roughness"].default_value, 0.3)
check.assertAlmostEqual(shader.inputs["Metallic"].default_value, 0.2)

before = set(bpy.data.images), set(bpy.data.materials)
for options in (
    {"orm": mask, "metallic": 0}, {"orm": mask, "roughness": mask},
    {"use_color_alpha": True, "opacity": mask}, {"height": mask},
    {"normal": mask, "meters": 1, "uv": None}, {"ior": float("nan")},
    {"opacity": 2}, {"transmission": True}, {"bump_strength": -1},
    {"alpha_cutoff": 0.5}, {"alpha_cutoff": 1.0, "opacity": mask},
    {"displacement_midlevel": 0.5},
    {"displacement_midlevel": -1, "height": mask, "depth": 0.1},
    {"displacement_midlevel": 0, "height": mask, "depth": 0.1, "bump_strength": 0.5},
    {"emission": mask, "emission_strength": float("inf")},
):
    with check.assertRaises(ValueError):
        material("Rejected", color=color, **{"uv": "UVMap", **options})
with check.assertRaises(FileNotFoundError):
    material("Missing", color=maps / "new.png", meters=1, opacity=maps / "absent.png")
assert before == (set(bpy.data.images), set(bpy.data.materials))
print("Verified material maps")
