# Direct one photograph

1. **Place the photographer.** Pick a moment, a place to stand and the first thing the eye should find. Set camera height and distance for the overlap you want, then choose sensor, lens and crop. Keep a supplied view locked. For a short prompt, one trace of recent activity can explain the scene. Wet footprints fade as they cross a sheltered floor.
2. **Check real photographs.** Look for [a comparable viewpoint and a close view](reference.md) under similar light. Use a familiar dimension to [estimate visible scale](detail.md). If a 90 cm threshold spans 240 pixels, a 10 cm print across that same line spans about 27 pixels. A 2 mm tread groove gets half a pixel. Spend effort on the shape and spacing of the prints first.
3. **Block an actual 3D set.** Sketch the horizon, silhouettes and the area where the requested effect must read. Build the major shapes at real scale, including supports, openings and anything off camera that casts a shadow or appears in a reflection. In Blender start with Cycles, scene-linear light and AgX when available.
4. **Test the picture before adding detail.** When permitted, render a cheap preview from the intended camera. Otherwise use projected outlines and [trace both camera and light obstructions](blocking.md). Follow the light from source past blocker to receiver. Does the bright doorway reflect in the wet tread while the dry boards stay matte? A low view can strengthen the reflection yet collapse the spacing between prints. If the effect is tiny, hidden or lost against the floor, adjust the allowed viewpoint, lighting or layout now. A successful ray test says nothing about contrast.

For a [film](film.md), follow the [film review limits](blind-review.md#lock-the-film-before-improving-the-look). Use only the same two or three production stills per round. Skip preview renders and extra angles.

For a tabletop shot that needs warm side light, try the [editable window set](starter.md) with its empty ledge. Use a new set if the subject belongs elsewhere. If the backdrop is visible but the subject is hidden, [locate the obstruction](blocking.md) before working on the subject. When only the reflection matters, check that path separately in its intended part of the frame.

## Resolve the hardest surface

Choose the material most likely to give away the shot. Find one boundary where its behavior changes. Damp wood darkens along the grain while standing water bridges grooves and reflects the doorway. Build a bed beneath clear water and a real view beyond glass. Check what shows through near normal incidence and what reflects at grazing angles.

Use [Blender material maps](surfaces.md) at known scale. Model breaks that change the silhouette or interrupt a highlight. Align grain with each piece and wear with contact. Avoid painted reflections, pasted scenery and blur that conceals missing construction.

## Inspect and finish

At normal size, point to each requested effect without the prompt. Remove the strongest competing distraction. At native resolution, check contacts, repeated patterns, noisy highlights and seams lost to denoising. Compare [matching patches of existing frames](patches.md) to catch detail lost during repairs.

For each finished round, spawn **exactly one fresh independent blind sub-agent** with empty history. Supply only the anonymous finished image at delivery resolution and the [neutral photograph brief](blind-review.md#neutral-reviewer-brief). Fix the visible causes and repeat with the same view until the first pass or an explicit constraint stops work. No fixed round limit. If independent review is unavailable, leave approval pending and label the image unreviewed. After a pass, [verify the approved pixels](review-log.md#one-photograph), reopen the editable scene and deliver both unchanged.

## When the user sets a deadline

Reserve review time up front. Time loading, sampling and finishing separately on the actual device. Estimate sampling cost from pixel count times samples. Simplify distant construction first. If dimensions are flexible, choose a sustainable resolution before review. Trade excess pixels for more samples if reflections still sparkle with noise. Save a complete fallback with its scene and settings early enough for repairs. Stop on time. Report unresolved findings and mark any version awaiting a verdict as unreviewed.
