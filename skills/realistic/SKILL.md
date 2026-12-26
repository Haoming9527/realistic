---
name: realistic
description: "Builds and repairs photorealistic 3D scenes, still photographs, cinematic videos and walkable worlds in Blender, Three.js, Godot 4, Unreal Engine 5 or an existing renderer. Use for a 3D render, lighting or material repair, camera move, location reconstruction, CGI cleanup or independent visual review. Excludes ordinary photo edits, flat artwork and UI."
---

# Realistic

Honor the requested medium, assets, camera and timing. Design original shapes, finishes and lighting from the brief. Treat examples as techniques. Let the subject determine the tools and style. On a deadline [reserve time for a real repair and review](references/workflow/local.md#leave-time-for-a-repair). Follow only the route relevant to the deliverable.

For an exact repeat, [reopen the recorded build](references/blender/build-and-replay.md), keeping the original intact.

## Choose one route

Start with what the camera should see and what should change as the subject, light or viewpoint moves. For unfamiliar physics, check a reliable reference. To depict lensing around a black hole, track how a background star appears to shift as the camera moves. Use a physical model when the brief requires accuracy. For a visual approximation, check that it preserves the observed behavior across the requested views and disclose its limits.

- [Photograph](references/workflow/photograph.md) · Choose a viewpoint and light that reveal the subject’s shape and material in one finished picture per round.
- [Film](references/workflow/film.md) · Trace the action, shadows and reflections along the camera path. Render only two or three locked stills per round, including diagnostics. No animation drafts. For keyframes alone, review the requested views together at delivery size and stop there.
- [Interactive](references/workflow/interactive.md) · Start with one working space and two or three repeatable views in the application. Move between them to check that surface marks stay attached while reflections respond to the camera.
- [Repair](references/workflow/diagnosis.md) · Locate the cause in the original shot. Keep the review rules for that medium.

## Establish the target before building

**Look at real examples before modeling.** Start with the supplied view. For photorealistic work, if the available references leave important details unresolved, [search for and inspect real photographs](references/scene/reference.md#find-evidence-for-what-the-camera-sees) when permitted and available. Match the subject, viewpoint and light. For imagined subjects, study real counterparts for the parts or physical behavior. Record the source and what it changes in the build. If access is restricted, use permitted local evidence, identify assumptions and proceed.

Identify a near edge, a defining contour and a distant landmark or shadow. [Set the target](references/scene/reference.md#set-the-target-before-building) for each in the intended crop. Compare the first permitted view against those observations. For a real site, [align map, city model and survey data](references/scene/geography.md) before detailing. For a locked composition, [measure landmark drift](references/scene/reference.md#measure-framing-error) without moving the camera.

## Choose a check that can change the result

Use these selectively in Blender, Three.js, Godot or Unreal. Start with the most consequential uncertainty. With an open brief, choose the composition and visual language freely.

When passing data between tools or engines, use the [shared schemas](references/scene/schemas.md) for camera tracks, daylight and materials, measured bounds and geometry checks. Verify axes, units and framing before rendering.

- **What draws the eye?** Decide what a viewer notices first and what they discover next. If the light feels wrong, [compare color and separation](references/scene/art-direction.md) across corresponding areas of the reference and the existing view. Preserve intentional departures.
- **How deep is it?** When rebuilding a real subject, [recover landmarks](references/scene/reconstruction.md) from calibrated photos or a measured plane. Check an unused view. With an unknown lens or scale, work from proportions and mark assumptions.
- **Does it fit?** Before shading, [measure the actual scene](references/scene/geometry-check.md) where contact, clearance, alignment or size matters. Declare only intended relationships. A levitating object may need a gap.
- **Did a fix break something else?** When revising a successful view, [compare protected details and measured costs](references/scene/progress.md) at matched settings. Use existing pictures. Keep all diagnostic sheets out of blind review.

## Keep each project together

Check the host OS, CPU architecture, installed engine and graphics device. Use the project’s supported renderer. Resolve tools from PATH or installed applications and match native libraries to the process architecture. Keep requested settings fixed and report the device actually used.

Set `R` to the folder containing this SKILL.md. Run examples from the project. For a project install under `.agents/skills`, use `export R="$PWD/.agents/skills/realistic"` in a POSIX shell. In PowerShell set `$R = (Resolve-Path '.agents/skills/realistic').Path` then `$env:R = $R`. Adjust for other install locations. Use `py -3` or your environment’s Python in place of `python3` as needed. In PowerShell join continued lines, use `&` before a quoted executable path and save inputs as UTF-8.

Respect an existing project's layout. For a new project run `python3 "$R/scripts/project.py" my-scene` with a name based on the brief, or [create the folders](scripts/project.py) with the host's file tools. Then enter the new project folder. Keep editable files in `source/`, inputs and credits in `assets/`, intermediate images in `previews/`, private review records in `reviews/` and portable final files in `deliverables/`. Keep previews and review notes out of the published site. Check packed assets or relative paths from the delivery folder.

## Use the installed tools early

- **Blender** · For new Cycles work, import [blender_kit](references/blender/blender-kit.md) from `$R/scripts` for daylight, window lighting and procedural materials. [Aim a fixture or rotate an HDRI](references/blender/luminaires.md) and [connect local PBR maps](references/blender/pbr-maps.md) when available. For [large environments](references/scene/large-scenes.md), share dimensions and camera before splitting the work. Use [turned profiles](references/scene/construction.md#turn-a-profile-in-blender) for curved sections or [mesh builders](scripts/parts.py) for custom structures.
- **Three.js** · Start with the [lighting and surface module](references/three/three-kit.md). [Use supplied PBR maps](references/three/pbr-maps.md) at the measured scale. Keep scene construction callable separately from the browser so you can check visibility in Node. See [Build a Three.js view](#build-a-threejs-view).
- **Godot 4** · Open the [Godot guide](references/godot/guide.md) before building. For new work copy [kit.gd](scripts/godot/kit.gd) into the project. Use its rounded geometry, batched structural members, scaled finishes and reflection test where they fit. Verify the chosen renderer in a drawn frame. Check what the brightest surface actually reflects and where the subject touches its support.
- **Unreal Engine 5** · Use [Unreal Editor staging](references/unreal/guide.md) in a copy of the level. Confirm unit conversion, material slots, sightlines and a lit viewport capture. Keep packaged behavior in the project.
- **Camera moves** · [Plan a track](references/camera/director.md) for Blender or Three.js, sample exact poses in Godot or Unreal, or preserve the existing move. When crossing lighting zones, [adapt exposure and tie motion to distance](references/camera/adaptation.md). Lock exposure for physical tests.

For repairs, preserve what already works. For new scenes, choose the forms and light that best express the idea. Only optimize repetition when it serves the design or a measured performance need.

## Cover the entire brief

1. **Read the prompt as a picture.** Pair every required subject, action, condition and constraint with a visible test. Decide where each will read in the shot. Include the setting and the effect of the light. Use the supplied target or [photographs](references/scene/reference.md) for dimensions and wear. Build the requested 3D world in depth. Keep concept art separate. Never project a generated picture onto a relief mesh as a substitute for geometry.
2. **Stage the whole view before detailing one object.** Block near, middle and far shapes together. Use a familiar scale cue, an uncluttered silhouette and room to see the required action. If an opening defines the place, let the viewer see through it and follow the light it admits. Respect locked cameras. Check [Blender sightlines](references/blender/sightline.md) or [Three.js coverage](references/three/framing.md#measure-what-survives-occlusion). When a view is free, favor the angle that explains the most important relationship.
3. **Make weight visible.** Match [one distinctive cross-section](references/scene/construction.md#shape-the-subject). Trace each important connection through both ends. Check that load-bearing parts touch, shadows start at contact, taut material changes direction around its support and slack settles under gravity. Keep the working joint visible.
4. **Carry the light through the scene.** Trace source, obstruction, landing point and reflected path. Find two independent signs of the requested conditions. A bright opening can shape both a cast shadow and a curved highlight. Under cloud, match the sky, soft reflections and distant contrast. Vary highlight strength by angle and roughness. Avoid identical bright accents on every fitting.
5. **Check the surroundings.** Look past the main subject. Give secondary objects thickness, recessed edges and a reason to be there. Show depth through glass. Vary repeated forms by function and distance. Place wear at contacts, runoff below joints and dampness in low spots. In an open world also look back along the route.

## Before spending more render time

Use the first permitted view. At phone size, identify the place, light and main event without rereading the prompt. Compare that reading with every requested cue. At native size follow a highlight, a contact shadow and any important opening. If a cue disappears, [check its separation](references/review/patches.md#check-an-edge-at-viewing-size) from its surroundings.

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

Choose the riskiest visible effect before the first capture. [Select and run physical checks](references/scene/validation.md) from scene cues when matched captures are available. Change one variable, compare the affected region with a control and preserve failures as regression tests. For films stay within the locked still budget. Use geometry checks for missing evidence and leave untested effects open. A passing measurement cannot decide photographic quality.

## Review the actual pictures

When matching a specific image, [check and record fidelity](references/scene/reference.md#compare-the-model-with-the-target) on the same finished views. Protect the defining cues during repairs.

**Spawn exactly one fresh independent blind-review sub-agent per finished round.** Use [the host's isolated review option](references/review/blind-review.md#run-one-independent-review) with empty history. Send only anonymous pictures and the [neutral brief](references/review/blind-review.md#neutral-reviewer-brief). Use the [one-step preparation](references/review/review-log.md#get-the-neutral-question) if helpful. Ask the reviewer to state their confidence in the verdict as a percentage. Report it with the verdict as a subjective estimate. Never use it as a pass threshold. Compare the reviewer's unprompted description with the required place, action and lighting. Resolve any mismatch in the scene without coaching the reviewer. Keep a preference between versions separate from the judgment that a camera could have captured the result.

Record the verdict per view and overall. For each of the three to five strongest faults, fewer if fewer exist, require a location, evidence, explanation, suggested repair and visible check. Start with what changes the whole picture. Fix local faults locally. Compare the repaired area and the strongest original cue at the same size. Restore any lost cue before accepting the fix.

**Repair from the strongest version.** Keep the best matching views with an editable snapshot or reproducible recipe. [Choose a baseline](references/review/learning.md#keep-the-strongest-version) before revising. Compare each attempt directly with it. Replace it only when the fault visibly recedes and protected details survive across the set. If a change makes things worse, restore the stronger source and try a different cause. Carry over only fixes that still help there.

Between failures on the same views, lower confidence in CGI suggests progress. Flat or rising confidence calls for a regression check. Reviewers use percentages differently. Never promote a version on confidence alone, invent a missing estimate or send prior scores to a critic. Only an explicit photographic verdict passes blind review.

**A failed blind review calls for a repair.** If the critic identifies a correctable defect, make the change in the scene before offering approval. Preserve the camera and the strongest cue. Recheck the named area at the same scale, then submit the changed picture or set to one fresh critic. When using the review helper, follow its private `repair` guidance. Keep it out of the blind packet.

After each verdict, consider [human review](references/review/blind-review.md#ask-for-human-review) when a real creative choice remains, further work would sacrifice a requested detail, or the user requested a checkpoint. A complete subject list alone cannot establish photographic realism. Pause if you ask. Explicit acceptance ends the loop immediately for that version. Keep the blind verdict intact.

If the user wants changes, turn their feedback and the critique into a targeted repair. Verify the improvement and run one fresh blind review. Otherwise stop on the first complete blind pass when no user decision is pending. No fixed round limit. Respect user limits. Never retry unchanged pictures or grant yourself approval.

Deliver approved stills unchanged. For a requested film, render once after approval and [verify playback](references/workflow/delivery.md). Include source, credits, evidence and limits. For repeatability [save and verify a recipe](references/blender/build-and-replay.md#save-a-recipe). Only for requested comparisons, [choose the claim](references/review/comparison.md) and [mask paired views for scoring](references/review/regression.md).

## Troubleshoot one visible problem

Open only the relevant guide. The [tool index](references/tools.md) lists the commands.

- **Light looks flat** · [Window setup](references/blender/starter.md), [light paths](references/scene/look.md), [blocked light](references/blender/lightpath.md), [missing highlights](references/blender/glints.md), [controlled tests](references/scene/experiments.md).
- **Detail disappears** · [First obstruction](references/blender/blocking.md), [visible area](references/blender/sightline.md), [fine marks](references/scene/detail.md), [cloth tension](references/blender/fabric.md), [repair boundaries](references/review/patches.md).
- **Motion looks artificial** · [Live-action brief](references/camera/cinema.md), [reference motion](references/camera/motion.md), [new camera path](references/camera/rail.md), [picture and sound timing](references/camera/timing.md).
- **Choosing an approach** · [Techniques by symptom](references/scene/techniques.md), [location and scale checks](references/scene/field-checks.md).
