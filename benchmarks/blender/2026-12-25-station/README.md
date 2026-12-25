# The 6:18 departure

**[Read Codex without Realistic](https://gist.github.com/Haoming9527/60df11887de959f3281bcbb06810695e#file-01-without-realistic-md)** · **[Read Codex with Realistic](https://gist.github.com/Haoming9527/60df11887de959f3281bcbb06810695e#file-02-with-realistic-md)**

Both sessions used GPT-6.3 Astra Low and received this exact line. We selected Realistic separately for the second session.

> Use Blender to photograph a vast 1930s railway station at sunrise. Steam drifts above a locomotive under a glass roof. A brass clock reads 6:18. Two worn suitcases sit on the wet platform between the trains.

| [Without Realistic](without-realistic/) | [With Realistic](with-realistic/) |
| --- | --- |
| [![Green coach and a locomotive on a misty platform](without-realistic/Departure.png)](without-realistic/Departure.png) | [![Sunrise through the glass roof above a green engine and red coach](with-realistic/Departure.png)](with-realistic/Departure.png) |
| 5m 09s · solo | 14m 10s · four builders assisting and four reviews |

## What changed?

Both builders noticed that the camera cut too close to the luggage. Both widened the view. The first builder checked the clock and the two cases, then delivered its image.

The second builder kept revising after feedback. Follow the steam from the chimney, then look through the windows on the right. Those are two places where reviewers spotted problems and the builder made visible changes.

| Elapsed | With Realistic |
| --- | --- |
| 04:54 | The first reviewer flagged gaps in the paving and dark windows. The builder closed the gaps and added detail in the distance. |
| 07:39 | The next reviewer saw steam floating above the chimney. The builder reconnected the plume and restored the sunrise reflection that the new skyline had weakened. |
| 11:20 | The third reviewer still saw black window panels. The builder changed the glass and moved the compartment lights. Seat backs became visible. |
| 13:56 | The fourth reviewer still found the wheels hard to see and the wear on the cases unconvincing. The builder delivered the image at 14:10 with those issues unresolved. |

**Did it pass as a photograph?** No. All four production reviewers called the Realistic image CGI. The baseline had no independent review during construction.

**Which image did the judge prefer?** A separate [blind comparison](review.md) favored Realistic. Both images still looked computer-generated. The second session took about 2.75 times as long and used more agents, so the pair cannot isolate the effect of the skill alone.

## Where the records came from

A local recorder captured events and visible messages from Codex as the sessions ran. We matched the saved messages to their timestamps afterward. The links above open those messages, including expandable reviewer replies. The summaries here are editorial. The Gist contains event metadata and the repository contains settings. They omit shell commands and tool output.

<details>
<summary>Technical records and reproduction instructions</summary>

[Run record](run.json) · [Method and settings](comparison.txt) · [Tested skill](https://github.com/Haoming9527/realistic/tree/c542fd4f8eea846b51ed8f3ca1593d4bcb50ceb5/skills/realistic)

| Run | Input | Events | Settings | Result |
| --- | --- | --- | --- | --- |
| Without Realistic | [input.json](without-realistic/input.json) | [events.jsonl](https://gist.github.com/Haoming9527/60df11887de959f3281bcbb06810695e#file-without-realistic-events-jsonl) | [settings.json](without-realistic/settings.json) | [result.json](without-realistic/result.json) |
| With Realistic | [input.json](with-realistic/input.json) | [events.jsonl](https://gist.github.com/Haoming9527/60df11887de959f3281bcbb06810695e#file-with-realistic-events-jsonl) | [settings.json](with-realistic/settings.json) | [result.json](with-realistic/result.json) |

## How to repeat the comparison

1. Start in two empty folders. Use separate, fresh Codex sessions with GPT-6.3 Astra at Low effort. Keep both sessions on the same machine with the same tool access.
2. Leave the first folder without Realistic. In the second, install the [tested revision](https://github.com/Haoming9527/realistic/tree/c542fd4f8eea846b51ed8f3ca1593d4bcb50ceb5/skills/realistic) and select the skill through Codex.
3. Send each session the exact contents of [prompt.txt](prompt.txt) once. Give neither a starting image, an existing project, extra instructions or a deadline.
4. Keep the image each session submits. Show an independent judge the two full frames with randomized labels, at equal width and then at native resolution. Allow either, a tie or neither. Fresh generations can differ.

## What the logs contain

Both sessions ran in Codex CLI 0.177.4 through the app server on a shared 20-core ARM machine. The host reported 37 enabled skills in the first workspace and 38 in the second. Realistic was the sole addition. The same Blender 4.0.2 installation supplied CPU Cycles and AgX. The labels for model and effort refer to the two primary sessions. The output token counts exclude helpers and the comparison judge.

Each folder preserves the submitted PNG, input, renderer settings and result. The [public Gist](https://gist.github.com/Haoming9527/60df11887de959f3281bcbb06810695e) holds the logs. The public input omits session IDs and expresses the skill path relative to the second workspace. The text hash covers UTF-8 bytes without the final line ending. The image hash covers the complete PNG. The project hash identifies the original editable file kept locally.

Event times are UTC receipt times. The initial logger grouped early helper messages under `session` and treated a luggage helper’s completion as a turn ending. We continued observing the same two primary sessions with separate worker labels. Some queued events therefore have nearly identical receipt times. No additional prompt was sent. Each main session’s final `end` event determines the elapsed time.

### Recovered Codex records

[Without Realistic](https://gist.github.com/Haoming9527/60df11887de959f3281bcbb06810695e#file-without-realistic-codex-diagnostics-jsonl) · [With Realistic](https://gist.github.com/Haoming9527/60df11887de959f3281bcbb06810695e#file-with-realistic-codex-diagnostics-jsonl)

Codex's local diagnostics database retained 990 rows for the first app-server process and 2,622 for the second. We matched the processes by their distinct working directories. The private exports preserve all retained columns. [The extraction script](diagnostics.py) selects final sampling records and surviving completion notifications, omits private columns, masks identifiers and hashes each corresponding private JSONL line including its newline.

These records show Astra Low, one thread in the first process and nine in the second. The last completion in each agrees with the recorder's finish time. Some early records are missing. The sessions were ephemeral and no full Codex session files were found. The prompt and skill selection come from the runner's saved inputs. The diagnostics alone cannot verify the prompt, skill selection or image origin. The hashes allow comparison with local files. They provide no independent signature.

Run `python3 verify.py` from this folder (the first run downloads and checks the pinned Gist, then caches it locally) to check the prompt, settings, completion times, reviewer counts and original PNGs without rendering.

</details>
