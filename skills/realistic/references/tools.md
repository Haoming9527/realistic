# Local tools

These tools are optional. Use a helper when it answers a specific question more directly than the project’s existing tools. Use the project’s own files and settings. Numerical examples illustrate syntax. Keep tests that create geometry or change lighting in a separate copy. Export `R` as the absolute path to the installed folder containing SKILL.md. Input and output paths are relative to your project unless specified otherwise. Python 3.9+ suffices for planning, receipts, technique lookup, projection and review logs. Image comparisons and media inspection also use local FFmpeg and ffprobe. These tools never install dependencies or contact a service.

## Choose one check

For scaling, unexpected resource growth, moving a project or interrupted work, see [production checks](workflow/production.md) and use `capacity`, `growth`, `handoff` or `resume` respectively.

Use [route.py](../scripts/route.py) when you know what the viewer should see but need the first operation for this renderer. The selector reads no scene data. Follow `first` in the indicated guide, inspect the actual result against `verify` and respect `budget`. Guide paths are relative to `R`. Use the [technique index](scene/techniques.md) for effects outside its scope.

Optional examples for a moving receiver in fixed light, an existing film with a missing reflection and a controlled shadow test. Substitute the engine, output and problem. Set `PLAN` to a new file in the project for the last example.

```sh
python3 "$R/scripts/route.py" threejs interactive bounce --fixed
python3 "$R/scripts/route.py" unreal film reflection
python3 "$R/scripts/route.py" godot photo shadow --plan-out "$PLAN"
```

Use `--plan-out` only with existing [controlled captures](scene/validation.md). It writes a blank manifest for `lighting`, `shadow`, `bounce`, `reflection` or `continuity`. Supply the real paths and limits from repeat measurements. Then run the checker on the completed file.

```sh
python3 "$R/scripts/validate_scene.py" "$PLAN"
```

A moving camera cannot substitute for the fixed-camera reflection pair. A two-way continuity test needs four existing captures. If the evidence is unavailable, trace geometry or inspect state changes between poses. Keep diagnostic captures separate from the blind packet and within the user's limits. Restore the original inputs and refresh affected caches after an experiment.

## Choose an engine

Use the [shared scene schemas](scene/schemas.md) to move a camera pose, daylight direction, material settings or measured geometry between tools.

- [Blender](blender/blender-kit.md) · use editable daylight, window lights, materials and paving.
- [Three.js](three/three-kit.md) · set up environment lighting and surface response, [bake indirect light](three/bounce.md), [walk a scene](three/walk.md), [check every subject in frame](three/framing.md) and [capture browser evidence](three/browser-check.md).
- [Godot 4](godot/guide.md) · light a native scene and capture a repeatable viewport.
- [Unreal Engine 5](unreal/guide.md) · stage a Cine Camera Actor and inspect a shot in the editor.
- [Static illumination](three/hybrid.md) · compute diffuse transport and probes in Three.js or [export Cycles lightmaps](blender/bake-indirect.md).
- [Physical checks](scene/validation.md) · select and measure controlled changes in captured views.
- [Location](scene/geography.md) · align site data for Blender and Three.js.
- [Shared camera](camera/director.md) · replay tracks in Blender or Three.js and check exact poses in Godot or Unreal.
- [Regression studies](review/regression.md) · collect anonymous paired judgments when comparing alternatives.

## Inspect a scene in any of the four engines

| Decision | Inputs | Tool |
| --- | --- | --- |
| Locate a feature in depth | Calibrated photographs and landmarks | [Reconstruct positions](scene/reconstruction.md) |
| Check contacts and clearances | Selected engine objects and intended relationships | [Export bounds and measure gaps](scene/geometry-check.md) |
| Recover the visual emphasis | Corresponding regions of two pictures | [Compare lighting and color](scene/art-direction.md) |
| Protect a detail through an edit | Previously captured views or measurements | [Check the change](scene/progress.md) |

## Set up the shot

- [Set a subject in frame, light a scene and keep a replayable recipe](blender/build-and-replay.md).
- [Assemble large environments](scene/large-scenes.md) with a common scale and editable Blender parts.
- [Inspect a Blender build](blender/preflight.md) for available modules, denoising and shader inputs before writing a builder.
- [Stage a reflection or a shadow](blender/staging.md) from a desired point in the picture. Solve a gap, subject position or light direction in world space.
- [Aim a Blender light](blender/luminaires.md), use an IES profile for a measured beam or rotate a local HDRI to line up a reflection.
- [Locate an obstruction](blender/blocking.md) on the way to the subject or the light. Check the reflection in the same camera.
- [Check a joint](scene/assembly.md#can-the-camera-see-the-join) on the mesh and from the camera before moving a subject that appears to float.
- [Build a window light study](blender/starter.md) in Blender. Keep the ledge empty or include a ceramic vase and a sprig.

## Make and verify a surface

- [Choose a technique by the visible change](scene/techniques.md#match-the-effect-to-the-shot). In Blender, [shape mist or backlit wax](blender/scattering.md), [focus light through water](blender/surfaces.md#focus-sunlight-through-water) or [grow tree limbs and lightning channels](blender/branching.md).
- Connect supplied PBR maps in [Blender](blender/pbr-maps.md) or [Three.js](three/pbr-maps.md). Check the repeat size, packed channels and normal direction.
- [Build Blender materials](blender/surfaces.md) from local color, roughness, wetness and height maps, or use a transmitting water boundary.
- [Check a light path](blender/lightpath.md) from a visible receiver back to the source. [Measure whether its shadow shows up](blender/lightpath.md#does-the-shadow-show-up-in-the-picture) in an existing frame.
- [Find a missing highlight](blender/glints.md) by tracing the reflected path to the face of a Blender area lamp.
- [Measure the same regions in two existing frames](review/patches.md) to catch lost wear and changes outside a repair.
- [Check the boundary between two surfaces](blender/sightline.md#does-the-boundary-read) against the local texture in a saved frame.

## Find the right check

Start with [local planning](workflow/local.md) to estimate a render budget from observed times.

- [Diagnose a visible symptom](workflow/diagnosis.md) or [query the technique index](scene/techniques.md).
- [Trace direct and reflected views in Blender](blender/sightline.md) through a sparse grid of rays.
- [Measure model fit](scene/assembly.md) and [check the camera path](camera/motion.md) before rendering.
- [Locate lookalikes in a shot](scene/field-checks.md#check-lookalikes-in-camera-space), [compare mirrored silhouettes](scene/field-checks.md#look-for-a-repeated-outline) and [measure fabric stretch and pin drift](blender/fabric.md) without another render.
- [Project a fine detail](scene/detail.md) through the lens at shutter open, middle and close.
- [Test an IK reach](blender/rigging.md) and measure contact error through a skeleton's motion.
- For a new move, [sample a camera rail](camera/rail.md) across its timed keys.
- [Scan a finished encode](workflow/delivery.md) for black frames, altered timing or an unexpected audio change.
- [Line up picture, effects and audio](camera/timing.md) on one timeline.
- [Prepare anonymous stills and record one independent decision](review/review-log.md) per round.
- [Trace a recurring defect and verify a repair](review/repairs.md) using the same pictures.
- [Design a fair comparison](review/comparison.md) from original outputs.

## Time a shoot

Read the exact frame rate, shot boundaries and optional audio rate from the edit. These independent examples show an edit with cuts and a cost estimate at a fractional rate.

```sh
python3 "$R/scripts/world.py" plan --seconds 20 --fps 24 --ends 120 216 312 480 --rate 48000
python3 "$R/scripts/world.py" plan --seconds 1001/100 --fps 24000/1001 --cold 5 --warm 1.3 1.5 1.8 --batch 60
```

Shot ends are 1-based, inclusive. Audio offsets count from zero. Exact decimals or rational values avoid rounding away a frame. For fractional rates, choose a duration that lands on a frame boundary. Use the optional projection only with observed seconds per frame. Cold includes setup and the first completed picture of each batch. The range uses min/max warm timings, assumes fixed batch size across the timeline and excludes any unmeasured finishing work.

## Measure the controlled intervention

Choose a signal and two regions from your own captures. This example tests for a shift toward red.

```sh
python3 "$R/scripts/world.py" compare blue.png red.png --receiver 10 30 80 60 --control 120 30 80 60 --expect red --threshold 3
```

Use registered, lossless SDR stills at identical exposure. Each rectangle is x, y, width, height in pixels from the top left. Pick a matte patch in shade and a separate, unaffected control away from edges. Read the two raw deltas before interpreting their difference. A red test measures the change in red minus the mean change in green and blue after subtracting the control's change. A brighter/darker test uses a signed weighted change in displayed RGB. Set the threshold above the measured noise floor of a no-change pair. This is a screen-space diagnostic, not a radiometer. Expect exit 1 for a missed signal and 2 for invalid input. Omit `--expect` to report only.

## Check a final film

Set the expected duration, frame rate, size and any required audio settings from the brief. This example checks a delivery that requires stereo sound.

```sh
python3 "$R/scripts/world.py" verify final.mp4 --seconds 20 --fps 24 --size 1920 1080 --audio --rate 48000 --channels 2
```

For a constant-rate movie with a zero-based timeline, one video and optionally one audio stream. Reads every video frame's size and presentation time, decodes the mix and compares the stream duration with the nearest sample clock. Requires explicit duration metadata on the audio stream. Reports any extra AAC tail padding separately. Omit `--audio` for an optional mix. Success checks timing and decoding. Still inspect the picture and listen to the sound for cuts, drift and clipping.

## Resume a batch

Use [receipts.py](../scripts/receipts.py) from a rendering script with this skill's `scripts` directory on the Python import path. Keep expensive input hashes outside the frame loop. Example for a project that provides its own renderer and decoder:

```python
from receipts import identity, produce

scene_key = identity({"engine": engine_version, "device": backend}, source_files)
for i in frames:
    key = identity({"scene": scene_key, "frame": i, "evaluated": settings_at(i)}, {})
    produce(raw_path(i), key, lambda path: render(i, path), valid_raw)
    look = identity(grade_settings, {"raw": raw_path(i), "filter": filter_path})
    produce(final_path(i), look, lambda path: grade(raw_path(i), path), valid_final)
```

Map logical names to all input files. Validators must return a boolean after checking decoding and expected shape or channels. Writers receive a temporary path with the real extension. The helper expects one writer per target and a single file per stage. Keep immutable versions in separate folders if a revision must survive. The sidecar verifies identity and content. It cannot infer a missing dependency or judge a picture.

## Locate held images

After the single final render, check for stutter in the decoded film or one fixed region. This uses FFmpeg and FFprobe. No new render is required.

```sh
python3 "$R/scripts/world.py" cadence film.mp4
python3 "$R/scripts/world.py" cadence film.mp4 --region 160 110 300 420 --threshold 0.25 --minimum 3
```

The region is x, y, width, height in coded pixels from the top left. Frame numbers are one-based. Times come from the actual presentation timestamps of the first and last pictures in a run. The minimum includes the first picture. Each pair in a run changes by at most the threshold, measured as mean absolute 8-bit luma difference on a grid downsampled to at most 64 pixels on its longer side. The default threshold is 0.15 and the minimum is two frames. A threshold of zero still compares downsampled luma. Intentional holds and still regions can match. Camera motion, grain or compression can mask frozen elements. Inspect flagged passages at speed before drawing a conclusion. Use `verify` for timestamps, frame counts and the soundtrack.

## Check a doorway in both directions

Use [experiments.md](scene/experiments.md) to set up a reproducible browser test. Run `python3 "$R/scripts/media/continuity.py" --help` for usage. This helper compares existing pictures. Keep new control captures outside a film review with a stills-only limit.
