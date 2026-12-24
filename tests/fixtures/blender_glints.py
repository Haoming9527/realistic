"""An orthographic camera and area lamp at equal angles to a level mirror."""

import json
import sys
from math import pi
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent / "scripts"))
import glints


def scene_state():
    bpy.context.view_layer.update()
    return scene.name, {
        obj.as_pointer(): (obj.name, obj.matrix_world.copy()) for obj in scene.objects
    }


def trace(**options):
    before = scene_state()
    result = glints.inspect(
        scene,
        bpy.context.evaluated_depsgraph_get(),
        "^Mirror$",
        "Strip",
        columns=16,
        **options,
    )
    assert scene_state() == before, "Inspection renamed or moved scene objects"
    return result


def screen(name, distance):
    bpy.ops.mesh.primitive_plane_add(
        size=5, location=(distance, 0, distance), rotation=(0, pi / 4, 0)
    )
    obj = bpy.context.object
    obj.name = name
    return obj


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.resolution_x = scene.render.resolution_y = 400
bpy.ops.object.camera_add(location=(-4, 0, 4), rotation=(0, -pi / 4, 0))
scene.camera = bpy.context.object
scene.camera.data.type = "ORTHO"
scene.camera.data.ortho_scale = 4
bpy.ops.mesh.primitive_plane_add(size=12)
bpy.context.object.name = "Mirror"
bpy.ops.object.light_add(type="AREA", location=(4, 0, 4), rotation=(0, pi / 4, 0))
lamp = bpy.context.object
lamp.name = "Strip"
lamp.data.shape = "RECTANGLE"
lamp.data.size = 2
lamp.data.size_y = 1

# All reflected rays eventually reach this plane, but only beyond the lamp.
screen("Far wall", 6)
reports = {"clear": trace()}
lamp.visible_glossy = False
reports["no_glossy"] = trace()
lamp.visible_glossy = True
lamp.hide_render = True
reports["hidden"] = trace()
lamp.hide_render = False
lamp.data.energy = 0
reports["unpowered"] = trace()
lamp.data.energy = 100
lamp.data.shape = "DISK"
reports["disk"] = trace()
lamp.data.shape = "RECTANGLE"

# The shield is outside the camera frame but covers all 256 reflected rays.
shield = screen("Shield", 2.75)
reports["blocked"] = trace()
reports["through"] = trace(through="^Shield$")
shield.location.y = 2.5
reports["half"] = trace()
shield.location.y = 0
lamp.rotation_euler.y += pi
reports["reversed"] = trace()
lamp.rotation_euler.y = pi / 4
lamp.location.y = 4
reports["displaced"] = trace()
shield.hide_render = True
reports["available"] = trace()
lamp.location = reports["available"]["placement"]["center_world"]
reports["moved"] = trace()
print("GLINTS", json.dumps(reports))
