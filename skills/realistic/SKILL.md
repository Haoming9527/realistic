---
name: realistic
description: "Build and critique photoreal 3D worlds, rendered photographs and cinematic films. Use for a realistic Blender still from a short prompt, architecture, landscapes, interiors, walkable browser worlds, rendered stills and camera moves in Blender, Three.js or an existing renderer. Use when scale, artificial materials, lighting, reflections or motion break the illusion. For flat illustrations, ordinary UI or a prompt alone, use the requested medium directly."
---

# Realistic

Build a place that makes sense from the next viewpoint. Deliver the user's requested world, picture or film. Use the host project's engine, conventions and assets when suitable. Keep the workings out of the final picture.

## Independent review comes before delivery

For **every photorealistic photograph, film or explorable world**, even a one-sentence prompt, follow [blind review](references/blind-review.md). In each round **spawn exactly one fresh blind-review sub-agent** with empty history. In Codex, use `fork_turns="none"` when available. Give it only anonymous pictures and the neutral brief. Never let the builder approve its own work. Follow explicit user limits on delegation and cost. If independent review is unavailable, disclose it, leave approval pending and identify the best available output as unreviewed.

- **One photograph** gets one finished view, at delivery resolution. Review the actual final pixels, including any noise reduction or grade. Deliver the accepted picture unchanged and the editable scene.
- **A film** gets only the same two or three representative production stills each round. No complete render until the first unanimous pass. Then render the entire film once.
- **An interactive world** gets two or three actual captures along a repeatable route. Test movement and controls separately. Keep early builds available as work in progress.

The reviewer must judge photographic plausibility for each view and overall, explain the strongest three to five visible problems or fewer, propose specific physical repairs and say how to verify each. Fix the causes, inspect the result and repeat with a new independent reviewer until all pass. No fixed round count. Stop on the first pass. Use the [review log](references/review-log.md) to strip identifying metadata, record criticism separately from fixes and verify the deliverable. Never pass off a geometric test, a score or elapsed effort as a visual verdict.

## Make each attempt teach the next one

Use the [improvement loop](references/learning.md) throughout the build. Check the project's prior findings first. Before adding detail, name what the viewer must see, where it belongs and what must stay intact. At normal viewing size, can you point to each requested effect without reading the prompt? Identify what draws attention away from it. Fix the framing or light path early, while it is cheap. Check the same area at native resolution for the cause.

A blind reviewer judges realism. You also own fidelity to the brief. For each failure, predict a visible result and choose a control that protects earlier successes. Compare both on the next permitted round. Keep verified lessons local, withdraw regressions and change the method when a problem repeats. Never ask a reviewer to validate your theory. Avoid extra renders for bookkeeping.

## When the user asks for a Blender photograph

For an explicit time limit, reserve time for the blind reviewer before choosing the output size. [Plan a timed still](references/photograph.md#when-the-user-sets-a-deadline) and keep a finished fallback. Treat a missing verdict as pending.

Read [one photograph](references/photograph.md) before building. Use a real camera position, Cycles and scene-linear lighting with AgX when available. Choose one difficult surface and a source of light whose effect the viewer can trace. Study real examples. Prefer measured materials at known scale on the nearest surfaces. Build what is behind glass and below water. Give important objects names that [sightline.py](references/sightline.md) can select. A reflected ray can reach a window even if the water looks like black paint.

Check the picture at small size and native detail. Point to each requested effect, test its physical cause and correct the most distracting shortcut. Before returning the photograph run the [single-picture review](references/review-log.md#one-photograph). Give the reviewer no hints about the brief or what changed.

## Choose the experience

For an ordinary photograph, picture the minute before the shutter opens. Could the photographer stand there? Would the light, weather and activity coexist? Resolve contradictions in details you invent, preserve the user's intended fiction and ask only if a conflict changes the brief.

Identify a place, moment, point of view, action, delivery format and one observable effect that will sell the scene. For example, the last tram has left and its red tail light slides along the wet edge of a platform. Decide what the viewer can approach, what moves and what changes the light. Fill ordinary gaps with a coherent choice. Clarify only consequential unknowns.

- **A still** starts with [directing one photograph](references/photograph.md). Read it even for a short prompt. Choose a view that makes the requested light path and evidence of use visible together. For a rendered still, keep the result in the requested engine. Preserve a copy of the accepted view and its editable scene.
- **An explorable world** needs a working route promptly. Build one convincing space with movement, solid boundaries and correct eye height, share a working local view when possible, then extend the same world. Read [interactive.md](references/interactive.md).
- **A film** needs a timed sequence, motion in the world and verified playback. Pick the shots before detailing the set. Read [film.md](references/film.md). For a live-action look, follow [the blind review](references/blind-review.md) before committing to animation.
- **An existing scene** needs a baseline at the reported pose. Keep what works. Diagnose the first visible failure using [look development](references/look.md) before changing the renderer.

When starting from scratch, prefer an offline path tracer for a photographic still or film and a browser renderer for a navigable link. A mixed brief can share geometry and camera data across two render budgets. Check each output separately. Avoid assuming an online service, paid compute, a particular GPU or publication is required.

## Set the visual target

Use [reference.md](references/reference.md) before building. Honor engine and asset restrictions throughout. A Blender-only or no-image-generation brief also rules out generating concept art or texture images with an image model. For a new place without a supplied target, research real photographs and generate one concept image by default when available and permitted. Save its prompt and identify it as a concept. Compare the constructed scene against its framing and light direction. Use survey evidence for dimensions. An existing sequence supplies its own baseline.

## Build from evidence

1. **Read the reference.** Inspect actual frames, including transitions and the view behind a foreground obstruction. If research is available, use real photographs for scale, construction, light and use. For a named place, compare dated views from different directions and verify a defining measurement. Separate measured facts from estimates and art direction. Keep private or uncleared material out of redistributable assets. If reference access is limited, say what you inferred.
2. **Set the camera and world together.** Use a local origin, explicit up/forward axes and a real scale. Establish the eye, field of view, horizon, distance layers and crop. Fit large shapes against more than one depth. Pick a foreground edge to pass, a middle-distance subject and a background that continues beyond it. Leave room for an unscripted glance. Read [construction.md](references/construction.md) for calibration, detail budgets and contact. For joined parts, [measure fit](references/assembly.md) at both extremes of motion.
3. **Build the holes first.** Construct the geometry behind reveals, under eaves, around stairs, between branches and outside the frame. When extra views are allowed, check a plain material pass with raking light, including a second angle. Correct silhouette, proportions, seams, support and parallax before surface detail.
4. **Give the light a path.** Place the sources and blockers. Name one indirect receiver and one reflecting surface when relevant. Decide what can be precomputed and what must respond to view, motion or weather. Use [look.md](references/look.md) to test light transport and separate materials, exposure and lens faults. For a color-bounce control or a moving threshold, save [a repeatable experiment](references/experiments.md).
5. **Show use at the right scale.** Put wear where hands, feet, water, wind and maintenance put it. Vary construction in families, then individual pieces. Include a few traces of something that happened just before this moment. Preserve quiet areas. [Estimate projected width and motion blur](references/detail.md) before committing to tiny marks. Resist procedural noise, random clutter and identical bright outlines everywhere.
6. **Make time legible.** Connect motion to the world. A flashing lamp changes the nearby wall. A boot meets its support. A gust reaches a flag before the far edge follows. [Check fabric strain and attachment](references/fabric.md) over the motion. Keep seeds stable across frames. Use camera motion with a reason to start and finish. [Compare camera tracks](references/motion.md) numerically. Tie impacts and sound to the [same clock](references/timing.md).

For a stubborn defect, start with [a diagnostic test](references/diagnosis.md) or [production examples](references/field-checks.md). [Look up a technique](references/techniques.md) by symptom, name and medium. Choose one intervention with an expected result. Verify that result before keeping the change. Leave unsupported or competing methods off.

## For a live-action film

Choose [a new build or an existing sequence](references/cinema.md). For a new film, start with metric blocking and timed camera motion. For an existing one, lock the subject, composition and camera pacing. Research real photographic cues. [Review the same selected keyframes](references/blind-review.md) using the final materials, lighting, camera and display transform. This limit includes test renders and alternate views. Deliver the editable scene and a concise record of findings, repairs and verification with the film.

## Inspect and finish

Render and **look** at the requested output. Use the approved review frames and final decode for films subject to blind review. A successful build or a plausible shader name cannot establish realism. For a moving world inspect the opening, near surface, reverse or occluded view, an unplanned angle, and neighboring frames where motion is difficult. Compare the actual delivery size and native crops. Look for floating supports, repeating silhouettes, clipped highlights, dark seams, ghosting and thin features that sparkle.

For the strongest visible defect, record the view, physical hypothesis and one change that could disprove it. Lock the camera, time, exposure, seed and grade for each comparison. Keep or revert on the evidence. If a symptom persists, reconsider the physical cause and change the technique. Do not keep adding polish to disguise a geometry fault. Preserve a clean reference frame for regressions. When a fault recurs, save a small, reusable test in the project, with its assumptions and a failure example. Carry forward verified fixes to later shots.

If asked to show the effect of this skill, [match the comparison conditions](references/comparison.md) and keep the originals. For repeatable checks see [tools.md](references/tools.md). Helpers are optional, run locally and live under this skill's `scripts/` directory. Use the installed skill path. Do not assume a repository checkout.

Give the user the finished artifact or working link first, plus controls if needed. Distinguish what was rendered, inspected and tested from estimates or limitations. Keep the editable source and enough settings to reproduce the result. Do not claim a faithful survey, exact physical simulation or creative approval without evidence.
