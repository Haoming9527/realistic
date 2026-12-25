# Realistic benchmarks

Each comparison starts with two fresh Codex sessions and one short prompt. The first session runs without Realistic. Select the skill separately in the second. Keep the text identical and let each session decide how to build the scene and whether to recruit helpers.

| Renderer | What to compare | Runs |
| --- | --- | --- |
| [Blender](blender/) | The original stills, scene settings, time and independent review | [The 6:18 departure](blender/2026-12-25-station/) |
| [Three.js](threejs/) | Views along a walk, controls, loading and frame times | Planned |

## Reading the logs

Each run has a dated folder. Start with the exact text in `prompt.txt`. The run record lists the model, effort, selected skill revision and actual resource use. The review notes distinguish feedback during construction from the final blind comparison.

Compare the complete pictures at the same width before looking at details. An independent judge can prefer either result or call a tie. A single pair illustrates what happened on that prompt. It cannot predict a win rate, a typical cost or the outcome of a new session.

Machine-specific files and raw session logs stay in the ignored `local/` directory of each run. The [station Gist](https://gist.github.com/Haoming9527/60df11887de959f3281bcbb06810695e) is a one-time public snapshot of the reviewed extracts. The recorder never uploads logs.

## Recording future runs

Use separate trusted workspaces. Install Realistic in the second workspace only. From this directory run each command once with a fresh output folder.

```sh
python3 record.py RUN/prompt.txt /path/to/first RUN/without-realistic
python3 record.py RUN/prompt.txt /path/to/second RUN/with-realistic --realistic
```

Each command starts a persistent Codex session with workspace write access. The private `local/capture/` folder stores the exact thread and turn requests, their responses, native thread, turn and item notifications, and a separate readable transcript. The recorder skips standalone reasoning events and unrelated account and setup traffic. Only the primary turn can finish the recording. Keep these files private. They can contain commands, paths and sensitive output. Review and redact any extracts before sharing.
