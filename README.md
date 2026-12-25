# realistic

An agent skill for building believable 3D photographs, films and walkable places. It helps your agent shape the subject, put light where the camera can see it and check the result with an independent reviewer.

[Explore the benchmarks](https://haoming9527.github.io/realistic/#demo) · [Compare the orbital station](https://haoming9527.github.io/realistic/#orbit) · [Compare the Boeing 747-400](https://haoming9527.github.io/realistic/#hangar) · [Read the skill](skills/realistic/SKILL.md)

## Install

From your project folder, run

```sh
npx skills add Haoming9527/realistic
```

Choose **realistic** and your agent, or use the command for a specific host.

| Host | Project install | Use in a new session |
| --- | --- | --- |
| Codex | `npx skills add Haoming9527/realistic --skill realistic -a codex` | `$realistic` followed by the brief |
| Claude Code | `npx skills add Haoming9527/realistic --skill realistic -a claude-code` | `/realistic` followed by the brief |
| Cursor | `npx skills add Haoming9527/realistic --skill realistic -a cursor` | Select the skill in your agent |

### Other install options

[Choose an install method](https://haoming9527.github.io/realistic/#install) or use one of these.

- **Your agent** · Ask your coding agent to install [Realistic](https://github.com/Haoming9527/realistic/tree/main/skills/realistic) into its project skills folder and check that it can find the scripts.
- **CLI** · Run `npx github:Haoming9527/realistic install` in your project with Node.js 18+. It copies the skill to `.agents/skills/realistic` and leaves existing installs intact.
- **Codex** · Paste `$skill-installer install https://github.com/Haoming9527/realistic/tree/main/skills/realistic` in Codex. Restart Codex and start your prompt with `$realistic`.
- **Claude plugin** · In Claude Code, run `/plugin marketplace add Haoming9527/realistic` and then `/plugin install realistic@realistic`. Run `/reload-plugins` if needed. Invoke `/realistic` in a fresh session.

Each installation uses the same [skill folder](skills/realistic/). The [installation tests](tests/integration/) check the installed files for all three hosts and native discovery in Codex and Claude Code. Independent visual review requires a host that can start a fresh reviewer with image input.

## Choose a renderer

| Renderer | Tools in the skill |
| --- | --- |
| [Blender](skills/realistic/references/blender/blender-kit.md) | Cycles scenes, camera moves, materials and [indirect light export](skills/realistic/references/blender/bake-indirect.md) |
| [Three.js](skills/realistic/references/three/hybrid.md) | Multi-bounce lighting for static sets, local probes, reflections and browser capture |
| [Godot 4](skills/realistic/references/godot/guide.md) | GDScript camera and lighting setup, surface controls and repeatable viewport captures |
| [Unreal Engine 5](skills/realistic/references/unreal/guide.md) | Editor Python camera staging, visibility and material checks, and a native capture procedure |

Use the engine and graphics backend supported by your machine. The [setup guide](skills/realistic/SKILL.md#keep-each-project-together) covers POSIX shells and PowerShell. The [portability tests](https://github.com/Haoming9527/realistic/actions/workflows/portability.yml) check the package and standalone helpers on Windows, macOS and Linux.

The [site importer](skills/realistic/references/scene/geography.md) and [adaptive camera](skills/realistic/references/camera/adaptation.md) target Blender and Three.js. The [image checks](skills/realistic/references/scene/validation.md) can use captures from any renderer. See the individual guides for requirements and test coverage.

## Try a brief

Invoke the skill in your host, then give it a prompt like this.

> Use Blender to photograph a rain-soaked tram stop at dusk. A passenger has just stepped under the shelter, leaving a short trail of wet footprints. The red tail lights of the departing tram reflect in a puddle.

For a film, add an action and timing.

> Make a six-second Blender tracking shot inside a bicycle workshop at sunrise. Move past a tool rack as a turning wheel casts spoke shadows across the floor.

For an existing scene, attach the source and describe what needs to change.

> The chair in this Blender scene looks like it floats. Fix the contact with the floor. Keep the camera and the pattern of sunlight on the wall.

The skill checks whether the meshes meet, what the camera actually sees and whether light explains the contact. [Try the geometry check](skills/realistic/references/scene/assembly.md#can-the-camera-see-the-join) without rendering.

For an interactive scene, describe where you want to walk and what should change as you move.

> Build a walkable pottery studio in Three.js. Morning light crosses a workbench. As I walk past a glazed jug, the window reflection slides across it while the glaze speckles stay put.

## One prompt, two renders

GPT-6.3 Astra Low · Blender · [Method](benchmarks/README.md#how-to-compare)

> Use Blender to photograph a vast 1930s railway station at sunrise. Steam drifts above a locomotive under a glass roof. A brass clock reads 6:18. Two worn suitcases sit on the wet platform between the trains.

| Without the skill | With Realistic |
| --- | --- |
| [![A black locomotive beside a green carriage, two brown cases and a clock above a bright wet platform.](docs/media/without.png)](docs/media/without.png) | [![A green steam locomotive opposite a red carriage, with a brass clock and two cases silhouetted against the wet platform.](docs/media/with.png)](docs/media/with.png) |

[Drag the comparison slider](https://haoming9527.github.io/realistic/#demo) · [Download all benchmark logs](https://github.com/Haoming9527/realistic/releases/download/logs-v1/logs.zip) · [All benchmarks](benchmarks/)

For large spaces, [share dimensions and split up the build](skills/realistic/references/scene/large-scenes.md). The installed mesh helpers make editable parts, link them to separate collections and batch repeated pieces.

## Code the agent can use while building

- In Blender, [turn a measured profile](skills/realistic/references/scene/construction.md#turn-a-profile-in-blender) into a bowl, column or hollow tube. [Choose grain and relief in millimeters](skills/realistic/references/blender/blender-kit.md) and check their projected size.
- In Three.js, [trace a connection from the camera](skills/realistic/references/three/framing.md#check-the-visible-connection). A cord and its support can both fit the frame while the actual attachment stays hidden. [Measure what remains visible](skills/realistic/references/three/framing.md#measure-what-survives-occlusion) before adding surface detail.
- In either renderer, [check an edge at viewing size](skills/realistic/references/review/patches.md#check-an-edge-at-viewing-size) using an existing PNG. A fine mark can disappear on a phone even if it reads clearly on a monitor.

## Rendering tools included with the skill

| Task | What the agent can use |
| --- | --- |
| Light a Blender scene | [Sun, sky and window lights](skills/realistic/references/blender/blender-kit.md), [aimed fixtures, IES profiles and HDRI lighting](skills/realistic/references/blender/luminaires.md) |
| Use supplied PBR textures | Connect color, packed roughness and metalness, and relief maps in [Blender](skills/realistic/references/blender/pbr-maps.md) or [Three.js](skills/realistic/references/three/pbr-maps.md) |
| Build a Three.js world | [Light rigs, contact shading and weathering](skills/realistic/references/three/three-kit.md), [puddle reflections](skills/realistic/references/three/puddles.md), [one diffuse bounce between two planes](skills/realistic/references/three/bounce.md), [walking controls](skills/realistic/references/three/walk.md) and [framing checks](skills/realistic/references/three/framing.md) |
| Match a move in both engines | [One camera track](skills/realistic/references/camera/director.md) with repeatable framing and a [check for sudden changes in screen velocity](skills/realistic/references/camera/motion.md#find-a-jolt-between-keys) using `--max-accel-px` |
| Check a revision | [Capture real browser views](skills/realistic/references/three/browser-check.md) and [compare anonymized frames](skills/realistic/references/review/regression.md) |

[Reproduce four visual tests](tests/visual/) to see what the lighting and surface tools change at fixed camera positions. These tests are separate from the gallery.

## Project layout

The agent follows an existing project’s structure. For a new scene the [project helper](skills/realistic/scripts/project.py) adds any missing folders without replacing work. From a clone, run `python3 skills/realistic/scripts/project.py my-scene`.

```text
my-scene/
  source/         Editable scenes and code
  assets/         Inputs and credits
  previews/       Intermediate pictures
  reviews/        Private review packets and findings
  deliverables/   Packed scenes, finished media or a site build
```

## What happens during a build

1. **Shape the subject.** Set scale and framing. Match the outline, support and [one distinctive section](skills/realistic/references/scene/construction.md#shape-the-subject) before dressing the background. A folded metal edge catches light differently from a solid block.
2. **Place the light.** [Predict where a shadow lands](skills/realistic/references/blender/staging.md) before spending samples. For the workshop shot, [check the whole move](skills/realistic/references/blender/staging.md#test-a-moving-camera). A tool rack can hide the shadow halfway through even when both endpoints work.
3. **Give surfaces different responses.** [Expose steel under worn paint](skills/realistic/references/blender/surfaces.md#worn-paint-on-a-moving-handle) and keep dust in the recesses as the object turns. For the tram stop, follow a reflection across a submerged joint and [check where it breaks](skills/realistic/references/blender/sightline.md#does-the-boundary-read) at the water's edge.
4. **Get a blind critique.** Each round uses one fresh, independent sub-agent. It sees only the finished pictures and a neutral question. [One command](skills/realistic/references/review/review-log.md#get-the-neutral-question) prepares both. The reviewer explains where the illusion breaks, suggests a physical fix and says how to check it.
5. **Choose when to finish.** After each blind review, your agent can [show you the preview](skills/realistic/references/review/blind-review.md#ask-for-human-review) when it looks ready. Accept it to stop, or ask for changes. The agent [checks the repair](skills/realistic/references/review/learning.md) and gets a fresh blind critique. Your decision and the critique are recorded separately.

By default, refinement ends on the first full blind pass. If the agent asks you to decide, it waits for your reply. There is no fixed round limit.

A photograph gets one finished image per round. Films use two or three fixed stills. Once the set passes or you accept it, the full sequence renders once. Motion, sound and encoding get separate checks.

## Check the setup without rendering

From a clone, [inspect Blender](skills/realistic/references/blender/preflight.md) for available Python packages, denoising support and shader inputs. Then run the installed examples test. It checks whether a post hides a shadow between two clear frames and whether the material examples produce editable nodes and masks.

```sh
blender -b --factory-startup --disable-autoexec -t 1 --python-exit-code 2 -P skills/realistic/scripts/preflight.py -- --sockets
python3 -m unittest discover -s tests -p test_skill.py -v
```

These checks verify specific behavior. Only the independent review judges the finished picture. Results depend on the agent, scene, assets and time available.

## Try a small scene

The [window light example](skills/realistic/references/blender/starter.md) builds an editable Blender set from local scripts. A sprig casts its shadow on limewashed plaster. A ceramic vase catches the same sun in its fluted glaze. Remove the subject with `--empty` to light your own object.

From a clone of this repository, build the scene and check the light without rendering a picture.

```sh
blender -b --factory-startup --python-exit-code 1 -P skills/realistic/scripts/starter.py -- --output window.blend
blender -b window.blend --disable-autoexec --python-exit-code 2 -P skills/realistic/scripts/blocking.py -- --subject '^Vase' --light 'Afternoon sun'
```

Open `window.blend` or try the [optional 594 × 396 framing preview](skills/realistic/references/blender/starter.md#optional-framing-preview) before spending time on a finished photograph. If you used the installer, replace `skills/realistic` with the installed skill directory.

## Requirements

- A coding agent that supports skills. Blind review requires independent sub-agents with image input. Visual judgments can vary.
- Blender 4+ with Cycles and AgX for the included set. The [interactive workflow](skills/realistic/references/workflow/interactive.md) also works with an existing browser renderer.
- The optional Three.js helpers use the project’s Three.js installation. Browser checks require Chromium, Playwright and Pillow. The offline JavaScript tests use Node.js 18+ and the bundled Three.js library.
- Python 3.9+ for the standalone helpers. Image and media checks use FFmpeg and ffprobe. The install command installs the skill only.

[Skill instructions](skills/realistic/SKILL.md) · [Photographs](skills/realistic/references/workflow/photograph.md) · [Films](skills/realistic/references/workflow/film.md) · [Blind review](skills/realistic/references/review/blind-review.md) · [Tool guide](skills/realistic/references/tools.md)

Run the offline tests from the repository root with `python3 -m unittest discover -s tests`. Check the summary for skipped tests if Blender or FFmpeg is missing.
