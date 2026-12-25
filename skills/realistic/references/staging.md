# Put a reflection or a shadow in the shot

Pick a point in the finished frame and a real surface under it. Use [stage.py](../scripts/stage.py) in a Blender builder to work back to a source, an opening or a shadow caster. The helper leaves the scene untouched.

Set `skill_dir` to the installed `realistic` folder. Update the scene after moving the camera.

```python
import sys
from pathlib import Path
import bpy

sys.path.insert(0, str(Path(skill_dir).resolve().parent))
try:
    from realistic.scripts import stage
finally:
    sys.path.pop(0)

scene = bpy.context.scene
graph = bpy.context.evaluated_depsgraph_get()
```

Use the active uncropped perspective or orthographic camera. Frame coordinates run from `(0, 0)` at the upper left to `(1, 1)` at the lower right. For the center of output pixel column 222, row 81, use `stage.pixel_uv(scene, 222, 81)`. Pixel indices start at zero and include the render percentage.

Each plane is a pair of **world point and world normal**. Face the mirror or receiver toward the camera. For a scaled mesh, transform the face normal by the inverse transpose of the object's world 3×3 matrix. Distances are in Blender units.

## Frame a doorway in a mirror

Suppose the camera looks along +Y from Y = −5 at a mirror on Y = 0. A curtain hangs on Y = −2 and a doorway stands behind the camera on Y = −7.

```python
mirror = ((0, 0, 0), (0, -1, 0))
path = stage.reflection(scene, graph, (0.70, 0.45), mirror)
gap = path.at(((0, -2, 0), (0, 1, 0)))
door = path.at(((0, -7, 0), (0, 1, 0)))
print(path.hit, gap, door)
```

Check that `path.hit` sits inside the silvered glass. Center the opening at `gap` and place the intended doorway detail at `door` if the set allows. The reflected subject can be behind the camera. Repeat for both edges of a wide subject to size the opening.

## Land a wheel's shadow on the floor

Choose where the **hub's shadow** should fall. With the sun fixed, intersect its path with the plane at hub height. For a wheel of radius 0.35 on Z = 0, the tire should touch the floor directly below the proposed hub.

```python
floor = ((0, 0, 0), (0, 0, 1))
uv = (0.24, 0.71)
sun = scene.objects["Sun"]
axis = sun.evaluated_get(graph).matrix_world.col[2].xyz
path = stage.sunlight(scene, graph, uv, floor, toward_sun=axis)
hub = path.at(((0, 0, 0.35), (0, 0, 1)))
```

With the wheel fixed instead, pass its actual hub center as `through`. The resulting unit vector points from the floor toward the sun. A Blender Sun emits along local −Z. For an unparented, unconstrained Sun in Euler mode, aim it as follows if lighting changes are allowed.

```python
hub_center = scene.objects["Hub"].evaluated_get(graph).matrix_world.translation
path = stage.sunlight(scene, graph, uv, floor, through=hub_center)
sun.rotation_euler = path.direction.to_track_quat("Z", "Y").to_euler()
```

Use the actual center if the hub's origin is offset. To test a shutter on X = 3 between the wheel and the sun, compare `path.at(((3, 0, 0), (1, 0, 0))).z` with the height of its bottom edge. If the ray meets the closed part, the wheel's shadow will fall in shade.

## Verify the real set

The helper projects the surface hit back into the camera and checks clipping. It rejects intersections behind the ray origin, sunlight below the receiving face and rays almost parallel to a plane (absolute dot product of unit ray and normal below 0.000001). A nearly grazing ray can put a proposed source far outside the room. Check the actual horizon and available space.

These planes extend forever. Confirm the finite mirror, gaps, obstructions and lit area with [blocking](blocking.md), [reflected sightlines](sightline.md) or [light paths](lightpath.md) in a tight region around the target. For a thin spoke, [sample the visible disk of the Sun](lightpath.md#will-a-fine-shadow-survive) before relying on its shadow. Inspect blur and contrast in the next permitted picture.
