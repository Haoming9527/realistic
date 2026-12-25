# Night Shift · Boeing 747-400

[Compare on the site](https://haoming9527.github.io/realistic/#hangar) · [Shared prompt](prompt.txt) · [Run record](run.json) · [Download benchmark logs](https://github.com/Haoming9527/realistic/releases/download/logs-v1/logs.zip)

> Use Unreal Engine 5 to photograph a Boeing 747-400 in a vast maintenance hangar before dawn, with amber work lamps lighting the nearest engine’s fan blades and exposed piping under raised cowls and the distinctive upper deck rising above service platforms in cool skylight. Save a direct 1280 × 720 capture of the native 3D viewport as view.png.

| Without the skill | With Realistic |
| --- | --- |
| [![Open engine and maintenance platforms beneath cool strip lights](../../../docs/media/gallery/night-shift/without.webp)](../../../docs/media/gallery/night-shift/without.webp) | [![Low view of the engine, exposed plumbing and reflections on concrete](../../../docs/media/gallery/night-shift/with.webp)](../../../docs/media/gallery/night-shift/with.webp) |

Two fresh GPT-6.3 Astra Low sessions started with identical empty Unreal Engine 5.8.4 projects and the same prompt. Only the second session had [Realistic 6dd674b](https://github.com/Haoming9527/realistic/tree/6dd674b70b64fbc12ca9ae1081cc297c5274e683/skills/realistic) selected. Both saved direct 1280 × 720 viewport captures. The gallery preserves every RGB pixel of each PNG.

## Run it on your machine

1. Start with a working, lit 3D viewport in your local Unreal Editor. Enable the [Python Editor Script Plugin and Editor Scripting Utilities](https://dev.epicgames.com/documentation/en-us/unreal-engine/scripting-the-unreal-editor-using-python). Make two clean copies of the empty project.
2. Use the same editor version, graphics backend, model and effort in both sessions. Keep the graphics settings appropriate to your machine. Send the [single line](prompt.txt) to both sessions and select Realistic only in the second.
3. Check each editor log for a 1280 × 720 capture of `view.png`. Each session chooses its own camera, lighting, sampling and stopping point. A new run can look different.

## Check the evidence

Open `night-shift/` in [logs.zip](https://github.com/Haoming9527/realistic/releases/download/logs-v1/logs.zip) for the prompt, run record and both primary sessions’ messages and selected events. The `public_events_sha256` values verify the extracted event files. The `events_sha256` values identify the original private recordings.

The [run record](run.json) lists the test machine and renderer. After capture, we checked both scenes through Unreal MCP. We reopened the saved level for the first session and ran the second session’s scene scripts with capture disabled. MCP is optional for reproducing this comparison.

[Benchmark method](../../README.md#how-to-compare) · [Previous Unreal comparison](../2026-12-25-hangar/)
