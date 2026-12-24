# Could these be live-action frames?

Use the optional [review log](review-log.md) to prepare anonymous PNGs, record a single verdict with findings and changes, and close the process on the first unanimous pass.

Use this loop for a film aiming to pass as camera footage. Apply it to a set of stills if the user asks for the same standard. Keep an explicitly stylized brief in its requested style.

## Lock the shot before improving the look

Record the original shot boundaries, subject, lens and sensor, camera curve, target, horizon, focus subject and delivery crop. Preserve composition and pace. Fix a defective camera only when the request allows it. Save the initial version. Match the intended camera and the expected lighting in real photographs. Use reference material only within its permitted use.

Pick **two or three representative frame numbers** in advance. Include the closest resolved surface or person, a difficult lighting condition and a wide view that exposes repeated construction. Two views can cover all three. Keep these views across rounds even when a different angle looks better. Do not substitute concept art, photographs or an alternate rendering pipeline for frames of the actual film.

## Run one economical round

1. Address the largest visible causes. Check scale, support and silhouette first. See [look.md](look.md) for how to test illumination and materials. Preserve the recorded view. For an active review limit, diagnose using the current frames, existing work and non-rendering checks. Do not spend extra frames on a test pass.
2. Render only the selected two or three stills, typically 1280 × 720 or 1920 × 1080, with the production camera, lighting, material logic, shutter and display transform. Keep their full aspect ratio. Reduce samples before changing the look. No turntable, extra angles, intermediate animation or full-length draft. A crop of an existing frame costs no new render.
3. Give **one fresh, independent blind reviewer** just those visible frames. Use one sub-agent per round with an empty history and no access to the producer's notes. Use neutral filenames, flatten any interface overlays and omit metadata about their origin. Never send them to an outside service for review without authorization. Provide no reference answer, previous verdict, target fix, engine, model, file history or leading hints. If independent review is unavailable, say so. A self-check cannot substitute for a requested independent pass.
4. Ask the reviewer to inspect the images themselves. Use the same question and standard every time. Keep its overall verdict, frame locations and at most five visual findings. A pass requires every view to be convincing. Any visibly synthetic view or inconclusive verdict keeps the full render on hold. Do not resubmit unchanged frames to fish for a different opinion.
5. On failure, fix the three to five material issues cited, or fewer if fewer are visible. Tie each correction to a visible location and a physical cause. Change the asset or technique if the same defect persists. Keep a concise log of the frame numbers, findings, changes, evidence and verdict for handoff. Start a fresh round with a fresh reviewer. **No fixed round limit.** Stop at the first pass. Honor explicit user limits, deadlines and real resource constraints. If a hard limit is reached without a pass, deliver the best stills with the unresolved findings and clearly report that the movie remains unrendered.

### Neutral reviewer brief

> Independently inspect only the supplied pictures. Judge what you can actually see at normal size and native detail. For each picture and the set overall choose “genuine live-action footage” or “artificial CGI” on visual appearance. Be highly critical and specific about proportions, materials, lighting, evidence of use and overall photographic realism. If the set falls short, list only the three to five most decisive visible tells, each tied to a picture and location. If fewer are visible, report only those. Do not infer the source from filenames or surroundings. Do not read code or other files, make images, seek another opinion or propose a redesign.

A blind judgment describes appearance. It cannot establish provenance. Identify rendered work as such.

## After a pass

Freeze the accepted scene, cameras, render parameters and grade. Use the approved frames for cost estimates. Run **one complete production render**, validating each frame and resuming only missing or invalid outputs after interruptions. Check the encoded movie and soundtrack as described in [film.md](film.md). Fix a mux, mix or delivery defect from cached pictures. Do not launch a second full visual render without a new request. A convincing still cannot establish that motion works.
