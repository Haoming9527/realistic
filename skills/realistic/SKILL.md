---
name: realistic
description: "Builds and repairs photorealistic 3D scenes, still photographs, cinematic videos and walkable worlds in Blender, Three.js or an existing renderer. Use for a 3D render, lighting or material repair, camera move, location reconstruction, CGI cleanup or independent visual review. Excludes ordinary photo edits, flat artwork and UI."
---

# Realistic

Honor the requested medium, assets, camera and timing. On a deadline [reserve time for a real repair and review](references/workflow/local.md#leave-time-for-a-repair). Follow only the route relevant to the deliverable.

For a new prompt, design the scene around its own subject and light. For an exact repeat, [reopen the recorded build](references/blender/build-and-replay.md), keeping the original intact.

## Keep each project together

Set `R` to the absolute directory containing this SKILL.md. Export it in a POSIX shell so Blender can read it too. Run examples from your project folder and keep outputs there. The examples use `python3`. Substitute your virtual environment’s Python or your platform’s Python 3 launcher as needed.

Respect an existing project's layout. For a new project run `python3 "$R/scripts/project.py" my-scene` with a name based on the brief, or [create the folders](scripts/project.py) with the host's file tools. Then enter the new project folder. Keep editable files in `source/`, inputs and credits in `assets/`, intermediate images in `previews/`, private review records in `reviews/` and portable final files in `deliverables/`. Keep previews and review notes out of the published site. Check packed assets or relative paths from the delivery folder.

## Use the installed tools early

- **Blender** · For new Cycles work, import [blender_kit](references/blender/blender-kit.md) from `$R/scripts` for linked sun and sky, window lighting, wood, stone, metal, dust and wet surfaces. For [large environments](references/scene/large-scenes.md), share dimensions and camera before splitting the work. Use [turned profiles](references/scene/construction.md#turn-a-profile-in-blender) for curved sections and batch repeated geometry with [parts](scripts/parts.py).
- **Three.js** · For a new scene, copy [the lighting and surface module](references/three/three-kit.md) into the project. Use the project's Three.js version. Keep the visible sky and environment in agreement. For continuous cloud use `cloudCover: 1` outdoors. For a fixed patch of reflected light, [bake a diffuse bounce](references/three/bounce.md). Add [walking controls](references/three/walk.md) if needed. [Check the framing of each requested object](references/three/framing.md) and [test visible connections](references/three/framing.md#check-the-visible-connection) before capture. Confirm the [browser capture path](references/three/browser-check.md) works as soon as one room is navigable. Node or a mocked canvas cannot verify the image.
- **Camera moves** · For a new move, [plan one track](references/camera/director.md) and replay the same poses in either renderer. For an existing move, check it without changing the path.

Keep an existing light rig or material when it already produces the requested effect. Use a preset as a starting point. Match the source direction, color and contrast to the brief before adding fine detail.

## Make the first picture count

1. **Name what the viewer must see.** In one sentence place the subject, the requested action or light effect and one detail to preserve. Use the supplied target or [photographs](references/scene/reference.md) for dimensions, light and wear. For a requested 3D renderer, build the scene in that renderer. Model visible forms, backgrounds and occluders in depth. Keep concept art separate from the result. Never project a generated scene onto a relief mesh as a substitute for geometry.
2. **Build the subject before its surroundings.** Match its outline, support and [one distinctive cross-section](references/scene/construction.md#shape-the-subject). On a worn boot, broad folds cross the flexing leather and fade toward the stiff toe. Make the highlight follow those folds before adding grain.
3. **Choose where light falls.** Separate the defining edge from its background. Match the reference's light direction and shadow softness. For a critical shadow or reflection, trace where it lands. Keep enough contrast to see what the light hits. For shiny subjects check what the near and far edges reflect. For clear ones check what remains visible through them.
4. **Read the whole shot first.** At phone size, can you tell where you are, how large the subject is and what the light is doing? Use the first permitted image. If a key cue is missing, fix framing, separation or a familiar scale reference before detailing surfaces. Respect locked views. In an open world, also check what fills the frame when looking back.

## Test the brief before refining

- **Relationships.** For each requested action or relationship, point to both ends in the view and follow the contact, gap, shadow or reflection between them. Check weight and support in geometry, then visibility from the camera. A recognizable object can still hide the part doing the work.
- **Atmosphere.** Find two independent signs of the same weather or light. A narrow opening should shape both a cast shadow and a curved reflection. Under cloud, check the sky, the soft highlight on a dark surface and the distant contrast together. Give the background its own depth, shading and evidence of use.
- **Readability.** Identify the weakest requested cue and one to preserve. If in doubt, [measure their separation](references/review/patches.md#check-an-edge-at-viewing-size) in the existing picture at full and small sizes. Fix the physical cause first. Recheck both cues after the repair. Leave convincing areas alone.

## Start a Blender build

In an unfamiliar build, [check dependencies](references/blender/preflight.md) before writing the scene.

```sh
blender -b --factory-startup --disable-autoexec -t 1 --python-exit-code 2 -P "$R/scripts/preflight.py"
```

For new offline work, [set up the camera, daylight and optional finishing nodes](references/blender/build-and-replay.md#set-up-a-new-blender-shot). Preserve locked settings. If Blender lacks a working denoiser, [save guides in the planned still render](references/blender/cpu-still.md) when a local CPU worker is available. For a finished PNG, [protect fine edges while reducing noise](references/blender/build-and-replay.md#when-a-still-has-no-guided-denoiser).

- **Light placement** · [Predict the cast shadow, aim sunlight or frame a reflection](references/blender/staging.md) before rendering.
- **Contact** · [Separate a real gap from an occluded join](references/scene/assembly.md#can-the-camera-see-the-join).
- **Materials** · [Layer dry deposits, wet finishes or standing water](references/blender/surfaces.md). Set grain and relief in millimeters. Check the projected size before spending geometry or samples on subpixel features.

## Choose one route

- [Photograph](references/workflow/photograph.md) · one finished picture per round.
- [Film](references/workflow/film.md) · only two or three locked stills per round, including diagnostics. No animation drafts. For keyframes alone, review the requested views together at delivery size and stop there.
- [Interactive](references/workflow/interactive.md) · one working space and two or three repeatable views in the application.
- [Repair](references/workflow/diagnosis.md) · locate the cause in the original shot. Keep the review rules for that medium.

## Review the actual pictures

**Spawn exactly one fresh independent blind-review sub-agent per finished round.** Use [the host's isolated review option](references/review/blind-review.md#run-one-independent-review) with empty history. Send only anonymous pictures and the [neutral brief](references/review/blind-review.md#neutral-reviewer-brief). Use the [one-step preparation](references/review/review-log.md#get-the-neutral-question) if helpful. Check fidelity to the user's request yourself. Keep a preference between versions separate from the judgment that a camera could have captured the result.

Record the verdict per view and overall. For each of the three to five strongest faults, fewer if fewer exist, require a location, evidence, explanation, suggested repair and visible check. Start with what changes the whole picture. Fix local faults locally. Compare the repaired area and the strongest original cue at the same size. Restore any lost cue before accepting the fix. If a fault returns, [test another cause](references/review/learning.md#when-feedback-repeats).

**Repeat until the first pass across all views and the set. No fixed round limit.** Never seek a new verdict on unchanged pictures. Respect user limits. Report blocked or unfinished review. Self-review cannot grant approval.

Deliver approved stills unchanged. For a requested film, render once after approval and [verify playback](references/workflow/delivery.md). Include source, credits, evidence and limits. For repeatability [save and verify a recipe](references/blender/build-and-replay.md#save-a-recipe). Only for requested comparisons, [choose the claim](references/review/comparison.md) and [mask paired views for scoring](references/review/regression.md).

## Troubleshoot one visible problem

Open only the relevant guide. The [tool index](references/tools.md) lists the commands.

- **Light looks flat** · [Window setup](references/blender/starter.md), [light paths](references/scene/look.md), [blocked light](references/blender/lightpath.md), [missing highlights](references/blender/glints.md), [controlled tests](references/scene/experiments.md).
- **Detail disappears** · [First obstruction](references/blender/blocking.md), [visible area](references/blender/sightline.md), [fine marks](references/scene/detail.md), [cloth tension](references/blender/fabric.md), [repair boundaries](references/review/patches.md).
- **Motion looks artificial** · [Live-action brief](references/camera/cinema.md), [reference motion](references/camera/motion.md), [new camera path](references/camera/rail.md), [picture and sound timing](references/camera/timing.md).
- **Choosing an approach** · [Techniques by symptom](references/scene/techniques.md), [location and scale checks](references/scene/field-checks.md).
