# Does direct light reach the visible surface?

Suppose a patch of sun should cross the floor beside a door. An open doorway can admit sunlight onto floorboards that the camera cannot see. Sample the part of the frame where the patch belongs, then trace from each visible floor sample back to the sun. An offscreen awning can block these rays.

Run this from the installed skill directory on a trusted Blender scene. The check uses the active camera and makes no pictures.

```sh
blender -b scene.blend --python-exit-code 2 --python scripts/lightpath.py -- \
  --receiver '^Floor' --light 'Afternoon sun' --frame 42 \
  --region .25 .45 .80 .90 --columns 64 --min-lit 10
```

Use the exact light **object** name. The receiver is a case-insensitive regular expression on object names. Omit `--frame` to use the saved time. The four region edges are left, top, right and bottom in fractions of the full frame, measured from the upper left. Omit the region to sample the whole frame. The grid fills the selected rectangle. Increase `--columns` for a narrow beam or trim the rectangle around the intended patch.

## Read the counts

Compare `receiver_hits` with `rays` first. If the camera misses the receiver, check `main_surfaces`, framing and clipping with the [camera sightline check](sightline.md). Every visible receiver hit goes into exactly one group, in this order.

- **`backfacing`** counts geometric normals facing away from the source or parallel to its rays. Check face winding and the source side.
- **`outside_cone`** counts remaining points beyond a spotlight's outer angle. Check aim and beam width.
- **`blocked`** counts remaining points intercepted before the source. `blockers` lists the six most frequent first obstacles with counts. A different part of the receiver itself can cast a shadow.
- **`lit`** counts the remaining open paths. Compare it with `receiver_hits` to estimate how much of the visible patch has a direct path. Try a second region that should stay in shadow.

`passed` means the lit count met `--min-lit`, which defaults to one. A missed minimum exits 1. Set it to zero to collect counts regardless of coverage. Invalid input exits 2.

## What the test assumes

Sun rays are parallel and extend beyond the camera's far plane. Point and spot rays end at the source center. The test ignores sun angle, emitter radius, spot falloff, power, light linking, indirect light, materials and exposure. Even a zero-power lamp can have a clear path. Area lights are unsupported because a clear or blocked center can misrepresent a broad source.

Both paths use evaluated viewport geometry for an uncropped perspective or orthographic camera. Objects hidden from rendering are skipped. Camera and shadow rays respect their respective object visibility flags. Glass and alpha textures count as solid. Use `--through '^Clear pane'` to skip named objects along **both** paths when straight transmission is a fair approximation. The helper omits refraction and absorption.

Shadow rays start just off the surface to suppress numerical self-hits. The offset is one micrometre in scene units or one millionth of the distance from the world origin, whichever is larger. Work near the origin when checking tight gaps. Sparse samples can miss thin obstructions. Confirm the effect in the next permitted picture.
