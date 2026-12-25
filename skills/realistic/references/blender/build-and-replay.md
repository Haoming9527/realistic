# Build from a prompt and keep it reproducible

## Decide what stays fixed

For a new prompt, choose dimensions from a real example. Translate the action into one light path, contact or movement a viewer should see. Pick a familiar object for scale and a feature that tells the viewer where they are. Keep them readable together in the first permitted image.

For the same prompt in a fresh session, a new build can differ. A random seed controls a particular generator. It cannot lock an agent's design choices. For the **same scene**, open the user's saved project and consult its recipe. Recover the original camera, geometry, materials, assets, versions and finishing steps. Preserve the original files. For a change of subject or setting, carry over only the requested constraints. A previous scene is never an automatic starter for another prompt or a comparison.

## Set up a new Blender shot

Use this recipe for a fresh daylight scene. Substitute the shot's own dimensions, viewpoint, light and exposure. Choose the light from an observed effect. For a subject lit by a gap, [solve the direction](staging.md) from the receiver through the gap. For a lamp-lit interior or a night exterior, skip the sky helper and place the actual sources. Use the display and tools of the target renderer for web work.

Set `R` to the installed directory containing SKILL.md. Run inside Blender with a fresh scene, no camera, lights or world and no existing compositor. Set the output size and pixel aspect before the camera. The helpers do not render or save.

```python
import os, sys, bpy
sys.path.insert(0, os.path.join(os.environ["R"], "scripts"))
import daylight, parts, stage
from media import develop

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.seed = 19
daylight.agx(scene, exposure=0)
camera = daylight.camera(
    scene, eye=(0, -6, 1.5), subject=(0, 0, 2), lens_mm=45,
    uv=(.4, .46), level=True, f_stop=8,
)
sun, sky = daylight.sky(
    scene, toward_sun=(1, -2, 3), sun_strength=3, sky_strength=.4,
)
mode = develop.setup(scene, threshold=1.5, strength=.04, denoise=True)
bpy.context.view_layer.update()
```

- [Camera and daylight](../../scripts/daylight.py) use world coordinates and linear color. The subject lands at a fraction of the image measured from the top left. A level camera uses lens shift to place it. Move the eye for perspective before adjusting the lens. The sky is a soft directional gradient that follows the Sun. Use measured lighting or a suitable environment when available. Check that the light enters the room and falls on the target.
- [Construction](../scene/large-scenes.md#assemble-in-blender) includes the `parts` API for editable profiles, batched boxes, tubes, bars and lettering. Model what will appear in reflections, including surfaces outside the frame. Use the [surface helpers](surfaces.md) for layered wetness or deposits. Trace the actual hit with `stage` before adjusting a mirror.
- [Finishing](../../scripts/media/develop.py) is optional for new single-layer AgX stills. Start with zero glow for neutral work. Compare bright edges at native size. `oidn` means the compositor uses guided denoising. `raw` means it leaves the render unfiltered before any requested effects. In that case preserve enough sampling time. Keep the existing finish on a locked shot. Do not apply AgX twice.

## When a still has no guided denoiser

If Blender lacks Open Image Denoise, disable unsupported Cycles denoising. For a new Blender 4.x still with a trusted OIDN 2 development package, [save color, albedo and normals in the same render](cpu-still.md). Reuse those aligned passes for the CPU finish. This avoids rebuilding the scene when only the finish needs a correction.

For a noisy, already developed RGB8 still, preserve the original and choose one filter. With NumPy and Pillow, the [edge-aware filter](../../scripts/media/clean_still.py) protects narrow strokes and rejects strong color changes. Start at half strength to retain isolated glints. Full strength can remove single-pixel highlights.

```sh
python3 "$R/scripts/media/clean_still.py" raw.png clean.png --strength 0.5
```

With only FFmpeg available, try a conservative patch filter.

```sh
ffmpeg -v error -nostdin -n -threads 1 -filter_threads 2 -i raw.png -vf "format=gbrp,nlmeans=s=5:p=5:r=13,format=rgb24" -frames:v 1 -threads 1 -update 1 clean.png
```

Inspect the same flat shadow, thin edge and fine texture before and after. If the filter erases real detail, reduce strength or keep the original. Confirm color and size. Send only the chosen finished picture for review. This fallback is for stills. Independent processing across a movie can make detail crawl.

## Save a recipe

Keep an editable scene, its permitted dependencies, an original prompt text file and the delivered media together. For a timed project save the last completed candidate and its matching project before attempting a revision. Record the actual seed, tool versions, sampling cap, resolution, camera, final review status and any outside finish. Mark unknowns honestly. Include full source and rights notices for shareable assets.

[recipe.py](../../scripts/recipe.py) records selected files and replay steps. It works for Blender, film and web projects and requires only Python 3.9+. Example for a directory named `shot` with the files already inside it. Substitute actual values.

```sh
python3 "$R/scripts/recipe.py" create shot \
  --prompt prompt.txt --tool "Blender 4.0.2" \
  --model "unknown" --effort "unknown" --revision "local" \
  --seed cycles=19 --file project scene.blend --file image still.png \
  --step "Open scene.blend and select the saved camera." \
  --step "Render frame 1 with the stored settings."
python3 "$R/scripts/recipe.py" verify shot
```

Repeat `--file source path` for scripts and `--file artifact path` for textures, sound and other dependencies. Paths are relative to the bundle. Use a new folder per version. Inspect the selected files and verbatim prompt and notes before sharing. Compare the result to the original using the same display transform. Verification checks the declared bytes against a trusted manifest. It cannot guarantee completeness, authenticity or identical rendering across hardware. Replay steps are plain text. Inspect unfamiliar scripts before running them.
