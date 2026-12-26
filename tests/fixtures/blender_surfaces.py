"""Run inside Blender in a disposable directory. Only the caustic check renders."""

import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
import surfaces as s
from test_surfaces import (
    check_graphs,
    check_invalid,
    check_invalid_layers,
    check_layers,
    shader,
    source,
)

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


def build_layers():
    """Expose metal through paint, then dust only the sheltered areas."""
    bpy.context.scene.unit_settings.scale_length = 0.01
    obj = bpy.data.objects["Cube"]
    obj.keyframe_insert("location", frame=1)
    obj.location.x = 7
    obj.keyframe_insert("location", frame=12)
    mat = bpy.data.materials.new("Painted steel")
    mat.use_nodes = True
    obj.active_material = mat
    tree = mat.node_tree
    new, link = tree.nodes.new, tree.links.new
    paint = shader(mat)
    output = tree.get_output_node("ALL")
    alternate = new("ShaderNodeOutputMaterial")
    alternate.name = "Original finish"
    link(paint.outputs[0], alternate.inputs["Surface"])
    link(new("ShaderNodeValue").outputs[0], paint.inputs["Roughness"])
    link(new("ShaderNodeBump").outputs[0], paint.inputs["Normal"])
    link(new("ShaderNodeDisplacement").outputs[0], output.inputs["Displacement"])
    link(new("ShaderNodeVolumeAbsorption").outputs[0], output.inputs["Volume"])

    def mask(name, index):
        data = obj.data.attributes.new(name, "FLOAT", "POINT")
        data.data[index].value = 1
        node = new("ShaderNodeAttribute")
        node.attribute_name = name
        return node.outputs["Fac"]

    metal = s.dry_layer(
        mat, mask("Wear", 1), color=(0.55, 0.56, 0.57), roughness=0.34, metallic=1
    )
    grain = new("ShaderNodeTexNoise")
    link(new("ShaderNodeTexCoord").outputs["Generated"], grain.inputs["Vector"])
    dust = s.dry_layer(
        mat,
        mask("Sheltered dust", 5),
        color=(0.25, 0.19, 0.14),
        roughness=0.82,
        height=grain.outputs["Fac"],
        depth=0.00003,
    )
    assert source(source(output, "Surface").node, 2).node == dust
    assert source(metal.outputs[0].links[0].to_node, 1).node == paint


def check_caustics():
    """Compare light on the bed through a flat and then a rippled interface."""
    from math import cos, tau
    from unittest import TestCase

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.world = None
    scene.cycles.samples = 8
    scene.cycles.use_denoising = False
    scene.cycles.use_adaptive_sampling = False
    scene.render.resolution_x = scene.render.resolution_y = 64
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "OPEN_EXR"
    bpy.data.objects.remove(bpy.data.objects["Cube"], do_unlink=True)
    sun = bpy.data.objects["Light"]
    sun.data.type = "SUN"
    sun.data.energy = 3
    sun.rotation_euler = (0, 0, 0)
    # Look straight down from below the boundary to exclude surface glints.
    scene.camera.location = (0, 0, 0.5)
    scene.camera.rotation_euler = (0, 0, 0)
    scene.camera.data.type = "ORTHO"
    scene.camera.data.ortho_scale = 1
    bpy.ops.mesh.primitive_plane_add(size=4)
    bed = bpy.context.object
    bpy.ops.mesh.primitive_grid_add(
        x_subdivisions=128, y_subdivisions=2, size=2, location=(0, 0, 1)
    )
    water = bpy.context.object
    water.active_material = s.water(roughness=0.005)
    with TestCase().assertRaisesRegex(ValueError, "smooth"):
        s.shadow_caustics(sun, water, bed)
    assert not sun.data.cycles.is_caustics_light
    assert not bed.cycles.is_caustics_receiver
    for face in water.data.polygons:
        face.use_smooth = True
    s.shadow_caustics(sun, water, bed)
    assert sun.data.cycles.is_caustics_light
    assert water.cycles.is_caustics_caster and bed.cycles.is_caustics_receiver

    def profile(amplitude):
        for v in water.data.vertices:
            v.co.z = amplitude * cos(tau * 2 * v.co.x)
        water.data.update()
        scene.render.filepath = str(blend.with_suffix(".exr"))
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(scene.render.filepath, check_existing=False)
        red = image.pixels[:][::4]
        bpy.data.images.remove(image)
        return [sum(red[x::64]) / 64 for x in range(64)]

    flat, waves = profile(0), profile(0.016)
    # A crest at x=0 and troughs a quarter metre either side.
    assert min(flat) > 0 and max(flat) < 1.3 * min(flat), flat
    assert min(waves[31:33]) > 1.5 * max(waves[16], waves[48]), waves
    assert 0.8 < sum(waves) / sum(flat) < 1.2


action = sys.argv[-1]
if action == "caustics":
    check_caustics()
elif action == "layers":
    build_layers()
    check_layers(bpy)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    check_layers(bpy)
elif action == "invalid-layers":
    check_invalid_layers(bpy, s)
elif action == "reopen":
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
