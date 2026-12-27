# Budget a local production

Check the project’s supported device, memory, disk space and requested output. Account for dependencies, caches, processing and delivery. Preserve user limits.

## Leave time for a repair

Work back from the deadline. Reserve the time for a candidate, an independent review, a meaningful repair, a revised candidate, another review and delivery. Use actual timings where available. If a render stops, compare the remaining time to its measured cost before retrying. Cut optional dressing or redundant previews first. Keep requested settings and report unresolved issues if a hard limit arrives.

## Choose what to compute

For a still, spend samples where noise obscures a visible detail. Inspect a crop of the existing picture. For a sequence, check the cost of the chosen renderer before changing the approach.

With [hybrid lighting](../scene/look.md), cache contributions only while their inputs remain fixed. Keep moving shadows, changing emission and view-dependent reflections live. Invalidate affected lightmaps, probes or simulation caches after a change. Verify one affected area before reusing the rest.

Follow [blind review](../review/blind-review.md). For a film, use only the same two or three stills and one fresh independent reviewer per round. Render the full sequence once after approval. Wait for the decision if you [ask for human review](../review/blind-review.md#ask-for-human-review).

## Read a render log

Measure elapsed time from launch to first saved frame. For later frames, subtract successive completion times in the same process. Estimate a range from observed warm times. Include startup once per batch, then add costs for any grading, mixing, encoding and verification.

Use the [planner](../tools.md#time-a-shoot) with the project’s duration, exact rate and measured timings. Preview costs alone cannot establish final render time. Update estimates from the production log without extra renders.

## Mix for distance

For a soundtrack, use original or cleared audio. Keep sources on separate tracks when they need different treatment. Follow any change in distance, obstruction or room response on the [event timeline](../camera/timing.md). Keep unrelated sounds stable. Check peaks, channel balance and intentional tails.

## Label the result

Record native image dimensions and rendered frame rate separately from delivery settings. Disclose any rescaling, interpolation or retiming. [Verify the encode](../tools.md#check-a-final-film) and inspect decoded edges, unintended repeated frames, unexpected black frames and any audio transitions. Correct packaging or mix errors from saved frames and tracks.

## Check capacity

Use this for large builds, simulations or batches. Start with one representative part of the current scene. Confirm the active renderer, acceleration and saved output from an allowed view. Measure startup and warm time separately. Include geometry evaluation, upload, sampling and denoising in peak measurements. If measurements are missing, keep work serial until measured. Stay within the existing review allowance.

Optional capacity check with [capacity.py](../../scripts/capacity.py). Set the variables from the production, using integer bytes. No render or file writes are involved.

```sh
python3 "$R/scripts/capacity.py" "$OUTPUT_DIR" --jobs "$JOBS" \
  --remaining "$NEW_BYTES" --reserve "$KEEP_FREE" --scratch "$TEMP_PER_JOB" \
  --memory-reserve "$RAM_HEADROOM" --pool ram auto "$PEAK_PER_JOB" --metric geometry "$OLD_BYTES" "$CURRENT_BYTES"
```

- Use an existing directory on the target volume. Count all remaining outputs, caches, exports and simultaneous retained versions once in NEW_BYTES. Exclude files already on disk. TEMP_PER_JOB covers additional scratch at peak. Check separate volumes individually and take the lowest limit.
- Run on the actual worker just before scheduling. Automatic host memory uses Linux MemAvailable and visible cgroup v2 limits, Windows available physical memory or conservative macOS free pages. For quotas or unsupported hosts, supply measured usable bytes in place of auto and omit the memory reserve flag. Use `--threads` with the configured thread count per job to limit CPU concurrency. Check quotas and current load separately.
- Measure usable memory with workers stopped, after reserving headroom for other work. Count independent GPU memory with another `--pool` argument. On unified memory replace both with `--pool shared auto "$COMBINED_PEAK"` and keep the reserve. Never use host availability for dedicated VRAM. Omitted pools remain unknown. With no pool supplied, the tool caps concurrency at one. This does not establish that a single job fits. Repeat `--metric` for comparable counts, bytes or milliseconds at the same resolution and scene state.
- Exit 1 means the requested batch exceeds an estimate. Reduce to at most `max_jobs` and recheck. Zero means even one job exceeds a limit. If the persistent output alone exceeds free space, serializing cannot fix it. Change destination or staging before proceeding. Exit 2 indicates invalid inputs. A fit estimates only supplied limits and never authorizes a render.

## Trace unexpected growth

Compare with the last working revision. If placement count grows while unique geometry should stay flat, inspect evaluated meshes and deformation caches. For identical parts try linked mesh data in Blender, InstancedMesh in Three.js, MultiMesh in Godot or instanced static mesh components in Unreal. Split batches by visibility region when a single large bound defeats culling. Preserve independent deformation, collision, local wear and timing where they matter. Check the nearest silhouette, shadows and motion in the same allowed views and measure again. Revert a cheaper version that changes the intended result.

Across shots, separate editable scene dependencies from camera and output settings. Track what each result depends on. A grading edit can use saved linear frames if they retain the needed range. A moving blocker can invalidate indirect light and reflections beyond its visible outline. A simulation change may invalidate every later frame from the last valid checkpoint. Resume an interrupted approved render only after checking frame integrity and matching scene, dependencies and settings. Preserve originals and recovery points. Report suspected duplicates for inspection before any cleanup.
