# Could a camera have captured this?

Judge appearance independently. The builder checks the user's actual request separately. A convincing photograph can still omit the main event. Keep intentionally stylized work in its requested style.

## Choose the review unit

- **Photograph** · One complete picture at delivery size, one decision per composition. Keep the viewpoint through repairs.
- **Film** · Lock two or three representative frame numbers before refinement. Include the closest resolved surface, difficult lighting and a wide view. Render only these stills per round, usually at 720p or 1080p. Preserve shot, aspect, camera, timing, shutter, lighting and display transform. Reduce samples if needed. Use existing pixels for crops. No extra tests, alternate angles, draft movies or full sequences.
- **Interactive** · Capture two or three fixed poses in the actual application, including a near detail, transition and wider view. Use its release display settings.

Show all requested layers. If the user explicitly excludes one from review, log the exception, restore and verify it in the release. Limit the claim to the reviewed material.

## Run one independent review

[Prepare anonymous copies and the matching brief](review-log.md#get-the-neutral-question) or supply unlabelled full pictures stripped of metadata. Spawn exactly **one fresh independent sub-agent** per finished round with empty history. Send only the following question and anonymous images. Keep the prompt, engine, references, prior results and file history private. Never involve an outside service without authorization.

- In Codex, use a fresh agent with `fork_turns="none"` when that option is available.
- In Claude Code, start a new subagent with image reading and no inherited conversation. Avoid resuming a builder or passing project history.
- In other hosts, use an equivalent isolated image reviewer. Check that the reviewer can actually see the anonymous pictures and receives no identifying project instructions.

If the host cannot isolate a reviewer or show it the pictures, save the anonymous packet locally, report the missing capability and leave approval pending. Continue any independent technical checks. Never count a text description, numeric check or the builder's opinion as a visual pass.

### Neutral reviewer brief

For a single photograph use this version.

> Inspect only the supplied image. Before looking for flaws, describe the apparent place, conditions and activity without guessing the creator. At normal viewing size, say what you notice first and which visible cues establish place, scale and light. Name the strongest cue worth preserving. Then check native resolution. Would you judge it a genuine camera photograph or artificial CGI from its appearance? Be highly critical. Explain the verdict using visible evidence about scale, construction, surfaces, light, shadows, wear and optics. If it falls short, rank three to five visible tells by their impact on the whole picture, fewer if fewer are present. For each give the precise location, what you see, why it differs from a plausible photograph, one specific physical repair that keeps the composition, and what should look different there after repair. Distinguish observation from possible cause. If it passes, identify which difficult details hold up. If you cannot decide, say what remains uncertain. Do not infer origin from filenames or surroundings, read other files, change the image, consult others or create images.

For film and interactive views use the following version.

> Independently inspect only the supplied pictures. Before looking for flaws, describe the apparent place, conditions and activity without guessing the creator. At normal viewing size, say what you notice first, what establishes scale and light and which cue to preserve across the set. Then check native detail. For each picture and the set overall choose “genuine live-action footage” or “artificial CGI” on visual appearance. Be highly critical about proportions, materials, light, shadows, evidence of use and photographic realism. Give a brief reason for each verdict. If a view is inconclusive, say why. If the set falls short, rank only the three to five most decisive visible tells. Report fewer if fewer are visible. For each finding identify the picture and exact location, describe the visible evidence, explain in detail why it breaks the illusion and what a camera would likely show there. Separate what you see from hypotheses about the cause. Suggest a specific physical correction that preserves the composition, and describe an observable check for the same view. If all pass, explain which difficult details look convincing and any limits of a still judgment. Do not infer the source from filenames or surroundings, read code or other files, change the pictures, create images or consult anyone else.

**Review format.** Record the judgment per picture and overall. Retain the ranked findings with locations, observations, explanations, repairs and visible checks. Ask the same reviewer to clarify missing evidence. Any synthetic view, inconclusive response or unavailable independent review leaves approval pending. Self-review cannot grant a pass.

## Repair and verify

Check the most consequential diagnosis first. A bright line under a loaded wheel may mean a gap or excessive shadow bias. Measure the actual joint before moving the tire. Expect a continuous contact while the raised fender keeps a separate shadow.

Address all reported issues. Record what changed and why. Compare the same area and one protected detail against the previous picture. A missing mention cannot prove a repair. If a flaw returns, [test a different cause](learning.md#when-feedback-repeats).

Repeat with changed pictures and a fresh independent reviewer until the first complete pass. **No fixed round limit.** Never resubmit an unchanged set for another opinion. Honor user limits and report unfinished work. A verdict describes appearance only. Identify rendered work accurately.

## After a pass

Confirm brief fidelity and freeze the accepted settings. A visible revision needs a new review. Deliver the [approved photograph](review-log.md#one-photograph) unchanged. For a world [check the route](../workflow/interactive.md) in the release build. For a film render **one complete sequence**, recover only missing or invalid frames and [check motion, image and sound](../workflow/film.md). Keep the full film on hold until approval unless the user explicitly requests an exception.
