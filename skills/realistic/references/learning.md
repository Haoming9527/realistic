# Learn from a failed picture

The goal is to change what the builder does on the next attempt. Never change the standard for passing. Keep the user’s brief, the blind reviewer’s question and the evidence separate.

## During a build

1. **Before rendering, decide what the eye should find.** Write one sentence naming the main event and the visible evidence. Include where it should occur and one thing the frame must preserve. Use the simplest test that could disprove your idea. Begin each new shot by checking whether this project has seen a similar failure before.
2. **Inspect the actual image at viewing size first.** Without zooming in, describe the first thing you see. Where is the strongest competing highlight, pattern or silhouette? Identify each requested effect by pointing to evidence. A plausible material and a hit count leave open whether the viewer can see it. Check at native size for the cause. For a film, only inspect the two or three allowed stills.
3. **Let the blind reviewer judge realism.** Keep the reviewer unaware of the intended events and every previous attempt. Separately check every user requirement yourself. A missing subject can survive blind review.
4. **Convert the strongest failure to a prediction.** Record the observation, an alternative explanation, one repair, a change to look for in the same location, and a nearby or related feature that must remain intact. Repair the other ranked issues as well. Keep an earlier version safe. If a previous fix failed, change the underlying approach.
5. **Test after the next independent review.** Compare the old and new views at the same scale. Inspect the control. A repeated complaint, a new defect elsewhere or an unchanged visual result can disprove the idea. Silence from the next reviewer is insufficient evidence. Revert regressions or supersede the repair. Keep working until the first full pass or a user constraint ends the attempt. Never render an extra view for this record.

## Carry useful lessons forward

Maintain a short project-local record. When the same mechanism occurs in a different scene, predict its effect there, then check the independent result. Keep a single-project lesson provisional. Treat contrary evidence as a reason to narrow the conditions or withdraw the advice. Preserve failed tests. Avoid collecting recipes tied to one scene, stock prompts, arbitrary numeric targets or private assets.

When maintaining the skill itself, add the smallest general correction to the relevant reference. Include a failing example and a counterexample or control. Run the existing tests and check for collateral changes. Verify the installed copy in a fresh context. Never silently edit an installed skill or share previous projects. Outside authorized maintenance, keep the notes with the project.

## Optional private ledger

Use brief notes for routine work. For recurring issues, [lessons.py](../scripts/lessons.py) stores predictions and evidence alongside a private [review log](review-log.md). It has one writer and no network access. List prior hypotheses before planning work. Empty results mean there are no recorded lessons.

```sh
python3 scripts/lessons.py list private/lessons.json
python3 scripts/lessons.py propose private/lessons.json sleeve-seam \
  --log private/review.json --round 1 --finding 1 \
  --hypothesis "A fused sleeve is pulling the coat hem toward the wrist." \
  --expected "The hand separates from the hip during the reach." \
  --protect "Keep the wrist trajectory and a closed shoulder seam."
```

After the next round has a verdict, enter what actually happened. The example below illustrates the syntax. Use your own observations.

```sh
python3 scripts/lessons.py test private/lessons.json sleeve-seam \
  --log private/review.json --round 2 --result improved \
  --change "Split the sleeve and sew an insert into the armhole." \
  --evidence "A gap is visible at the hand. The triangular flap is gone." \
  --control "Wrist projection stayed fixed and the shoulder remained closed."
```

Choose **improved**, **unclear** or **regressed**. The check concerns one defect. The verdict on the whole picture is stored separately. A different image from the same view in a later round is required for the first test. If another independent case is available in this project, use its separate review log and `--view B` when the same mechanism appears in B. Check on an actual new case. Starting a second log of the same scene does not count.

The helper records `untested`, `provisional`, `reproduced`, `revise` or `retire`. An unclear result or regression stays visible. Give a revised hypothesis a new key. The script checks image identities and recorded decisions. It cannot authenticate a reviewer, certify distinct scenes, judge the image, or grant approval. Keep the book private and never feed its contents to a reviewer.
