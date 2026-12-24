# Show what changed

Choose the claim before collecting images. A pair of independent builds illustrates how two runs answered a brief. Changing one physical detail in a single scene tests its effect. Label these separately.

## With and without the skill

1. **Freeze the request.** Save the exact prompt, starting files, permitted assets, delivery format, budget and stopping rule. Write down the views, actions and visible failures you will check before seeing either result.
2. **Start two clean sessions.** Give both the same brief, model and version, reasoning effort, tools, hardware, reference access, time and compute limits. Use separate copies of the same starting project. Keep previous answers, generated assets and feedback out of the other session. Enable and verify use of `realistic` in one session only. Record its revision and any invocation outside the brief. Let the baseline use its normal research, iteration and quality settings. If you cannot isolate the runs, disclose that and describe a demonstration.
3. **Keep both complete outputs.** Record actual time, settings, failures and any deviations. Apply the same checks to each result, hiding the labels while judging when possible. If repeating, choose the run count and display rule in advance and report all outcomes, including ties and regressions.
4. **Show the pair fairly.** Reserve “Without the skill” and “With the skill” for verified runs. Show both full views at equal size. Use identical scaling and crop coordinates for aligned details. Disclose different framing or missing views. Where permitted, share the exact brief and link both original outputs. Include versions, budgets, trial count and a caption pointing to a visible difference or tie. Outputs vary between runs. Limit conclusions to the runs shown.

### Test an ordinary copyable prompt

When the question is what happens with a short user prompt, give both sessions precisely that text. Let each decide tools, viewpoint, lighting and treatment within the request. Toggle the skill separately. Keep the user's exact wording available to copy. Do not silently add a starter scene, extra directions or a favorable example. Show both images even if the difference is slight. If the underlying tools differ, say so.

A separate fixed-camera experiment can isolate decisions about materials. Label it separately, publish the shared technical constraints and distinguish the scene description from the full input. Treat a change of model or reasoning effort as a new pair. A single pair cannot attribute every visual difference to the skill.

### Example brief

> Build a walkable ferry waiting room after rain. Afternoon sun hits a red bench beside the doorway. Its color spills onto the shaded plaster. A puddle reflects the window. Let me step sideways, cross the doorway and walk back.

Check the starting view, a sideways step and the return crossing. Look for a reflection stuck to the floor, a flash at the threshold or a route blocked by an invisible wall. Inspect native pixels where the reflected window meets the dry floor. Test movement with real controls. Report untestable behavior explicitly. Avoid subtracting pixels across independently composed scenes.

## One physical correction under lock

Label the pair by the intervention, for example **“Before and after enabling indirect light from the bench.”** Use one scene revision and hold camera, materials, direct light, exposure, seed, grade and resolution fixed. Change only the bench's indirect contribution and refresh any affected bake. Predict a red shift on shaded plaster with little change behind a divider. Measure both registered patches with [world.py](../scripts/world.py) `compare`. A global red cast weakens the claim.

For a doorway flash, use [continuity.py](../scripts/continuity.py) on nearly coincident poses in each direction before and after the fix. Calibrate against unchanged and within-room pairs as in [experiments.md](experiments.md). A quiet crossing says little about the rest of the route.

During [blind film review](blind-review.md), reuse only the selected stills. Skip extra captures, controls, comparison renders and reviewers.
