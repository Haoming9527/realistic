# Build a large environment

## Lock a shared space

Set a familiar height at the near edge, a readable subject in the middle distance and a landmark far enough away to reveal scale. Draw three lines through the lens. Where does the architecture converge? Where does the eye meet the subject? What crosses the light before it reaches the subject? Leave room for its shadow or reflection.

For a level camera looking along +Y, horizontal sensor fit, square pixels and zero horizontal shift, the horizontal half-width at forward depth `d` is `h = d * sensor_width / (2 * lens)`. The vertical limits relative to the eye are `2*h*shift_y ± h*height/width`. Use matching units for lens and sensor. A small upward shift can show more ceiling while preserving upright verticals. Check the nearest corners against the actual camera. Preserve any locked camera.

## Split the build early

For independent parts that benefit from parallel work, split the build when permitted. Give every builder the same short contract.

- Record axes, units, working origin, eye, direction, lens, shift, aspect ratio, light direction, palette and output time.
- Give each module one responsibility, an envelope in metres and the exact points where it meets its neighbours. A door needs an opening, a hinge axis and an unobstructed swing. The wall builder owns the opening.
- Each builder exports a single `build()` function. Keep scene resets, world, camera, lighting, output and rendering with one owner. Leave enough time to assemble, check contact, render and get independent feedback. Construction helpers never judge their own work.

Start where the viewer can judge scale. In a building, model the near profile, thickness, actual support, glazing depth and visible interior. In terrain, establish the drainage and silhouette before cutting smaller channels. Follow the local history of each area. Match structural dimensions where the design calls for repetition, and vary repairs, dirt and light where their causes differ.

Check one relationship that spans modules, such as a stair meeting a landing, with [world bounds](geometry-check.md). If the scene strains the device, [compare measured costs](progress.md) before simplifying a distant region. Preserve the near silhouette, reflections and variation that make each place distinct.

## Light the whole space

From the camera, trace the light across at least two surfaces at different depths. A grazing key can reveal a foreground profile while picking out a distant edge. Give shiny surfaces an environment to reflect. Keep the brightest source outside the view if looking into it would hide the subject. Preserve intentional backlight.

Use an existing preview to compare the shadow side to the background. If two forms merge, redirect a plausible bounce or change the overlap while respecting the shot. For airborne material, keep the narrow origin visible, break up the expanding volume and leave clear gaps. Depth haze should follow distance. Check the nearest subject for lost contrast.

## Assemble in Blender

[parts.py](../../scripts/parts.py) supplies small, editable mesh builders. With the installed skill path exported as `R`, run inside Blender.

```python
import os, sys, bpy
sys.path.insert(0, os.path.join(os.environ["R"], "scripts"))
import parts as p

group = bpy.data.collections.new("Canopy")
bpy.context.scene.collection.children.link(group)
p.TARGET = group
iron = p.mat("Painted iron", (.038, .081, .085), rough=.42, metal=.16, grain=.35)
p.box("Foot", (0, 0, .02), (.34, .34, .04), iron, bevel=.003)
p.cyl("Post", (0, 0, .04), (0, 0, 3.2), .065, iron, sides=32)
p.bar("Brace", (0, 0, 2.46), (.72, 0, 3.16), .065, .08, iron, bevel=.002)
p.box("Beam", (.46, 0, 3.25), (1.1, .14, .10), iron, bevel=.003)
p.TARGET = None
```

Dimensions are full extents. Bars and cylinders join two endpoints. Use `boxes(name, [(center, size), ...], material, bevel=0)` to batch rectangular pieces into a single mesh. Colors are scene-linear. Grain uses world coordinates for static architecture. Use UV or object coordinates on moving subjects. Add [mapped materials](../blender/surfaces.md) for the broad surfaces. Keep visibility checks cheap. Trace [a reflection](../blender/staging.md) from the visible floor toward a recognizable edge. Confirm that real geometry allows the light through. A clean ray proves reachability. Check highlight width, contrast and haze in the actual image.

For a single [photograph](../workflow/photograph.md), inspect the complete frame before spending the remaining budget on detail. After assembly, the same [independent review](../review/blind-review.md) applies to the entire shot.
