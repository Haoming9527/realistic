# Plan and verify a film

## Lock the edit

[For an existing sequence](../camera/cinema.md#refine-an-existing-sequence), save the original. Match the subject, shot boundaries, camera transforms, lens, focus, horizon, crop and pace. Read a reference clip for changes of scale, near edges crossing far landmarks and what each cut reveals. Describe uncertainty when inferring a camera.

[For new work](../camera/cinema.md#build-a-new-place), study [reference footage](../scene/reference.md#find-evidence-for-what-the-camera-sees) for timing and weight, then block the scale, action and framing before detail. Decide what should hold attention and what changes over time. Include geometry visible through motion, shadows, reflections or transmission. Preserve any requested single take.

Record inclusive shot frames, projection, focus, intended action, frame rate, output size and color transform. For constant-rate delivery, N frames play for N/fps seconds. Their first and last samples are (N − 1)/fps seconds apart. [Map events to the project timeline](../camera/timing.md).

Work in the project’s renderer. Use a fixed view or [author a move](../camera/rail.md) as the shot requires. When transferring a [camera track](../camera/director.md), verify the same landmarks at the same times. Keep cuts separate. Check the final sensor fit and aspect ratio.

## Check the path without rendering

Evaluate motion at endpoints, crossings, turns and between keys. [Measure screen travel](../camera/motion.md), horizon, collisions, focus and contact. Watch for a foreground edge crossing too fast, a pause at every key or foot sliding under load. Extend curves for shutter samples within shots. Never blur across cuts. For a moving highlight or shadow, [recheck its path](../blender/staging.md) with updated transforms.

For an articulated subject, [test the rig](../blender/rigging.md) at plant, full load and release. Track a hand or foot relative to its support through the whole contact, including between the selected stills.

Even small steps can hide a sudden reversal. To [find jolts between keys](../camera/motion.md#find-a-jolt-between-keys), sample every frame within each shot and set `--max-accel-px` on `projection.py` in pixels per frame² at delivery resolution and frame rate. Inspect the middle frame in `first_accel_issue` to distinguish an interpolation error from an intended turn.

## Review just two or three stills

Lock two or three frame numbers that best expose the shot’s most important risks. Include a difficult intermediate moment if endpoints hide the problem. **These are the entire render allowance per round**, including diagnostics. Keep full framing, materials, shutter and display transform. Use 720p or 1080p and reduce samples before changing the look. No rough animation or extra angles.

Read device, denoising and effective settings from the allowed work. [Estimate cost](local.md) from setup, sampling, output and grading. A small preview cannot certify a faster production profile.

At playback size check what reads first. At native size follow contact, reflected detail and light falloff. If the foreground competes with the subject, check overlapping silhouettes, brightness and focus. Preserve locked choices. Prepare display-ready sRGB PNGs with the same dimensions.

Pair each locked frame number with its image, optionally using the [review helper](../review/review-log.md#prepare-a-film-or-interactive-set). Keep the same order on every round. Send only the [set question](../review/blind-review.md#neutral-reviewer-brief) and anonymous pictures to one fresh independent reviewer. [Record the actual decision](../review/review-log.md#record-the-actual-decision). Verify every requested effect yourself. By default, repair and repeat on the same frames until all views and the set pass together. If you [ask for human review](../review/blind-review.md#ask-for-human-review), wait for the user's decision. Explicit acceptance of those stills ends refinement. Report any user exception and its scope.

## Render once and check playback

Freeze the approved settings, assets, grading and dependencies. Render the full sequence once. Keep source frames, developed frames and any audio separately. [Validate each output](../tools.md) before reusing it. Resume only missing or invalid frames.

Inspect the first and last frames, the most sensitive transition and a moment withheld from tuning when available. Watch the encode at speed for flicker, slipping textures, exposure jumps, strobing and cut errors. If there is audio, use original or cleared tracks and listen across both ends and transitions. [Check frame count, timestamps and decoded sound](delivery.md). Fix packaging from cached pictures and tracks. Verify any hosted copy separately.

Reopen the [editable source](../camera/cinema.md#handoff). Include the movie, dependencies, credits, actual findings and changes, settings and outstanding limits.
