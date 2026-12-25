# Keep a private review log

This optional Python 3.9+ helper prepares anonymous copies of existing stills and records [the blind review](blind-review.md). It never renders, sends pictures or appoints reviewers. A fresh alias cannot prove independence or visual quality. Use one private log per photograph, film or route, with one writer. Run the commands from the installed skill directory or use an absolute script path.

## Get the neutral question

For a new round, add `--brief` to `prepare` to make anonymous copies, verify their pixels and return the right question in one step. Choose one command for your medium.

```sh
python3 scripts/review.py prepare private/photo.json --still finished.png --brief
```

```sh
python3 scripts/review.py prepare private/review.json --frame 24 near.png --frame 81 wide.png --brief
```

Use the returned `packet` directory to locate the files named in `pictures`. Spawn exactly one fresh independent agent with empty history. Send only the `brief` and the anonymous pictures. Preparation leaves the verdict pending. After a failed round, add `--change` with the actual repair and keep the same log. The first-round examples below are alternatives. If you already prepared a packet, continue with the decision for that round.

To check an existing pending packet again, set `PACKET` to the random folder printed by the command. Supply the log you used. The following example assumes a film.

```sh
python3 scripts/review.py brief private/review.json --packet "$PACKET"
```

This checks the anonymous copies against the pending record and returns only the correct question and filenames. It refuses extra files, changed pictures, symlinks or metadata added to the prepared copies. Give one new reviewer the `brief` and those pictures. Use attachments or anonymous paths. Keep the producer's notes and the log private. The check does not start a reviewer. Reading a brief twice does not authorize a second reviewer.

For the same check as you record a verdict, add `--packet "$PACKET"` to `record`. If the packet changed, investigate which copies the reviewer actually saw before accepting a decision. Never transfer a verdict between images.

## One photograph

Export a finished PNG in display-ready sRGB. Run these steps separately. Stop for an independent visual review between preparation and recording. The tool does not spawn an agent itself.

```sh
python3 scripts/review.py prepare private/photo.json --still finished.png
```

Spawn exactly one fresh blind-review sub-agent with only the anonymous A.png and the [photograph brief](blind-review.md#neutral-reviewer-brief). Use the actual verdict as both `--views` and `--overall`, and include the rationale. A failure requires detailed critique. For example, if the reviewer found an opaque puddle, the record could look like this.

```sh
python3 scripts/review.py record private/photo.json --reviewer photo01 \
  --views fail --overall fail --reason "Shallow water looks like polished metal." \
  --critique A "Lower left, the grout stops at the waterline." \
  "Looking down through the shallow edge should reveal some of the bed." \
  "Give the surface transmission and continue the tile underneath." \
  "Look for submerged grout at the near edge and a window reflection beyond."
```

After repairing the scene, prepare the next finished image with the original dimensions and `--change`. Send the new anonymous copy to **one new independent sub-agent**. Keep the review loop going until a pass. Record the pass only when the reviewer gives it. Check the file immediately before delivery.

```sh
python3 scripts/review.py prepare private/photo.json --still repaired.png \
  --change "Continued the grout below the water and used a transmitting surface."
# Wait for the new reviewer and record the actual verdict and reason.
python3 scripts/review.py status private/photo.json --still repaired.png
```

Only a zero exit from `status` with the proposed file verifies approval and identical RGB pixels. A renamed copy is fine. A resized, regraded or substituted picture will fail. Keep the reviewed PNG as the master if the user also needs a different encoding. The helper cannot prove a reviewer's identity or that the producer followed the procedure.

## Prepare a film or interactive set

Choose the same two or three production frame numbers for every round. Use only those stills. Export flattened, display-ready sRGB PNGs of equal size, with no text or overlays that identify the source. The helper accepts non-interlaced 8-bit or 16-bit RGB and opaque RGBA up to 64 megapixels. Apply any color profile or orientation before export. The copies retain pixels and omit profiles, metadata and original filenames.

```sh
python3 scripts/review.py prepare private/review.json \
  --frame 24 round1/024.png --frame 81 round1/081.png
```

Use actual positive frame numbers. For three pictures add a third `--frame NUMBER PNG`. The command prints a local, randomly named temporary directory and its neutral filenames. A, B and C follow argument order. Keep the originals and the log private.

Give **one fresh independent reviewer** only the anonymous pictures and the [neutral reviewer brief](blind-review.md#neutral-reviewer-brief). Ensure the agent begins with empty history and cannot access producer notes. If the temporary path reveals the project, attach just the pictures. Never share the log, shell output, prior findings or source paths with this reviewer. If independent review is unavailable, leave the round pending and report the limitation.

Each label needs a different picture. After a failure, use a corrected picture for every failed view. Moving the same pixels to another label cannot clear a rejection. A passing view can stay unchanged. If all views passed individually and continuity failed, change at least one view to repair the set. The helper checks the recorded decisions and image identifiers when loading a log, including older logs.

## Record the actual decision

The following commands illustrate a failure and a subsequent pass. Record the reviewer's own judgment. Use a unique alias for each independent reviewer, list the views in A, B, C order, and include the set verdict. Use `--reason` or its alias `--rationale` to explain why the set passes or fails. This explanation is optional and separate from individual findings.

```sh
python3 scripts/review.py record private/review.json --reviewer r01 \
  --views pass fail --overall fail \
  --reason "The rear wheel appears suspended despite convincing light and scale elsewhere." \
  --critique B \
    "Lower left, a bright gap separates the rear tire from the road." \
    "The shadow starts beyond the gap, so the wheel appears to carry no weight." \
    "Check the axle height against the local pavement and seat the tire." \
    "In B at native size, check that the shadow meets the tire without a bright seam."
python3 scripts/review.py status private/review.json
```

Use one `--critique` per finding. After the picture letter, quote each of four parts separately. Describe the location and visible observation, explain why it matters, propose a targeted repair, then specify an observable check. Keep proposed causes tentative when the pixels support several explanations. Use existing evidence or the next permitted stills for checks.

Record the strongest three to five findings on a failure, fewer if fewer were visible. The short form `--finding B "Lower left, daylight shows under the rear tire."` remains available for earlier reviews. Both forms share a limit of one to five findings in total and preserve their order. Old logs work without conversion. An inconclusive view keeps the film on hold. Record it as a failure if the reviewer gave concrete findings. Otherwise keep the round open and seek clarification from that same reviewer.

Investigate the cited causes and make the corrections. Prepare the next round with the same frame numbers, order and dimensions. Repeat `--change` for work actually completed and evidence of its effect. The log keeps the reviewer's suggested repair and proposed check with the original finding. Reordering, renaming or recompressing any previous set of unchanged pixels cannot start a new round.

```sh
python3 scripts/review.py prepare private/review.json \
  --frame 24 round2/024.png --frame 81 round2/081.png \
  --change "B lower left, corrected a depression in the road mesh. The contact gap is gone."
```

Give the new anonymous copies to one fresh reviewer. Record a pass only if that reviewer passed every picture and the whole set.

```sh
python3 scripts/review.py record private/review.json --reviewer r02 \
  --views pass pass --overall pass \
  --reason "Both views show weight on the tires. Contact shadows follow the road surface."
python3 scripts/review.py status private/review.json
python3 scripts/review.py handoff private/review.json > private/handoff.json
```

`status` exits 1 for `pending` or `needs_changes` and 0 for `approved`. Other commands exit 0 when successful, including a recorded failure. Invalid inputs or transitions exit 2. The handoff includes frame numbers, dimensions, rounds, findings and changes, omitting temporary paths and pixel hashes. Keep it with the producer until delivery. Remove temporary picture folders after review.

Repeat after fixes with no fixed round limit. The first unanimous pass closes the log. For a film, freeze the approved setup and render the complete film once. Record final playback and delivery checks separately.

## Keep the reviewed files together

When the scene is packed, add one `--input LABEL FILE` per important input at preparation. Include the stage and any separate camera, settings or finishing files that could change the pictures. Use the same labels for every later set. The examples below are for a fresh log. Record the actual verdict between the two commands.

```sh
python3 scripts/review.py prepare private/cut.json \
  --frame 24 shot/024.png --frame 81 shot/081.png \
  --input stage shot/set.blend --input grade shot/grade.py
# After recording the independent verdict, run immediately before production.
python3 scripts/review.py status private/cut.json \
  --input stage shot/set.blend --input grade shot/grade.py
```

Proceed only on a zero exit from **status**. It requires all recorded inputs and matches file contents, so a moved file is fine. A missing or changed input returns 2. Restore the accepted files before proceeding. The private log stores labels and checksums. The handoff omits both. Unlisted dependencies and changes in the execution environment are outside this check. File checks cannot establish who produced or reviewed an image.
