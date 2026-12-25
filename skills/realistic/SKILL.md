---
name: realistic
description: "Build or repair photorealistic 3D scenes, Blender photographs, cinematic films and walkable worlds. Use for realistic lighting, materials, camera moves, real locations, CGI cleanup and independent visual review in Blender, Three.js or an existing renderer. Keep ordinary photo edits, flat artwork and UI in their requested medium."
---

# Realistic

Work on the requested scene immediately. Keep the user's engine, assets, budget, camera and timing constraints. Save editable source. Open only the route you need.

- **[Photograph](references/photograph.md)** — establish the view, subject and light. One finished picture per round.
- **[Repair](references/diagnosis.md)** — preserve the original shot. Locate the visible fault before changing anything. Use the review rules for the requested medium.
- **[Film](references/film.md)** — lock two or three representative frame numbers. Render only those stills per round, including all diagnostics. No animation drafts.
- **[Interactive](references/interactive.md)** — build one navigable space. Capture two or three repeatable views in the application. Test movement separately.

## Before adding detail

Use the supplied target or [photographic evidence](references/reference.md) for scale and light. For a new world without a target, make a concept first if permitted. Blender-only work stays in Blender.

1. **Frame the request.** Identify the single detail that makes the shot unmistakable. Reserve room for it. [Place a critical shadow or reflection](references/staging.md) before building the surrounds.
2. **Show weight and light.** Trace the subject to its support and the light to the surface it reaches. Make the connection visible at viewing size. [Check a hidden joint](references/assembly.md#can-the-camera-see-the-join) before moving anything.
3. **Check the brief.** Locate every requested effect in the allowed view. Preserve one successful detail while repairing the weakest one. Open [tools](references/tools.md) only to answer a specific question.

## Independent review

**Spawn exactly one fresh independent blind-review sub-agent per finished round**, with empty history (`fork_turns="none"` in Codex). Send only anonymous pictures and the [neutral brief](references/blind-review.md#neutral-reviewer-brief). Keep instructions, sources and prior results private. [Prepare copies and the brief together](references/review-log.md#get-the-neutral-question) with `review.py prepare --brief` if useful.

Require a verdict for each view and overall. For CGI, request the three to five strongest tells, fewer if fewer exist. Each needs a location, evidence, physical explanation, specific correction and visible check.

**Repair and repeat until every view and the set pass together. No fixed round limit.** [Record what changed](references/learning.md). When a flaw returns, test a different cause. Never seek another verdict on identical pictures. Stop at the first pass. Honor user limits. Report interrupted or unavailable review honestly. Measurements and self-review cannot grant approval.

Deliver the approved photograph unchanged. Render the full film once after approval and [check the encode](references/delivery.md). Include source, credits, checks, verdicts and limits. Run [comparisons](references/comparison.md) only when requested.
