---
name: realistic
description: "Build, repair and independently review photorealistic 3D scenes, Blender photographs, cinematic films and interactive worlds. Use when a render looks artificial, a real place must be reconstructed, or the user wants a realistic camera move, material, lighting change or walkable environment in Blender, Three.js or an existing renderer. Keep ordinary photos, flat artwork and UI tasks in their requested medium."
---

# Realistic

Deliver the requested picture, film or place. Make it hold up at the size and viewpoint the viewer will actually see. Use the project's engine and existing assets when suitable. Read only the route you need and the review instructions.

## Start with the shot

Choose one row. Start building after that short read. Keep the plan, tests and notes proportional to the work.

| User wants | First move |
| --- | --- |
| A [Blender photograph](references/photograph.md) | Place a real camera. Block the subject, one light path and its receiver. For an unconstrained still, inspect an inexpensive framing preview before dressing the set. |
| A [film](references/film.md) | For a new sequence, block the timed moves. For an existing one, [preserve the original composition, subject and pacing](references/cinema.md). Lock two or three representative frame numbers before rendering. |
| A [walkable world](references/interactive.md) | Build one room or route at real eye height. Check contact, parallax and how light changes across one threshold before expanding. |
| An existing render looks artificial | Keep its strongest features. Locate the first visible failure in the supplied frame and [test a physical cause](references/diagnosis.md). Preserve locked camera, timing and framing. |

Read the actual input and [compare with real references](references/reference.md). For a named place check a defining dimension and a second viewpoint. When starting a new place without a target, use a concept image if permitted. A Blender-only or no-image-generation brief excludes generated concepts and textures. Respect the user's asset and cost constraints.

Before adding detail, picture the minute before the shutter opens. Could the photographer stand there? Could the light, weather and activity coexist? Keep intended fiction. For a short prompt, supply one grounded detail that explains past use. A door sweeps a clean arc in dusty paving. Keep the surrounding area quiet.

## Build what will show

Name the subject and one thing the viewer should notice about it first. Check that at normal size before zooming in. When the place is the subject, keep the light, landmarks and depth of the place legible. If an incidental detail keeps drawing attention, fix the staging or shared cause before spending another round on that prop.

1. **Stage the action.** Separate what must be legible from incidental detail. Direct attention through a gesture, a shadow or a line of sight. If the setting is the subject, a visitor turning toward it can lead the eye. Keep any required expression, pose or action clearly visible.
2. **Check the path before polishing.** Point to the requested effect at viewing size. In Blender, [locate what blocks the subject, reflection or light](references/blocking.md) on the rough set. If the camera misses a required detail, fix the permitted staging or opening and check again with the same camera. If an optional detail stays out of sight, leave it simple. A clear path can still produce an invisible highlight.
3. **Spend detail where it survives.** [Estimate projected size and motion blur](references/detail.md). Build the silhouette, load-bearing joints and contact first. Give windows real depth and clear water a visible bed. Check near, middle and far forms for a sudden drop in construction quality.
4. **Resolve one difficult material.** Pick a boundary such as patina against worn brass or damp pores beside standing water. Match roughness, relief and edge shape to the cause. Keep highlights out of base color. Use [editable Blender shaders](references/surfaces.md) or adapt the [window light example](references/starter.md) for a suitable tabletop brief. [Test the light](references/look.md) before grading.

## Review every photorealistic result

Read [the neutral brief and review procedure](references/blind-review.md). **Spawn exactly one fresh independent blind-review sub-agent per round**, with empty history. In Codex use `fork_turns="none"` when available. Supply only anonymous finished pictures and the neutral brief. Hide the request, references, engine, previous verdicts and proposed fixes. The builder separately checks fidelity to the request.

- **Photograph** — one finished view at delivery resolution, including finishing. Deliver the accepted pixels unchanged.
- **Film** — only the same two or three key stills per round, including diagnostic renders. No animation drafts. Once every view and the set pass together, render the full sequence once.
- **Interactive** — two or three reproducible captures from the running world. Test movement, transitions and controls separately.

Get a live-action or CGI verdict per view and overall. For each of the three to five strongest tells, or fewer if fewer are visible, require the location, visible evidence, detailed explanation, proposed physical repair and a way to verify it. Save the verdict and changes. The [review helper](references/review-log.md) can strip identifiers and check delivered pixels. It cannot judge images.

**Fix, verify and repeat until the first full pass. No fixed round limit.** Never resubmit unchanged images for a different opinion. Respect explicit user limits. If independent review is unavailable or a hard limit interrupts it, report the actual status and unresolved issues. Leave full film rendering on hold.

## Learn from each repair

Keep a brief [project-local record](references/learning.md). Predict a visible change and protect a nearby detail. Compare the same views after the repair. If a defect returns, [trace earlier attempts](references/learning.md#when-feedback-repeats) before revising it. When fixes pull in opposite directions, change the underlying approach. [Measure both areas](references/patches.md) using existing pixels. Preserve failed tests. A metric never grants approval.

Return the artifact first, with editable source, credits, concise review history, checks performed and remaining limits. [Verify a film after encoding](references/delivery.md). For a specific obstacle, [find one tool](references/tools.md) or [one technique](references/techniques.md) by symptom. For an explicit comparison request, [set fair conditions](references/comparison.md) before any runs.
