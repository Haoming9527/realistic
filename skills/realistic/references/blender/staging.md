# Put a reflection or a shadow in the shot

[Load the helper in Blender](#blender-setup) and trace the shadow or reflection your shot needs. Use world points from your geometry, the actual receiving plane and your light's object name. The first example predicts where three points on a railing cast shadows.

```python
floor = ((0, 0, 0), (0, 0, 1))
rail = {"left": (-1, 0, 1), "post": (0, 0, 1), "right": (1, 0, 1)}
cast = stage.shadow(scene, graph, rail, floor, scene.objects["Sun"])
print(cast["bounds"], cast["points"]["post"])
```

Each point gives a `world` hit, camera `uv`, `state` and `object`. Look for `clear` with the floor's name. With `no_surface` the ray reaches the mathematical plane but finds no mesh. The shadow may run past the floor. An `occluded` point names the foreground object, such as a chair hiding the post's shadow.

`bounds` gives left, top, right, bottom for anchors between the clip planes, including offscreen and occluded points. It can extend outside the frame or be `None` if no anchors qualify. Check individual states for clipping and backfaces. Hits at or behind the camera have no UV. Anchors below the plane have no hit.

For film, [check between the endpoints](#test-a-moving-camera). Both can be clear while a post hides the subject mid-shot.

## Blender setup

Export `R` as the absolute path to the installed `realistic` folder. Get the graph after scene edits. [stage.py](../../scripts/stage.py) reads the set without changing it.

```python
import os
import sys
from pathlib import Path
import bpy

sys.path.insert(0, str(Path(os.environ["R"]).absolute().parent))
try:
    from realistic.scripts import lightpath, stage
finally:
    sys.path.pop(0)

scene = bpy.context.scene
graph = bpy.context.evaluated_depsgraph_get()
```

Use an uncropped perspective or orthographic camera. UV runs from upper left `(0, 0)` to lower right `(1, 1)`. `stage.pixel_uv(scene, 222, 81)` centers a zero-based output pixel at the render percentage.

A plane pairs a **world point and world normal** facing the camera. For scaled meshes, transform normals by the inverse transpose of the world 3×3 matrix. Use Blender units.

## Land a wheel's shadow on the floor

To place a shadow at a chosen image point, trace back toward the light until the ray reaches the caster's height. This example uses a fixed Sun and a wheel whose hub sits 0.35 units above the floor.

```python
floor = ((0, 0, 0), (0, 0, 1))
uv = (0.24, 0.71)
sun = scene.objects["Sun"]
axis = sun.evaluated_get(graph).matrix_world.col[2].xyz
path = stage.sunlight(scene, graph, uv, floor, toward_sun=axis)
hub = path.at(((0, 0, 0.35), (0, 0, 1)))
```

If the wheel is fixed and lighting can change, aim an unparented, unconstrained Sun in Euler mode with zero delta rotation. Its local −Z emits light.

```python
hub_center = scene.objects["Hub"].evaluated_get(graph).matrix_world.translation
path = stage.sunlight(scene, graph, uv, floor, through=hub_center)
sun.rotation_euler = path.direction.to_track_quat("Z", "Y").to_euler(sun.rotation_mode)
```

Use the real center if the hub origin is offset. Check intervening geometry along the ray. For example, if a shutter lies at X = 3, compare `path.at(((3, 0, 0), (1, 0, 0))).z` with its bottom edge.

## Frame a doorway in a mirror

Trace from the chosen image point to the reflector, then check where the reflected ray crosses each relevant plane. In this example the camera looks along +Y from Y = −5 at a mirror on Y = 0. The reflected ray must pass through a curtain opening to reach a doorway behind the camera.

```python
mirror = ((0, 0, 0), (0, -1, 0))
path = stage.reflection(scene, graph, (0.70, 0.45), mirror)
gap = path.at(((0, -2, 0), (0, 1, 0)))
door = path.at(((0, -7, 0), (0, 1, 0)))
```

Check that `path.hit` falls on the reflective surface. Compare `gap` and `door` with the actual openings. Repeat for both edges and move only what the brief leaves free.

## Test a moving camera

For the fixed rail and floor above, find frames where any mark goes missing. Replace `Floor` with the receiving object's actual name. This samples the camera path without making pictures.

```python
saved = scene.frame_current, scene.frame_subframe
misses = []
try:
    for frame in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(frame)
        graph = bpy.context.evaluated_depsgraph_get()
        cast = stage.shadow(scene, graph, rail, floor, scene.objects["Sun"])
        for name, p in cast["points"].items():
            if p["state"] != "clear" or p["object"] != "Floor":
                misses.append((frame, name, p["state"], p["object"]))
finally:
    scene.frame_set(saved[0], subframe=saved[1])
print(len(misses), misses[:3])
```

Update any moving marks and planes inside the loop. For rigid motion use `obj.evaluated_get(graph).matrix_world @ local_point` with a local `Vector`. For deformation follow the evaluated surface. A point check cannot certify the silhouette or the interval between samples. Check subframes at fast crossings.

## Verify the real set

Keep the Sun above the receiving face and avoid grazing angles. `shadow` traces camera rays through evaluated viewport geometry. It checks object visibility and render-enabled collection paths for directly linked objects. Glass counts as solid. Check instances, render-only modifiers, holdouts and light linking separately.

A clear view cannot establish illumination. For a modeled rail, sample [direct light](lightpath.md) in a rectangle straddling its expected shadow. Substitute the floor's name and the actual region in upper-left UV.

```python
graph = bpy.context.evaluated_depsgraph_get()
patch = lightpath.inspect(scene, graph, "^Floor$", "Sun", columns=32,
                          region=(0.4, 0.45, 0.6, 0.55), sun_grid=5)
print(patch["receiver_hits"], patch["blocked"], patch["partial"], patch["blockers"])
```

Check that the floor is visible and the rail appears among the blockers. If only a fraction of the Sun is hidden, [check shadow softness](lightpath.md#will-a-fine-shadow-survive). Inspect actual contrast in the next permitted picture.
