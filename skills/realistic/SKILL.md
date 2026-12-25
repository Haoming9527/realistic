---
name: realistic
description: "Build or repair photorealistic 3D scenes, Blender still photographs, cinematic videos and walkable worlds. Use for realistic lighting, materials, camera moves, real locations, CGI cleanup and independent visual review in Blender, Three.js or an existing renderer. Keep ordinary photo edits, flat artwork and UI in their requested medium."
---

# Realistic

Honor the requested medium, assets, camera and timing. Keep editable source in the project. On a deadline [reserve time for a real repair and review](references/local.md#leave-time-for-a-repair). Open only the section you need.

For a new prompt, design the scene around its own subject and light. For an exact repeat, [reopen the recorded build](references/build-and-replay.md), keeping the original intact.

For a [large environment](references/large-scenes.md), one builder owns the composition and light. Share camera and dimensions before splitting the work. Give each builder the [Blender parts](scripts/parts.py) for repeated forms. Own the space between subjects too. Check foreground contact, a middle-distance cue for scale and what closes the view.

## Make the first picture count

1. **Name what the viewer must see.** In one sentence place the subject, the requested action or light effect and one detail to preserve. Use the supplied target or [photographs](references/reference.md) for dimensions, light and wear. For a new world, make a concept first when permitted. Keep Blender-only work in Blender.
2. **Build the subject before its surroundings.** Match its outline, support and [one distinctive cross-section](references/construction.md#shape-the-subject). On a worn boot, broad folds cross the flexing leather and fade toward the stiff toe. Make the highlight follow those folds before adding grain.
3. **Choose where light falls.** Separate the defining edge from its background. Match the reference's light direction and shadow softness. For a critical shadow or reflection, trace where it lands. Keep enough contrast to see what the light hits.
4. **Read the whole shot first.** At phone size, can you tell where you are, how large the subject is and what the light is doing? Use the first permitted image. If a key cue is missing, fix framing, separation or a familiar scale reference before detailing surfaces. Respect locked views.

## Start a Blender build

Set `R` to the absolute directory containing this SKILL.md and export it. In an unfamiliar build, [check dependencies](references/preflight.md) before writing the scene.

```sh
blender -b --factory-startup --disable-autoexec -t 1 --python-exit-code 2 -P "$R/scripts/preflight.py"
```

For new offline work, [set up the camera, daylight and optional finishing nodes](references/build-and-replay.md#set-up-a-new-blender-shot). Preserve locked settings. If Blender lacks a working denoiser, [save guides in the planned still render](references/cpu-still.md) when a local CPU worker is available. For a finished PNG, [protect fine edges while reducing noise](references/build-and-replay.md#when-a-still-has-no-guided-denoiser).

- **Light placement** · [Predict the cast shadow, aim sunlight or frame a reflection](references/staging.md) before rendering.
- **Contact** · [Separate a real gap from an occluded join](references/assembly.md#can-the-camera-see-the-join).
- **Materials** · [Layer dry deposits, wet finishes or standing water](references/surfaces.md). Give the exposed material its own response to light.

## Choose one route

- [Photograph](references/photograph.md) · one finished picture per round.
- [Film](references/film.md) · only two or three locked stills per round, including diagnostics. No animation drafts. For keyframes alone, review the requested views together at delivery size and stop there.
- [Interactive](references/interactive.md) · one working space and two or three repeatable views in the application.
- [Repair](references/diagnosis.md) · locate the cause in the original shot. Keep the review rules for that medium.

## Review the actual pictures

**Spawn exactly one fresh independent blind-review sub-agent per finished round.** Start with empty history (`fork_turns="none"` in Codex). Send only anonymous pictures and the [neutral brief](references/blind-review.md#neutral-reviewer-brief). Use the [one-step preparation](references/review-log.md#get-the-neutral-question) if helpful. Check fidelity to the user's request yourself.

Record the verdict per view and overall. For each of the three to five strongest faults, fewer if fewer exist, require a location, evidence, explanation, suggested repair and visible check. Start with what changes the whole picture. Fix local faults locally. Compare the repaired area and the strongest original cue at the same size. Restore any lost cue before accepting the fix. If a fault returns, [test another cause](references/learning.md#when-feedback-repeats).

**Repeat until the first pass across all views and the set. No fixed round limit.** Never seek a new verdict on unchanged pictures. Respect user limits. Report blocked or unfinished review. Self-review cannot grant approval.

Deliver approved stills unchanged. For a requested film, render once after approval and [verify playback](references/delivery.md). Include source, credits, evidence and limits. For repeatability [save and verify a recipe](references/build-and-replay.md#save-a-recipe). [Compare workflows](references/comparison.md) only on request.
