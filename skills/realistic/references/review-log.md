# Keep a private review log

This optional Python 3.9+ helper prepares anonymous copies of existing stills and records [the blind review](blind-review.md). It never renders, sends pictures or appoints reviewers. A fresh alias cannot prove independence or visual quality. Use one private log for the film, with one writer. Run the commands from the installed skill directory or use an absolute script path.

## Prepare the first set

Choose the same two or three production frame numbers for every round. Use only those stills. Export flattened, display-ready sRGB PNGs of equal size, with no text or overlays that identify the source. The helper accepts non-interlaced 8-bit or 16-bit RGB and opaque RGBA up to 64 megapixels. Apply any color profile or orientation before export. The copies retain pixels and omit profiles, metadata and original filenames.

```sh
python3 scripts/review.py prepare private/review.json \
  --frame 24 round1/024.png --frame 81 round1/081.png
```

Use actual positive frame numbers. For three pictures add a third `--frame NUMBER PNG`. The command prints a local, randomly named temporary directory and its neutral filenames. A, B and C follow argument order. Keep the originals and the log private.

Give **one fresh independent reviewer** only the anonymous pictures and the [neutral reviewer brief](blind-review.md#neutral-reviewer-brief). Ensure the agent begins with empty history and cannot access producer notes. If the temporary path reveals the project, attach just the pictures. Never share the log, shell output, prior findings or source paths with this reviewer. If independent review is unavailable, leave the round pending and report the limitation.

## Record the actual decision

The following commands illustrate a failure and a subsequent pass. Supply the reviewer's own verdicts and findings. Use a unique alias for each independent reviewer, list the views in A, B, C order, and include the set verdict.

```sh
python3 scripts/review.py record private/review.json --reviewer ash \
  --views pass fail --overall fail \
  --finding B "Lower left, daylight shows under the rear tire."
python3 scripts/review.py status private/review.json
```

For a failure use one `--finding PICTURE "location and issue"` for each of the strongest three to five tells, fewer if fewer were visible. At least one is required. An inconclusive view keeps the film on hold. Record it as a failure if the reviewer gave concrete findings. Otherwise keep the round open and seek clarification from that same reviewer.

Fix the cited causes. Prepare the next round with the same frame numbers, order and dimensions. Repeat `--change` as needed to record corrections and evidence. Reordering, renaming or recompressing any previous set of unchanged pixels cannot start a new round.

```sh
python3 scripts/review.py prepare private/review.json \
  --frame 24 round2/024.png --frame 81 round2/081.png \
  --change "B lower left, aligned the rear axle with the road. The contact gap is gone."
```

Give the new anonymous copies to one fresh reviewer. Record a pass only if that reviewer passed every picture and the whole set.

```sh
python3 scripts/review.py record private/review.json --reviewer elm \
  --views pass pass --overall pass
python3 scripts/review.py status private/review.json
python3 scripts/review.py handoff private/review.json > private/handoff.json
```

`status` exits 1 for `pending` or `needs_changes` and 0 for `approved`. Other commands exit 0 when successful, including a recorded failure. Invalid inputs or transitions exit 2. The handoff includes frame numbers, dimensions, rounds, findings and changes, omitting temporary paths and pixel hashes. Keep it with the producer until delivery. Remove temporary picture folders after review.

Repeat after fixes with no fixed round limit. The first unanimous pass closes the log. Freeze the approved setup and render the complete film once. Record final playback and delivery checks separately.
