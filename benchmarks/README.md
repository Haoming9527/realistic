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

The left images and their logs are the December 25, 2026 baselines. On December 26 we reran the right side with [Realistic a0f386c](https://github.com/Haoming9527/realistic/tree/a0f386cd41d706523bfe11e5f7cb4f7045ee5f1e/skills/realistic). Each fresh session received the original single line and the skill selection. We provided no reference images, links, search terms or follow-up prompts. The agents used their own searches and opened photographs before modeling.

Each agent chose its camera, settings and stopping point. The gallery shows individual results. It does not measure average improvement. We excluded one earlier Harbor attempt after a temporary file collision and repeated it with a private temporary directory.

Both [Harbor](threejs/2026-12-26-pier/) opening views fill a 1440 × 900 Chrome viewport at DPR 1. Each capture followed the first WebGL draw by 2.5 seconds. Departure shows the original 1500 × 900 baseline alongside a matched preview of the 1600 × 1040 render. Both [original PNGs](blender/2026-12-26-station/) remain available. The other three comparisons use lossless WebP files that preserve the source RGB pixels.

[Rendering tests](../tests/visual/) check individual tools separately.

## Check the published files

Download [logs.zip](https://github.com/Haoming9527/realistic/releases/download/logs-v1/logs.zip) and run the following from the matching repository checkout with Python 3.

```sh
python3 benchmarks/verify_release.py /path/to/logs.zip
```

The [verifier](verify_release.py) checks each archived prompt and run record against this checkout, both event log hashes, and both full-size gallery images. For the four new sessions it also checks the requests, model, effort, empty starting history, single user message and a search followed by an image view.

Open each `with-realistic/` folder to inspect the Codex records.

- `thread.json` and `turn.json` show the session setup and exact prompt plus skill selection.
- `start.json` contains the corresponding fields from the Codex start response, including the model, effort, initial turns and instruction sources.
- `events.jsonl` lists primary session events, search queries and viewed filenames in order. `messages.md` indexes message times.
- Night Shift also includes `viewport.log` with the Unreal version, Vulkan device and native screenshot entries. The separate `night-shift/comparison.md` contains the blind comparison, randomized label key and both file hashes.

In each new run, `reference` in `run.json` identifies the first photograph the agent opened. Its size and SHA-256 describe the local image it viewed, which the agent may have resized. The ZIP excludes third-party photographs.

The exports redact local paths and session IDs and omit message bodies, commands and tool output. The baseline folders retain the original public logs. The Blender baseline has a partial event history and separate diagnostics. These checks establish consistency between the files. The logs are publisher-provided and carry no independent attestation.

Compare the SHA-256 of each extracted `events.jsonl` with `public_events_sha256`. Use `source_sha256` for original PNGs, `display.sha256` for the fitted Departure preview and `webp_sha256` for full-size WebP files. Where available, `events_sha256` identifies the private recording.

## Recording future runs

Use separate trusted workspaces and disable memory for both sessions. Isolate temporary storage too, including absolute temporary paths. Install Realistic in the second workspace only. From this directory run each command once with a fresh output folder.

```sh
python3 record.py RUN/prompt.txt /path/to/first RUN/without-realistic
python3 record.py RUN/prompt.txt /path/to/second RUN/with-realistic --realistic
```

On Windows use `py -3` or your Python environment and quote paths containing spaces. Save the prompt as UTF-8. Keep the OS, renderer and device consistent within a pair. The hardware in a published record describes that run.

Before a Three.js pair, test the same browser and WebGL preview in both environments. For reference searches or local browser sockets, when network access is permitted, add `--network` to both commands. It enables network access for each benchmark turn while keeping file writes scoped to the workspace and temporary directories.

Each command starts a Codex session with workspace write access and archives that chat after completion. Use `--keep-open` to leave it in the sidebar.

The private `local/capture/` folder stores the exact thread and turn requests, their responses, native thread, turn and item notifications, and a separate readable transcript. The recorder skips standalone reasoning events and unrelated account and setup traffic. Only the primary turn can finish the recording. Keep these files private. They can contain commands, paths and sensitive output. Review and redact any extracts before sharing.

With both private recordings available, run `python3 verify_pair.py RUN`. It checks for matching sandbox settings, verifies the saved request and response for each thread and requires exactly one matching user message and a completed primary turn. The printed hashes identify the recorded files. They do not prove which software generated a picture.
