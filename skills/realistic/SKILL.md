---
name: realistic
description: "Builds and repairs photorealistic 3D scenes, still photographs, cinematic videos and walkable worlds in Blender, Three.js, Godot 4, Unreal Engine 5 or an existing renderer. Use for a 3D render, lighting or material repair, camera move, location reconstruction, CGI cleanup or independent visual review. Excludes ordinary photo edits, flat artwork and UI."
---

# Realistic

Start with the user’s brief and the actual project. Preserve its medium, subject, assets, scale, camera, timing and delivery constraints. Where choices are open, design the scene for the requested result.

**Examples are optional.** Take only the relevant technique. Derive objects, dimensions, motion, lighting, timing, labels, paths and tolerances from the current work. Never add a prop, action, effect or sound just to match an example. Keep standalone demonstrations separate from the deliverable.

Use only the guides that apply. On a deadline [reserve time for a real repair and review](references/workflow/local.md#leave-time-for-a-repair).

For an exact repeat, reopen the project’s recorded build in a copy. In Blender, [replay the recipe](references/blender/build-and-replay.md) if one was saved.

## Choose one route

Decide what the camera can see, what should change with motion and what must stay fixed. For unfamiliar physics, consult a reliable reference. Match the requested accuracy and disclose approximations.

**Take the premise as given.** For an invented world, identify which ordinary rule changes and one visible consequence. Keep the rest coherent. A floating object can have a gap beneath it. If it blocks light, a cast shadow still has to agree with its height and the light direction. Do not invent extra effects to explain a deliberate choice.

- [Photograph](references/workflow/photograph.md) · Choose a viewpoint and light that reveal the subject’s shape and material in one finished picture per round.
- [Film](references/workflow/film.md) · Trace the action, shadows and reflections along the camera path. Render only two or three locked stills per round, including diagnostics. No animation drafts. For keyframes alone, review the requested views together at delivery size and stop there.
- [Interactive](references/workflow/interactive.md) · Start with one working space and two or three repeatable views in the application. Move between them to check that surface marks stay attached while reflections respond to the camera.
- [Repair](references/workflow/diagnosis.md) · Locate the cause in the original shot. Keep the review rules for that medium.

## Establish the target before building

**Look at real examples before modeling.** Start with the supplied view. For photorealistic work, if the available references leave important details unresolved, [search for and inspect real photographs](references/scene/reference.md#find-evidence-for-what-the-camera-sees) when permitted and available. Match the subject, viewpoint and light. For imagined subjects, study real counterparts for the parts or physical behavior. Record the source and what it changes in the build. If access is restricted, use permitted local evidence, identify assumptions and proceed.

Choose a few cues that distinguish the subject at delivery size, such as a contour, scale relationship, material boundary or change of light. [Set the target](references/scene/reference.md#set-the-target-before-building) for those cues in the intended crop. Compare the first permitted view against those observations. For geographic reconstruction, [align available location data](references/scene/geography.md) before detailing. For a locked composition, [measure landmark drift](references/scene/reference.md#measure-framing-error) without moving the camera.

## Choose a check that can change the result

Use the checks that apply in the project’s renderer. Start with the most consequential uncertainty. With an open brief, choose the composition and visual language freely.

When passing data between tools or engines, use the [shared schemas](references/scene/schemas.md) for camera tracks, daylight and materials, measured bounds and geometry checks. Verify axes, units and framing before rendering.

- **What draws the eye?** Decide what a viewer notices first and what they discover next. If the light feels wrong, [compare color and separation](references/scene/art-direction.md) across corresponding areas of the reference and the existing view. Preserve intentional departures.
- **How deep is it?** When rebuilding a real subject, [recover landmarks](references/scene/reconstruction.md) from calibrated photos or a measured plane. Check an unused view. With an unknown lens or scale, work from proportions and mark assumptions.
- **Does it fit?** Before shading, [measure the actual scene](references/scene/geometry-check.md) where contact, clearance, alignment or size matters. Declare only intended relationships. A levitating object may need a gap.
- **Did a fix break something else?** When revising a successful view, [compare protected details and measured costs](references/scene/progress.md) at matched settings. Use existing pictures. Keep all diagnostic sheets out of blind review.

## Keep each project together

Check the host OS, CPU architecture, installed engine and graphics device. Use the project’s supported renderer. Resolve tools from PATH or installed applications and match native libraries to the process architecture. Keep requested settings fixed and report the device actually used.

Set `R` to the folder containing this SKILL.md. Use the project’s working folder for inputs and outputs. Choose unused output paths. For a project install under `.agents/skills`, use `export R="$PWD/.agents/skills/realistic"` in a POSIX shell. In PowerShell set `$R = (Resolve-Path '.agents/skills/realistic').Path` then `$env:R = $R`. Adjust for other install locations. Use `py -3` or your environment’s Python in place of `python3` as needed. In PowerShell join continued lines, use `&` before a quoted executable path and save inputs as UTF-8.

Respect an existing project's layout. For a new project run `python3 "$R/scripts/project.py" my-scene` with a name based on the brief, or [create the folders](scripts/project.py) with the host's file tools. Then enter the new project folder. Keep editable files in `source/`, inputs and credits in `assets/`, intermediate images in `previews/`, private review records in `reviews/` and portable final files in `deliverables/`. Keep previews and review notes out of the published site. Check packed assets or relative paths from the delivery folder.

## Choose tools for the renderer

- **Blender** · In Cycles, use [blender_kit](references/blender/blender-kit.md) from `$R/scripts` for daylight, window lighting and procedural materials. [Aim a fixture or rotate an HDRI](references/blender/luminaires.md) and [connect local PBR maps](references/blender/pbr-maps.md) when available. For [large environments](references/scene/large-scenes.md), share dimensions and camera before splitting the work. Use [turned profiles](references/scene/construction.md#turn-a-profile-in-blender) for curved sections or [mesh builders](scripts/parts.py) for custom structures.
- **Three.js** · Use the [lighting and surface module](references/three/three-kit.md) where it complements the project. [Use supplied PBR maps](references/three/pbr-maps.md) at the measured scale. Keep scene construction callable separately from the browser so you can check visibility in Node. See [Build a Three.js view](#build-a-threejs-view).
- **Godot 4** · Open the [Godot guide](references/godot/guide.md) before building. Copy [kit.gd](scripts/godot/kit.gd) if its helpers suit the scene. Use its rounded geometry, batched structural members, scaled finishes and reflection test where they fit. Verify the chosen renderer in a drawn frame. Inspect any important reflections, contacts or gaps.
- **Unreal Engine 5** · Use [Unreal Editor staging](references/unreal/guide.md) in a copy of the level. Confirm unit conversion, material slots, sightlines and a lit viewport capture. Keep packaged behavior in the project.
- **Camera moves** · [Plan a track](references/camera/director.md) for Blender or Three.js, sample exact poses in Godot or Unreal, or preserve the existing move. Where the camera calls for it, [adapt exposure or tie walking motion to distance](references/camera/adaptation.md). Lock exposure for physical tests.

For repairs, preserve what already works. For new scenes, choose the forms and light that best express the idea. Only optimize repetition when it serves the design or a measured performance need.

## Cover the entire brief

1. **Read the prompt as a picture.** Pair every required subject, action, condition and constraint with a visible test. Decide where each will read in the shot. Include the setting and the effect of the light. Use the supplied target or [photographs](references/scene/reference.md) for dimensions and wear. Build the requested 3D world in depth. Keep concept art separate. Never project a generated picture onto a relief mesh as a substitute for geometry.
2. **Stage the whole view before detailing one object.** Block the visible depth and composition together. Make the intended scale, silhouette and action legible. If an opening defines the place, let the viewer see through it and follow the light it admits. Respect locked cameras. Check [Blender sightlines](references/blender/sightline.md) or [Three.js coverage](references/three/framing.md#measure-what-survives-occlusion). When a view is free, favor the angle that explains the most important relationship.
3. **Show how the subject holds together.** Check the [shape](references/scene/construction.md#shape-the-subject) and any important connections. Follow load paths where weight matters. Test clearances, deformation and motion against the forces or constraints in the depicted world.
4. **Carry the light through the scene.** Trace relevant paths from the light source to the camera. Look for consistent evidence of the requested conditions. A bright opening can shape both a cast shadow and a curved highlight. Under cloud, match the sky, soft reflections and distant contrast. Vary highlight strength by angle and roughness. Avoid identical bright accents on every fitting.
5. **Check the surroundings.** Look past the main subject. Give secondary objects thickness, recessed edges and a reason to be there. Where relevant, show depth through glass and vary repeated forms by function. Apply wear or moisture only where use or weather explains it. Preserve deliberate uniformity. In an open world also look back along the route.

## Before spending more render time

At the intended viewing size, identify the subject, light and action without rereading the prompt. Trace a cue across a boundary. Does a reflection follow the curved surface? Does one subject pass behind another in the right order? Check [separation](references/review/patches.md#check-an-edge-at-viewing-size) where a cue disappears. Detail matters most where it changes the reading of the shot.

**Repair visible shortcuts before scaling up.** Compare neighboring surfaces. Watch for [copied wear](references/review/patches.md#check-for-repeated-wear), highlights that reset at each object boundary, coarse noise on small details and dark cutouts where the view should have depth. Use the relevant [physical checks](references/scene/look.md#check-the-first-view) on the existing pixels. Fix the largest visible cause and verify it alongside the best original detail. Increase samples for sampling noise. More samples cannot fix missing construction, texture scale or light placement.

## Build a Three.js view

Copy the relevant `.mjs` modules from `$R/scripts/three/` into the project. In TypeScript, include the matching `.d.mts` files and [check the types](references/three/three-kit.md#typescript) before rendering. Use the project's Three.js version. Test [browser capture](references/three/browser-check.md) with the first space. If unavailable, keep the geometry checks and report visual review pending.

- Use [frameSubjects](references/three/framing.md) for framing and [inspectJoints](references/three/framing.md#check-the-visible-connection) for contacts. Test important views at the delivery aspect ratio.
- Align sky, reflection environment and direct light. For continuous overcast use `cloudCover: 1` with gentle tonal variation. For one patch [bake a diffuse bounce](references/three/bounce.md). For small static sets use [multi-bounce lightmaps and local probes](references/three/hybrid.md). For UV-mapped architecture [bake indirect light with Cycles](references/blender/bake-indirect.md). Keep direct light and specular reflections live.
- [Trace a missing shadow](references/three/framing.md#check-a-missing-shadow) before adding fill. If ambient light washes out an otherwise grounded support, use [contactShade](references/three/three-kit.md#ground-a-support-in-diffuse-light) at the actual footprint.
- [Locate a required reflection](references/three/framing.md#place-a-reflection). For wet ground, preserve the lit rough base and its shadows between [irregular puddles](references/three/puddles.md). For moving water vary ripple scale and soften distant glitter.
- Add [walking controls](references/three/walk.md) when requested. Recheck near surfaces, doorways and the return view.

## Start a Blender build

In an unfamiliar build, [check dependencies](references/blender/preflight.md) before writing the scene.

```sh
blender -b --factory-startup --disable-autoexec -t 1 --python-exit-code 2 -P "$R/scripts/preflight.py"
```

For new offline work, [set up the camera, daylight and optional finishing nodes](references/blender/build-and-replay.md#set-up-a-new-blender-shot). Preserve locked settings. If Blender lacks a working denoiser, [save guides in the planned still render](references/blender/cpu-still.md) when a local CPU worker is available. For a finished PNG, [protect fine edges while reducing noise](references/blender/build-and-replay.md#when-a-still-has-no-guided-denoiser).

- **Light placement** · [Predict the cast shadow, aim sunlight or frame a reflection](references/blender/staging.md) before rendering.
- **Contact** · [Separate a real gap from an occluded join](references/scene/assembly.md#can-the-camera-see-the-join).
- **Materials** · [Layer dry deposits, wet finishes or standing water](references/blender/surfaces.md). Set grain and relief in millimeters. Check the projected size before spending geometry or samples on subpixel features.

## Test the intended behavior

Choose the most consequential uncertainty. Select [physical checks](references/scene/validation.md) by the response you expect, even when the subject has no familiar name. If several surfaces fail together, test the shared light, camera, atmosphere or finishing first. If one surface fails, compare it with a nearby working surface under the same conditions. Choose a check that distinguishes plausible causes. Predict a change in one place and protect another. Use existing views and geometry before spending another render.

For film and interactive work, keep review fast with matched previews at the smallest size that still resolves the issue. Keep each crop, aspect, pose, lighting, simulation time and display transform fixed. Cache unchanged work and invalidate anything affected by the edit. For a photograph, review the finished pixels. A measurement can rule out a cause. It cannot approve an image.

## Review the actual pictures

**One standard for every world.** If the depicted event were happening in front of the camera, would everything look photographed together? Accept fictional premises and judge their visible consequences with the same rigor. Separately [check fidelity](references/scene/reference.md#compare-the-model-with-the-target) to the user's brief and any references.

**Spawn exactly one fresh independent blind-review sub-agent per finished round.** Use [empty history](references/review/blind-review.md#run-one-independent-review). Send only anonymous pictures and the [neutral brief](references/review/blind-review.md#neutral-reviewer-brief). The [review helper](references/review/review-log.md#get-the-neutral-question) prepares a photograph, locked film frames or fixed interactive views. With `--view`, different screen sizes can share one review. Keep the same dimensions for each view across rounds.

Record the verdict for each view and the set, with subjective confidence and the three to five strongest faults, fewer if fewer exist. Require the location, visible evidence, explanation, repair and observable check. Compare the reviewer's unprompted reading with the requested subject, action and lighting. Resolve discrepancies in the scene without coaching the reviewer.

**Repair from the strongest version.** Keep the best matching views with an editable snapshot or reproducible recipe. [Choose a baseline](references/review/repairs.md#keep-the-strongest-version) before revising. Compare each attempt directly with it. Replace it only when the fault visibly recedes and protected details survive across the set. If a change makes things worse, restore the stronger source and try a different cause. Carry over only fixes that still help there.

A change in confidence prompts a closer comparison. Report the percentage with the verdict when supplied. Reviewers use percentages differently. Never rank versions by confidence alone, use it as a pass threshold or share previous scores with a reviewer. Every view and the set need an explicit photographic verdict.

For a correctable failure, fix the cause before offering approval. If a complaint recurs, [trace the earlier attempts](references/review/repairs.md#when-a-defect-returns). Keep only the changes that improved the affected region without hurting the protected cue. Before applying the same repair elsewhere, check that the cause is present and the apparent fault is unintended.

After each verdict, consider [human review](references/review/blind-review.md#ask-for-human-review) when a real creative choice remains, further work would sacrifice a requested detail, or the user requested a checkpoint. A complete subject list alone cannot establish photographic realism. Pause if you ask. Explicit acceptance ends the loop immediately for that version. Keep the blind verdict intact.

If the user wants changes, turn their feedback and the critique into a targeted repair. Verify the improvement and run one fresh blind review. Otherwise stop on the first complete blind pass when no user decision is pending. No fixed round limit. Respect user limits. Never retry unchanged pictures or grant yourself approval.

Deliver approved stills unchanged. For a requested film, render once after approval and [verify playback](references/workflow/delivery.md). Include source, credits, evidence and limits. For repeatability save the project settings and inputs. In Blender, [verify the saved recipe](references/blender/build-and-replay.md#save-a-recipe). Only for requested comparisons, [choose the claim](references/review/comparison.md) and [mask paired views for scoring](references/review/regression.md).

## Troubleshoot one visible problem

Open only the relevant guide. The [tool index](references/tools.md) lists the commands.

- **Light looks flat** · [Light paths](references/scene/look.md), [blocked light](references/blender/lightpath.md), [missing highlights](references/blender/glints.md), [controlled tests](references/scene/experiments.md), [optional window demo](references/blender/starter.md).
- **Detail disappears** · [First obstruction](references/blender/blocking.md), [visible area](references/blender/sightline.md), [fine marks](references/scene/detail.md), [cloth tension](references/blender/fabric.md), [repair boundaries](references/review/patches.md).
- **Motion looks artificial** · [Live-action brief](references/camera/cinema.md), [reference motion](references/camera/motion.md), [new camera path](references/camera/rail.md), [picture and sound timing](references/camera/timing.md).
- **Choosing an approach** · [Techniques by symptom](references/scene/techniques.md), [location and scale checks](references/scene/field-checks.md).
