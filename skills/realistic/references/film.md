# A film through a place

Use [observed render times](local.md) to budget the job. Use the [cue sheet and simulation checks](timing.md) to keep effects and sound on the shot clock. Check [camera movement](motion.md) numerically when previews are limited.

## Establish the edit

For a live-action target, choose the relevant workflow in [cinema.md](cinema.md) and read [blind-review.md](blind-review.md) first. The stills-only limit governs testing, budgeting and review until the frames pass. Keep a timing sheet and check curves without rendering a draft. See [motion.md](motion.md) for portable camera moves and timestamped feedback.

Read a supplied clip for **relationships**. Count cuts and changes of altitude or scale. Watch how a near edge crosses a far landmark, what disappears and what the next shot reveals. Hear where accents and quiet fall. A compressed reference rarely establishes the exact lens or speed. Preserve its useful visual grammar while building an original scene and sound.

Design the cut as a journey. For example, approach down a wet street, pass behind an awning, follow a reflection to a lit doorway, then turn to see the street from inside. Let scale, direction, geography, light or a sound bridge connect each cut. Do not impose a montage on a requested single take.

Record each shot's inclusive first and last frames, camera position and target, sensor, lens, focus, intended motion, foreground crossing and endpoint. Choose an edition with exact rational frame rate, raster, color output, audio clock and duration. Validate contiguous coverage. At 24 fps, 1 through 480 lasts 20 seconds, while the gap between the first and last poses is 479/24 seconds. Round cumulative audio boundaries once, then take differences. Avoid duplicating an endpoint when concatenating.

Block the camera in world units at final timing. Extend curves beyond cuts for shutter sampling. Use continuity in world speed and rotation rather than stopping the camera at every key. Focus on a real target. A moving shot can begin in motion. Track a stable landmark and check the speed of foreground edges in pixels per frame. Check collisions, horizon, roll, focus breathing, moving actors and strobing. Use motion samples around the correct instant. Never blur across a cut.

## Direct the action

For a film about a place, identify the landmark, its surroundings and the path the eye should take through them. Look at the full picture at playback size. Is the first thing you notice the intended subject? If the foreground competes for attention, check relative brightness, overlapping silhouettes and focus distance against the story. Respect any locked framing and lens choices.

When the same peripheral issue returns after a detailed repair, reconsider how the whole shot reads. For example, a highlight behind two visitors can join them into a single silhouette. A little separation in depth or a more plausible direction for the light may help both. Keep the blind review independent and record any issue that remains. Never crop the review, obscure the problem with a filter or weaken the pass criteria.

Decide which way each person is looking and why. A skater passing a lit tree might turn to look up at it. When the subject is the place and the performance is yours to direct, that turn can guide the viewer to the main subject. If the brief needs a readable expression or a specific pose, keep it visible and resolve the likeness.

When a change of staging is allowed, let the head lead the shoulders. Keep the weight on the supporting foot and check the action before and after the turn. To keep a face out of view, test sightlines from the moving lens to the eyes, nose and mouth throughout the shot, including entrances, reflections and the ends of the shutter interval. Avoid changing the lens or smearing the image to hide an unresolved detail.

## Pay for the right things

Before committing a long render, test the actual executable and dependencies on one of the permitted frames. Verify device, denoiser and effective overrides separately. In Blender, inspect evaluated transforms, animation overrides, shutter, sample limit, adaptive threshold, passes and view transform at the frame. A device name in preferences alone proves little.

Measure launch through the first verified picture and subsequent pictures in the same process. In a blind round use only the selected keyframes. Include load, scene updates, acceleration structures, sampling, output, denoising, grading and I/O. Include a demanding view in the sample. Project a range with sample count and reserve time for failed frames, audio, encoding and playback. A different scene, filter or render size needs recalibration. Avoid unrequested remote spending.

If setup dominates, batch static geometry and keep the process alive. If sampling dominates, reduce unnecessary light paths and test variance on a matched crop. If memory dominates, inspect evaluated instances, duplicate materials, peak allocations and processes sharing the device. After a material quality change recheck a representative view within the review budget. Inspect motion on the completed movie. A quick preview does not sign off a different final profile.

## Protect the work

Keep scene inputs, raw pictures, developed pictures, sound and encode separate. Fingerprint the **dependencies of each stage**, including external textures, effective device and settings, scripts and native filters. Publish a frame atomically with a checksum receipt last. Skip only fresh, validated outputs. A crash during grading should leave the raw picture reusable. Missing audio or a broken container needs a new mix or encode. See [tools.md](tools.md) for helpers.

Review the shot at the first, most revealing and last frames, then several consecutive frames through a hard moment. Look at native-size crops of a highlight, joint, support and moving silhouette. Check one view or instant withheld from tuning. For a live-action brief the independent review of stills happens before this step. Keep notes by shot and edition. Separate technical pass, visual judgment and any user exception.

When sound is requested or appropriate, match perspective and action. Use original or cleared material, keep stereo and headroom, and listen to the edit including both ends. Verify frame count, presentation times and decoded audio on the final deliverable. Watch the encoded result at speed. Inspect the hosted copy separately if distribution is in scope.

[Inspect the finished encode](delivery.md) for unintended black frames. Compare a web copy with its master when timing or sound should match.
