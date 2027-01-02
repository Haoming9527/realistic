---
name: realistic
license: MIT
description: "Build, repair or review photorealistic 3D stills, films and interactive worlds in Blender, Three.js, Godot 4, Unreal Engine 5 or the project's renderer. Use for scene reconstruction, materials, texture mapping, lighting, skeletal animation, camera motion and blind review of photorealism. Excludes ordinary photo edits, flat artwork and UI."
---

# Realistic

Honor the brief, the existing project and the user's limits. Where the brief leaves room, choose the viewpoint, visual language, materials, lighting and construction method freely. Design an original scene. Let the subject determine the tools.

## Look at real examples before modeling

Inspect the user's references first. For a new photorealistic scene without adequate references, [search for and open real photographs](references/scene/reference.md#find-evidence-for-what-the-camera-sees) before building when permitted and available. Match the physical conditions and viewpoint. For an invented world, study real counterparts for its surfaces, anatomy or the way light travels. Keep the imagined premise intact.

Find a defining contour, a revealing junction or an interaction with light. Record the source and the decision it informed. Compare the first allowed view against that observation. References inform choices. Only match a specific composition when requested. If research is restricted or unavailable, work from permitted evidence and state important assumptions. For a repair, start with the supplied result and research the uncertain detail.

When a key effect is unfamiliar, the current approach falls short or the user requests current methods, [research recent techniques](references/scene/reference.md#research-a-rendering-method) where permitted. Look for analogous works, scientific papers and practitioner interviews. Test a promising method against the existing approach only where it fits the shot, renderer and budget.

## Choose the deliverable

Start with the matching output guide. Open additional guides only to answer a specific question. For a [repair](references/workflow/diagnosis.md), work on a copy, lock the original composition and pacing, and identify what to preserve. For a critique or technical check alone, report findings and stop.

| Output | First decision | One review round |
| --- | --- | --- |
| [Photograph](references/workflow/photograph.md) | Choose the viewpoint for overlap and depth, then the lens for framing. | One finished image per composition at delivery resolution. |
| [Film](references/workflow/film.md) | Lock two or three frame numbers that expose the action and its hardest transition. Check motion between them in the scene. | Only those stills, including diagnostics. No draft movies or extra angles. |
| [Interactive world](references/workflow/interactive.md) | Make one route work before expanding. Check the closest approach, the return view and the intended controls. | Two or three repeatable captures from the running application. |

For requested comparisons, [set fair conditions](references/review/comparison.md) before either run and [mask the results](references/review/regression.md) for scoring.

## Build for the intended view

Choose what the viewer should notice first and what gives it scale. Before locking a free composition, trace each defining relationship in the delivery crop. Can you follow the action to its consequence, or a form to its attachment? Check where the frame edge, another surface or glare breaks that reading. Respect intentional crops and locked views. Include what appears through openings, in reflections and during motion.

Build editable geometry when the user asks for a 3D scene. Check supports and distinguish deliberate gaps from poor contact. Use evidence of wear where the scene calls for it.

Follow the light past blockers to its receiver. When light should reveal something, [check the shape it reveals](references/scene/art-direction.md#follow-the-light-in-the-picture) at viewing size.

Use [physically based (PBR) materials](references/scene/look.md#choose-the-visible-surface) for physical surfaces. Match the exposed layer, relief scale and highlight to the reference. Keep lighting and reflections out of base color.

## Choose checks that can change the result

The bundled tools, starter scenes, example values and folder layouts are optional. Use the project's native tools, write a custom solution or use a [renderer guide](#renderer). Verify measurable requirements against actual project data. Derive tolerances from the brief and viewing conditions. Never turn an artistic choice into a numeric target or use a score to approve a picture.

If the cause is unclear, the [tool selector](references/tools.md#choose-one-check) suggests a first check by engine, output and symptom. For example, inspect the reflected path when a highlight disappears. Check camera framing first if several landmarks disappear together. Skip checks unrelated to the shot.

For expensive work, [estimate capacity](references/workflow/production.md) from measured costs on the target device. Reduce concurrency before reducing quality.

## Test a cause before rendering again

Inspect the first permitted view at delivery size. Compare what reads first with the brief. Find where a defect begins and ends. If it crosses several materials, check shared lighting, exposure or filtering first. If isolated, compare the affected surface with a nearby one under the same light.

For pixelation, jagged edges or shimmer, [trace the first affected pass](references/scene/detail.md#diagnose-aliasing). Use anti-aliasing or shader filtering suited to the cause. Protect sharp detail and intentional texture.

Choose a [physical check](references/scene/validation.md) that separates plausible causes. Predict one visible change and name a nearby detail to protect. Use existing pixels and geometry first. For a [controlled test](references/scene/experiments.md), vary one cause and hold exposure, framing, time and display transform fixed unless one of them is the variable. Use the smallest preview that resolves the issue within the review allowance.

Fix the largest visible cause first. Spend samples on noise and geometry on visible shape, contact and shadow. If a repair hides the symptom by removing a physical interaction, restore the interaction and fix its cause. Recheck contact, shadows and reflections wherever that change reaches. Invalidate affected caches. For moving views, check that surface marks stay attached while reflections respond to the viewpoint.

## Review and decide

For photorealistic deliverables, follow the [blind review procedure](references/review/blind-review.md). Check prompt fidelity separately. The review standard applies with any toolchain.

- **Isolate.** Spawn exactly one fresh independent blind-review sub-agent per finished round with empty history. In Codex use `fork_turns="none"` when available. Send only [anonymous pictures and the neutral brief](references/review/review-log.md#get-the-neutral-question).
- **Judge.** Would a camera there have captured this? Accept the premise in every world. Require photographic evidence across the whole frame, a difficult subject detail and a separate area. A visible CGI tell anywhere fails the picture. Check continuity across views.
- **Record.** Preserve the reviewer's response verbatim, including evidence, confidence and any ranked repairs. Ask the same reviewer to clarify incomplete evidence. The optional [review helper](scripts/review.py) prepares anonymous copies, checks the report and verifies delivery. If using the helper, request [structured formatting](references/review/review-log.md#record-the-actual-decision) from that same reviewer after the verdict. Never supply a judgment yourself.
- **Repair.** Keep the [strongest editable version](references/review/repairs.md) and its matching views. Compare the same areas at matched scale, pose and display settings. Keep a change only if the fault recedes and protected details survive across the set. Otherwise restore the stronger version and test another cause. If a defect returns, check what earlier attempts actually changed. A confidence change invites inspection. Scores alone cannot rank or approve a version.
- **Stop or repeat.** Stop at the first explicit pass for every view and the set unless a user decision is pending. On failure, repair and repeat within user limits. No fixed round limit. Never resubmit unchanged pixels for another opinion.
- **Human decision.** For a requested checkpoint, a creative choice or a repair that risks a valued detail, [show the exact set](references/review/blind-review.md#ask-for-human-review) and pause. Explicit acceptance ends refinement for that version. Record it separately from the blind verdict. For requested changes, repair and review the revised set.
- **Pending.** If independent review is unavailable, inconclusive or interrupted, report the unresolved issues. Keep user acceptance separate from any blind verdict.

## Deliver the accepted version

Verify the exact reviewed version before delivery or a full render. With the helper, check `review.py status` for `approved` by blind review or `accepted` by the user. Hold full film rendering until approval unless the user explicitly authorizes an exception.

Return the requested artifact first. Preserve approved still pixels. For keyframes alone, stop there. For a film, render the full sequence once, recover only invalid or missing frames and [verify playback and audio](references/workflow/delivery.md). For interactive work, test the release build on the intended devices and report what you actually measured.

Include editable source, dependencies, credits, settings, concise review findings, changes and limits. Verify relative paths or packed assets from the delivery folder. Keep previews and private reviews out of published files.

## Keep each project together

Use the installed engine and supported device. Check architecture and dependencies before choosing binaries. Set `R` to the absolute directory containing this file. For a project install, use `export R="$PWD/.agents/skills/realistic"` in POSIX shells or `$R = (Resolve-Path '.agents/skills/realistic').Path` and `$env:R = $R` in PowerShell. Adapt paths and the Python launcher to the host.

Work in the project's own folders and choose unused output paths. For a new project, you can [create separate folders](scripts/project.py) for source, assets, previews, reviews and deliverables. On a deadline, [reserve time for repair and review](references/workflow/local.md#leave-time-for-a-repair).

## Open only the guide you need

Use the [tool index](references/tools.md) for commands or [find a technique by symptom](references/scene/techniques.md). For transfers, [check units, axes and schemas](references/scene/schemas.md).

### Renderer

- **Blender** · [Preflight](references/blender/preflight.md), [set up or replay a shot](references/blender/build-and-replay.md), [Cycles kit](references/blender/blender-kit.md), [CPU denoising](references/blender/cpu-still.md).
- **Three.js** · Use the project's version with [lighting and TypeScript helpers](references/three/three-kit.md). Check [framing and joins](references/three/framing.md), [walking controls](references/three/walk.md) and [browser capture](references/three/browser-check.md) early. Geometry tests cannot certify the rendered view.
- **Godot 4** · [Build and verify a native scene](references/godot/guide.md) in the selected renderer.
- **Unreal Engine 5** · [Stage a copy of the level](references/unreal/guide.md) and verify the lit viewport and packaged behavior.

### Scene and camera

- **Scale and depth** · [Location data](references/scene/geography.md), [photo reconstruction](references/scene/reconstruction.md), [field checks](references/scene/field-checks.md), [large environments](references/scene/large-scenes.md).
- **Construction** · [Silhouette](references/scene/construction.md), [joint visibility](references/scene/assembly.md), [clearance](references/scene/geometry-check.md), [projected detail](references/scene/detail.md), [cloth tension](references/blender/fabric.md).
- **Camera and sound** · [Shot design](references/camera/cinema.md), [timed poses](references/camera/rail.md), [track transfer](references/camera/director.md), [motion checks](references/camera/motion.md), [exposure and gait](references/camera/adaptation.md), [audio sync](references/camera/timing.md).

### Choose effects from visible evidence

Use the [technique guide](references/scene/techniques.md#match-the-effect-to-the-shot) for requested effects. Verify the result in the project's renderer at viewing size.

- **Surface detail** · Mask small cutouts. If relief changes the outline or shadow, use displacement in [Blender](references/blender/pbr-maps.md#silhouette-displacement) or [Three.js](references/three/pbr-maps.md#silhouette-displacement).
- **Light in matter** · Distinguish [volumetric and subsurface scattering](references/blender/scattering.md) from [refractive caustics](references/blender/surfaces.md#focus-sunlight-through-water).
- **Articulated motion** · Check [skeletal animation and inverse kinematics](references/blender/rigging.md) between keys, especially during contact.
- **Branching shapes** · Keep [connected forks](references/blender/branching.md) stable across frames.

### Light, materials and diagnosis

- **Surface response** · [Light and finish](references/scene/look.md), [Blender maps](references/blender/pbr-maps.md), [Three.js maps](references/three/pbr-maps.md), [layered materials](references/blender/surfaces.md), [puddles](references/three/puddles.md).
- **Indirect light** · [One bounce](references/three/bounce.md), [lightmaps and probes](references/three/hybrid.md), [Cycles baking](references/blender/bake-indirect.md). Keep view-dependent reflections live.
- **Blender lighting** · [Fixtures and HDRIs](references/blender/luminaires.md), [shadow placement](references/blender/staging.md), [blocked light](references/blender/lightpath.md), [missing highlights](references/blender/glints.md), [optional window study](references/blender/starter.md).
- **Lost detail** · [First obstruction](references/blender/blocking.md), [sightlines](references/blender/sightline.md), [visual emphasis](references/scene/art-direction.md), [local comparison](references/review/patches.md), [regression checks](references/scene/progress.md).
