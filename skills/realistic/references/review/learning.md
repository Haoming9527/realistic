# Learn from a failed picture

The goal is to change what the builder does on the next attempt. Never change the standard for passing. Keep the user’s brief, the blind reviewer’s question and the evidence separate.

## During a build

1. **Before rendering**, check for similar failures in the project. Name the main event, its visible evidence, location and one detail to preserve. Choose the simplest test that could disprove your idea.
2. **At viewing size**, name what catches your eye first. Locate each requested object, action and light effect. Check competing highlights, patterns and silhouettes. Inspect the cause at native size. For film, use only the two or three allowed stills.
3. **Before submission**, compare the target area and protected detail with the strongest saved version at the same size, using [patches](patches.md) when useful. Correct omissions before declaring a photograph finished. For a locked film, submit the permitted set for its one independent review even if something is missing. Track omissions privately. Never leak your diagnosis or make extra views.
4. **Convert the strongest failure to a prediction.** Record the observation, an alternative explanation, one repair, a change to look for in the same location, and a nearby or related feature that must remain intact. Repair the other ranked issues as well. Keep an earlier version safe. If a previous fix failed, change the underlying approach.
5. **Record what happened after independent review.** Compare the verdict with your observations of both areas. A repeated complaint, a new defect elsewhere or an unchanged visual result can disprove the idea. Silence from the next reviewer is insufficient evidence. Revert regressions or supersede the repair. Follow the [human review and stopping rules](blind-review.md#ask-for-human-review). Never render an extra view for this record.

Treat requested changes as the next test. Preserve what the user liked, predict the visible difference, change the cause and compare the repaired area with the last version. After the next blind verdict, check whether the user’s concern was resolved. Keep personal preferences scoped to this project. User acceptance ends refinement and supplies no evidence of a blind pass or a general fix.

A realism verdict concerns the images the reviewer saw. Brief compliance is a separate responsibility. If an omission is discovered after approval, keep the original decision with those files. Repair the omission and start a linked revision with its own log, referring to the prior file and change in the private notes. Never erase a failure, relabel a pass or seek a second opinion on unchanged pixels. Verify the brief and the decision for this exact revision before production.

## Keep the strongest version

Save the first complete attempt that fits the brief. Keep its exact views and enough editable state to rebuild them, including camera, seeds, materials, lighting, simulation settings and finishing. Use a named version, source revision or compact recipe. Avoid copying large caches for every attempt. The optional [checkpoint command](review-log.md#keep-an-editable-baseline) remembers your choice.

1. **Start each repair from that source.** Name the visible change and the detail at risk. Lock the other settings. When several people or agents help, give each a separate cause and the same starting version.
2. **Compare the full set after review.** At the same crop and scale, verify the repair, check what you meant to protect and look for new defects elsewhere. Keep a stronger candidate only if it fits the brief and preserves those cues. If just one change helped, apply that change alone to the stronger source before the next repair. Never combine unrelated frames into an apparent pass.
3. **Recover from a regression.** Restore the saved source into a separate working copy. Recheck the original critique there. Discard complaints unique to the abandoned change and [test another cause](#when-feedback-repeats) for what remains. Preserve the failed test privately. A restoration alone is never a fresh submission.

For example, a repair closes a visible gap under a chair but darkens the whole room. Keep the daylight from the stronger version, correct the leg length there and check the contact and window reflection together. A lower CGI confidence on the darker picture cannot justify losing the daylight.

## When feedback repeats

Compare the same region in the existing pictures, even if reviewers used different words. Read the earlier observation, actual repair and subsequent verdict privately. What shape survived the repair?

If bright beads persist after reducing gloss, follow the mesh along the edge. Does each bead sit on a peak? Where the reference shows a continuous fold, replace those peaks with a [connected lip](../scene/construction.md#shape-the-subject). Check that the light now follows the fold. If the profile already fits, [trace what the camera sees](../workflow/diagnosis.md#when-the-same-complaint-returns) before rebuilding.

```sh
python3 "$R/scripts/lessons.py" trace private/review.json --view A --terms leaf leaves vein veins
```

This read-only search matches any listed whole word in observations for one view. It counts matching rounds and prints the most recent three. Use `--limit 10` for more history. It skips guesses and proposed fixes. A following verdict covers the entire view. When a later attempt branched from a saved version, `next_base_round` identifies its source. A match can refer to a different object, and silence about one defect cannot prove a repair.

If two complaints alternate, separate their causes. Brightening veins on a folded leaf can create a herringbone pattern. Follow the highlight from stem to tip. If it stays on one flat half, curve the blade and roll its edge. Keep the central vein readable and let finer branches soften with distance. Protect a leaf that already catches the right light.

## Carry useful lessons forward

Separate an optional skill experiment from the user’s requested deliverable. Before another experimental render, name the reusable change under test, the observation that would disprove it and why existing images or a small test cannot answer it. If only the example asset would improve, end the experiment and record its actual verdict. Keep the full review requirement for requested deliverables. A failed study never counts as an approval.

Maintain a short project-local record. When the same mechanism occurs in a different scene, predict its effect there, then check the independent result. Keep a single-project lesson provisional. Treat contrary evidence as a reason to narrow the conditions or withdraw the advice. Preserve failed tests. Avoid collecting recipes tied to one scene, stock prompts, arbitrary numeric targets or private assets.

When maintaining the skill itself, add the smallest general correction to the relevant reference. Include a failing example and a counterexample or control. Run the existing tests and check for collateral changes. Verify the installed copy in a fresh context. Never silently edit an installed skill or share previous projects. Outside authorized maintenance, keep the notes with the project.

## Optional private ledger

Use brief notes for routine work. For recurring issues, [lessons.py](../../scripts/lessons.py) stores predictions and evidence alongside a private [review log](review-log.md). It has one writer and no network access. List prior hypotheses before planning work. Empty results mean there are no recorded lessons.

```sh
python3 "$R/scripts/lessons.py" list private/lessons.json
python3 "$R/scripts/lessons.py" propose private/lessons.json sleeve-seam \
  --log private/review.json --round 1 --finding 1 \
  --hypothesis "A fused sleeve is pulling the coat hem toward the wrist." \
  --expected "The hand separates from the hip during the reach." \
  --protect "Keep the wrist trajectory and a closed shoulder seam."
```

After the next round has a verdict, enter what actually happened. The example below illustrates the syntax. Use your own observations.

```sh
python3 "$R/scripts/lessons.py" test private/lessons.json sleeve-seam \
  --log private/review.json --round 2 --result improved \
  --change "Split the sleeve and sew an insert into the armhole." \
  --evidence "A gap is visible at the hand. The triangular flap is gone." \
  --control "Wrist projection stayed fixed and the shoulder remained closed."
```

Choose **improved**, **unclear** or **regressed**. The check concerns one defect. The verdict on the whole picture is stored separately. A different image from the same view in a later round is required for the first test. If another independent case is available in this project, use its separate review log and `--view B` when the same mechanism appears in B. Use a genuine second case. A second log of the same scene does not count. For a transfer at round N, use `--round N --view B` if the affected view was B. The helper compares B with B in the selected baseline, or round N−1 if no baseline was selected. It checks for reused evidence. A single observation without a preceding round stays provisional. Never spend another render solely to confirm a lesson. Older books remain readable and gain the complete set identity on a matching local check. Unpaired older transfers stay provisional.

The helper records `untested`, `provisional`, `reproduced`, `revise` or `retire`. An unclear result or regression stays visible. Give a revised hypothesis a new key. The script checks image identities and recorded decisions. It cannot authenticate a reviewer, certify distinct scenes, judge the image, or grant approval. Keep the book private and never feed its contents to a reviewer.
