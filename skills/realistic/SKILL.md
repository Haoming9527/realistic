---
name: realistic
description: "Build and critique lifelike 3D places from a brief, photo or film reference. Use for photoreal environments, architecture, landscapes, interiors, walkable browser worlds, rendered stills and cinematic camera moves in Blender, Three.js or an existing renderer. Use when scale, artificial materials, lighting, reflections or motion break the illusion. For flat illustrations, ordinary UI or a prompt alone, use the requested medium directly."
---

# Realistic

Build a place that makes sense from the next viewpoint. Deliver the user's requested world, picture or film. Use the host project's engine, conventions and assets when suitable. Keep the workings out of the final picture.

## Choose the experience

Identify a place, moment, point of view, action, delivery format and one observable effect that will sell the scene. Example: the last tram has left and its red tail light slides along the wet edge of a platform. Decide what the viewer can approach, what moves and what changes the light. Fill ordinary gaps with a coherent choice. Clarify only consequential unknowns.

- **A still** needs a convincing composition and a real source for each important reflection or shadow. Spend detail where it will resolve. A small camera offset can reveal a false contact even if only one image ships.
- **An explorable world** needs a working route promptly. Build one convincing space with movement, solid boundaries and correct eye height, share a working local view when possible, then extend the same world. Read [interactive.md](references/interactive.md).
- **A film** needs a timed sequence, motion in the world and verified playback. Pick the shots before detailing the set. Read [film.md](references/film.md).
- **An existing scene** needs a baseline at the reported pose. Keep what works. Diagnose the first visible failure using [look development](references/look.md) before changing the renderer.

When starting from scratch, prefer an offline path tracer for a photographic still or film and a browser renderer for a navigable link. A mixed brief can share geometry and camera data across two render budgets. Check each output separately. Avoid assuming an online service, paid compute, a particular GPU or publication is required.

## Build from evidence

1. **Read the reference.** Inspect actual frames, including transitions and the view behind a foreground obstruction. If research is available, use real photographs for scale, construction, light and use. For a named place, compare dated views from different directions and verify a defining measurement. Separate measured facts from estimates and art direction. Keep private or uncleared material out of redistributable assets. If reference access is limited, say what you inferred.
2. **Set the camera and world together.** Use a local origin, explicit up/forward axes and a real scale. Establish the eye, field of view, horizon, distance layers and crop. Fit large shapes against more than one depth. Pick a foreground edge to pass, a middle-distance subject and a background that continues beyond it. Leave room for an unscripted glance. Read [construction.md](references/construction.md) for calibration, detail budgets and contact.
3. **Build the holes first.** Construct the geometry behind reveals, under eaves, around stairs, between branches and outside the frame. Check a plain material pass with raking light, including a second angle. Correct silhouette, proportions, seams, support and parallax before surface detail.
4. **Give the light a path.** Place the sources and blockers. Name one indirect receiver and one reflecting surface when relevant. Decide what can be precomputed and what must respond to view, motion or weather. Use [look.md](references/look.md) to test light transport and separate materials, exposure and lens faults.
5. **Show use at the right scale.** Put wear where hands, feet, water, wind and maintenance put it. Vary construction in families, then individual pieces. Include a few traces of something that happened just before this moment. Preserve quiet areas. Resist procedural noise, random clutter and identical bright outlines everywhere.
6. **Make time legible.** Connect motion to the world. A flashing lamp changes the nearby wall. A boot meets its support. A gust reaches a flag before the far edge follows. Keep seeds stable across frames. Use camera motion with a reason to start and finish.

## Inspect and finish

Render and **look** at the requested output. A successful build or a plausible shader name cannot establish realism. For a moving world inspect the opening, near surface, reverse or occluded view, an unplanned angle, and neighboring frames where motion is difficult. Compare the actual delivery size and native crops. Look for floating supports, repeating silhouettes, clipped highlights, dark seams, ghosting and thin features that sparkle.

For the strongest visible defect, record the view, physical hypothesis and one change that could disprove it. Lock the camera, time, exposure, seed and grade for each comparison. Keep or revert on the evidence. After two or three unsuccessful changes to the same symptom, reassess the cause or simplify the shot. Do not keep adding polish to disguise a geometry fault. Preserve a clean reference frame for regressions.

For repeatable checks see [tools.md](references/tools.md). Helpers are optional, run locally and live under this skill's `scripts/` directory. Use the installed skill path. Do not assume a repository checkout.

Give the user the finished artifact or working link first, plus controls if needed. Distinguish what was rendered, inspected and tested from estimates or limitations. Keep the editable source and enough settings to reproduce the result. Do not claim a faithful survey, exact physical simulation or creative approval without evidence.
