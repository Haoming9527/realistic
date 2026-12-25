# Budget a local production

Use the installed renderer, local storage and local audio tools. Check usable device memory and free space for the scene, caches, frame sequence and encode. Keep full logs on disk. Carry forward only the shot settings, current evidence and next decision.

## Leave time for a repair

Work back from the user's deadline. Include loading, rendering, saving, independent review and handoff. Reserve time for a meaningful correction while the set is still simple. Use measured times on comparable work where possible. A small preview can reveal startup overhead, but adaptive sampling, high resolution and denoising can change the cost.

Suppose a finished still takes 45 seconds from launch to save, review takes 30 seconds, one repair needs 60 seconds and reopening and delivery need 20 seconds. Start the first candidate with at least **230 seconds** left to fit two candidates, two reviews, the repair and handoff. These are example inputs. Update the plan with real timings. Protect the sample budget for the final image. If a render stops midway, check the time left against the measured cost before retrying. Cut optional dressing or redundant previews first. Preserve the requested settings and report any unresolved review when a hard limit arrives.

## Choose what to compute

**Still.** Prefer local path tracing when glass, subtle bounce or overlapping reflections carry the picture. Spend samples where noise obscures a visible detail. Check that detail in a crop of the existing image.

**Continuous shot.** Keep tracing if it fits the measured budget. Otherwise consider a local raster renderer with [hybrid lighting](../scene/look.md). In a station, cache diffuse bounce from the fixed skylight. Compute the train’s moving shadow, headlight spill and wet rail reflections as it passes. Exclude those contributions from the cache. Keep real geometry where the camera can see around a column.

Follow [blind review](../review/blind-review.md). Render only the same two or three key stills per round. Send just those images to one fresh independent critic with no history. Render the full film **once** after the first full pass or, if you [ask for human review](../review/blind-review.md#ask-for-human-review), after the user accepts those stills. No benchmark frames or draft movies.

## Read a render log

Read elapsed wall time from process launch to each completed picture. Suppose one process logs completions at 8, 10 and 13 seconds. The first picture takes 8 seconds including startup. The next two take 2 and 3 seconds. Run this example from your project folder.

```sh
python3 "$R/scripts/world.py" plan --seconds 10 --fps 24 --cold 8 --warm 2 3 --batch 60
```

Four batches of 60 give four first pictures and 236 warm frames. The projected 504–740 seconds exclude mixing, encoding and playback. Replace the example timings with observations from the same device, scene and settings. Set `--batch` to frames per process. With only preview timings, leave final cost unknown and update from the production log as it grows.

## Mix for distance

Mix original or cleared ambience, action and music on separate tracks in a local editor. As train doors close, soften the platform announcement’s direct sound and high frequencies while keeping the carriage hum clear. Restore detail as the doors reopen. Automate the affected track against the [cue sheet](../camera/timing.md). Save a lossless master. Listen in stereo and mono, check peaks and leave room for reverb tails.

## Label the result

Record the original picture size and rendered frame rate alongside the delivery format. A 1920 × 800 render at 24 fps enlarged, letterboxed and frame-doubled to 3840 × 2160 at 48 fps still has 24 source frames per second. Disclose interpolation separately. [Verify the encode](../tools.md) and inspect decoded edges, repeated frames, unexpected black frames and audio transitions. Correct packaging or mix errors from saved frames and tracks.
