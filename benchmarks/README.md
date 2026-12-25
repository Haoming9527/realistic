# Realistic benchmarks

Each agent comparison starts with two fresh Codex sessions and one short prompt. The first session runs without Realistic. Select the skill separately in the second. Keep the text identical and let each session decide how to build the scene and whether to recruit helpers.

| Renderer | What to compare | Runs |
| --- | --- | --- |
| [Blender](blender/) | Independently composed stills | [The 6:18 departure](blender/2026-12-25-station/) |
| [Three.js](threejs/) | Opening views and the station walk | [The 6:18 departure](threejs/2026-12-25-station/) · [Pottery studio](threejs/2026-12-25-studio/) · [Harbor](threejs/2026-12-25-pier/) |

## Reading the logs

Each run has a dated folder. Start with the exact text in `prompt.txt`. The run records identify the primary model, effort, skill revision and images. The two station pairs use an earlier revision. The studio and harbor share a single recorded revision. These pictures predate the latest changes to the skill.

Compare the complete pictures at the same width before looking at details. An independent judge can prefer either result or call a tie. A single pair illustrates what happened on that prompt. It cannot predict a win rate, a typical cost or the outcome of a new session.

The additional Blender arcade and telescope runs stopped before both sessions had recorded completion. Their drafts are excluded. Machine-specific files and session logs stay out of Git. The [rendering fixtures](../tests/visual/) exercise individual helpers and are separate from these agent runs.

## Recording future runs

Use separate trusted workspaces. Install Realistic in the second workspace only. From this directory run each command once with a fresh output folder.

```sh
python3 record.py RUN/prompt.txt /path/to/first RUN/without-realistic
python3 record.py RUN/prompt.txt /path/to/second RUN/with-realistic --realistic
```

Each command starts a persistent Codex session with workspace write access. The private `local/capture/` folder stores the exact thread and turn requests, their responses, native thread, turn and item notifications, and a separate readable transcript. The recorder skips standalone reasoning events and unrelated account and setup traffic. Only the primary turn can finish the recording. Keep these files private. They can contain commands, paths and sensitive output. Review and redact any extracts before sharing.

With both private recordings available, run `python3 verify_pair.py RUN`. It checks the saved request and response for each thread and requires exactly one matching user message and a completed primary turn. The printed hashes identify the recorded files. They do not prove which software generated a picture. The older Blender station run has [its own verifier](blender/2026-12-25-station/verify.py).
