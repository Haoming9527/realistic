---
name: realistic
description: "Build and critique photoreal 3D worlds, rendered photographs and cinematic films. Use for a realistic Blender still from a short prompt, architecture, landscapes, interiors, walkable browser worlds, rendered stills and camera moves in Blender, Three.js or an existing renderer. Use when scale, artificial materials, lighting, reflections or motion break the illusion. For flat illustrations, ordinary UI or a prompt alone, use the requested medium directly."
---

# Realistic

Build a place that makes sense from the next viewpoint. Deliver the user's requested world, picture or film. Use the host project's engine, conventions and assets when suitable. Keep the workings out of the final picture.

## When the user asks for a Blender photograph

Start with [one photograph](references/photograph.md). Use Cycles and a scene-linear workflow with AgX when available. Put the camera inside the usable space. Before a costly render, use [sightline.py](references/sightline.md) to check the subject, especially if the request includes a reflection. Give important objects names the check can select. Build the physical sources, receiving surfaces and off-camera surroundings that the viewer will see indirectly.

Inspect the actual picture at small size and native detail. Point to each requested effect in the pixels. If a wall hides the subject, a highlight replaces a reflection or a smooth primitive stands in for the focal material, correct the scene and inspect again. Return a full-size image and a working scene. Honor any stricter [film review](references/blind-review.md) or user limits.

## Choose the experience

Identify a place, moment, point of view, action, delivery format and one observable effect that will sell the scene. For example, the last tram has left and its red tail light slides along the wet edge of a platform. Decide what the viewer can approach, what moves and what changes the light. Fill ordinary gaps with a coherent choice. Clarify only consequential unknowns.

- **A still** starts with [directing one photograph](references/photograph.md). Read it even for a short prompt. Choose a view that makes the requested light path and evidence of use visible together. For a rendered still, keep the result in the requested engine. Inspect the first build and correct its strongest visible defects before delivering it. Keep the editable scene.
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

## For live-action realism

Choose [a new build or an existing sequence](references/cinema.md). For a new film, start with metric blocking and timed camera motion. For an existing one, lock the subject, composition and camera pacing. Research real photographic cues. For each round render just two or three representative keyframes from the production pipeline at preview size. Give them to exactly one independent, highly critical sub-agent with no prior context or origin clues. Require a live-action or CGI verdict with reasons per view and overall. For the three to five strongest visible tells, request precise evidence, a detailed physical explanation, a targeted suggested repair and an observable check. Keep proposals separate from actual changes. Test the diagnosis, fix the cited causes and repeat with a fresh reviewer until the entire set passes, with no fixed round count. Stop at the first pass. Only then render the full film once. Follow [blind-review.md](references/blind-review.md) for the review prompt, limits and recovery. The optional [review log](references/review-log.md) prepares anonymous copies, tracks the decision and can verify the approved stage and grade before rendering. The stills-only rule takes precedence over any other test renders, including alternate views. Deliver the editable scene and a concise record of findings, changes and verification with a cinematic film.

## Inspect and finish

Render and **look** at the requested output. Use the approved review frames and final decode for films subject to blind review. A successful build or a plausible shader name cannot establish realism. For a moving world inspect the opening, near surface, reverse or occluded view, an unplanned angle, and neighboring frames where motion is difficult. Compare the actual delivery size and native crops. Look for floating supports, repeating silhouettes, clipped highlights, dark seams, ghosting and thin features that sparkle.

For the strongest visible defect, record the view, physical hypothesis and one change that could disprove it. Lock the camera, time, exposure, seed and grade for each comparison. Keep or revert on the evidence. If a symptom persists, reconsider the physical cause and change the technique. Do not keep adding polish to disguise a geometry fault. Preserve a clean reference frame for regressions. When a fault recurs, save a small, reusable test in the project, with its assumptions and a failure example. Carry forward verified fixes to later shots.

If asked to show the effect of this skill, [match the comparison conditions](references/comparison.md) and keep the originals. For repeatable checks see [tools.md](references/tools.md). Helpers are optional, run locally and live under this skill's `scripts/` directory. Use the installed skill path. Do not assume a repository checkout.

Give the user the finished artifact or working link first, plus controls if needed. Distinguish what was rendered, inspected and tested from estimates or limitations. Keep the editable source and enough settings to reproduce the result. Do not claim a faithful survey, exact physical simulation or creative approval without evidence.
