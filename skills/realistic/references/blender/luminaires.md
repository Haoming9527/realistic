# Aim a fixture or rotate an environment

Use [luminaires.py](../../scripts/luminaires.py) in Blender 4+ Cycles. The [daylight preset](blender-kit.md) pairs a procedural sky with a Sun. For a specific fixture, beam or highlight, choose the matching example below and supply your own coordinates and asset paths. Each call adds one editable source. Preserve locked lighting. Use the installed skill's scripts folder on `sys.path`.

## Place a reflection

For a strip reflected in a level tabletop at Z = 0, choose the center of the highlight in upper-left camera UV. Put the strip on that reflected ray and aim it back at the hit.

```python
import bpy
import luminaires as lights
import stage

scene = bpy.context.scene
graph = bpy.context.evaluated_depsgraph_get()
table = ((0, 0, 0), (0, 0, 1))
ray = stage.reflection(scene, graph, (.6, .7), table)
strip = lights.area(scene, "Soft strip", ray.hit + 2 * ray.direction, ray.hit,
                    size=(1.4, .12), watts=65, spread_deg=90, roll_deg=15)
```

Confirm the hit lies on the actual table. Check the footprint and intervening objects with [glints](glints.md). Change width and height to shape the streak. Roll turns the long axis about local +Z. Spread controls the full emission angle from 0 to 180 degrees. Use a pair of dimensions for `RECTANGLE` or `ELLIPSE`, a single side for `SQUARE` or diameter for `DISK`.

## Light a subject

Choose the call that matches the physical source. Positions, targets, dimensions and radii use world Blender units. The examples assume one metre per unit. RGB is linear. The power settings are starting points for the scene.

```python
globe = lights.point(scene, "Pendant", (0, 1, 2.3), watts=15,
                     radius=.08, rgb=(1, .59, .31))
pool = lights.spot(scene, "Track", (2, -1, 3), (0, 1, .8), watts=90,
                   radius=.03, beam_deg=35, blend=.25)
sun = lights.sun(scene, "Late sun", (8, -2, 3), (0, 0, 0),
                 strength=2, diameter_deg=.53)
```

A larger radius softens cast shadows. Spot blend (0–1) softens the cone edge. At distance *d*, the outer diameter on a perpendicular wall is approximately `2 * d * tan(radians(beam_deg / 2))`. Use a full beam angle of 1–180 degrees. For a Sun only the direction from origin to target matters. Its angular diameter controls shadow softness. [Check the landing point](staging.md).

## Use a measured beam

```python
fixture = lights.point(scene, "Wall wash", (1, 0, 3), target=(1, 2, 1),
                       watts=1, ies="assets/wash.ies", roll_deg=90)
```

Use a UTF-8 or ASCII profile with `TILT=NONE`. The helper embeds it as editable text and connects the [IES Texture](https://docs.blender.org/manual/en/latest/render/shader_nodes/textures/ies.html) to emission strength. Use a point for the full distribution. A spot clips it to its cone. Check an asymmetric pattern against the fixture diagram and adjust roll. The helper checks the tilt declaration only. Confirm the pattern and brightness in the next permitted view. No lux calibration is implied.

## Rotate a local panorama

```python
world = lights.hdri(scene, "assets/courtyard.exr", rotation_deg=35, strength=.6)
```

Use a floating-point equirectangular HDR or EXR. Positive angles turn the panorama from +X toward +Y about world +Z. Match a bright landmark to its reflection before changing strength. Avoid adding a second Sun when the panorama already casts the desired shadow.

An existing world requires `allow_existing=True`. The old local world is retained on save. Existing lamps, camera and exposure stay in place. Include the external panorama with the project or pack its image. Use paths relative to the working directory or `//` relative to the saved blend file.
