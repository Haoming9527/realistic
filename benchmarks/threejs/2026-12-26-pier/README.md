# Harbor

[Compare on the site](https://haoming9527.github.io/realistic/#harbor) · [Prompt](prompt.txt) · [Run record](run.json) · [Download logs.zip](https://github.com/Haoming9527/realistic/releases/download/logs-v1/logs.zip)

> Use Three.js to model a realistic working harbor on an overcast morning with an iron mooring bollard, coiled rope and a fishing boat beyond the wet quay, using only 3D geometry and procedural materials.

| Without the skill | With Realistic |
| --- | --- |
| [![Harbor without the skill](../../../web/media/gallery/pier-v2/without.webp)](../../../web/media/gallery/pier-v2/without.webp) | [![Harbor with Realistic](../../../web/media/gallery/pier-v2/with.webp)](../../../web/media/gallery/pier-v2/with.webp) |
| 2026-12-25 · 1440 × 900 | 2026-12-26 · 1440 × 900 |

GPT-6.3 Astra Low · [Realistic a0f386c](https://github.com/Haoming9527/realistic/tree/a0f386cd41d706523bfe11e5f7cb4f7045ee5f1e/skills/realistic) · [Method](../../README.md#how-to-compare)

We opened both submitted scenes in Chrome on the same NVIDIA GB10. Both WebGL drawing buffers and canvases filled a 1440 × 900 viewport at DPR 1. We captured each opening view 2.5 seconds after its first WebGL draw, without touching the controls.

The Realistic session opened [a fishing trawler photograph](https://www.shipphotos.co.uk/images/karenannii2.jpg) for the raised bow, tire fenders and rigging. It ran with a private temporary directory. We excluded an earlier attempt after a temporary filename collision with Departure.

Open `harbor/` in the archive for the prompt, run record and both sessions’ filtered event logs.
