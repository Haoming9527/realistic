# Exposure across a lighting change

Use exposure adaptation when the intended camera would meter a changing scene. Keep it fixed for product comparisons, physical experiments, locked grades and any shot where darkness is intentional. Decide whether the camera is carried, mounted or stationary before adding movement.

## Meter the light once

Choose a patch of the subject or a representative part of the frame. Feed `meter` a small set of **scene-linear sRGB** triplets from this region, before exposure and tone mapping. It uses median luminance to ignore a few hot pixels. Avoid changing the patch from a dark object to a white wall. That would confound reflectance with illumination. Supply a calibrated lighting zone instead if the target moves out of sight.

Set `reference` to the meter reading in the correctly graded opening view. The controller starts at zero compensation, closes faster in bright light and recovers slowly in shade. The default time constants are 0.22 and 0.95 seconds. Compensation stops at ±2 stops. Set `limit` to 0 to lock it. Use one controller per uninterrupted shot. For a replay, restart from the first frame and replay the same meter values and time steps.

## Blender

Use [adaptation.py](../../scripts/camera/adaptation.py) with the [director track](director.md) in a fresh active scene at the final frame rate. Add the skill's `scripts` directory to Python's import path. This creates camera keys and writes **scene-wide display exposure** keys. Start with a clean scene copy. Existing exposure keys in the active action and exposure drivers block the operation. Check for NLA overrides separately.

```python
from camera.adaptation import blender_shot, readings

# Supply (frame, linear luminance) pairs spanning the shot.
light = readings(meter_samples)
scene.camera = blender_shot(scene, track, light, reference=light[0])
```

Use the two or three permitted linear stills or existing light estimates. The helper interpolates sparse readings in stops. For a sharp transition, use readings on either side of the threshold or supply the full per-frame list directly. The first and last frames must match the shot. Walking adds gentle lateral and vertical motion from distance traveled. Leave it off for smooth tracks. When focusing, measure depth along the optical axis in metres. For a scene-linear EXR finish, transfer each keyed exposure as a multiplier of `2 ** exposure` in the grade exactly once.

## Three.js

Copy [adaptation.mjs](../../scripts/camera/adaptation.mjs) into the project. Use a metre-scale, unparented perspective camera and an exposure-aware display transform. Set `initialMeterReading` from the approved opening exposure. For a fixed or mounted camera pass zero walking distance. With [walk controls](../three/walk.md), use the distance returned after collisions. At a wall the step phase stops and the residual sway eases out. Keep the same camera state for picking if pixel-accurate selection is needed.

```js
import { Response, withCamera, readMeter } from './adaptation.mjs';
const response = new Response({ reference: initialMeterReading });
let level = initialMeterReading;

function draw(dt) {
  const moved = controls.update(dt); // elapsed seconds in, actual metres out
  const state = response.step(level, dt, moved);
  withCamera(renderer, camera, state, () => renderer.render(scene, camera));
}
```

Update `level` from a lighting zone or a reduced linear HDR target. For example, run the following after writing a 16 × 16 RGBA `FloatType` target with opaque subject samples. Use one asynchronous read at a time at a low cadence. On devices without floating-point readback keep the calibrated zone value. An empty transparent meter must be repositioned.

```js
level = await readMeter(THREE, renderer, reducedTarget);
```

The draw callback is synchronous. Camera and renderer state are restored afterward. For optional thin-lens sampling, pass a fifth argument such as `{focusM: 4, fStop: 5.6, sensorMM: 36, u, v}` for each uniformly distributed unit disk sample. Use the same optical-axis depth and horizontal sensor width as Blender. Accumulate the samples in linear HDR at one instant, apply the returned state's `2 ** state[0]` multiplier in the final display pass, and tone map once. A single offset sample alone creates parallax. Omit this option for an ordinary real-time draw.

## Calibrate optical light falloff

Use this optional pass only if the reference lens loses light away from the center. Sample a uniformly lit neutral card at the same aperture and focal length. Measure the difference in stops with `log2(center / corner)` on linear values. Both implementations use the same radial attenuation, calibrated at the image corner. A half-stop retains about 71% of the corner light. Pixel locations, framing, center exposure and alpha stay fixed.

Start at zero. Skip the pass if the source already includes the falloff. Use square pixels and apply it to the complete linear image before the display transform.

- **Blender** · After loading a floating-point RGBA EXR, call `from camera.adaptation import lens_falloff`, then `graded = lens_falloff(image, corner_stops=0.5)`. The helper uses Blender's NumPy and returns a new floating-point image. Save it through the intended view transform, then release that copy before processing another frame. Zero returns the original image.
- **Three.js** · Import `lensFalloff` from the same module as `Response`. Set the material on a full-screen `PlaneGeometry(2, 2)` to `lensFalloff(THREE, linearTarget.texture, width / height, 0.5)`. Disable frustum culling on this quad. Feed it the current frame and draw into a different target or the screen. Update `material.uniforms.aspect.value` on resize. Dispose of it with the other passes. It includes the renderer's output transform when drawing to screen.

## Check the move

Check the actual transition at the intended pace. For free movement, test both directions. Verify that highlights recover promptly, shadows open more slowly, and a stationary subject settles without pumping. Compare exposure at equivalent elapsed times at two frame rates. Check that a point on the focus plane stays fixed across aperture samples and a nearer edge spreads. Freeze adaptation, motion and aperture sampling before a [threshold regression test](../scene/experiments.md).
