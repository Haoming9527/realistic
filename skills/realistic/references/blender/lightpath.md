# Does direct light reach the visible surface?

Suppose a patch of sun should cross the floor beside a door. An open doorway can admit sunlight onto floorboards that the camera cannot see. Sample the part of the frame where the patch belongs, then trace from each visible floor sample back to the sun. An offscreen awning can block these rays.

Run from your project folder with a trusted Blender scene. The check uses the active camera and makes no pictures.

```sh
blender -b scene.blend --python-exit-code 2 --python3 "$R/scripts/lightpath.py" -- \
  --receiver '^Floor' --light 'Afternoon sun' --frame 42 \
  --region .25 .45 .80 .90 --columns 64 --min-lit 10
```

Use the exact light **object** name. The receiver is a case-insensitive regular expression on object names. Omit `--frame` to use the saved time. The four region edges are left, top, right and bottom in fractions of the full frame, measured from the upper left. Omit the region to sample the whole frame. The grid fills the selected rectangle. Increase `--columns` for a narrow beam or trim the rectangle around the intended patch.

## Read the counts

Compare `receiver_hits` with `rays` first. If the camera misses the receiver, check `main_surfaces`, framing and clipping with the [camera sightline check](sightline.md). Every visible receiver hit goes into exactly one group, in this order.

- **`backfacing`** counts geometric normals facing away from the source or parallel to its rays. Check face winding and the source side.
- **`outside_cone`** counts remaining points outside a spot beam or the emitting side and spread of an area lamp. Check aim and beam width.
- **`blocked`** counts receiver points with every eligible path intercepted. `blockers` lists the six most frequent first obstacles by shadow ray count. A different part of the receiver itself can cast a shadow.
- **`lit`** counts the remaining open paths. Compare it with `receiver_hits` to estimate how much of the visible patch has a direct path. Try a second region that should stay in shadow.

`passed` means the lit count met `--min-lit`, which defaults to one. A missed minimum exits 1. Set it to zero to collect counts regardless of coverage. Invalid input exits 2.

## Broad and partly hidden lights

A column can hide the center of a softbox while leaving both edges visible. For a Blender area light the helper samples across the emitting face. Run the same check with an area lamp and a tight region around the expected shadow.

```sh
blender -b scene.blend --disable-autoexec --python-exit-code 2 -P "$R/scripts/lightpath.py" -- \
  --receiver '^Floor' --light 'Softbox' --region .35 .71 .54 .81 \
  --columns 32 --area-grid 5 --min-lit 0
```

A 5 × 5 grid tests 25 paths per receiver point for a square or rectangle and 21 inside a disk or ellipse. `lit` includes both `full` and `partial`. A partial sample sees some of the lamp, whether the rest is obstructed, outside the spread or behind the surface. `blocked` means there was an eligible direction but all eligible rays were obstructed. Check `open_rays` against `eligible_rays`. On a half-screened panel a test floor had 48 partially lit points, eight fully lit and eight fully blocked out of 64. A center-only test would miss the entire penumbra.

The grid width is odd, 3–15, with 5 as the default. Cost grows with the square of that width. For a thin blocker narrow the region first, then check that counts stabilize with a finer source grid. Compare the same receiver under each key and fill light. A clear path from a second lamp can explain why the visible shadow stays faint.

## Will a fine shadow survive?

A single ray through the middle of the Sun can hit a thin rod while most of the Sun remains visible around it. Check this before spending time on fine detail. With a Blender Sun selected by name, sample its angular diameter over a small part of the frame.

```sh
blender -b room.blend --disable-autoexec --python-exit-code 2 -P "$R/scripts/lightpath.py" -- \
  --receiver '^Floor' --light 'Sun' --region .43 .73 .55 .81 \
  --columns 32 --sun-grid 9 --min-lit 0
```

The default `--sun-grid 1` follows the center. An odd width from 3 to 15 samples a disk across the light's Angle setting. A zero angle always gives one direction. Check `blocked`, `partial` and `full` across the intended shadow. In a geometry test a 2 mm strip cast a fully blocked core 5 cm from the floor. At 2 m under the same 0.53° source those points saw most of the Sun. Both positions blocked the center ray.

When a critical detail casts only a partial shadow, check how much of the source remains open. A narrow strip may need finer sampling in both the camera and the source. Try the part nearest the receiver or choose a larger existing silhouette. Preserve physical scale and the brief's lighting. Check the next allowed picture for fill light, blur and actual contrast. Avoid sharpening a shadow by drawing it on the receiver.

## Does the shadow show up in the picture?

Use a PNG you already have. Add `--image` to the ray check. Keep the exact scene, camera, frame, crop and render dimensions. Use an opaque SDR picture before any distortion, stabilization or resizing that moves pixels. FFmpeg must be available. This step does not render anything.

```sh
blender -b scene.blend --disable-autoexec --python-exit-code 2 -P "$R/scripts/lightpath.py" -- \
  --receiver '^Floor' --light 'Softbox' --frame 42 --region .35 .71 .54 .81 \
  --columns 72 --area-grid 5 --image 0042.png --pair-radius 30
```

For each fully shadowed sample, the tool looks for the nearest fully lit sample of the same object and material within the radius in pixels. The default is 64. Increase the grid density for a narrow shadow. Avoid crossing paint, wet patches, strong reflections or unrelated pools of light. A lit sample can serve more than one pair. Partly lit samples stay out of the comparison.

Read `shadow_contrast.pairs`, then `median`, `p10` and `p90`. Each difference is lit minus shadow in displayed luma from 0 to 255. A positive median means the shadow usually reads darker. A negative lower percentile can reveal a surface change or another light. Zero pairs gives null measurements. The helper checks PNG dimensions up to 64 megapixels. It cannot tell whether a file matches the scene.

For two skaters under different lights, 373 pairs under one skate gave a median of 21.8. Under the other, 226 pairs gave only 4.6 even though the blade touched the ice. Moving that blade farther into the floor would not solve the contrast problem. Check which part of the lamp is blocked, how much fill reaches the area, and the [width of the contact during exposure](../scene/detail.md). The numbers describe the whole finished picture at the sampled points, including other lights, material changes, grading and motion blur. They never decide the review or alter `passed`.

## What the test assumes

Each sampled sun direction is constant across the set and extends beyond the camera's far plane. Point and spot rays end at the source center. The test ignores point and spot radius, spot falloff, power, light linking, indirect light, materials and exposure. Even a zero-power lamp can have a clear path. The counts describe geometric visibility. They cannot determine irradiance or shadow contrast.

Both paths use evaluated viewport geometry for an uncropped perspective or orthographic camera. Objects hidden from rendering are skipped. Camera and shadow rays respect their respective object visibility flags. Glass and alpha textures count as solid. Use `--through '^Clear pane'` to skip named objects along **both** paths when straight transmission is a fair approximation. The helper omits refraction and absorption.

Shadow rays start just off the surface to suppress numerical self-hits. The offset is one micrometre in scene units or one millionth of the distance from the world origin, whichever is larger. Work near the origin when checking tight gaps. Sparse samples can miss thin obstructions. Confirm the effect in the next permitted picture.
