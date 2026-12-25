# The 6:18 departure

Two fresh Codex sessions received [the same line](prompt.txt) at the same time. The second session also received a native selection of [Realistic at c542fd4](https://github.com/Haoming9527/realistic/tree/c542fd4f8eea846b51ed8f3ca1593d4bcb50ceb5/skills/realistic). Each chose its own camera, render settings, finishing, helpers and stopping point.

| [Without Realistic](without-realistic/) | [With Realistic](with-realistic/) |
| --- | --- |
| [![Green coach and a locomotive on a misty platform](without-realistic/Departure.png)](without-realistic/Departure.png) | [![Sunrise through the glass roof above a green engine and red coach](with-realistic/Departure.png)](with-realistic/Departure.png) |
| 5m 09s · solo | 14m 10s · four builders assisting and four reviews |
| [Input](without-realistic/input.json) · [Events](without-realistic/events.jsonl) · [Settings](without-realistic/settings.json) · [Result](without-realistic/result.json) | [Input](with-realistic/input.json) · [Events](with-realistic/events.jsonl) · [Settings](with-realistic/settings.json) · [Result](with-realistic/result.json) |

**One blind judge strongly preferred the Realistic image overall.** The steam reaches the stack, the carriage windows show interior depth and the sunrise reflection breaks across the wet paving. Both pictures still looked computer-generated. Realistic took about 2.75 times as long and used more agents. This single example measures the outcome of two independent builds with different costs.

[Read the blind comparison](review.md) · [Run record](run.json) · [Method and settings](comparison.txt) · [Download the side-by-side PNG](../../../docs/media/station-comparison.png)

## How to repeat the comparison

1. Start in two empty folders. Use separate, fresh Codex sessions with GPT-6.3 Astra at Low effort. Keep both sessions on the same machine with the same tool access.
2. Leave the first folder without Realistic. In the second, install the [tested revision](https://github.com/Haoming9527/realistic/tree/c542fd4f8eea846b51ed8f3ca1593d4bcb50ceb5/skills/realistic) and select the skill through Codex.
3. Send each session the exact contents of [prompt.txt](prompt.txt) once. Give neither a starting image, an existing project, extra instructions or a deadline.
4. Keep the image each session submits. Show an independent judge the two full frames with randomized labels, at equal width and then at native resolution. Allow either, a tie or neither. Fresh generations can differ.

## What the logs contain

Both sessions ran in Codex CLI 0.177.4 through the app server on a shared 20-core ARM machine. The host reported 37 enabled skills in the first workspace and 38 in the second. Realistic was the sole addition. The same Blender 4.0.2 installation supplied CPU Cycles and AgX. The labels for model and effort refer to the two primary sessions. The output token counts exclude helpers and the comparison judge.

Each folder preserves the submitted PNG, input, renderer settings, event log and result. The public input omits session IDs and expresses the skill path relative to the second workspace. The text hash covers UTF-8 bytes without the final line ending. The image hash covers the complete PNG. The project hash identifies the original editable file kept locally.

Event times are UTC receipt times. The initial logger grouped early helper messages under `session` and treated a luggage helper’s completion as a turn ending. We continued observing the same two primary sessions with separate worker labels. Some queued events therefore have nearly identical receipt times. No additional prompt was sent. Each main session’s final `end` event determines the elapsed time. The `mentions_` fields indicate words present in a command, which can also be an inspection or a failed attempt.

Run `python3 verify.py` from this folder to check the prompt, run settings, timestamps, reviewer counts and original PNGs without rendering.
