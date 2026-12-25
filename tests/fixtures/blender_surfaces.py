"""Run inside Blender in a disposable directory. No rendering is required."""

import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
import surfaces as s
from test_surfaces import check_graphs, check_invalid, shader, source

blend = Path(__file__).with_name("surfaces.blend")
maps = Path(__file__).with_name("maps")
color, rough, height, normal, wet = [
    maps / f"{k}.png" for k in ("color", "rough", "height", "normal", "wet")
]


def build():
    bpy.context.scene.unit_settings.scale_length = 0.01
    existing = bpy.data.images.load(str(color))
    mat = bpy.data.materials.new("Box")
    mat.use_nodes = True
    bsdf = shader(mat)
    upstream = mat.node_tree.nodes.new("ShaderNodeTexCoord").outputs["Normal"]
    mat.node_tree.links.new(upstream, bsdf.inputs["Normal"])
    data = s.channels(
        mat,
        color=color,
        roughness=rough,
        height=height,
        meters=(2, 2, 2 / 0.91),
        blend=0.23,
    )
    assert set(data) == {"color", "roughness", "height"}
    assert data["color"].node.image == existing
    assert source(bsdf, "Normal") == upstream
    mat.node_tree.links.new(data["color"], bsdf.inputs["Base Color"])
    mat.node_tree.links.new(data["roughness"], bsdf.inputs["Roughness"])
    bump = s.relief(mat, bsdf, data["height"], depth=0.002, strength=0.69)
    assert source(bump, "Normal") == upstream

    # Deliberately use a file as both color and packed data in different shaders.
    damp = s.scan(
        "Damp",
        color=color,
        uv="Stones",
        orm=color,
        normal=normal,
        height=height,
        depth=0.003,
        wet=wet,
        darkening=0.25,
    )
    dry = s.scan("Dry", color=color, meters=0.5, dry_roughness=0.62)
    direct = s.scan("Direct", color=color, uv="Stones", normal=normal)
    film = s.scan("Runoff", color=color, meters=2.0, height=height, depth=0.001)
    surface = shader(film)
    coverage = film.node_tree.nodes.new("ShaderNodeValue").outputs[0]
    ripples = film.node_tree.nodes.new("ShaderNodeBump").outputs["Normal"]
    s.wet_coat(film, surface, coverage, normal=ripples, darkening=0.0, roughness=0.06)
    water = s.water()
    for m in (mat, damp, dry, direct, water, film):
        assert not m.users
        m.use_fake_user = True
    assert existing.colorspace_settings.name == "sRGB"
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))


action = sys.argv[-1]
if action == "reopen":
    assert not maps.exists()
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    check_graphs(bpy.data.materials)
else:
    maps.mkdir()
    image = bpy.data.images.new("Synthetic", 2, 2)
    for path in (color, rough, height, normal, wet):
        image.filepath_raw = str(path)
        image.file_format = "PNG"
        image.save()
    bpy.data.images.remove(image)
    if action == "build":
        build()
        check_graphs(bpy.data.materials)
    else:
        assert action == "invalid"
        check_invalid(bpy, s, maps)
print(f"Verified {action}")
