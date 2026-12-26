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
