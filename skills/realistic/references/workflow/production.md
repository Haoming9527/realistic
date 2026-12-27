# Check a production stage

Use when expanding a scene, changing an expensive system, resuming or moving work. Skip the machinery for a small edit with no such risk. Set R to the installed skill directory. Use a private project folder for reports. Keep one coordinator for all workers on a device.

## Before scaling

Inspect the installed engine, version, render backend, active device and destination. Check current system and GPU pressure alongside other processes. Save and reopen a small editable portion in an isolated location. Confirm the device actually used from a permitted output or runtime trace. For setup-only requests stop after the requested checks. Do not change project policies or start a render just to collect numbers.

| Engine | Measure at the same pose and quality | Investigate a regression |
| --- | --- | --- |
| Blender | Run [preflight](../blender/preflight.md) on the project. Count evaluated dependency graph instances separately from unique source meshes. Read peak memory and sampling time from the log and device monitor. | Check render subdivision, hair, modifier order and simulation caches. Linked data can still incur separate evaluation. Compare deformation cost with a shared animated prototype and individual phase offsets where motion permits. |
| Three.js | Collect renderer.info.render.calls and triangles, memory.geometries and textures across the same passes. If using manual resets, reset only at the frame boundary. Measure load and frame time separately. | Counts are not GPU bytes. Compare geometry and texture identities, buffer lengths and decoded dimensions. Check repeated uploads, disposal and culling bounds. Use [browser checks](../three/browser-check.md) for supported live views. |
| Godot | In the running build use Performance.get_monitor with OBJECT_NODE_COUNT, RENDER_TOTAL_PRIMITIVES_IN_FRAME and RENDER_TOTAL_DRAW_CALLS_IN_FRAME where supported. Inspect the Profiler for physics spikes. | Compare active instance counts with shared resources. Check MultiMesh bounds and visibility ranges. Test streaming on the return path using the [actual view](../godot/guide.md#capture-the-actual-viewport). |
| Unreal | Use stat unit to separate game, draw and GPU time. Read stat RHI for the same view. Trace loading in Unreal Insights where available. | Inspect hard references in Reference Viewer and Size Map. Check visible instances, streaming cells and shader warmup. Verify the [target build](../unreal/guide.md) separately from editor measurements. |

Before a bake or parallel launch [calculate capacity](local.md#check-capacity). Use measured incremental peaks from the heaviest permitted workload. Include existing jobs and queue additional work behind the shared cap. If the workload changes, pause new launches until remeasured. Never give each agent the full free memory budget. Unknown limits remain unknown.

## At a significant edit

Use [production.py](../../scripts/production.py) after the changed stage in the project's existing build or review loop. Capture available counts, largest texture dimensions, worker peak bytes, load and frame milliseconds. Keep the same metric names, units, dependency set and scope across revisions. Separate profiles for different devices, poses, quality or passes. Omit unavailable counters. A zero from an unsupported monitor is not a measurement.

Optional example using measured values and a required nonempty file. SCOPE identifies the workload, not the revision. Save stdout to a fresh private report. Omit the previous report on the first run. Repeat the metric and file flags for each measurement and local dependency.

```sh
python3 "$R/scripts/production.py" stage "$SCOPE" \
  --metric triangles "$TRIANGLES" --metric peak_bytes "$PEAK" \
  --require "$DEPENDENCY" --duplicates --previous "$BASELINE"
```

When the project specifies a hard maximum, pass `--limit "$NAME" "$MAXIMUM"` for each constrained count, byte size or duration in the same units as its measurement. Use `file_bytes` for the sum of the supplied unique paths. Keep limits in the project check command and pass them on every run. A baseline supplies comparisons only. Run the check before the dependent build step and propagate its exit status. An optional check becoming mandatory requires an actual project constraint.

Exit 1 blocks the dependent step for missing or empty required files, missing required measurements or exceeded maxima. Exit 2 indicates an input or access problem. Resolve either before proceeding. Exit 0 covers only supplied inputs. Review missing measurements, growth and byte-identical files separately. Hashing is optional and reads equal-size candidates. It cannot detect duplicated meshes inside a packed scene or prove a resource unused. Trace dependencies, dynamic loads and overrides before suggesting removal.

If the cost rises, isolate a change and [compare the same workload](local.md#trace-unexpected-growth). Keep variation that serves the shot. Separate simulation, shading, animation, cameras, grading and audio so one edit does not invalidate everything. Partition by what can be loaded together. Preserve off-camera contributors to shadows, mirrors and later views.

Select the cheapest check that can answer the question. Evaluate camera timing, projection and motion from keyframes first. For appearance, keep the production renderer and inspect native crops from permitted images. A simplified viewport can establish layout but cannot validate shading. If the user explicitly requests a motion draft, keep the approved camera, frame rate, timing and sound sync and save it separately. Otherwise avoid draft movies.

At a milestone show the strongest permitted view and the decision it informs. Let technical specialists check evidence, structure or motion separately when appropriate. Keep the independent visual verdict with the [single blind reviewer](../review/blind-review.md). Check continuous motion in scene data before approval and in the delivered sequence afterward. Verify a performance repair against both measured cost and the protected visual detail.

## Handoff and recovery

Package editable sources with dependent assets, fonts, plugins, baked simulations and color configuration. Record engine build, backend, resolution, timing, seeds, shutter, sample policy and revision. Verify from a relocated copy without the original search paths. Match references and check native detail after denoising. Use higher samples where noise survives, and trace missing light paths before increasing bounces. Keep [film review limits](film.md) on every worker. For remote work include transfer, queue, startup, storage and charges in the estimate. Obtain permission before uploading or spending.

For an approved offline sequence, use individually recoverable outputs where supported. Prefer linear half-float EXR when later grading needs the range and the pipeline supports it. Isolate revisions. Optional check after interruption or before encoding using the actual inclusive frame range and filename pattern, with one # per padded digit.

```sh
python3 "$R/scripts/production.py" frames "$FRAME_DIR" "$PATTERN" "$FIRST" "$LAST"
```

Check each contiguous range independently. Exit 1 lists missing and empty frames. For suspect ranges, add `--decode` to check each nonempty file in isolation. FFmpeg must decode one picture without error diagnostics. JPEGs need an end marker for the main image, even when an embedded thumbnail is intact. Animated PNGs and multipage TIFFs fail the still check because a decoder can expose just the default image or first page.

If `decode_failed` includes a file that opens normally, check a known-good frame with the same format and settings. Support for formats such as EXR and AVIF depends on the installed FFmpeg build. Before scheduling repairs, use the production reader to verify dimensions, channels, settings and revision. Never mix incompatible files. Resume only the affected frames of the approved job, restoring simulation state and temporal history from a valid checkpoint. For a still or interactive build reopen the saved source, confirm cache inputs and recheck the accepted view or route. Preserve originals, approvals and a rollback point. Keep cleanup separate from validation.
