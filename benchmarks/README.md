# Realistic benchmarks

Each comparison starts with two fresh Codex sessions and one short prompt. The first session runs without Realistic. Select the skill separately in the second. Keep the text identical and let each session decide how to build the scene and whether to recruit helpers.

| Renderer | What to compare | Runs |
| --- | --- | --- |
| [Blender](blender/) | The original stills, scene settings, time and independent review | [The 6:18 departure](blender/2026-12-25-station/) |
| [Three.js](threejs/) | Views along a walk, controls, loading and frame times | Planned |

## Reading the logs

Each run has a dated folder. Start with the exact text in `prompt.txt`. The run record lists the model, effort, selected skill revision and actual resource use. The review notes distinguish feedback during construction from the final blind comparison.

Compare the complete pictures at the same width before looking at details. An independent judge can prefer either result or call a tie. A single pair illustrates what happened on that prompt. It cannot predict a win rate, a typical cost or the outcome of a new session.

Machine-specific files and raw session logs stay in the ignored `local/` directory of each run.
