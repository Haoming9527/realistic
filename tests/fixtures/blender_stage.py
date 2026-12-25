"""Check proposed placements against Blender projection and actual mesh hits."""

import sys
import unittest
from math import pi
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
from realistic.scripts import lightpath, sightline, stage

check = unittest.TestCase()
floor = ((0, 0, 0), (0, 0, 1))


def setup(projection, location, rotation):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    render = scene.render
    render.resolution_x, render.resolution_y = 640, 360
    render.resolution_percentage = 50
    render.pixel_aspect_y = 1.2
    bpy.ops.object.camera_add(location=location, rotation=rotation)
    scene.camera = bpy.context.object
    data = scene.camera.data
    data.type = projection
    data.shift_x, data.shift_y = 0.08, 0.03
    data.ortho_scale = 6
    return scene


def plane(name, center, angle=0):
    bpy.ops.mesh.primitive_plane_add(size=0.4, location=center, rotation=(angle, 0, 0))
    obj = bpy.context.object
    obj.name = name
    return obj


def check_projection(scene, point, uv):
    x, y, depth = world_to_camera_view(scene, scene.camera, point)
    check.assertGreater(depth, 0)
    check.assertAlmostEqual(x, uv[0], places=5)
    check.assertAlmostEqual(1 - y, uv[1], places=5)


def region(uv):
    u, v = uv
    return (u - 0.005, v - 0.005, u + 0.005, v + 0.005)


graph = bpy.context.evaluated_depsgraph_get
scene = setup("PERSP", (0, -5, 2), (pi / 2, 0, 0))
uv = stage.pixel_uv(scene, 222, 81)
check.assertEqual(uv, (222.5 / 320, 81.5 / 180))
mirror = ((0, 0, 0), (0, -2, 0))
path = stage.reflection(scene, graph(), uv, mirror)
gap = path.at(((0, -2, 0), (0, 1, 0)))
source = path.at(((0, -7, 0), (0, 1, 0)))
# The real subject is behind the camera. Its virtual image must land at uv.
check_projection(scene, Vector((source.x, -source.y, source.z)), uv)
panel = plane("Mirror", path.hit, pi / 2)
plane("Stage", source, -pi / 2)


def reflected():
    return sightline.inspect(
        scene, graph(), "^Stage$", "^Mirror$", columns=8, region=region(uv)
    )


view = reflected()
check.assertGreater(view["rays"], 0)
check.assertEqual(view["reflected_subject_hits"], view["rays"])
curtain = plane("Curtain", gap, -pi / 2)
check.assertEqual(reflected()["in_reflection"], [("Curtain", view["rays"])])
curtain.location.x += 1
panel.location.x += 1
check.assertEqual(reflected()["reflector_hits"], 0)

scene = setup("ORTHO", (1, -2, 5), (0.15, -0.17, 0.25))
uv = (0.24, 0.71)
path = stage.sunlight(scene, graph(), uv, floor, toward_sun=(1.2, 0.4, 0.35))
check_projection(scene, path.hit, uv)
hub = path.at(((0, 0, 0.35), (0, 0, 1)))
aim = stage.sunlight(scene, graph(), uv, floor, through=hub)
check.assertLess((aim.direction - path.direction).length, 1e-6)
gap = aim.at(((path.hit.x + 2.4, 0, 0), (1, 0, 0)))
check.assertAlmostEqual(gap.z, 0.7, places=5)
plane("Floor", path.hit)
caster = plane("Hub", hub)
bpy.ops.object.light_add(type="SUN")
sun = bpy.context.object
sun.rotation_euler = aim.direction.to_track_quat("Z", "Y").to_euler()


def lit():
    return lightpath.inspect(
        scene, graph(), "^Floor$", sun.name, columns=8, region=region(uv)
    )


view = lit()
check.assertGreater(view["rays"], 0)
check.assertEqual(view["blockers"], [("Hub", view["rays"])])
caster.location.x += 1
check.assertEqual(lit()["lit"], view["rays"])

for pixel in ((-1, 1), (320, 0), (0, 180), (0.5, 1)):
    with check.assertRaises(ValueError):
        stage.pixel_uv(scene, *pixel)
for bad in ((0,), (0, 1.1), (-1, 0), (0, float("nan"))):
    with check.assertRaises(ValueError):
        stage.reflection(scene, graph(), bad, floor)
for bad in (None, ((0, 0, 0), (0, 0, 0)), ((1, 2, float("inf")), (0, 1, 0))):
    with check.assertRaises(ValueError):
        path.at(bad)
with check.assertRaisesRegex(ValueError, "grazes"):
    path.at(((0, 0, 0), (1, -3, 0)))
with check.assertRaisesRegex(ValueError, "behind"):
    path.at(((0, 0, -1), (0, 0, 1)))
for options in (
    {},
    {"through": hub, "toward_sun": aim.direction},
    {"through": path.hit},
    {"toward_sun": (0, 0, -1)},
    {"toward_sun": (1, 0, 0)},
):
    with check.assertRaises(ValueError):
        stage.sunlight(scene, graph(), uv, floor, **options)
camera = scene.camera.matrix_world
for depth, error in ((-1, "behind"), (0.01, "clip"), (2000, "clip")):
    point = camera @ Vector((0, 0, -depth))
    with check.assertRaisesRegex(ValueError, error):
        stage.reflection(scene, graph(), uv, (point, camera.col[2].xyz))
scene.render.use_border = True
with check.assertRaisesRegex(ValueError, "uncropped"):
    stage.reflection(scene, graph(), uv, floor)
print("Verified camera, mirror and sunlight")
