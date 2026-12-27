---
name: realistic
license: MIT
description: "Build, repair or review photorealistic 3D stills, films and interactive worlds in Blender, Three.js, Godot 4, Unreal Engine 5 or the project's renderer. Use for scene reconstruction, materials, texture mapping, lighting, skeletal animation, camera motion and blind review of photorealism. Excludes ordinary photo edits, flat artwork and UI."
---

# Realistic

Start with the brief and the actual project. Preserve the user's subject, medium, assets, locked settings, timing and budget. Derive dimensions, actions and tolerances from this project. Examples are optional and belong outside the deliverable.

## Choose the deliverable

Start with the matching output guide. Open additional guides only to answer a specific question. For a [repair](references/workflow/diagnosis.md), work on a copy, lock the original composition and pacing, and identify what to preserve. For a critique or technical check alone, report findings and stop.

| Output | First decision | One review round |
| --- | --- | --- |
| [Photograph](references/workflow/photograph.md) | Choose the viewpoint for overlap and depth, then the lens for framing. | One finished image per composition at delivery resolution. |
| [Film](references/workflow/film.md) | Lock two or three frame numbers that expose the action and its hardest transition. Check motion between them in the scene. | Only those stills, including diagnostics. No draft movies or extra angles. |
| [Interactive world](references/workflow/interactive.md) | Make one route work before expanding. Check the closest approach, the return view and the intended controls. | Two or three repeatable captures from the running application. |

For requested comparisons, [set fair conditions](references/review/comparison.md) before either run and [mask the results](references/review/regression.md) for scoring.

## Make constraints executable

Turn each repeatable requirement into a rule with a trigger, observable result and action on failure. When code can decide it, run the smallest reliable check before the dependent step and after relevant changes. Prefer existing checks. For a gap, add a project-local check with a passing case and a failing case. Stop on a proven violation or missing required evidence. Keep estimates and subjective judgments separate. Never invent thresholds or let a metric approve a picture.

## Choose the first check

Name the effect the viewer should see, what can change and what must hold. Check the actual renderer and device. Start with the [engine guide](#renderer) if the tool is clear. Otherwise use the [local selector](references/tools.md#choose-one-check) for the first uncertain step. Set `R` to the folder containing this file and substitute the values below.

```sh
python3 "$R/scripts/route.py" ENGINE OUTPUT ISSUE
```

- `ENGINE` is `blender`, `threejs`, `godot` or `unreal`. Use `photo`, `film` or `interactive` for `OUTPUT`.
- Pick one `ISSUE`. For a mismatch use `reference`, `framing` or `contact`. For light reaching a surface use `lighting`, `shadow` or `bounce`. For lost detail, sliding marks or missing highlights use `detail`, `surface` or `reflection`. Use `motion` for timing or movement. For a sudden flash try `continuity` before `exposure`.
- Add `--fixed` to `bounce` only when the contributing lights, blockers and reflecting surfaces stay fixed. A camera move alone permits a static bake. Keep view-dependent effects live.

Run the suggested check on the actual scene when applicable. If required data or support is missing, use the nearest observable check and report what remains unknown. A plan alone provides no evidence.

## Build for the intended view

For costly work use [production checks](references/workflow/production.md). Route `capacity` before scaling or running concurrent jobs, `growth` after significant changes, `handoff` before moving a project and `resume` after interruption. Keep the requested quality and reduce concurrency first.

1. **Establish the target.** Inspect supplied material first. If important details remain uncertain, [search for and inspect real photographs](references/scene/reference.md) when permitted and available. Match viewpoint, light and scale. Record the source and what it changed. If access is limited, use local evidence and state assumptions.
2. **Accept the premise.** Apply the same standard to every subject. Preserve its identity and the rules of its world. Show how each action affects its surroundings. Distinguish contact from intentional gaps.
3. **Stage the whole shot.** Locate every required subject, action and lighting effect in the intended crop. Block near, middle and distant forms together. Include what appears through openings, in reflections or during motion. Build editable geometry. Never substitute a projected generated image for the requested 3D world.
4. **Follow the light.** Trace the source through blockers to the receiving surface and back to the camera. Match contact, shadow direction and highlight width to geometry and roughness. Anchor texture scale to the object. Keep highlights out of base color. Let use and weather explain surface variation.

## Test a cause before rendering again

Inspect the first permitted view at delivery size. Compare what reads first with the brief. Find where a defect begins and ends. If it crosses several materials, check shared lighting, exposure or filtering first. If isolated, compare the affected surface with a nearby one under the same light.

Choose a [physical check](references/scene/validation.md) that separates plausible causes. Predict one visible change and name a nearby detail to protect. Use existing pixels and geometry first. For a [controlled test](references/scene/experiments.md), vary one cause and hold exposure, framing, time and display transform fixed unless one of them is the variable. Use the smallest preview that resolves the issue within the review allowance.

Fix the largest visible cause first. Spend samples on noise and geometry on visible shape, contact and shadow. Invalidate affected caches. For moving views, check that surface marks stay attached while reflections respond to the viewpoint.

## Review and decide

For photorealistic deliverables, follow the [blind review procedure](references/review/blind-review.md). Check fidelity to the prompt separately.

- **Isolate.** Spawn exactly one fresh independent blind-review sub-agent per finished round with empty history. In Codex use `fork_turns="none"` when available. Send only [anonymous pictures and the neutral brief](references/review/review-log.md#get-the-neutral-question). Hide the prompt, references, engine, build history and previous verdicts.
- **Judge.** Does the scene look photorealistic in its own world? Base the verdict on visible interactions. Leave the origin of the pictures out of the decision. Record a verdict per view and overall, subjective confidence and the strongest cue to preserve. For a failure, rank up to five inconsistencies by impact. Require location, visible evidence, explanation, physical repair and a way to verify it.
- **Repair.** Keep the [strongest editable version](references/review/repairs.md) and its matching views. Compare the same areas at matched scale, pose and display settings. Keep a change only if the fault recedes and protected details survive across the set. Otherwise restore the stronger version and test another cause. If a defect returns, check what earlier attempts actually changed. A confidence change invites inspection. Scores alone cannot rank or approve a version.
- **Stop or repeat.** Stop at the first explicit pass for every view and the set, unless a user decision is pending. Otherwise repair and repeat without a fixed round limit. Never resubmit unchanged pixels for another opinion.
- **Human decision.** For a requested checkpoint, a creative choice or a repair that risks a valued detail, [show the exact set](references/review/blind-review.md#ask-for-human-review) and pause. Explicit acceptance ends refinement for that version. Record it separately from the blind verdict. For requested changes, repair and review the revised set.
- **Pending.** If review is unavailable, inconclusive or interrupted by a hard limit, report what remains unresolved. Keep the full film on hold unless the user explicitly authorizes an exception.

## Deliver the accepted version

Return the requested artifact first. Preserve approved still pixels. For keyframes alone, stop there. For a film, render the full sequence once after approval, recover only invalid or missing frames and [verify playback and audio](references/workflow/delivery.md). For interactive work, test the release build on the intended devices and report what you actually measured.

Include editable source, dependencies, credits, settings, concise review findings, changes and limits. Verify relative paths or packed assets from the delivery folder. Keep previews and private reviews out of published files.

## Keep each project together

Use the installed engine and supported device. Check architecture and dependencies before choosing binaries. Set `R` to the absolute directory containing this file. For a project install, use `export R="$PWD/.agents/skills/realistic"` in POSIX shells or `$R = (Resolve-Path '.agents/skills/realistic').Path` and `$env:R = $R` in PowerShell. Adapt paths and the Python launcher to the host.

Work in the project's own folders and choose unused output paths. For a new project, [create separate folders](scripts/project.py) for source, assets, previews, reviews and deliverables. On a deadline, [reserve time for repair and review](references/workflow/local.md#leave-time-for-a-repair).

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
