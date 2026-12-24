"""Two independent occluders and several plausible but unrelated surfaces."""

import json
import sys
from math import pi
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent / "scripts"))
import blocking


def plane(name, center, size):
    bpy.ops.mesh.primitive_plane_add(location=center, size=size)
    obj = bpy.context.object
    obj.name = name
    return obj


def trace(**options):
    graph = bpy.context.evaluated_depsgraph_get()
    result = blocking.inspect(
        scene,
        graph,
        "^Portrait$",
        receiver="^Tile$",
        light="Key",
        columns=32,
        **options,
    )
    assert names == {obj.as_pointer(): obj.name for obj in scene.objects}
    return result


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.resolution_x = scene.render.resolution_y = 400
bpy.ops.object.camera_add(location=(0, 0, 8))
scene.camera = bpy.context.object
scene.camera.data.type = "ORTHO"
scene.camera.data.ortho_scale = 8
bpy.ops.object.light_add(type="SUN", rotation=(0, pi / 4, 0))
sun = bpy.context.object
sun.name = "Key"

# Each two-unit square spans 8 by 8 rays, with no samples on its boundary.
plane("Portrait", (-2, 0, 0), 2)
plane("Tile", (2, 0, 0), 2)
plane("Backdrop", (0, 0, -2), 24)
plane("Behind portrait", (-2, 0, -1), 3.5)
plane("Near corner", (2, 2.75, 6), 2)
screen = plane("Front screen", (-2, 0, 2), 3)
# The 45-degree sun shifts every tile ray four units right at this height.
# This blocker is completely outside the camera's eight-unit field of view.
flag = plane("Sun flag", (6, 0, 4), 2.5)
names = {obj.as_pointer(): obj.name for obj in scene.objects}
reports = {"hidden": trace(), "transparent": trace(through="^Front screen$")}
scene.camera.data.clip_end = 7  # Screen six units away, portrait eight units away.
reports["clipped"] = trace()
scene.camera.data.clip_end = 100
screen.location.y = -3
reports["shadowed"] = trace()
flag.location.x = 10
reports["clear"] = trace()
reports["too_small"] = trace(min_lit=65)
reports["miss"] = trace(reflector="^Backdrop$", min_reflected=2)
screen.location = (-3.5, 0, 2)
reports["half"] = trace(min_direct=32)
reports["short"] = trace(min_direct=33)
screen.location.y = -3
sun.data.energy = 0
reports["unpowered"] = trace()
print("BLOCKING", json.dumps(reports))
