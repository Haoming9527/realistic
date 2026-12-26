# Does the scene look physically convincing in its own world?

Apply one standard to every subject. Accept the depicted premise and check whether its visible consequences hold together at photographic detail. A suspended object may clear the floor. A load resting on that same floor needs support. Test either claim against the light, shadows and surrounding geometry. The builder separately checks the subject, action and composition against the user's brief.

## Choose the review unit

- **Photograph** · One complete picture at delivery size, one decision per composition. Keep the viewpoint through repairs.
- **Film** · Lock two or three representative frame numbers before refinement. Choose moments in the planned edit that show the requested action and expose likely defects, such as a contact or a lighting transition. Render only these stills per round, usually at 720p or 1080p. Preserve shot, aspect, camera, timing, shutter, lighting and display transform. Reduce samples if needed. Use existing pixels for crops. No extra tests, alternate angles, draft movies or full sequences.
- **Interactive** · Capture two or three fixed poses in the actual application at release display settings. Choose reachable views that test the main interaction and reveal what changes with the viewpoint.

Show all requested layers. If the user explicitly excludes one from review, log the exception, restore and verify it in the release. Limit the claim to the reviewed material.

## Run one independent review

[Prepare anonymous copies and the matching brief](review-log.md#get-the-neutral-question) or supply unlabelled full pictures stripped of metadata. Spawn exactly **one fresh independent sub-agent** per finished round with empty history. Send only the matching question and anonymous images. Keep the prompt, artist, engine, production details, references, prior results and file history private. Never involve an outside service without authorization.

- In Codex, use a fresh agent with `fork_turns="none"` when that option is available.
- In Claude Code, start a new subagent with image reading and no inherited conversation. Avoid resuming a builder or passing project history.
- In other hosts, use an equivalent isolated image reviewer. Check that the reviewer can actually see the anonymous pictures and receives no identifying project instructions.

If the host cannot isolate a reviewer or show it the pictures, save the anonymous packet locally, report the missing capability and leave approval pending. Continue any independent technical checks. Never count a text description, numeric check or the builder's opinion as a visual pass.

### Neutral reviewer brief

Use this brief for every picture.

> Inspect only the supplied visual material. Do not speculate about its origin, read other files, consult others, alter the pictures or create images. At normal viewing size, describe what you notice first, the place, conditions and action. Name the strongest cue worth preserving. Then inspect native detail. Take the depicted premise as given. Does the scene look physically convincing in its own world? Trace how the visible elements affect one another through scale, weight, contact, motion, shadows and reflected light. Check whether perspective, materials, focus and exposure agree across the scene. Give the visible evidence before your verdict. Pass if the difficult details hold up together and explain why. Fail if a visible inconsistency breaks the illusion. Rank the three to five most consequential problems, fewer if fewer are present. For each, locate it precisely, describe what you see, explain what you would expect under the same conditions, suggest a physical repair that preserves the premise and composition, and give a visible check for that repair. Separate observations from possible causes. If the evidence is insufficient, say “inconclusive” and identify what is missing. Give your subjective confidence in the verdict (0–100%) and state what evidence would change your mind.

For two or three pictures, append this instruction.

> Give a verdict for each picture and the set overall. Identify the picture for each finding. Check continuity of light, scale, materials and motion across views, allowing for changes in viewpoint and time. State what the stills cannot establish. Report confidence for the overall verdict.

**Review format.** Record the verdict, evidence and ranked findings. A pass requires an explicit judgment that each picture and the set overall are physically convincing. Record a single picture's verdict as the overall result. If a reviewer relies on a guess about origin, rejects the premise itself or gives no visible evidence, ask that same reviewer for clarification. Leave an unresolved or inconclusive review pending. Self-review cannot grant a pass.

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

Confirm brief fidelity and freeze the accepted settings. A visible revision needs a new review. Deliver the [approved photograph](review-log.md#one-photograph) unchanged. For a world [check the route](../workflow/interactive.md) in the release build. For a film render **one complete sequence**, recover only missing or invalid frames and [check motion, image and sound](../workflow/film.md). Keep the full film on hold until approval unless the user explicitly requests an exception.
