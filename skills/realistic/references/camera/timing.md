# Picture and sound on one clock

Share event IDs across animation, effects and mix. For frame `f` numbered from 1, the zero-based sample offset per channel is `round((f - 1) × sample_rate / fps)`. Use the exact frame rate and record intentional delays separately.

A tram interior cuts to the platform after frame 48. Both shots share one 24 fps clock with 48 kHz sound.

| Event | Frame | Visible action | Sound and target sample |
| --- | ---: | --- | --- |
| stop | 25 | Thumb bottoms out on the button | Switch click at 48,000 |
| bell | 47 | Striker hits the bell | Ring at 92,480 including 10 ms travel time. Carry the tail across the cut. |
| line | 61 | Passenger parts lips on “Please wait” | First /p/ burst at 120,000 |

Align the audible transient, allowing for silence at the head of the recording. For dialogue, mark a lip closure and release against the waveform. Check a later stressed syllable for drift. Preserve breaths and deliberate overlaps.

## Test without pictures

Generate the set once from a saved seed and stable object IDs. Evaluate animation at absolute time. Advance physics from known initial conditions in fixed steps. Bake the cache far enough to cover shutter samples before and after the shot.

Compare **numeric transforms only**. Evaluate frames 46–50 in order, reopen the scene and query 49, 46, 50, 47, 48. Match each frame to its own baseline for a fixed seat, a moving joint and a simulated strap. Record peak errors in millimetres and degrees. If they exceed project tolerances, check for missing caches, resampled randomness or dependence on the previous frame.

## Finish

Follow [blind review](../review/blind-review.md). Render only the same two or three representative stills per round, then give just those images to exactly one fresh independent blind reviewer. If you [ask for human review](../review/blind-review.md#ask-for-human-review), wait for the user's decision. Render the full film once after approval. No other renders.

Play the encoded film at full speed with sound. For early and late cues record `decoded onset − target sample`. A constant offset suggests a track shift. Growing error suggests a clock mismatch. Fix mix or mux errors from cached pictures. Hand off the sheet, seed, cache revision and playback findings, including unresolved visual defects.
