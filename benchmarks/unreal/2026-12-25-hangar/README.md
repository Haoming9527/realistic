# First flight · Unreal Engine 5.8.4

[Compare on the site](https://haoming9527.github.io/realistic/#hangar) · [Shared prompt](prompt.txt) · [Run record](run.json) · [Download benchmark logs](https://github.com/Haoming9527/realistic/releases/download/logs-v1/logs.zip)

> Use Unreal Engine 5 with only native 3D geometry and procedural materials to render a realistic vintage silver propeller plane in an open hangar after rain, with morning sunlight catching its rivets and its red nose reflected in a puddle, saving the 1280 × 720 opening view as view.png.

| Without the skill | With Realistic |
| --- | --- |
| [![Without Realistic](../../../docs/media/gallery/hangar-ue/without.webp)](../../../docs/media/gallery/hangar-ue/without.webp) | [![With Realistic](../../../docs/media/gallery/hangar-ue/with.webp)](../../../docs/media/gallery/hangar-ue/with.webp) |

GPT-6.3 Astra Low · [Realistic 8599237](https://github.com/Haoming9527/realistic/tree/8599237f8d407ffabb9a2a8c4b3304ceabe78730/skills/realistic) · [Method](../../README.md#how-to-compare)

Both sessions received one line in identical empty Unreal Engine 5.8.4 projects on the same ARM64 machine. Neither session had GPU access. Each chose its own camera and rendering method.

| Without the skill | With Realistic |
| --- | --- |
| A custom CPU ray tracer called from Unreal Python read back the native dynamic meshes and rendered at 1280 × 720. | The Unreal viewport used software Vulkan through llvmpipe. The session reduced a 5120 × 2880 capture to 1280 × 720. |

The images show the complete workflows. Renderer choice, lighting and composition all affect the comparison. The WebP files preserve each final PNG’s RGB pixels.

After both sessions finished, we reopened copies of their saved levels and queried visible actors through Epic's Unreal MCP plugin. Both contained dynamic meshes and a directional light. The [run record](run.json) includes the level hashes and query counts. These checks verify the saved scenes. They do not establish that both images came from the Unreal viewport.

The public logs are in `first-flight-unreal/` inside the ZIP.

[Project setup](../hangar/) · [Earlier Three.js comparison](../../threejs/2026-12-25-hangar-v2/)
