# Picture and sound on one clock

Read the project’s timeline origin, exact frame rate, cuts and retiming before placing cues. Keep animation, simulations and any audio on the same presentation clock. For a silent shot, skip the audio steps.

## Map an event to the timeline

Use a shared ID for each event that needs synchronization. Record the visible instant, the intended offset and the matching simulation or sound cue. Use the actual onset in the recording, allowing for leading silence, propagation, deliberate overlaps and tails across cuts.

For constant-rate output, let `f0` be the first frame at time zero, `f` the event frame, `fps` the exact rate and `delay` the intentional offset in seconds. With a mix starting at time zero, the zero-based target sample per channel is

```text
round(((f - f0) / fps + delay) × sample_rate)
```

Use rational rates when available. Round once per event from the common origin. For retimed or variable-rate material use the event’s presentation time instead of dividing by a nominal rate. Subtract the audio start time if its origin differs. Preserve intentional lead-ins when a cue precedes the first displayed frame.

## Test without pictures

Use stable object IDs and reproducible randomness where needed. Advance history-dependent physics from known initial conditions. Cache enough time for any shutter samples outside the shot.

Select frames around the most timing-sensitive event. Evaluate transforms in order, reopen the scene and query the same times out of order using the cache or replay from a known state. Compare each result with its own baseline in consistent coordinates. If a position or orientation exceeds the shot’s tolerance, check cache coverage, changing seeds, time units and dependence on the previous query.

## Finish

Follow [blind review](../review/blind-review.md). Use only the same two or three key stills per round. Render the requested film once after approval, waiting for a decision if you [ask for human review](../review/blind-review.md#ask-for-human-review).

Check the [encoded result](../workflow/delivery.md) at playback speed. For synchronized audio, compare decoded onset against the target sample early and late in the edit. A constant offset suggests a track shift. Growing error suggests clock drift. A jump near a cut points to a local edit. Correct packaging or mix errors from cached material.
