---
name: realistic
description: "Build, repair and independently review photorealistic 3D scenes, Blender photographs, cinematic films and interactive worlds. Use when a render looks artificial, a real place must be reconstructed, or the user wants a realistic camera move, material, lighting change or walkable environment in Blender, Three.js or an existing renderer. Keep ordinary photos, flat artwork and UI tasks in their requested medium."
---

# Realistic

Deliver the requested photograph, film or place with editable source. Keep the user's engine, framing, timing, asset and cost constraints. Read one route and the relevant part of [blind review](references/blind-review.md). Start building. Open a helper only for a specific problem.

## Direct the shot

| Request | First decision |
| --- | --- |
| [Blender photograph](references/photograph.md) | Choose where the photographer stands and what catches the eye first. |
| [Film](references/film.md) | Block the timed moves or [preserve the existing shots](references/cinema.md). Lock two or three representative frame numbers. |
| [Walkable world](references/interactive.md) | Make one space convincing on approach, at arm's length and on the return walk. |
| Repair | Keep the strongest part of the supplied frame. [Trace the weakest visible detail](references/diagnosis.md) to the actual object, material or light. |

Choose [a real reference](references/reference.md) for the light and one for construction. For a named place verify a dimension and another viewpoint. For a new world without a target, generate a concept first when permitted. A Blender-only or no-generation brief excludes generated concepts and textures.

**Work backward from one visible event.** Picture what happened a minute earlier. Name the easiest way to misread the shot and the cue that rules it out. A red reflection can be wet stone. A reflection that bridges a joint and breaks on an exposed corner reveals a puddle. Reserve space for that cue in the frame.

1. **Stage it before dressing it.** For a critical reflection or cast shadow, [solve the placement from the camera](references/staging.md). [Check for obstructions](references/blocking.md) on the rough set. Look for the event at normal viewing size in the first permitted picture.
2. **Match the reference.** Compare the main silhouette, where the light ends and which surfaces remain quiet. Build supports, contact and one [material transition](references/surfaces.md) at the [scale the lens resolves](references/detail.md). Give wear a cause. Keep shine out of base color. Cut details that compete with the subject.
3. **Protect the brief.** Check each requested effect in the delivered framing. Recheck the cue and one nearby detail after repairs. If a change hides the cue, keep the better parts and revise the cause. Use [existing pixels](references/patches.md) or [a surface boundary](references/sightline.md#does-the-boundary-read) when uncertain.

## Review the finished pictures

**Spawn exactly one fresh independent blind-review sub-agent per round.** Use empty history (in Codex, `fork_turns="none"`). Give it only anonymous images and the [neutral brief](references/blind-review.md#neutral-reviewer-brief). Keep the request, engine, references and prior verdicts private. The builder checks fidelity separately.

- **Photograph** — one finished frame at delivery resolution per round. Deliver approved pixels unchanged.
- **Film** — only the same two or three stills per round, including diagnostics. No animation drafts. Render the full film once after all views and the set pass together.
- **Interactive** — two or three repeatable captures. Check movement, thresholds and controls separately.

Require a live-action or CGI verdict for each view and overall. Get the three to five strongest tells, fewer if fewer exist. For each require location, visible evidence, detailed explanation, physical repair and a verification step.

**Repair and repeat until the first full pass. No fixed round limit.** [Record findings and changes](references/learning.md). If a finding returns, check prior attempts and change the underlying approach. Never resubmit unchanged images. Metrics cannot grant approval. Respect explicit user limits. If independent review is unavailable or interrupted, report the actual status and unresolved issues. Hold full film rendering pending approval.

Return the artifact first, with source, credits, checks, review history and limits. [Verify the encoded film](references/delivery.md). For an explicit comparison, [set fair conditions](references/comparison.md) before starting. [Tools](references/tools.md) and [techniques](references/techniques.md) are available by symptom.
