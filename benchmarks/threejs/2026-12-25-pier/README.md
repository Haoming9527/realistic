# Harbor

[Compare on the site](https://haoming9527.github.io/realistic/#pier) · [Copy the exact prompt](prompt.txt) · [Run record](run.json)

> Use Three.js to model a realistic working harbor on an overcast morning with an iron mooring bollard, coiled rope and a fishing boat beyond the wet quay, using only 3D geometry and procedural materials.

| Without the skill | With Realistic |
| --- | --- |
| [![Harbor without the skill](../../../docs/media/gallery/pier/without.webp)](../../../docs/media/gallery/pier/without.webp) | [![Harbor with Realistic](../../../docs/media/gallery/pier/with.webp)](../../../docs/media/gallery/pier/with.webp) |

## How to repeat the comparison

Use two new Codex sessions in separate empty projects on one machine. Select GPT-6.3 Astra with Low reasoning effort for both. Send the single line above once per session. Give the second session [this version of Realistic](https://github.com/Haoming9527/realistic/tree/4b4a3d6db13d03354a72e1d35d777c1d5476e5e1/skills/realistic) as a native skill input. Leave the first project without it.

The sessions could not launch Chromium inside their workspaces. The pictures show the initial Three.js views captured after submission. We loaded each submitted build separately in the same Chrome browser at 1280 × 720 with a device pixel ratio of one. We captured the full viewport 2.5 seconds after the page loaded and a WebGL2 draw was detected, without steering the camera. The gallery uses lossless WebP. We compared the decoded RGB pixels with each source before publishing.

We checked both sessions with the [pair verifier](../../verify_pair.py). The recorded inputs and responses confirm the primary model and effort, submitted text, skill selection and completed turns. Each agent made its own decisions about tools, helpers and when to stop. A run record links the files to the original captures by hash. The private session logs are required to repeat the event checks.

An earlier batch stopped before it finished. A second launch could not start a working shell. Both sides started again in empty folders. An initial harbor prompt also allowed a generated image as a relief surface. We stopped that pair and specified 3D geometry and procedural materials for both sessions. This page shows one complete pair. Results can vary.
