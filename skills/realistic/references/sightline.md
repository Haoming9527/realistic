# Check what the camera can actually see

A complete modeled object can be invisible behind the set. A perfectly reflective surface can miss the object it was meant to reflect. Check both paths before spending samples on light.

## From Blender

Give the subject, the reflecting surface and any optically clear layer distinct object names. Save a working copy with the camera active. Use the installed skill directory as the working directory or pass the full path to the script. Run on a trusted scene.

```sh
blender -b scene.blend --python-exit-code 2 --python scripts/sightline.py -- \
  --subject '^Lantern' --reflector '^Mirror' --columns 96
```

To test only the primary view, omit `--reflector`. Use `--through '^Clear cover'` for a pane that light can cross without meaningful distortion. The selectors are case-insensitive regular expressions on object names. Use `--min-direct 0` if only the reflected object belongs in frame. Increase the grid density for a narrow subject or a long lens.

**Check a particular part of the picture.** A sign might reflect in the roof when the brief calls for the hood. Use a crop of the existing frame to choose a rectangle. Divide its left and right edges by the image width and its top and bottom edges by the height. Origin is at the upper left. Aim for a patch inside the intended surface. Sample only that rectangle without moving the camera.

```sh
blender -b scene.blend --python-exit-code 2 --python scripts/sightline.py -- \
  --subject '^Neon' --reflector '^Body' --region .25 .49 .53 .62 \
  --columns 120 --min-direct 0 --min-reflected 10
```

The grid now fills the region. The sign itself is outside this rectangle, so test direct visibility in a separate full-frame call. The field `reflected_sample_bounds` gives the minimum and maximum coordinates of successful sample centers in full-frame fractions. It is empty (`null`) when no path reaches the sign. Sparse points can span a wide area with very little coverage. Check the hit count and full-size picture too.

For an existing build script, the same test can run just before rendering.

```python
import sys
import bpy
from pathlib import Path
skill_dir = "/path/to/installed/realistic"
sys.path.insert(0, str(Path(skill_dir).absolute().parent))
try:
    from realistic.scripts import sightline
finally:
    sys.path.pop(0)

scene = bpy.context.scene
graph = bpy.context.evaluated_depsgraph_get()
report = sightline.inspect(scene, graph, subject="^Lantern", reflector="^Mirror")
print(report)
```

## Does the reflection show up in the picture?

A wet footpath can reflect a shoe toward the camera while the shoe barely shows in the finished frame. Use an existing opaque SDR PNG from that camera and frame. Keep its full render dimensions and original pixel positions. The check uses FFmpeg and accepts up to 64 megapixels. It checks dimensions only. A different frame, crop, stabilization or lens distortion can put the samples in the wrong place.

```sh
blender -b scene.blend --disable-autoexec --python-exit-code 2 -P scripts/sightline.py -- \
  --subject '^Shoe' --reflector '^Wet path' --frame 42 --min-direct 0 \
  --region .30 .65 .70 .95 --columns 96 --image 0042.png --pair-radius 24
```

Omit `--frame` to use the saved time. Include some path around the reflected shoe in the region. Each reflected subject sample is paired with the nearest control pixel on the same evaluated reflector object and material. A control reflects another object or the world. One control can serve several samples. The default search radius is 64 pixels.

When nearby pixels share the same blur, adjust `--columns` to space sample centers about one blur disc diameter apart and compare several regions.

Read `reflection_contrast.pairs` first. Zero pairs gives a reason and null measurements. Check the region, grid spacing and material boundaries before widening the radius. The `median`, `p10` and `p90` summarize **reflected subject minus control** in displayed luma on a 0–255 scale. A negative median means the shoe area usually reads darker. A positive one means brighter.

A value near zero can accompany a faint return, a color difference at equal brightness or a mixture of bright and dark details. Check the spread and inspect the existing picture at delivery size. Surface texture, other light, roughness, grading and blur all affect these pixels. This comparison cannot isolate the shoe's contribution and never changes `passed`.

## Act on the evidence

- **Zero direct hits**. Inspect the most common first surfaces. Check for a wall across the view, a camera embedded in a prop, clipped near geometry or a target outside the field of view. Move an unconstrained camera into a plausible position. For a locked view repair the misplaced geometry.
- **The reflector is in view but the subject is missing from it.** Imagine the virtual subject mirrored across the real surface. The line from the eye to that virtual subject must cross a visible reflective area. Check the surface height, blockers and reflected directions. Adjust only the parts the brief leaves open.
- **Both counts are positive.** Check their size relative to the grid. A single ray may hit the corner of an object the viewer should easily recognize. Verify adequate coverage at delivery size. Confirm the material actually reveals the reflected object in the picture.

The script samples a regular grid through the active camera and counts first hits. On the reflector it follows one perfect specular bounce about the geometric normal. Each required path defaults to one hit. Set project-specific floors with `--min-direct N` and `--min-reflected N`. Check the printed `passed` field. An unmet minimum exits 1. Invalid inputs stop the script.

The rays use evaluated viewport geometry at the selected frame, with a full-frame perspective or orthographic camera. They ignore shaders, masked regions, transmittance, roughness, refraction, displacement at render time, compositing, blur and exposure. After 48 ignored layers the check stops. A miss can be caused by sparse sampling. A geometric path does not prove that an image looks real. For [film review](blind-review.md), use this test without extra renders.
