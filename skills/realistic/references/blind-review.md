# Could a camera have captured this?

The optional [review log](review-log.md) can prepare anonymous PNGs, [check the copies and print the neutral question](review-log.md#get-the-neutral-question), then record a single verdict with findings and changes. Stop on the first unanimous pass.

Apply this by default to every photorealistic still, film and interactive world. Keep deliberately stylized briefs in their requested style. An explicit user constraint takes priority. The builder checks fidelity to the request separately. The reviewer sees nothing about the task, the source, the intended repairs or earlier decisions.

## Choose the review unit

- **Photograph.** One candidate, one finished picture. Keep the viewpoint stable during repairs. Give the reviewer the full image at delivery resolution. It can inspect regions of the same pixels. No duplicate views or extra angle to fill a quota. For a collection of unrelated photographs, keep a separate decision per composition.
- **Interactive world.** Record two or three reproducible poses covering the near surface, a difficult transition and a wider view. Capture from the real application, using its intended display settings. Use stable positive pose IDs for the log. Recheck the route with motion and controls after the visual pass.
- **Film.** Lock the shot and select the frames below. Do not use a single picture to approve a sequence.

## Lock the film before improving the look

Record the original shot boundaries, subject, lens and sensor, camera curve, target, horizon, focus subject and delivery crop. Preserve composition and pace. Fix a defective camera only when the request allows it. Save the initial version. Match the intended camera and the expected lighting in real photographs. Use reference material only within its permitted use.

Pick **two or three representative frame numbers** in advance. Include the closest resolved surface or person, a difficult lighting condition and a wide view that exposes repeated construction. Two views can cover all three. Keep these views across rounds even when a different angle looks better. Do not substitute concept art, photographs or an alternate rendering pipeline for frames of the actual film.

Keep every requested layer visible by default. If the user explicitly asks to judge only the environment, switch off the specified layer in memory for those views. Use the same scene, cameras, lighting and timing. Record the exclusions in the production log, keep the reviewer blind, and verify the original layer is visible in the final output. Report the verdict as applying only to what the reviewer saw.

## Run one economical round

1. Address the largest visible causes. Check scale, support and silhouette first. See [look.md](look.md) for how to test illumination and materials. Preserve the recorded view. For an active review limit, diagnose using the current frames, existing work and non-rendering checks. Do not spend extra frames on a test pass.
2. Prepare only the selected view or views. For a film, render only two or three stills, typically 1280 × 720 or 1920 × 1080, with the production camera, lighting, material logic, shutter and display transform. Keep their full aspect ratio. Reduce samples before changing the look. No turntable, extra angles, intermediate animation or full-length draft. A crop of an existing frame costs no new render.
3. Give **one fresh, independent blind reviewer** just those visible frames. Spawn exactly one sub-agent per round with empty history. In Codex, select a fresh context with `fork_turns="none"` when supported. Give it only the neutral brief below and the anonymous image paths or attachments. Instruct it to open only those pictures. Do not reuse a worker that built the scene. Use neutral filenames, flatten any interface overlays and omit metadata about their origin. Never send them to an outside service for review without authorization. Provide no reference answer, previous verdict, target fix, engine, model, file history or leading hints. If independent review is unavailable or prohibited, leave the review pending. Explain the limitation and label any delivered work unreviewed. A self-check cannot grant approval.
4. Ask the reviewer to inspect the images themselves. Use the same question and standard every time. Keep its overall verdict, frame locations and at most five visual findings. A pass requires every view to be convincing. Any visibly synthetic view or inconclusive verdict blocks approval. If a response is unclear or incomplete, ask that same reviewer for the missing evidence. Do not resubmit unchanged frames to fish for a different opinion.
5. On failure, fix the three to five material issues cited, or fewer if fewer are visible. Tie each correction to a visible location and a physical cause. Change the asset or technique if the same defect persists. Keep a concise log of the frame numbers, findings, changes, evidence and verdict for handoff. Start a fresh round with a fresh reviewer. **No fixed round limit.** Stop at the first pass. Honor explicit user limits, deadlines and real resource constraints. If a hard limit is reached without a pass, label the best available work as unfinished, report unresolved findings and keep any full film render on hold.

### Neutral reviewer brief

For a single photograph use this version.

> Inspect only the supplied image at normal viewing size and native resolution. Would you judge it a genuine camera photograph or artificial CGI from its appearance? Be highly critical. Explain the verdict using visible evidence about scale, construction, surfaces, light, shadows, wear and optics. If it falls short, rank the three to five strongest visible tells, fewer if fewer are present. For each give the precise location, what you see, why it differs from a plausible photograph, one specific physical repair that keeps the composition, and what should look different there after repair. Distinguish observation from possible cause. If it passes, identify which difficult details hold up. Do not infer origin from filenames or surroundings, read other files, change the image, consult others or create images.

For film and interactive views use the following version.

> Independently inspect only the supplied pictures at normal viewing size and native detail. For each picture and the set overall choose “genuine live-action footage” or “artificial CGI” on visual appearance. Be highly critical about proportions, materials, light, shadows, evidence of use and photographic realism. Give a brief reason for each verdict. If the set falls short, rank only the three to five most decisive visible tells. Report fewer if fewer are visible. For each finding identify the picture and exact location, describe the visible evidence, explain in detail why it breaks the illusion and what a camera would likely show there. Separate what you see from hypotheses about the cause. Suggest a specific physical correction that preserves the composition, and describe an observable check for the same view. If all pass, explain which difficult details look convincing and any limits of a still judgment. Do not infer the source from filenames or surroundings, read code or other files, change the pictures, create images or consult anyone else.

**Review format.** Give a verdict and a short reason for each picture and the set. Then give one entry per issue, in order of impact.

| Field | What to provide |
| --- | --- |
| Location and observation | Label, region and plainly visible detail. Mention its size or relation to a nearby landmark. |
| Explanation | Compare it with the expected behavior of real objects or optics under this light. Say what is uncertain. |
| Suggested repair | Name a specific mechanism and what should remain unchanged. Leave the choice of implementation to the builder. |
| Verification | Predict what should be visible in the same view after correction. Use a measurement when helpful. |

For example, a narrow bright line separating a loaded wheel from its own shadow suggests a support gap or excessive shadow bias. Check the evaluated tire against the surface first. If the geometry meets, check the shadow offset. Expect a continuous dark contact at the load point while the elevated fender retains a separate shadow. Keep this example out of the neutral review request.

### Turn a review into a test

The builder checks the new picture twice using the same pixels. At normal size, can you still tell what just happened? At native size, did the named fault change while the protected detail survived? For example, a repair to harsh lighting can also erase the shadow that made an opening legible. Keep the improvement and recover the missing cue locally. Log that regression even if the next reviewer never mentions it. Keep these checks out of the blind brief.

Keep the reviewer’s explanation and proposal distinct from the actual fix. Before changing the scene, try to disprove the proposed cause with geometry, material values, movement or the existing picture. Record why you selected a different intervention if the evidence points elsewhere. After the next independent judgment, compare the same region with the prior round. A missing mention alone does not prove a fix. Repeated findings call for a changed method and a specific check. Update a project-local checklist with findings that generalize. Keep the next reviewer blind to that record.

A blind judgment describes appearance. It cannot establish provenance. Identify rendered work as such.

## After a pass

Freeze the accepted scene, cameras, render parameters and grade. For a photograph, verify the exact approved pixels with [the review log](review-log.md#one-photograph) and deliver that file. For an interactive world, test the same poses in the release build and include [movement checks](interactive.md). A visual change after approval needs a new independent decision.

For a film, use the approved frames for cost estimates. Run **one complete production render**, validating each frame and resuming only missing or invalid outputs after interruptions. Check the encoded movie and soundtrack as described in [film.md](film.md). Fix a mux, mix or delivery defect from cached pictures. Do not launch a second full visual render without a new request. A convincing still cannot establish that motion works.
