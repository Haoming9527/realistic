# International Space Station

[Compare on the site](https://haoming9527.github.io/realistic/#iss) · [Prompt](prompt.txt) · [Run record](run.json) · [Download logs.zip](https://github.com/Haoming9527/realistic/releases/download/logs-v1/logs.zip)

> Use Godot 4.5 with only native 3D geometry and procedural materials to photograph the International Space Station from an approaching spacecraft at sunrise, its golden solar arrays, long truss and connected modules lit by grazing sunlight above the blue rim and cloud bands of Earth. Save the 1280 × 720 opening view as view.png.

| Without the skill | With Realistic |
| --- | --- |
| [![International Space Station without the skill](../../../web/media/gallery/iss/without.webp)](../../../web/media/gallery/iss/without.webp) | [![International Space Station with Realistic](../../../web/media/gallery/iss/with.webp)](../../../web/media/gallery/iss/with.webp) |
| 2026-12-25 · 1280 × 720 | 2026-12-26 · 1280 × 720 |

GPT-6.3 Astra Low · [Realistic a0f386c](https://github.com/Haoming9527/realistic/tree/a0f386cd41d706523bfe11e5f7cb4f7045ee5f1e/skills/realistic) · [Method](../../README.md#how-to-compare)

Both sessions used Godot 4.5.1 with software rendering. Each built its own 3D scene and saved the 1280 × 720 opening view directly from the viewport.

The Realistic session inspected [NASA photo S134-E-010590](https://images-assets.nasa.gov/image/s134e010590/s134e010590~small.jpg) for the contrast between illuminated and shadowed solar panels.

Open `iss/` in the archive for the prompt, run record and both sessions’ filtered event logs.
