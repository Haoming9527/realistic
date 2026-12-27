# Does this look like a photograph?

Accept the depicted event. Require the same photographic appearance in every world. A suspended object can clear the floor. Check how it occludes its surroundings and casts a shadow. A load resting on the floor needs support. In either case the whole view and its most demanding details must look photographed together. The builder checks fidelity to the user's brief separately.

## Choose the review unit

- **Photograph** · One complete picture at delivery size, one decision per composition. Keep the viewpoint through repairs.
- **Film** · Lock two or three representative frame numbers before refinement. Choose moments in the planned edit that show the requested action and expose likely defects, such as a contact or a lighting transition. Render only these stills per round, usually at 720p or 1080p. Preserve shot, aspect, camera, timing, shutter, lighting and display transform. Reduce samples if needed. Use existing pixels for crops. No extra tests, alternate angles, draft movies or full sequences.
- **Interactive** · Capture two or three fixed poses in the actual application at release display settings. Choose reachable views that test the main interaction and reveal what changes with the viewpoint.

Show all requested layers. If the user explicitly excludes one from review, log the exception, restore and verify it in the release. Limit the claim to the reviewed material.

## Run one independent review

Prepare anonymous pictures once per finished round with [`review.py prepare --brief`](review-log.md#get-the-neutral-question) or an equivalent method. Spawn exactly **one fresh independent sub-agent** with empty history. Send only the neutral brief below and anonymous images. Keep the prompt, artist, engine, production details, references, prior results and file history private. Never involve an outside service without authorization.

- In Codex, use a fresh agent with `fork_turns="none"` when that option is available.
- In Claude Code, start a new subagent with image reading and no inherited conversation. Avoid resuming a builder or passing project history.
- In other hosts, use an equivalent isolated image reviewer. Check that the reviewer can actually see the anonymous pictures and receives no identifying project instructions.

If the host cannot isolate a reviewer with image access, report the blocker and leave the blind verdict pending. Keep available review files private and continue independent technical checks. Honor explicit user decisions separately. Neither a technical check nor the builder's opinion can grant a visual pass.

### Neutral reviewer brief

For a single photograph use this version.

> Inspect only the supplied image. Before looking for flaws, describe the apparent place, conditions and activity without guessing the creator. At normal viewing size, say what you notice first and which visible cues establish place, scale and light. Name the strongest cue worth preserving. Then check native resolution. Take the depicted premise as given, even if impossible. Does everything look photographed together? Trace how elements affect one another through weight, contact, shadows or reflected light. Would you judge it a genuine camera photograph or artificial CGI from its appearance? Be highly critical. Explain the verdict using visible evidence about scale, construction, surfaces, light, wear and optics. If it falls short, rank three to five visible tells by their impact on the whole picture, fewer if fewer are present. For each give the precise location, what you see, why it differs from a plausible photograph, one specific physical repair that keeps the composition and premise, and what should look different there after repair. Distinguish observation from possible cause. If it passes, identify which difficult details hold up. If you cannot decide, say what remains uncertain. Give a percentage (0–100%) for your subjective confidence in your verdict and state what specific visible evidence would change your mind. Do not infer origin from filenames or surroundings, read other files, change the image, consult others or create images.

For film and interactive views use the following version.

> Independently inspect only the supplied pictures. Before looking for flaws, describe the apparent place, conditions and activity without guessing the creator. At normal viewing size, say what you notice first, what establishes scale and light and which cue to preserve across the set. Then check native detail. Take the depicted premise as given, even if impossible. Does everything look photographed together? Trace how elements affect one another through weight, contact, shadows or reflected light. Check continuity across views, allowing for changes in viewpoint and time. For each picture and the set overall choose “genuine live-action footage” or “artificial CGI” on visual appearance. Be highly critical about proportions, materials, light, evidence of use and optics. Give a brief reason for each verdict. If a view is inconclusive, say why. If the set falls short, rank only the three to five most decisive visible tells. Report fewer if fewer are visible. For each finding identify the picture and exact location, describe the visible evidence, explain in detail why it breaks the illusion and what a camera would likely show there. Separate what you see from hypotheses about the cause. Suggest a specific physical correction that preserves the composition and premise, and describe an observable check for the same view. If all pass, explain which difficult details look convincing and any limits of a still judgment. Give a percentage (0–100%) for your subjective confidence in the overall verdict and state what specific visible evidence would change your mind. Do not infer the source from filenames or surroundings, read code or other files, change the pictures, create images or consult anyone else.

**Review format.** Keep the first judgment in the reviewer's own words. Judge photographic appearance, including the whole frame, a demanding subject detail and an independent area. A visible CGI tell in any of them fails the picture. Require explicit photographic verdicts for all pictures and continuity across a set. An unresolved judgment leaves approval pending. Confidence cannot grant approval.

Ask the same reviewer to clarify missing evidence or a conclusion based on the subject's existence. Never dismiss a concern about one location because another looks convincing. Keep the reviewer's original wording and the clarification together. If they conflict, resolve the conflict with that reviewer before recording a decision.

### Optional report format

Only after receiving the independent answer, use this follow-up with that same reviewer if [recording a structured report](review-log.md#record-the-actual-decision). Keep both replies. This step records the judgment and cannot grant a second opinion.

> Format your existing review as JSON. Preserve your verdicts, observations and confidence. Use only visible evidence from the supplied pictures. Leave unsupported judgments inconclusive. In "pictures" key each picture by letter. Give each a "first" impression string, then "frame", "subject" and "elsewhere" each as [judgment, specific visible evidence] for the full picture, a difficult detail on the subject and a separate area. Use distinct observations and judge each as "photographic", "rendered" or "inconclusive". Give each picture a "verdict" of "pass", "fail" or "inconclusive". At the top level include "reason", "preserve" (strongest cue), "reconsider" (what would change your mind), "confidence" (numeric percentage), "overall" (pass, fail or inconclusive) and "findings" (a ranked array). For each finding include "picture" (letter), "issue" (location and observation), "explanation" (expected appearance and possible cause), "suggested_repair" and "verification" (visible change to check). Cover every failed picture. Use an empty array if there are no findings. Return JSON only.

For a set, append the following.

> Include "continuity" at the top level as [judgment, specific cross-view evidence]. Use "consistent", "broken" or "inconclusive". Include the limits of stills in your reason.

## Ask for human review

After each completed blind review, check the brief and the actual pictures. When a failure has a visible, testable cause within scope, [repair it](#repair-and-verify) first. For example, a dark window that reads as solid can be tested by checking the recess, interior and reflected environment from the chosen camera. Preserve the successful lighting while fixing the missing depth. A reviewer’s confidence alone cannot settle this.

Invite the user to decide when the remaining issue is a judgment call, another repair risks losing a detail they like, or they requested a checkpoint. In an unattended run, continue feasible repairs within the user's budget. If blocked, identify the constraint and return the best checked version as unapproved. Never treat an unanswered question as acceptance.

Show exactly the reviewed picture or full set. Name the strongest remaining concern in one sentence. Ask “Use this version or make changes?” Give an easy way to describe changes. [Record the request](review-log.md#record-a-human-decision) and pause further renders, reviews and delivery. Silence or an unclear reply leaves it pending.

- **Use this version.** Stop refinement immediately. A clear unsolicited acceptance of the current version counts too. Preserve the original blind verdict and record user acceptance separately. Skip further reviews of these pixels.
- **Make changes.** Even after a blind pass, use the user's direction to choose the next correction. Preserve what they liked. Define the visible improvement, repair the cause and compare the same area before and after. Submit the revised set to one fresh blind reviewer. Keep user feedback out of the blind packet.

Without a request for human review or changes, a complete blind pass ends refinement by default. Avoid asking again about unchanged work. If the user requires personal sign-off, wait for it.

## Repair and verify

Check the most consequential diagnosis first. For example, a bright line under a loaded wheel may mean a gap or excessive shadow bias. Measure the actual joint before moving the tire. Verify contact and preserve the clearance of nearby parts.

Address the issues present in the [strongest saved version](repairs.md#keep-the-strongest-version). Compare the same area and a protected detail against that version at matching scale. Check whether a new complaint disappears when you restore it. A missing mention cannot prove a repair. If a flaw returns, [test a different cause](repairs.md#when-a-defect-returns).

Reconsider the decision after every new verdict. **No fixed round limit.** Never resubmit an unchanged set for another opinion. Honor user limits and report unfinished work. A verdict describes appearance only. Identify rendered work accurately.

## After approval

Before delivery or a full film render, check the private record for a complete independent pass or explicit user acceptance of this version. Resolve any pending user decision first. Match the pixels and project inputs to the reviewed version. If using the [optional helper](review-log.md), confirm `approved` or `accepted` with `review.py status`, supplying `--still` for a photograph and any tracked inputs. Verify the brief and freeze the accepted settings. A visible revision needs a new review.

Deliver the [approved photograph](review-log.md#one-photograph) unchanged. For a world [check the route](../workflow/interactive.md) in the release build. For a film render **one complete sequence**, recover only missing or invalid frames and [check motion, image and sound](../workflow/film.md). Keep the full film on hold until approval unless the user explicitly requests an exception.
