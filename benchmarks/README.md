# Realistic benchmarks

[Download all benchmark logs](https://github.com/Haoming9527/realistic/releases/download/logs-v1/logs.zip) · [Archive contents and checksum](https://github.com/Haoming9527/realistic/releases/tag/logs-v1)

| Renderer | What to compare | Runs |
| --- | --- | --- |
| [Blender](blender/) | Independently composed stills | [The 6:18 departure](blender/2026-12-26-station/) |
| [Three.js](threejs/) | Opening views | [Harbor](threejs/2026-12-26-pier/) |
| [Unreal Engine](unreal/2026-12-26-night-shift/) | Native viewport captures | [Night Shift · Boeing 747-400](unreal/2026-12-26-night-shift/) |
| [Godot](godot/2026-12-26-iss/) | Native 3D stills | [International Space Station](godot/2026-12-26-iss/) |

## How to compare

Open two fresh Codex sessions in separate projects on one machine. Use GPT-6.3 Astra Low for both. Select Realistic only in the second and send the same line from `prompt.txt` to each. Each session chooses its own camera and tools.

The left images and their logs are the December 25, 2026 baselines. The right images come from December 26 sessions. Departure and ISS used [Realistic 41a22bc](https://github.com/Haoming9527/realistic/tree/41a22bc6e2dbd5d8e9b89441ca13f639db0ee38b/skills/realistic). Harbor and Night Shift used [a1198f7](https://github.com/Haoming9527/realistic/tree/a1198f717dba92c457869e64482e3efdc54776f1/skills/realistic) after the review workflow changed. The texture diagnostic and photo research update came later.

Each session chose its own camera, render settings and stopping point. Departure, Harbor and Night Shift show requested repeats of the assisted runs. These are individual examples. They do not measure the average improvement over multiple runs. The archive covers the eight displayed results.

Both [Harbor](threejs/2026-12-26-pier/) opening views fill a 1440 × 900 Chrome viewport at DPR 1. Each capture followed the first WebGL draw by 2.5 seconds. The Blender images are the submitted PNGs. The other three comparisons use lossless WebP files that preserve the source RGB pixels.

[Rendering tests](../tests/visual/) check individual tools separately.

## Check the published files

Each scene folder in [logs.zip](https://github.com/Haoming9527/realistic/releases/download/logs-v1/logs.zip) contains the same `prompt.txt` and `run.json` as this repository. The baseline folders retain the original public logs. The Blender baseline has a partial event history and separate diagnostics. Each new assisted run includes a filtered timeline of the primary session and a message index. The new exports omit message bodies, command contents and local paths.

Compare the SHA-256 of each extracted `events.jsonl` with `public_events_sha256`. Use `source_sha256` for original PNGs and `webp_sha256` for full-size WebP files. Where available, `events_sha256` identifies the private recording.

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

With both private recordings available, run `python3 verify_pair.py RUN`. It checks for matching sandbox settings, verifies the saved request and response for each thread and requires exactly one matching user message and a completed primary turn. The printed hashes identify the recorded files. They do not prove which software generated a picture.
