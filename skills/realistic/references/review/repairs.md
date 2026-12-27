# Verify a repair

## Keep the strongest version

1. Save the strongest complete set with its editable source or build recipe. Keep the camera, simulation time, seed, lighting and finishing settings. Use a [checkpoint](review-log.md#keep-an-editable-baseline) if working with a review file.
2. Reproduce the defect in that version. Identify where it starts and stops. Pick a test that distinguishes two possible causes. Predict the visible change and choose a nearby detail that must survive.
3. Change the cause. Compare the same crop at the same scale using [existing pixels](patches.md). Check the other views for regressions. Keep a change only if the fault recedes and the protected details survive.
4. If a change makes things worse, restore the stronger source and test a different cause. Never splice together unrelated views or send unchanged images to another reviewer. Follow the [review and stopping rules](blind-review.md).

## When a defect returns

Compare the failed change with the source it actually used. If only one surface stays blurry, check its mapping and sampling. If neighboring surfaces at the same depth also soften, check focus, filtering and motion first. [Trace the visible defect](../workflow/diagnosis.md#when-the-same-complaint-returns) before adding more detail.

To find past attempts in an existing [review file](review-log.md), search visible observations for the same view.

```sh
python3 "$R/scripts/repairs.py" trace private/review.json --view A --terms edge seam gap
```

This lists the last three matching rounds, the next changes and the verdict for that view. Use `--limit 10` for more. When `next_base_round` is present, compare against that round. A later reviewer's silence about a defect never proves it is fixed.

## Check whether the same fix applies

Identify the mechanism and an exception. A painted stripe should stay attached to a moving panel. A stripe of light projected through a window can slide across it. Check which one the brief calls for before changing coordinates.

For a recurring issue, [repairs.py](../../scripts/repairs.py) can compare observations from existing review rounds. Use a private file and one writer. Replace these examples with evidence from the project.

```sh
python3 "$R/scripts/repairs.py" propose private/repairs.json sleeve-seam \
  --log private/review.json --round 1 --finding 1 \
  --hypothesis "A shared seam pulls the hem toward the wrist." \
  --expected "The hand separates from the hip during the reach." \
  --protect "Keep the wrist trajectory and shoulder seam." \
  --applies-when "The sleeve and body share vertices below the armhole." \
  --exception "The design joins the sleeve and body to form a wing."
python3 "$R/scripts/repairs.py" test private/repairs.json sleeve-seam \
  --log private/review.json --round 2 --result improved \
  --change "Separated the sleeve below the armhole." \
  --evidence "The gap beside the hand is visible." \
  --control "The wrist follows the same path and the shoulder stays closed."
python3 "$R/scripts/repairs.py" list private/repairs.json
```

Supply both conditions or omit both. Choose `improved`, `unclear` or `regressed` for the specific defect. First test the view named in the finding. Compare it with the selected checkpoint, or the preceding round if no checkpoint was selected. Restoring that view unchanged cannot demonstrate a repair, even if another view changed.

Another case needs its own reviewed before and after pair using the same baseline rule. Use its review file and the matching view, such as `--view B`. Never spend a render just to confirm reuse.

A local improvement stays provisional until the same correction works on a different case. An unclear result calls for a narrower test. Discard a regressing fix. The tool checks image identities and recorded outcomes. Only the independent reviewer can grant a blind pass.

### Continue older records

`list` reads older `realistic-lessons-v1` files without rewriting them. The next successful `propose` or `test` saves the history in `realistic-repairs-v1` format. Older local checks without a recorded baseline count toward reproduction only when the finding came from the first round and the check from the second. Later checks with an unknown baseline remain in the history.
