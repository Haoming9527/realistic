"""Disposable PythonScript commandlet fixture. No level is saved."""

import json
import os
import sys
from pathlib import Path

import unreal as ue

sys.path.insert(0, os.environ["BOUNDS_SCRIPTS"])
from scene_bounds import unreal_bounds

editor = ue.get_editor_subsystem(ue.EditorActorSubsystem)
mesh = ue.load_asset("/Engine/BasicShapes/Cube")
if not mesh:
    raise RuntimeError("Engine basic shapes are required")
parts = {}
try:
    for key, center, scale in [
        ("base", (350, 200, -25), (8, 6, 0.5)),
        ("load", (350, 200, 50), (3, 2, 1)),
    ]:
        actor = editor.spawn_actor_from_class(
            ue.StaticMeshActor, ue.Vector(*center), transient=True
        )
        parts[key] = actor
        component = actor.get_component_by_class(ue.StaticMeshComponent)
        component.set_mobility(ue.ComponentMobility.MOVABLE)
        component.set_static_mesh(mesh)
        actor.set_actor_scale3d(ue.Vector(*scale))
    before = unreal_bounds(parts)
    parts["load"].set_actor_location(ue.Vector(350, 200, 52), False, True)
    path = Path(os.environ["BOUNDS_OUTPUT"])
    path.write_text(json.dumps([before, unreal_bounds(parts)]), encoding="utf-8")
finally:
    for actor in parts.values():
        editor.destroy_actor(actor)
