# Realistic benchmarks

[Download all benchmark logs](https://github.com/Haoming9527/realistic/releases/download/logs-v1/logs.zip) · [Archive contents and checksum](https://github.com/Haoming9527/realistic/releases/tag/logs-v1)

| Renderer | What to compare | Runs |
| --- | --- | --- |
| [Blender](blender/) | Independently composed stills | [The 6:18 departure](blender/2026-12-25-station/) |
| [Three.js](threejs/) | Opening views | [Harbor](threejs/2026-12-25-pier-v2/) |
| [Unreal Engine](unreal/2026-12-25-night-shift/) | Native viewport captures | [Night Shift · Boeing 747-400](unreal/2026-12-25-night-shift/) |
| [Godot](godot/2026-12-25-iss/) | Native 3D stills | [International Space Station](godot/2026-12-25-iss/) |

Earlier comparisons · [Orbit in Godot](godot/2026-12-25-orbit/) · [First flight in Unreal](unreal/2026-12-25-hangar/) · [First flight in Three.js](threejs/2026-12-25-hangar-v2/) · [Pottery studio in Godot](godot/2026-12-25-studio/) · [Pottery studio in Three.js](threejs/2026-12-25-studio/)

## How to compare

Open two fresh Codex sessions in separate projects on one machine. Use GPT-6.3 Astra Low for both. Select Realistic only in the second and send the same line from `prompt.txt` to each. Each session chooses its own camera and tools.

The gallery shows one completed pair per prompt. Three.js opening views were captured in Chrome at 1280 × 720, DPR 1, after the first WebGL draw and a 2.5-second pause. The WebP images preserve the source RGB pixels. Each run record identifies the skill revision and file hashes.

The gallery excludes interrupted runs, including two extra Blender scenes. For the harbor, the final shared prompt specified 3D geometry and procedural materials. [Rendering tests](../tests/visual/) check individual tools separately.

## Recording future runs

Use separate trusted workspaces. Install Realistic in the second workspace only. From this directory run each command once with a fresh output folder.

```sh
python3 record.py RUN/prompt.txt /path/to/first RUN/without-realistic
python3 record.py RUN/prompt.txt /path/to/second RUN/with-realistic --realistic
```

On Windows use `py -3` or your Python environment and quote paths containing spaces. Save the prompt as UTF-8. Keep the OS, renderer and device consistent within a pair. The hardware in a published record describes that run.

Before a Three.js pair, test the same browser and WebGL preview in both environments. If browser sockets need network access and that is permitted, add `--network` to both commands. It enables network access for each benchmark turn while keeping file writes scoped to the workspace and temporary directories.

Each command starts a Codex session with workspace write access and archives that chat after completion. Use `--keep-open` to leave it in the sidebar.

The private `local/capture/` folder stores the exact thread and turn requests, their responses, native thread, turn and item notifications, and a separate readable transcript. The recorder skips standalone reasoning events and unrelated account and setup traffic. Only the primary turn can finish the recording. Keep these files private. They can contain commands, paths and sensitive output. Review and redact any extracts before sharing.

With both private recordings available, run `python3 verify_pair.py RUN`. It checks for matching sandbox settings, verifies the saved request and response for each thread and requires exactly one matching user message and a completed primary turn. The printed hashes identify the recorded files. They do not prove which software generated a picture. The older Blender station run has [its own verifier](blender/2026-12-25-station/verify.py).
