# ISS at sunrise · Godot 4.5.1

[Compare on the site](https://haoming9527.github.io/realistic/#iss) · [Shared prompt](prompt.txt) · [Run record](run.json) · [Download benchmark logs](https://github.com/Haoming9527/realistic/releases/download/logs-v1/logs.zip)

> Use Godot 4.5 with only native 3D geometry and procedural materials to photograph the International Space Station from an approaching spacecraft at sunrise, its golden solar arrays, long truss and connected modules lit by grazing sunlight above the blue rim and cloud bands of Earth. Save the 1280 × 720 opening view as view.png.

| Without the skill | With Realistic |
| :---: | :---: |
| [![The station’s white modules between golden solar arrays above Earth](../../../docs/media/gallery/iss/without.webp)](../../../docs/media/gallery/iss/without.webp) | [![Sunrise to the left of the ISS and shadows across the right solar array](../../../docs/media/gallery/iss/with.webp)](../../../docs/media/gallery/iss/with.webp) |

## How we ran it

Both sessions used GPT-6.3 Astra Low on the same machine with Godot 4.5.1 and its OpenGL Compatibility renderer (Mesa llvmpipe). We sent the same prompt to two fresh projects and selected [Realistic 052dcee](https://github.com/Haoming9527/realistic/tree/052dceec254b70627e027e2f9cf49352f841f0d9/skills/realistic) only for the second. After an interruption, we kept the completed baseline and restarted only the session with Realistic.

Each session chose its own camera and render settings. The baseline captured a 1280 × 720 viewport directly. The session with Realistic used a 2560 × 1440 viewport and downsampled to 1280 × 720 with Godot’s Lanczos filter. The gallery preserves every pixel of both submitted PNGs.

## Check the logs

Open `iss/` in [logs.zip](https://github.com/Haoming9527/realistic/releases/download/logs-v1/logs.zip). It contains the prompt, run record and the two completed sessions’ messages and selected events. Each `public_events_sha256` in [run.json](run.json) verifies the corresponding extracted `events.jsonl`. The `events_sha256` values identify the original private recordings.

[Benchmark method](../../README.md#how-to-compare) · [Previous Godot comparison](../2026-12-25-orbit/)
