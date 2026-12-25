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
sun.rotation_mode = "ZYX"
sun.rotation_euler = aim.direction.to_track_quat("Z", "Y").to_euler(sun.rotation_mode)


def lit():
    return lightpath.inspect(
        scene, graph(), "^Floor$", sun.name, columns=8, region=region(uv)
    )


view = lit()
check.assertGreater(view["rays"], 0)
check.assertEqual(view["blockers"], [("Hub", view["rays"])])
landed = stage.shadow(scene, graph(), {"hub": hub}, floor, sun)["points"]["hub"]
check.assertEqual((landed["state"], landed["object"]), ("clear", "Floor"))
check.assertLess((Vector(landed["uv"]) - Vector(uv)).length, 1e-5)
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


def matrix_uv(scene, point):
    # Independent control through Blender's homogeneous projection matrix.
    camera = scene.camera.evaluated_get(graph())
    r = scene.render
    projection = camera.calc_matrix_camera(
        graph(),
        x=r.resolution_x,
        y=r.resolution_y,
        scale_x=r.pixel_aspect_x,
        scale_y=r.pixel_aspect_y,
    )
    clip = projection @ camera.matrix_world.inverted() @ Vector((*point, 1))
    return (1 + clip.x / clip.w) / 2, (1 - clip.y / clip.w) / 2


def close(actual, expected):
    check.assertLess((Vector(actual) - Vector(expected)).length, 1e-5)


def check_forward(projection):
    scene = setup(projection, (0, 0, 5), (0, 0, 0))
    scene.camera.data.clip_start, scene.camera.data.clip_end = 1, 6
    slope = ((0, 0, 0), (0, -3, 3))
    target = Vector((0.9, 0.2, 0.2))
    ramp = plane("Ramp", target, pi / 4)
    bpy.ops.object.light_add(type="SUN", rotation=(0, pi / 4, 0))
    sun = bpy.context.object
    sun.scale.z = 2
    anchors = {
        "tip": target + Vector((1, 0, 1)),
        "miss": (0.5, 0.5, 1.5),
        "outside": (20, 1, 2),
        "below": (0, 1, 0),
    }

    def cast():
        return stage.shadow(scene, graph(), anchors, slope, sun)

    report = cast()
    points = report["points"]
    tip = points["tip"]
    check.assertEqual((tip["state"], tip["object"]), ("clear", "Ramp"))
    close(tip["world"], target)
    close(tip["uv"], matrix_uv(scene, target))
    close(
        stage.sunlight(scene, graph(), tip["uv"], slope, through=anchors["tip"]).hit,
        target,
    )
    check.assertEqual(points["miss"]["state"], "no_surface")
    check.assertIsNone(points["miss"]["object"])
    check.assertEqual(points["outside"]["state"], "offscreen")
    check.assertEqual(points["below"]["state"], "below_plane")
    check.assertIsNone(points["below"]["world"])
    left, _ = matrix_uv(scene, (-0.5, 0.5, 0.5))
    right, top = matrix_uv(scene, (19, 1, 1))
    close(report["bounds"], (left, top, right, tip["uv"][1]))
    check.assertGreater(right, 1)

    # Use the actual line to the tip. In ortho it misses the camera origin.
    eye = Vector((0, 0, 5)) if projection == "PERSP" else Vector((0.9, 0.2, 5))
    plane("Before near clip", eye.lerp(target, 0.1))
    plane("Behind ramp", eye.lerp(target, 1.1))
    screen = plane("Screen", eye.lerp(target, 0.5))
    blocked = cast()["points"]["tip"]
    check.assertEqual((blocked["state"], blocked["object"]), ("occluded", "Screen"))
    check.assertEqual(cast()["bounds"], report["bounds"])
    screen.hide_render = True
    check.assertEqual(cast()["points"]["tip"]["object"], "Ramp")
    screen.hide_render, screen.visible_camera = False, False
    check.assertEqual(cast()["points"]["tip"]["object"], "Ramp")

    # Marks resting on a rotated mesh can round just below its world plane.
    ramp.rotation_euler = (0.2, -0.16, 0.25)
    matrix = ramp.evaluated_get(graph()).matrix_world
    surface = (matrix.translation, matrix.col[2].xyz)
    contacts = {str(x): matrix @ Vector((x, 0, 0)) for x in (-0.1, 0.1)}
    contacts["below"] = matrix @ Vector((0, 0, -0.001))
    samples = stage.shadow(scene, graph(), contacts, surface, sun)["points"]
    check.assertEqual(samples["below"]["state"], "below_plane")
    for name in ("-0.1", "0.1"):
        close(samples[name]["world"], contacts[name])
        check.assertEqual(samples[name]["object"], "Ramp")

    sun.rotation_euler.y = 0
    for depth, state in (
        (0, "behind_camera"),
        (-1, "behind_camera"),
        (0.5, "near_clip"),
        (1, "no_surface"),
        (6, "no_surface"),
        (7, "far_clip"),
    ):
        point = (0, 0, 5 - depth)
        clipped = stage.shadow(scene, graph(), {"p": point}, (point, (0, 0, 1)), sun)
        sample = clipped["points"]["p"]
        check.assertEqual(sample["state"], state)
        check.assertEqual(sample["world"], point)
        check.assertEqual(sample["uv"] is None, depth <= 0)
        check.assertEqual(clipped["bounds"] is None, state != "no_surface")


check_forward("PERSP")
check_forward("ORTHO")


def check_translated_set(offset):
    scene = setup("PERSP", (offset, 0, 5), (0, 0, 0))
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    tile = plane("Tile", (offset, 0, -0.005))

    def cast():
        anchors = {"tip": (offset, 0, 1)}
        return stage.shadow(scene, graph(), anchors, floor, sun)["points"]["tip"]

    check.assertEqual(cast()["state"], "no_surface")
    tile.location.z = 0.005
    check.assertEqual(cast()["state"], "occluded")
    tile.location.z = 0
    check.assertEqual(cast()["state"], "clear")
    screen = plane("Blind", (offset, 0, 0.01))
    screen.hide_render = True
    check.assertEqual(cast()["object"], "Tile")


def check_slope():
    scene = setup("PERSP", (0, 0, 5), (0, 0, 0))
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    marks = {"tip": (0, 0, 0.001), "below": (0, 0, -0.001)}
    for d in (0, 1000):
        slope = ((0, d, d), (0, -1, 1))
        shadow = stage.shadow(scene, graph(), marks, slope, sun)["points"]
        close(shadow["tip"]["world"], (0, 0, 0))
        check.assertEqual(shadow["below"]["state"], "below_plane")


def check_collections():
    scene = setup("PERSP", (0, 0, 5), (0, 0, 0))
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    tile = plane("Tile", (0, 0, 0))
    post = plane("Post", (0, 0, 1))
    group = bpy.data.collections.new("Hidden")
    subgroup = bpy.data.collections.new("Child")
    scene.collection.children.link(group)
    group.children.link(subgroup)
    subgroup.objects.link(post)
    scene.collection.objects.unlink(post)

    def cast():
        anchors = {"tip": (0, 0, 1)}
        return stage.shadow(scene, graph(), anchors, floor, sun)["points"]["tip"]

    check.assertEqual(cast()["object"], "Post")
    group.hide_render = True
    check.assertEqual(cast()["object"], "Tile")
    scene.collection.objects.link(post)
    check.assertEqual(cast()["object"], "Post")
    scene.collection.objects.unlink(post)
    subgroup.objects.link(tile)
    scene.collection.objects.unlink(tile)
    check.assertEqual(cast()["state"], "no_surface")


check_translated_set(0)
check_translated_set(10000)
check_slope()
check_collections()
scene = setup("PERSP", (0, 0, 5), (0, 0, 0))
anchors = {"tip": (0, 0, 1)}
plane("Tile", (0, 0, 0))
bpy.ops.object.light_add(type="SUN")
sun = bpy.context.object
for frame, x, angle in ((1, 0, 0), (12, 0.25, pi / 4)):
    scene.camera.location.x = x
    scene.camera.keyframe_insert("location", frame=frame)
    sun.rotation_euler.y = angle
    sun.keyframe_insert("rotation_euler", frame=frame)
for frame, x in ((1, 0), (12, -1)):
    scene.frame_set(frame)
    report = stage.shadow(scene, graph(), anchors, floor, sun)
    check.assertEqual(report["frame"], frame)
    check.assertEqual(
        report["points"]["tip"]["state"], "clear" if frame == 1 else "no_surface"
    )
    check.assertEqual(report["points"]["tip"]["object"], "Tile" if frame == 1 else None)
    close(report["points"]["tip"]["world"], (x, 0, 0))
    close(report["points"]["tip"]["uv"], matrix_uv(scene, (x, 0, 0)))
    same_floor = ((1e6, 0, 0), (0, 0, 1))
    check.assertEqual(stage.shadow(scene, graph(), anchors, same_floor, sun), report)

for bad in ({}, {"tip": (1, 2)}, {"tip": (0, 1, float("nan"))}):
    with check.assertRaises(ValueError):
        stage.shadow(scene, graph(), bad, floor, sun)
with check.assertRaisesRegex(ValueError, "Sun light"):
    stage.shadow(scene, graph(), anchors, floor, scene.camera)
sun.animation_data_clear()
for angle, error in ((pi / 2, "grazes"), (pi, "above")):
    sun.rotation_euler.y = angle
    with check.assertRaisesRegex(ValueError, error):
        stage.shadow(scene, graph(), anchors, floor, sun)
ceiling = ((0, 0, 2), (0, 0, -1))
back = stage.shadow(scene, graph(), anchors, ceiling, sun)
check.assertEqual(back["points"]["tip"]["state"], "backface")
sun.scale.z = 0
with check.assertRaisesRegex(ValueError, "nonzero"):
    stage.shadow(scene, graph(), anchors, floor, sun)
print("Verified camera, mirror and sunlight, including forward shadows")
