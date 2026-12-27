# Keep a private review log

The optional [`review.py`](../../scripts/review.py) automates the checks below. Run `prepare --brief` for each round, `record --report` for each blind pass or failure and `status` before delivery or a full film render. The script copies pictures, verifies pixels and records decisions. It never renders, sends files or spawns a reviewer.

If an independent image reviewer is unavailable, report the blocker and leave the blind verdict pending. Honor explicit user decisions separately. The log accepts a human decision only after a blind verdict. Never invent one to advance the log.

With another toolchain, use the [matching neutral question](blind-review.md#neutral-reviewer-brief) for one picture or a set. Strip identifying metadata, retain the exact pixels and preserve the original verdict privately. Check the same evidence, decision and continuity rules below. Confirm the delivered version matches the reviewed material. If the evidence is missing or contradictory, leave approval pending.

## Get the neutral question

Run from your project with `R` set to the installed skill directory. Use one writer and one private log per composition, film or route. Prepare **once** per finished round with the option for your medium. The optional examples below illustrate the steps. Substitute your own paths and frame or view numbers.

Use display-ready sRGB PNGs, non-interlaced 8-bit or 16-bit RGB or opaque RGBA, up to 64 megapixels. Bake orientation and color conversion first. Copies retain pixels and remove metadata, profiles and identifying filenames.

```sh
python3 "$R/scripts/review.py" prepare private/photo.json --still finished.png --brief
```

```sh
python3 "$R/scripts/review.py" prepare private/review.json --frame 24 near.png --frame 81 wide.png --brief
```

```sh
python3 "$R/scripts/review.py" prepare private/views.json --view 1 wide.png --view 2 phone.png --brief
```

Spawn **one fresh, independent blind reviewer** with empty history. Send only the [neutral question](blind-review.md#neutral-reviewer-brief) in `brief` and the anonymous image files. Keep the preparation output private because `packet` contains the absolute directory. Attach the pictures directly if the path identifies the project. Omit the prompt, production notes, log, reference, source and prior reviews.

To recheck a pending packet, set `PACKET` to the returned directory. Use the original log. This refuses extra files, changed copies, symlinks or added metadata. Rechecking never authorizes a second reviewer.

```sh
python3 "$R/scripts/review.py" brief private/review.json --packet "$PACKET"
```

## Record the actual decision

Save the original reply verbatim outside the packet. Keep the initial question free of report fields. For the optional Python log, obtain the [formatting instructions](blind-review.md#optional-report-format) after the reviewer has answered.

```sh
python3 "$R/scripts/review.py" brief private/review.json --packet "$PACKET" --report-format
```

Send only the returned `brief` to **the same reviewer** in the same conversation. Keep their JSON reply alongside the original. Check that the verdict, findings and confidence agree. If they differ, ask that reviewer to clarify and leave the log pending. For every new decision, use `record LOG --reviewer ALIAS --report FILE --packet PATH` with a unique alias per reviewer. Use the packet from this round. The helper verifies its filenames, metadata and pixels again before saving the report.

```sh
python3 "$R/scripts/review.py" record private/review.json --reviewer r01 \
  --report private/report-01.json --packet "$PACKET"
```

The helper checks structure and agreement between judgments. It cannot judge the pictures or verify independence. Read the evidence yourself. Ask **the same reviewer** to complete missing comparisons or clarify contradictions. Never fill in a judgment or rewrite the verdict.

The `pictures` object holds one entry per supplied letter. Each includes the `first` impression, a `verdict` and three pairs of judgment and evidence. Check that each pair gives distinct evidence at the disputed location.

| Field | What the reviewer tests |
| --- | --- |
| `frame` | Whether the whole picture still looks photographic at normal size |
| `subject` | What resolves or confirms the weakest detail on the main subject |
| `elsewhere` | How a separate revealing area holds up under local comparison |

Each judgment is `photographic`, `rendered` or `inconclusive`. For example, `["photographic", "The tread flattens where it meets the road shadow."]` supports contact. It cannot settle a concern about flat paint higher up. Any `rendered` judgment means `fail` for that picture. Three `photographic` judgments mean `pass`. Otherwise the picture is `inconclusive`.

Sets also need a top-level `continuity` pair with `consistent`, `broken` or `inconclusive` and visible evidence across pictures, such as a scuff staying on the same tread block as it rotates.

- Record `overall` as reported. A failed picture or broken continuity means `fail` even if another check is inconclusive. Preserve both judgments. A `pass` requires every picture to pass and continuity to hold where applicable. Any unresolved check without a failure leaves the round pending. Attempting to record it exits 2.
- The report also names what to `preserve`, what would make the reviewer `reconsider`, the `reason` for the overall decision and the reviewer's numeric `confidence` (0–100%). Confidence never grants approval.
- A pass has an empty `findings` array. A failure needs one to five findings in priority order, covering every failed picture. Each gives the `picture` letter, `issue` with location and observation, likely `explanation`, `suggested_repair` and visible `verification`. Assign findings only to failed pictures. A continuity break may also be located in a picture that passes on its own. If a finding contradicts a verdict, ask the same reviewer to clarify.

When `record` or `status` returns `needs_changes`, read the private `repair` object. Apply user feedback first. Verify each proposed cause against the scene, then check the predicted visible difference and a protected detail at the same scale. Decide whether to [invite the user to review](#record-a-human-decision) before starting another round. Keep all prior findings away from the next reviewer.

## One photograph

Use the photo log when [recording the report](#record-the-actual-decision). Only `A` appears in `pictures`. Its verdict must match `overall`. Omit `continuity`.

For example, grout may stop abruptly at the waterline while submerged tile chips remain visible beside it. Check for missing joints on the submerged surface and preserve the step shadow. A reflection hiding the bottom at a grazing angle would call for a different judgment. After a confirmed repair, prepare the new picture.

```sh
python3 "$R/scripts/review.py" prepare private/photo.json --still repaired.png --brief \
  --change "Extended the grout onto the submerged surface and kept the step shadow."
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

The examples below follow the film log. For interactive work, substitute your log path and keep the option used in the first round, even for older logs started with `--frame`.

After [recording a failure](#record-the-actual-decision), repair every failed view. A passing view may stay unchanged. If all passed individually but the set failed, change at least one. Renaming, reordering or recompressing unchanged pixels cannot clear a failure.

```sh
python3 "$R/scripts/review.py" prepare private/review.json --brief \
  --frame 24 next/near.png --frame 81 next/wide.png \
  --change "Corrected a depression under the rear tire. The contact gap is gone."
```

Update `PACKET` to the new directory. Obtain a fresh independent review and record the new report.

```sh
python3 "$R/scripts/review.py" record private/review.json --reviewer r02 \
  --report private/report-02.json --packet "$PACKET"
python3 "$R/scripts/review.py" status private/review.json
python3 "$R/scripts/review.py" handoff private/review.json > private/handoff.json
```

## Keep an editable baseline

Save the strongest editable source and its pictures privately when a revision is needed. This can be a failed attempt or a passing round the user explicitly asked to revise. Pin that round with a brief explanation.

```sh
python3 "$R/scripts/review.py" keep private/review.json --round 1 \
  --source "edit-01" --protect "Daylight reflected along the wheel rim" \
  --evidence "The tire floats, but both views retain the window light and the axle alignment."
```

The command remembers an identifier. It never copies, opens or restores the named source. If the selected round used `--input`, pass the same labels with the archived files to `keep` so their contents can be verified. Inputs added only by a later discarded attempt need not be restored. Restore a working copy yourself. Supply the saved round number when preparing each subsequent repair.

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

`status` exits 0 for `approved` by blind review or `accepted` by the user. It exits 1 for `pending`, `awaiting_human`, `needs_changes` or `legacy_pass`. Other commands exit 0 on success, including recording a failure. Invalid inputs or transitions exit 2. The handoff omits temporary paths and pixel hashes. Remove temporary copies after review. The log cannot authenticate a reviewer or user response.

## Keep the reviewed files together

For packed work, append one `--input LABEL FILE` per important file to the **initial** preparation, every subsequent one and the pre-production status check. For example, add `--input stage shot/set.blend --input grade shot/grade.py`. Keep labels stable. A moved file is fine. Missing or changed inputs block verification. Remember external textures, settings and dependencies. Only listed files are fingerprinted.

## Continue an older review

Finish a pending round or revise a failed one in the original log using the current report format. A version 1 blind pass stays in the handoff as historical evidence. It lacks the current checks, so `legacy_pass` blocks delivery and `prepare` cannot append a round.

To deliver the same pixels, [record explicit user acceptance](#record-a-human-decision). Record `revise` only if the user requests changes. That returns the log to `needs_changes` so you can prepare the revision there.

If a new delivery changes the pictures for another reason, preserve the old log and [start a new one](#get-the-neutral-question) with the revised pictures and one fresh independent reviewer. Never resubmit an unchanged set.
