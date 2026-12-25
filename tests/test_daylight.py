"""Exercise the standalone daylight helpers in a disposable Blender session."""

import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPT = Path(__file__).resolve().parents[1] / "skills/realistic/scripts/daylight.py"
BLENDER = shutil.which("blender")


@unittest.skipUnless(BLENDER, "Blender unavailable")
class DaylightTests(unittest.TestCase):
    def test_daylight(self):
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
            self.assertIn("Verified daylight", result.stdout)


def verify():
    import math
    import os

    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    assert bpy.app.background and not bpy.data.filepath

    @bpy.app.handlers.persistent
    def reject_render(*args):
        print("Unexpected render", flush=True)
        os._exit(1)

    bpy.app.handlers.render_init.append(reject_render)
    scene = bpy.context.scene
    camera, world = scene.camera, scene.world
    lamp = next(o for o in scene.objects if o.type == "LIGHT")
    before = lamp.data.energy, camera.matrix_world.copy(), world.node_tree
    view = scene.view_settings
    view.view_transform, view.exposure = "Standard", 1.25
    settings = scene.render.engine, scene.render.resolution_x, scene.render.resolution_y

    def inventory():
        return tuple(
            len(assets)
            for assets in (
                bpy.data.objects,
                bpy.data.cameras,
                bpy.data.lights,
                bpy.data.worlds,
            )
        )

    initial = inventory()
    sys.path.insert(0, str(Path(__file__).parent))
    import daylight

    case = unittest.TestCase()
    shot = {"eye": (2, -3, 1), "subject": (5, 1, 3)}
    direction = Vector((1, -2, 3))
    with case.assertRaises(ValueError):
        daylight.camera(scene, **shot)
    with case.assertRaises(ValueError):
        daylight.sky(scene, toward_sun=direction)
    assert (scene.camera, scene.world) == (camera, world)
    assert inventory() == initial
    replacement = daylight.camera(scene, **shot, allow_existing=True)
    new_sun, new_world = daylight.sky(scene, toward_sun=direction, allow_existing=True)
    assert replacement == scene.camera != camera and new_world == scene.world != world
    assert all(o in list(scene.objects) for o in (lamp, camera, new_sun))
    assert before == (lamp.data.energy, camera.matrix_world, world.node_tree)
    assert settings == (
        scene.render.engine,
        scene.render.resolution_x,
        scene.render.resolution_y,
    )
    assert (view.view_transform, view.exposure) == ("Standard", 1.25)
    with case.assertRaises(ValueError):
        daylight.agx(scene, exposure=33)
    assert (view.view_transform, view.exposure) == ("Standard", 1.25)
    daylight.agx(scene, exposure=-0.5)
    assert (view.view_transform, view.exposure) == ("AgX", -0.5)

    scene = bpy.data.scenes.new("Fresh")
    bpy.context.window.scene = scene
    assert not scene.camera and not scene.world
    scene.collection.objects.link(lamp)
    with case.assertRaises(ValueError):
        daylight.sky(scene, toward_sun=direction)
    scene.collection.objects.unlink(lamp)
    scene.world = world
    with case.assertRaises(ValueError):
        daylight.sky(scene, toward_sun=direction)
    scene.world = None

    initial = inventory()
    inf, nan = float("inf"), float("nan")
    for change in (
        {"eye": shot["subject"]},
        {"eye": (5, 1, -2), "level": True},
        {"eye": (inf, 0, 0)},
        {"subject": (0, nan, 1)},
        {"subject": (0, 0)},
        {"lens_mm": 0},
        {"level": "False"},
        {"sensor_mm": 10**1000},
        {"sensor_mm": 1e50},
        {"clip": (8, 9)},
        {"clip": (0, 100)},
        {"clip": (0.1, 5), "level": True},
        {"uv": (0.1, 1.1)},
        {"f_stop": -2},
    ):
        with case.assertRaises(ValueError, msg=change):
            daylight.camera(scene, **{**shot, **change})
    scene.render.use_border = True
    with case.assertRaises(ValueError):
        daylight.camera(scene, **shot)
    scene.render.use_border = False

    for change in (
        {"toward_sun": (0, 0, 0)},
        {"toward_sun": (0, 1, inf)},
        {"toward_sun": (1, 2)},
        {"sun_strength": -1},
        {"sky_strength": nan},
        {"sun_rgb": (-0.1, 0, 1)},
        {"halo_rgb": (True, 1, 1)},
        {"sky_rgb": (0, 1, 1e90)},
        {"diameter_deg": 181},
        {"halo_deg": 0},
    ):
        with case.assertRaises(ValueError, msg=change):
            daylight.sky(scene, **{"toward_sun": direction, **change})
    assert inventory() == initial and not scene.camera and not scene.world

    # Real camera projection handles a portrait frame and rectangular pixels.
    scene.render.resolution_x, scene.render.resolution_y = 640, 960
    scene.render.pixel_aspect_y = 1.5
    scene.unit_settings.scale_length = 0.1
    target = Vector(shot["subject"])
    for level, depth in ((True, 5), (False, math.sqrt(29))):
        cam = daylight.camera(
            scene,
            **shot,
            uv=(0.32, 0.61),
            level=level,
            f_stop=4,
            lens_mm=40,
            sensor_mm=32,
            clip=(0.5, 10),
        )
        bpy.context.view_layer.update()
        x, y, z = world_to_camera_view(scene, cam, target)
        assert abs(x - 0.32) < 1e-5 and abs(1 - y - 0.61) < 1e-5
        assert abs(z - depth) < 1e-5
        assert cam.data.dof.use_dof and cam.data.dof.aperture_fstop == 4
        assert abs(cam.data.dof.focus_distance - depth) < 1e-5
        assert (cam.data.clip_start, cam.data.clip_end) == (0.5, 10)
        if level:
            assert abs(cam.matrix_world.col[2].z) < 1e-6
            assert abs(cam.data.shift_y - (2 / 5 * 40 / 32 + 0.11 * 2.25)) < 1e-6
        scene.camera = None

    # A near-vertical view must still point at the target on a long lens.
    overhead = Vector((0.0001, 0, -2))
    cam = daylight.camera(scene, eye=(0, 0, 0), subject=overhead, lens_mm=85)
    bpy.context.view_layer.update()
    x, y, _ = world_to_camera_view(scene, cam, overhead)
    assert abs(x - 0.5) < 1e-5 and abs(y - 0.5) < 1e-5
    assert not cam.data.dof.use_dof

    sun, sky = daylight.sky(
        scene,
        toward_sun=direction,
        sun_strength=5,
        sky_strength=0.25,
        sky_rgb=(0.5, 0.75, 1),
        halo_rgb=(3, 3, 3),
        halo_deg=60,
    )
    assert scene.world == sky and sun.type == "LIGHT" and sun.data.type == "SUN"
    assert 0.53 < math.degrees(sun.data.angle) < 0.54 and sun.data.energy == 5
    assert tuple(sun.data.color) == (1, 1, 1)
    for i, toward in enumerate((direction, Vector((-3, -1, 1)))):
        if i:
            # Verify the prior world and the new rig both survive a round trip.
            old_name, scene_name, sun_name = world.name, scene.name, sun.name
            with TemporaryDirectory() as folder:
                path = str(Path(folder) / "day.blend")
                bpy.ops.wm.save_as_mainfile(filepath=path)
                bpy.ops.wm.open_mainfile(
                    filepath=path, load_ui=False, use_scripts=False
                )
            assert old_name in bpy.data.worlds
            scene = bpy.data.scenes[scene_name]
            bpy.context.window.scene = scene
            sun, sky = scene.objects[sun_name], scene.world
            sun.rotation_euler = toward.to_track_quat("Z", "Y").to_euler()
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        assert (
            sun.evaluated_get(graph).matrix_world.col[2].xyz.dot(toward.normalized())
            > 0.99999
        )
        nodes = sky.evaluated_get(graph).node_tree.nodes
        bg = next(n for n in nodes if n.type == "BACKGROUND")
        assert bg.inputs["Strength"].default_value == 0.25
        ramp = bg.inputs["Color"].links[0].from_node
        dot = ramp.inputs["Fac"].links[0].from_node
        assert dot.operation == "DOT_PRODUCT"
        assert dot.inputs[0].links[0].from_socket.name == "Position"
        axis = dot.inputs[1].links[0].from_node
        assert axis.operation == "NORMALIZE"
        value = Vector(axis.inputs[0].default_value).normalized()
        assert value.dot(toward.normalized()) > 0.99999
        assert tuple(ramp.color_ramp.evaluate(1)) == (3, 3, 3, 1)
        assert tuple(ramp.color_ramp.evaluate(0.5)) == (0.5, 0.75, 1, 1)
        assert 0.5 < ramp.color_ramp.evaluate(0.75)[0] < 3
    print("Verified daylight")


if __name__ == "__main__":
    if sys.argv[-2:] == ["--", "verify"]:
        verify()
    else:
        unittest.main()
