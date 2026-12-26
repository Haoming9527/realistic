# Build a large environment

## Lock a shared space

Choose scale cues already present in the brief. Check how near and distant forms overlap, where the viewer meets the subject and what crosses the light before it reaches the subject. Preserve the requested composition.

For a level camera looking along +Y, horizontal sensor fit, square pixels and zero horizontal shift, the horizontal half-width at forward depth `d` is `h = d * sensor_width / (2 * lens)`. The vertical limits relative to the eye are `2*h*shift_y ± h*height/width`. Use matching units for lens and sensor. A small upward shift can show more ceiling while preserving upright verticals. Check the nearest corners against the actual camera. Preserve any locked camera.

## Split the build early

For independent parts that benefit from parallel work, split the build when permitted. Give every builder the same short contract.

- Record axes, units, working origin, eye, direction, lens, shift, aspect ratio, light direction, palette and output time.
- Define each module’s extent in metres and where it meets its neighbours. Agree who builds each shared feature. For a hinged door, match the opening and pivot and check clearance through the swing.
- Use the project's assembly interface. Coordinate changes to the shared world, camera, lighting and output. Leave time to assemble, check contact, render and get independent feedback.

Start where the viewer can judge scale. For a facade, inspect the near profile, supports and depth behind any glazing. For terrain, establish drainage and silhouette before cutting smaller channels. Match structural dimensions where the design repeats. Vary wear and light where their causes differ.

Check one relationship that spans modules, such as a stair meeting a landing, with [world bounds](geometry-check.md). If the scene strains the device, [compare measured costs](progress.md) before simplifying a distant region. Preserve the near silhouette, reflections and variation that make each place distinct.

## Light the whole space

Trace a shared light across the visible depths. A grazing key can reveal a foreground profile while picking out a distant edge. Give shiny surfaces an environment to reflect. Check that bright sources leave the intended silhouette readable. Preserve deliberate backlight.

Use an existing preview to compare the shadow side to the background. If two forms merge, check the overlap and sources of indirect light. Where haze matters, compare the distance through the medium with the contrast lost at each depth.

## Assemble in Blender

[parts.py](../../scripts/parts.py) supplies editable mesh builders. For a structure made of rectangular members, pass the destination collection and one tuple per member from the design. Use world endpoints, full section dimensions in metres and the assigned material.

```python
import os, sys
sys.path.insert(0, os.path.join(os.environ["R"], "scripts"))
import parts as p

def add_members(collection, members):
    previous = p.TARGET
    try:
        p.TARGET = collection
        for name, start, end, width, depth, material in members:
            p.bar(name, start, end, width, depth, material)
    finally:
        p.TARGET = previous
```

Use `boxes(name, [(center, size), ...], material, bevel=0)` to batch axis-aligned pieces. Anchor [mapped materials](../blender/surfaces.md) to moving subjects with UV or object coordinates. Where a reflection matters, [trace its path](../blender/staging.md) from the visible surface to the source. Check highlight width and contrast in the actual image.

For a single [photograph](../workflow/photograph.md), inspect the complete frame before spending the remaining budget on detail. After assembly, the same [independent review](../review/blind-review.md) applies to the entire shot.
