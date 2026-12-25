# Show what changed

Choose the claim before collecting images. A pair of independent builds illustrates how two runs answered a brief. Changing one physical detail in a single scene tests its effect. Label these separately.

Use the [paired review tool](regression.md) for anonymous, matched images. It also records category regressions when the overall preference improves.

## Decide what the result can show

- **Creative demonstration.** Two builders respond to one short text. Framing, assets and sampling can change. Display the prompt, whole images, differences and actual cost. A prettier view can win on composition alone.
- **Controlled repair.** Give both builders the same starting file, camera, assets, output size, renderer settings and request. Make copies of the starting file, then verify the camera transforms, resolution and render profile in both submissions. Publish the constraints separately from the short prompt. If the request is to fix a locked shot, fail a changed viewpoint even if it looks nicer.
- **Physical experiment.** Change one variable in the same project and read the affected surfaces and a protected control. This identifies a mechanism. It does not establish an advantage for a skill.

For a permitted A/B evaluation, keep the person or agent judging the comparison separate from the individual production reviewers. Randomize the labels and show complete frames at matching display sizes before original-size crops. Record fidelity to the request, visual preference and measurable errors independently. Permit a tie or neither. Reveal the identities, number of attempts, elapsed time, review effort and tools afterwards. Never turn one pair into a win rate. Only repeat when requested or within an agreed trial plan.

## With and without the skill

1. **Freeze the request.** Save the exact prompt, starting files, permitted assets, delivery format, budget and stopping rule. Write down the views, actions and visible failures you will check before seeing either result.
2. **Start two clean sessions.** Give both the same brief, model and version, reasoning effort, tools, hardware, reference access, time and compute limits. Use separate copies of the same starting project. Keep previous answers, generated assets and feedback out of the other session. Enable and verify use of `realistic` in one session only. Record its revision and any invocation outside the brief. Let the baseline use its normal research, iteration and quality settings. If you cannot isolate the runs, disclose that and describe a demonstration.
3. **Keep both complete outputs.** Record actual time, settings, failures and any deviations. Apply the same checks to each result, hiding the labels while judging when possible. If repeating, choose the run count and display rule in advance and report all outcomes, including ties and regressions.
4. **Show the pair fairly.** Reserve “Without the skill” and “With the skill” for verified runs. Show both full views at equal size. Use identical scaling and crop coordinates for aligned details. Disclose different framing or missing views. Where permitted, share the exact brief and link both original outputs. Include versions, budgets, trial count and a caption pointing to a visible difference or tie. Outputs vary between runs. Limit conclusions to the runs shown.

### Test an ordinary copyable prompt

Decide whether the question concerns an ordinary session or a directed production. For an ordinary session, give a fresh agent only the exact user request. Keep the control free of this skill and its advice. Enable the skill in the other session through the host. If an explicit invocation is necessary, disclose it. Do not add instructions to recruit helpers, seek a critique, spend longer or use a specific technique. Let the agent decide. Record spontaneous tool and helper use.

If a shared production brief directs either team beyond the visible request, show that extra text with the result. Label it a directed comparison. Equal permission to spend time or recruit helpers can lead to very different actual costs. Check the model and effort of each contributor against the run records before naming a setting. Treat an earlier image with unknown or different settings as a separate reference.

Check whether the skill already includes the chosen scene, its composition or a worked solution. Such a pair can demonstrate a feature. For evidence of transfer choose a new setting and a different combination of materials or actions. Freeze that choice before seeing either picture. Keep the test prompt out of the installed skill.

When you choose the subject, start with a moment someone could actually photograph. Check the implied time, weather, access, power and recent activity together. If the scene needs a backstory to explain why anything works, simplify it. Borrow one recognizable motif from the intended setting. A doorway at sunset can test masonry scale, occlusion, colored bounce and atmospheric depth in one ordinary view. Keep a deliberately fantastical brief when the user requests one.

When the question is what happens with a short user prompt, give both sessions precisely that text. Let each decide tools, viewpoint, lighting and treatment within the request. Toggle the skill separately. Keep the user's exact wording available to copy. Do not silently add a starter scene, extra directions or a favorable example. Show both images even if the difference is slight. If the underlying tools differ, say so.

A separate fixed-camera experiment can isolate decisions about materials. Label it separately, publish the shared technical constraints and distinguish the scene description from the full input. Treat a change of model or reasoning effort as a new pair. A single pair cannot attribute every visual difference to the skill.

### Example brief

> Build a walkable ferry waiting room after rain. Afternoon sun hits a red bench beside the doorway. Its color spills onto the shaded plaster. A puddle reflects the window. Let me step sideways, cross the doorway and walk back.

Check the starting view, a sideways step and the return crossing. Look for a reflection stuck to the floor, a flash at the threshold or a route blocked by an invisible wall. Inspect native pixels where the reflected window meets the dry floor. Test movement with real controls. Report untestable behavior explicitly. Avoid subtracting pixels across independently composed scenes.

## One physical correction under lock

Label the pair by the intervention, for example **“Before and after enabling indirect light from the bench.”** Use one scene revision and hold camera, materials, direct light, exposure, seed, grade and resolution fixed. Change only the bench's indirect contribution and refresh any affected bake. Predict a red shift on shaded plaster with little change behind a divider. Measure both registered patches with [world.py](../../scripts/world.py) `compare`. A global red cast weakens the claim.

For a doorway flash, use [continuity.py](../../scripts/media/continuity.py) on nearly coincident poses in each direction before and after the fix. Calibrate against unchanged and within-room pairs as in [experiments.md](../scene/experiments.md). A quiet crossing says little about the rest of the route.

During [blind film review](blind-review.md), reuse only the selected stills. Skip extra captures, controls, comparison renders and reviewers.

## Compare under a clock

Before starting, tell **both** builders the wall-clock budget and the same absolute cutoff. Release the prompt to them together. Include scene building, asset access, render time, finishing and any review in each budget. If the user changes the limit, tell both immediately. Record the new end time, any interruption and whether GPU capacity was shared. Keep time separate from compute cost. An extra reviewer can consume tokens even when elapsed time is equal.

Collect the last complete, decodable submission and matching scene from each session at the cutoff. Preserve checksums and timestamps. Keep a fallback image in case a late render never finishes. Disclose a fallback or missing output, and distinguish the reviewed candidate from any newer unreviewed revision. A timed comparison can show two unfinished pictures. A timeout never converts a failure into a pass.

Compare framing and construction separately. If the reflections are prominent, inspect what produced them. A camera-hidden copy that appears only to reflection rays can disagree with the position or lettering of the visible sign. State such shortcuts alongside the visual evidence. Sampling, denoising and grading can also produce visible differences. Disclose those settings without retroactively harmonizing the images.
