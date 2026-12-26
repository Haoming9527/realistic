# Check what the camera can actually see

A complete modeled object can be invisible behind the set. A perfectly reflective surface can miss the object it was meant to reflect. Check both paths before spending samples on light.

## From Blender

Give the subject, the reflecting surface and any optically clear layer distinct object names. Save a working copy with the camera active. Run from your project folder with a trusted scene. Substitute its file, object names and image regions in the examples below.

```sh
blender -b scene.blend --python-exit-code 2 --python "$R/scripts/sightline.py" -- \
  --subject '^Lantern' --reflector '^Mirror' --columns 96
```

To test only the primary view, omit `--reflector`. Use `--through '^Clear cover'` for a pane that light can cross without meaningful distortion. The selectors are case-insensitive regular expressions on object names. Use `--min-direct 0` if only the reflected object belongs in frame. Increase the grid density for a narrow subject or a long lens.

**Check a particular part of the picture.** A sign might reflect in the roof when the brief calls for the hood. Use a crop of the existing frame to choose a rectangle. Divide its left and right edges by the image width and its top and bottom edges by the height. Origin is at the upper left. Aim for a patch inside the intended surface. Sample only that rectangle without moving the camera.

```sh
blender -b scene.blend --python-exit-code 2 --python "$R/scripts/sightline.py" -- \
  --subject '^Neon' --reflector '^Body' --region .25 .49 .53 .62 \
  --columns 120 --min-direct 0 --min-reflected 10
```

The grid now fills the region. The sign itself is outside this rectangle, so test direct visibility in a separate full-frame call. The field `reflected_sample_bounds` gives the minimum and maximum coordinates of successful sample centers in full-frame fractions. It is empty (`null`) when no path reaches the sign. Sparse points can span a wide area with very little coverage. Check the hit count and full-size picture too.

For an existing build script, the same test can run just before rendering.

```python
import os
import sys
import bpy
from pathlib import Path
sys.path.insert(0, str(Path(os.environ["R"]).absolute().parent))
try:
    from realistic.scripts import sightline
finally:
    sys.path.pop(0)

scene = bpy.context.scene
graph = bpy.context.evaluated_depsgraph_get()
report = sightline.inspect(scene, graph, subject="^Lantern", reflector="^Mirror")
print(report)
```

## A joint at a known point

Use [the assembly example](../scene/assembly.md#can-the-camera-see-the-join) with `--joint X Y Z` and `--beside` to examine one intended contact. Supply world coordinates in Blender units. Use separate, narrowly named mesh groups for the object and its support. This replaces `--region`. Here `--columns` sets the side length of a square in output pixels, with one ray per pixel center. The square clips to the picture edges. A point outside the camera frustum produces an input error. To measure the same visible boundary in an existing full-size PNG, add `--image`.

- **Fit.** Use individual meshes. The check rejects selected dependency graph instances because the same name can identify several placements. For each group, `joint` reports a nearby evaluated mesh point and `offset_bu` from the proposed point. It uses local closest points transformed to world space. With nonuniform scale or shear these are upper bounds. Neither offset measures penetration, load or the signed distance between the two meshes.
- **Visibility.** `center_px` is measured from the top left. `visible_samples` counts first hits on the selected object inside the patch. `others_in_view` lists up to six more objects in that group. A hit can land on any part of an object within the square. A foreground piece can hide the exact joint.
- **Decision.** Compare both results. Two parts separated in depth can share a screen edge. Two touching parts can hide behind a rail. `passed` still reports only the requested direct and reflected counts. Check the picture before deciding to move or rebuild anything.

## Does the reflection show up in the picture?

A wet footpath can reflect a shoe toward the camera while the shoe barely shows in the finished frame. Use an existing opaque SDR PNG from that camera and frame. Keep its full render dimensions and original pixel positions. The check uses FFmpeg and accepts up to 64 megapixels. It checks dimensions only. A different frame, crop, stabilization or lens distortion can put the samples in the wrong place.

```sh
blender -b scene.blend --disable-autoexec --python-exit-code 2 -P "$R/scripts/sightline.py" -- \
  --subject '^Shoe' --reflector '^Wet path' --frame 42 --min-direct 0 \
  --region .30 .65 .70 .95 --columns 96 --image 0042.png --pair-radius 24
```

Omit `--frame` to use the saved time. Include some of the surrounding reflector in the region. Each reflected subject sample is paired with the nearest control pixel on the same evaluated reflector object and material. A control reflects another object or the world. One control can serve several samples. The default search radius is 64 pixels.

When nearby pixels share the same blur, adjust `--columns` to space sample centers about one blur disc diameter apart and compare several regions.

Read `reflection_contrast.pairs` first. Zero pairs gives a reason and null measurements. Check the region, grid spacing and material boundaries before widening the radius. The `median`, `p10` and `p90` summarize **reflected subject minus control** in displayed luma on a 0–255 scale. A negative median means the reflected subject usually reads darker. A positive one means brighter.

A value near zero can accompany a faint return, a color difference at equal brightness or a mixture of bright and dark details. Check the spread and inspect the existing picture at delivery size. Surface texture, other light, roughness, grading and blur all affect these pixels. This comparison cannot isolate the subject's contribution and never changes `passed`.

## Does the boundary read?

An object can reflect correctly while its supporting surface is hard to recognize. For adjacent objects with different names, trace the meeting edge in an existing full-frame PNG. In this example the subject is the water itself. Choose the rectangle from the saved picture. Use the same camera, region and grid across revisions.

```sh
blender -b lane.blend --disable-autoexec --python-exit-code 2 -P "$R/scripts/sightline.py" -- \
  --subject '^Water' --beside '^Stone' --region .05 .6 .95 .98 \
  --columns 120 --image lane.png
```

Start with `boundary.contacts`, the number of horizontal and vertical neighbors on opposite surfaces. A usable `span` has two consecutive cells on each side. Omit the image for this geometry check. Empty coverage can mean a blocked view, a narrow feature or a selection error. The command's `passed` field checks only the requested direct and reflected hit counts. Always read `boundary` separately.

For each span covering four distinct pixels, compare the luma step **across** the boundary to the steps **within** the two sides. The report gives the number measured and the median of each absolute step in display levels from 0 to 255. For each span, subtract the mean of the two local steps from its crossing step. The median of these differences is `excess`. A flat gradient can have a large step but little excess. Missing data gives `null`, separate from a measured zero.

If a repair preserves the geometry and the contrast falls sharply, look for a lost transition in the picture. Check both sides before changing anything. A harsh black cut can score high. A subtle color change can read clearly at equal luma. Never maximize this measure or use it to grant approval. It reports adjacency in projection, even across a gap in depth. It cannot locate boundaries painted within a single mesh. Blur, displacement, lens distortion and transparent geometry can move the visible boundary away from the selected samples.

## Act on the evidence

- **Zero direct hits**. Inspect the most common first surfaces. Check for a wall across the view, a camera embedded in a prop, clipped near geometry or a target outside the field of view. Move an unconstrained camera into a plausible position. For a locked view repair the misplaced geometry.
- **The reflector is in view but the subject is missing from it.** Imagine the virtual subject mirrored across the real surface. The line from the eye to that virtual subject must cross a visible reflective area. Check the surface height, blockers and reflected directions. Adjust only the parts the brief leaves open.
- **Both counts are positive.** Check their size relative to the grid. A single ray may hit the corner of an object the viewer should easily recognize. Verify adequate coverage at delivery size. Confirm the material actually reveals the reflected object in the picture.

The script samples a regular grid through the active camera and counts first hits. On the reflector it follows one perfect specular bounce about the geometric normal. Each required path defaults to one hit. Set project-specific floors with `--min-direct N` and `--min-reflected N`. Check the printed `passed` field. An unmet minimum exits 1. Invalid inputs stop the script.

The rays use evaluated viewport geometry at the selected frame, with a full-frame perspective or orthographic camera. They ignore shaders, masked regions, transmittance, roughness, refraction, displacement at render time, compositing, blur and exposure. After 48 ignored layers the check stops. A miss can be caused by sparse sampling. A geometric path does not prove that an image looks real. For [film review](../review/blind-review.md), use this test without extra renders.
