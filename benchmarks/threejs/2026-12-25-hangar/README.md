# First flight

[Compare on the site](https://haoming9527.github.io/realistic/#hangar) · [Copy the exact prompt](prompt.txt) · [Run record](run.json)

> Use Three.js to create a realistic 3D scene of a vintage silver propeller plane in an open hangar after rain, with morning sunlight catching its rivets and its red nose reflected in a puddle.

| Without the skill | With Realistic |
| --- | --- |
| [![First flight without the skill](../../../docs/media/gallery/hangar/without.webp)](../../../docs/media/gallery/hangar/without.webp) | [![First flight with Realistic](../../../docs/media/gallery/hangar/with.webp)](../../../docs/media/gallery/hangar/with.webp) |

[Open without the skill](https://haoming9527.github.io/realistic/threejs/hangar/without/) · [Open with Realistic](https://haoming9527.github.io/realistic/threejs/hangar/with/)

Drag to orbit and scroll to zoom.

## How to repeat the comparison

Use two new Codex sessions in separate empty projects on one machine. Select GPT-6.3 Astra with Low reasoning effort for both. Send the single line above once per session. Give the second session [this version of Realistic](https://github.com/Haoming9527/realistic/tree/376c1222096f189420b5a7c04edec4c0ecb19171/skills/realistic) as a native skill input. Leave the first project without it.

Both sessions ran geometry checks. Neither workspace could launch Chromium, so neither session saw a browser preview. The pictures show the initial Three.js views after submission. We loaded each submitted build separately in the same Chrome browser at 1280 × 720 with a device pixel ratio of one. We captured the full viewport 2.5 seconds after the page loaded and a WebGL2 draw was detected, without steering the camera. The gallery uses lossless WebP. We compared the decoded RGB pixels with each source before publishing.

We checked both sessions with the [pair verifier](../../verify_pair.py). The recorded inputs and responses confirm the primary model and effort, submitted text, skill selection and completed turns. Each agent made its own decisions about tools, helpers and when to stop. A run record links the files to the original captures by hash. The private session logs are required to repeat the event checks.

This page shows one complete pair. Results can vary.
