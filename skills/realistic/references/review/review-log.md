# Keep a private review log

The optional [review helper](../../scripts/review.py) copies existing pictures, verifies their pixels and records decisions. It never renders, sends files or spawns a reviewer. Run from your project with `R` set to the installed skill directory. Use one writer and one log per composition, film or route.

## Get the neutral question

Start **once** with the command for your medium. Substitute your private log path, files and chosen frame or view numbers throughout the examples. If you already have the packet, proceed to the decision. Use display-ready sRGB PNGs, non-interlaced 8-bit or 16-bit RGB or opaque RGBA, up to 64 megapixels. Bake orientation and color conversion first. Copies retain pixels and remove metadata, profiles and identifying filenames.

```sh
python3 "$R/scripts/review.py" prepare private/photo.json --still finished.png --brief
```

```sh
python3 "$R/scripts/review.py" prepare private/review.json --frame 24 near.png --frame 81 wide.png --brief
```

```sh
python3 "$R/scripts/review.py" prepare private/views.json --view 1 wide.png --view 2 phone.png --brief
```

The [shared question](blind-review.md#neutral-reviewer-brief) asks whether the scene looks physically convincing in its own world. A set adds a continuity check and requires a verdict for each picture and the set overall.

Spawn **one fresh, independent blind reviewer** with empty history. Send only the `brief` text and the anonymous image files. Keep the JSON private because `packet` contains the absolute directory. Attach the pictures directly if the path identifies the project. Omit the prompt, production notes, log, reference, source and prior reviews. If independent review is unavailable, keep the round pending.

To recheck a pending packet, set `PACKET` to the returned directory. Use the original log. This refuses extra files, changed copies, symlinks or added metadata. Rechecking never authorizes a second reviewer.

```sh
python3 "$R/scripts/review.py" brief private/review.json --packet "$PACKET"
```

## One photograph

For a photograph the view and overall verdict must agree. Include the reviewer's reason. Here is an example failure followed by a repair. Replace the sample rationale and findings with actual evidence.

```sh
python3 "$R/scripts/review.py" record private/photo.json --reviewer photo01 \
  --views fail --overall fail --reason "Shallow water looks like polished metal." \
  --critique A "Lower left, the grout stops at the waterline." \
  "The bed should be visible through the shallow edge." \
  "Give the water transmission and continue the tile underneath." \
  "Look for submerged grout nearby and a window reflection beyond."
python3 "$R/scripts/review.py" prepare private/photo.json --still repaired.png --brief \
  --change "Continued the grout below the water and used a transmitting surface."
```

Stop for a fresh independent review after each preparation. Record each actual decision. After approval verify the exact file.

```sh
python3 "$R/scripts/review.py" status private/photo.json --still repaired.png
```

A renamed copy with identical RGB pixels can pass. Resizing or regrading invalidates the match. Keep the reviewed PNG as master if the user needs a different encoding.

## Prepare a film or interactive set

Choose two or three distinct pictures with distinct numbers. Keep those numbers and their order in each round. A, B and C follow argument order. Show the full images without overlays.

- Use `--frame NUMBER PNG` for film frames of the same dimensions. Keep the project's nonnegative frame numbers, including frame 0 on a zero-based timeline.
- Use `--view NUMBER PNG` for fixed views of one interactive experience. Assign each view a positive integer. Views may differ in size. Keep each view's own dimensions through repairs.

The examples below follow the film log. For interactive work, substitute your log path and keep the option used in the first round, even for older logs started with `--frame`. Both use `record --views` in picture order and `--overall` for the full set.

## Record the actual decision

Use a unique alias per independent reviewer. List view verdicts in order, then the verdict for the set. For a failure include the strongest three to five findings, fewer if fewer exist. Repeat `--critique` with the picture letter and four quoted fields for location and observation, physical explanation, proposed repair and visible check. For an unclear response seek clarification from that reviewer alone.

```sh
python3 "$R/scripts/review.py" record private/review.json --reviewer r01 \
  --views pass fail --overall fail --reason "The rear wheel appears suspended." \
  --critique B "Lower left, light separates the rear tire from its shadow." \
  "A loaded wheel should touch the road." \
  "Check axle height against the local pavement." \
  "The contact shadow should meet the tire without a bright seam."
```

Add `--packet "$PACKET"` to `record` to verify the copies again. Investigate any mismatch. Decide whether to [invite the user to review](#record-a-human-decision) before starting another round. When revising, repair every failed view. A passing view may stay unchanged. If all passed individually but the set failed, change at least one. Renaming, reordering or recompressing unchanged pixels cannot clear a failure.

```sh
python3 "$R/scripts/review.py" prepare private/review.json --brief \
  --frame 24 next/near.png --frame 81 next/wide.png \
  --change "Corrected a depression under the rear tire. The contact gap is gone."
```

After another independent decision, record a pass **only** if every view and the set passed.

```sh
python3 "$R/scripts/review.py" record private/review.json --reviewer r02 \
  --views pass pass --overall pass --reason "Both tire shadows follow the road surface."
python3 "$R/scripts/review.py" status private/review.json
python3 "$R/scripts/review.py" handoff private/review.json > private/handoff.json
```

When `record` or `status` returns `needs_changes`, read the private `repair` object. Apply any user feedback first. The findings retain the reviewer's priority order and picture labels. Verify each proposed cause against the scene, then check the predicted visible difference and a protected detail at the same scale. Keep this information away from the next reviewer.

## Keep an editable baseline

Optionally include `--confidence 68` in `record` when the reviewer actually reported 68% confidence in the verdict. Omit the flag if no estimate was given. When a failed attempt is the strongest match so far, save its editable source and pictures privately. Pin that round with a brief explanation.

```sh
python3 "$R/scripts/review.py" keep private/review.json --round 1 \
  --source "edit-01" --protect "Daylight reflected along the wheel rim" \
  --evidence "The tire floats, but both views retain the window light and the axle alignment."
```

The command remembers an identifier. It never copies, opens or restores the named source. If the selected round used `--input`, pass the same labels with the archived files to `keep` so their contents can be verified. Restore a working copy yourself. Supply the saved round number when preparing each subsequent repair.

```sh
python3 "$R/scripts/review.py" prepare private/review.json --base-round 1 --brief \
  --frame 24 next/near.png --frame 81 next/wide.png \
  --change "Lowered the wheel onto the road while keeping the original window light."
```

After another failure, compare `repair.baseline` with the latest findings. When both reviewers gave an estimate, `repair.verdict_confidence` shows their confidence in their respective judgments. The percentages cannot rank the pictures. Stay with the saved round if the attempted repair lost a protected detail. Run `keep` again only to change the saved choice. Saving a baseline grants no approval. The reviewer receives only the new pictures and neutral brief.

## Record a human decision

After recording either blind verdict, [offer human review](blind-review.md#ask-for-human-review) when appropriate. Use the current log and the exact packet from that round. This example uses a film. For a still use its photo log throughout.

```sh
python3 "$R/scripts/review.py" ask private/review.json --packet "$PACKET"
```

`ask` verifies the pictures and marks the round `awaiting_human`. The helper does not contact the user. Show the listed pictures in chat, relay any outstanding concern briefly and ask the returned question. Pause until they reply. Use the returned round number in place of `2` below. If the user has already explicitly decided on this exact version, skip `ask` and record their decision directly.

Only if the user accepts the version, run

```sh
python3 "$R/scripts/review.py" human private/review.json --round 2 --decision accept
```

This ends refinement as `accepted` and preserves the blind verdict, even a failure. Verify delivery with `status`, including `--still` for a photograph and any tracked inputs. A later visual edit needs its own review.

If the user requests changes, record that outcome instead. Summarize only relevant feedback, without personal details. The summary appears in the handoff.

```sh
python3 "$R/scripts/review.py" human private/review.json --round 2 --decision revise \
  --feedback "Keep the reflection and soften the overhead light."
```

This returns `needs_changes` even after a blind pass. Make the repair, check the protected detail, then use `prepare` with changed pictures and `--change`. Give a fresh reviewer only the new anonymous packet and neutral question.

`status` exits 0 for `approved` by blind review or `accepted` by the user. It exits 1 for `pending`, `awaiting_human` or `needs_changes`. Other commands exit 0 on success, including recording a failure. Invalid inputs or transitions exit 2. The handoff omits temporary paths and pixel hashes. Remove temporary copies after review. The log cannot authenticate a reviewer or user response.

## Keep the reviewed files together

For packed work, append one `--input LABEL FILE` per important file to the **initial** preparation, every subsequent one and the pre-production status check. For example, add `--input stage shot/set.blend --input grade shot/grade.py`. Keep labels stable. A moved file is fine. Missing or changed inputs block verification. Remember external textures, settings and dependencies. Only listed files are fingerprinted.
