# Night Shift · Boeing 747-400

[Compare on the site](https://haoming9527.github.io/realistic/#night-shift) · [Prompt](prompt.txt) · [Run record](run.json) · [Download logs.zip](https://github.com/Haoming9527/realistic/releases/download/logs-v1/logs.zip)

> Use Unreal Engine 5 to photograph a Boeing 747-400 in a vast maintenance hangar before dawn, with amber work lamps lighting the nearest engine’s fan blades and exposed piping under raised cowls and the distinctive upper deck rising above service platforms in cool skylight. Save a direct 1280 × 720 capture of the native 3D viewport as view.png.

| Without the skill | With Realistic |
| --- | --- |
| [![Night Shift · Boeing 747-400 without the skill](../../../web/media/gallery/night-shift/without.webp)](../../../web/media/gallery/night-shift/without.webp) | [![Night Shift · Boeing 747-400 with Realistic](../../../web/media/gallery/night-shift/with.webp)](../../../web/media/gallery/night-shift/with.webp) |
| 2026-12-25 · 1280 × 720 | 2026-12-26 · 1280 × 720 |

GPT-6.3 Astra Low · [Realistic a0f386c](https://github.com/Haoming9527/realistic/tree/a0f386cd41d706523bfe11e5f7cb4f7045ee5f1e/skills/realistic) · [Method](../../README.md#how-to-compare)

Both sessions started with the same empty Unreal Engine 5.8.4 project. Each modeled its own approximation of a 747-400. Both native viewport captures used Vulkan with llvmpipe.

The Realistic session inspected [a HAECO maintenance photograph](https://haeco.blob.core.windows.net/haeco/assets/large_HAECO_113_press_release_807c403a60.png) to study how the cowling supports cross the exposed pipework. This requested repeat used a private temporary directory.

Open `night-shift/` in the archive for the prompt, run record and both sessions’ filtered event logs.
