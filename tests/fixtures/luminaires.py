"""Check editable light settings, orientation and world replacement in Blender."""

import sys
from math import degrees, isclose
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, sys.argv[-1])
from realistic.scripts import luminaires as lights

scene = bpy.context.scene
scene.render.engine = "CYCLES"
camera, old, exposure = scene.camera, scene.world, scene.view_settings.exposure
origin, target = (3, -4, 6), (1, 0, 2)
profile = Path("Down light.ies")
profile.write_text(
    """IESNA:LM-63-2002
[TEST] Synthetic downlight
TILT=NONE
1 1000 1 4 1 1 2 0 0 0
1 1 10
0 30 60 90
0
350 150 50 0
""",
    encoding="ascii",
)

bulb = lights.point(scene, "Globe", origin, watts=12, radius=0.1, rgb=(1, 0.5, 0.25))
assert bulb.data.type == "POINT" and bulb.data.energy == 12
assert tuple(bulb.data.color) == (1, 0.5, 0.25)
assert isclose(bulb.data.shadow_soft_size, 0.1, rel_tol=1e-6)
lamp = lights.point(scene, "Sconce", origin, watts=1, target=target, ies=profile)
tree = lamp.data.node_tree
emit = next(n for n in tree.nodes if n.type == "EMISSION")
node = emit.inputs["Strength"].links[0].from_node
assert node.type == "TEX_IES" and node.mode == "INTERNAL"
assert node.ies.as_string().strip() == profile.read_text().strip()
spot = lights.spot(scene, "Pool", origin, target, watts=50, beam_deg=30, blend=0.25)
assert isclose(degrees(spot.data.spot_size), 30, rel_tol=1e-6)
assert spot.data.spot_blend == 0.25
strip = lights.area(
    scene, "Strip", origin, target, watts=40, size=(2, 0.25), roll_deg=90, spread_deg=60
)
assert (strip.data.shape, strip.data.size, strip.data.size_y) == ("RECTANGLE", 2, 0.25)
assert isclose(degrees(strip.data.spread), 60, rel_tol=1e-6)
disk = lights.area(scene, "Round", origin, target, watts=60, size=1, shape="DISK")
assert disk.data.shape == "DISK" and disk.data.size == 1
sun = lights.sun(scene, "Raking", origin, target, strength=2, diameter_deg=1)
assert sun.data.energy == 2 and isclose(degrees(sun.data.angle), 1, rel_tol=1e-6)
bpy.context.view_layer.update()
for obj in (lamp, spot, strip, disk, sun):
    assert tuple(obj.location) == origin
    assert (-obj.matrix_world.col[2].xyz).dot(
        (Vector(target) - obj.location).normalized()
    ) > 0.99999
assert strip.matrix_world.col[0].xyz.dot(disk.matrix_world.col[1].xyz) > 0.99999
assert scene.world == old

image = bpy.data.images.new("Sky", width=8, height=4, float_buffer=True)
image.file_format = "OPEN_EXR"
image.filepath_raw = str(Path("Tiny sky.exr").resolve())
image.save()
for invalid in (
    lambda: lights.hdri(scene, image.filepath_raw),
    lambda: lights.hdri(scene, "missing.exr", allow_existing=True),
    lambda: lights.point(scene, "Bad", origin, watts=1, ies=profile),
    lambda: lights.area(scene, "Bad", origin, target, watts=1, size=(1, 0)),
    lambda: lights.spot(scene, "Bad", origin, target, watts=1, beam_deg=0.5),
    lambda: lights.sun(scene, "Bad", origin, origin, strength=1),
):
    before = tuple(
        len(d)
        for d in (bpy.data.worlds, bpy.data.objects, bpy.data.lights, bpy.data.images)
    )
    try:
        invalid()
    except ValueError:
        assert scene.world == old
        assert before == tuple(
            len(d)
            for d in (
                bpy.data.worlds,
                bpy.data.objects,
                bpy.data.lights,
                bpy.data.images,
            )
        )
    else:
        raise AssertionError("Accepted invalid setup")

world = lights.hdri(
    scene, image.filepath_raw, rotation_deg=90, strength=0.5, allow_existing=True
)
assert scene.world == world and old.use_fake_user
assert scene.camera == camera and scene.view_settings.exposure == exposure
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
assert bg.inputs["Strength"].default_value == 0.5
env = bg.inputs["Color"].links[0].from_node
assert env.projection == "EQUIRECTANGULAR" and tuple(env.image.size) == (8, 4)
mapping = env.inputs["Vector"].links[0].from_node
assert mapping.inputs["Vector"].links[0].from_socket.name == "Generated"
assert isclose(degrees(mapping.inputs["Rotation"].default_value.z), -90, rel_tol=1e-6)
print("Verified luminaires")
