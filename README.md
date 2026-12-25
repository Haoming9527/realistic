# realistic

An agent skill for building believable 3D photographs, films and walkable places. It helps your agent shape the subject, put light where the camera can see it and check the result with an independent reviewer.

[Compare two Blender stations](https://haoming9527.github.io/realistic/#demo) · [Read the skill](skills/realistic/SKILL.md)

## Install

From your project folder, run

```sh
npx skills add Haoming9527/realistic
```

Select **realistic** and your agent. For a project-local Codex install, use

```sh
npx skills add Haoming9527/realistic --skill realistic -a codex
```

Open a new session in that project. In Codex, mention `$realistic` in your request.

> $realistic Use Blender to photograph a rain-soaked tram stop at dusk. A passenger has just stepped under the shelter, leaving a short trail of wet footprints. The red tail lights of the departing tram reflect in a puddle.

For a film, add an action and timing.

> $realistic Make a six-second Blender tracking shot inside a bicycle workshop at sunrise. Move past a tool rack as a turning wheel casts spoke shadows across the floor.

For an existing scene, attach the source and describe what needs to change.

> $realistic The chair in this Blender scene looks like it floats. Fix the contact with the floor. Keep the camera and the pattern of sunlight on the wall.

The skill checks whether the meshes meet, what the camera actually sees and whether light explains the contact. [Try the geometry check](skills/realistic/references/assembly.md#can-the-camera-see-the-join) without rendering.

## One prompt, two stations

Two fresh GPT-6.3 Astra Low sessions got this single line. Only the second had Realistic selected in Codex.

> Use Blender to photograph a vast 1930s railway station at sunrise. Steam drifts above a locomotive under a glass roof. A brass clock reads 6:18. Two worn suitcases sit on the wet platform between the trains.

| Without the skill | With Realistic |
| --- | --- |
| [![A black locomotive beside a green carriage, two brown cases and a clock above a bright wet platform.](docs/media/without.png)](docs/media/without.png) | [![A green steam locomotive opposite a red carriage, with a brass clock and two cases silhouetted against the wet platform.](docs/media/with.png)](docs/media/with.png) |

The blind reviewer strongly preferred the Realistic image for photographic realism and overall. The steam connects to the chimney, the carriage has visible depth and the sunrise breaks across the wet paving. Both images still looked computer-generated.

The first session worked solo. The second used four construction helpers and four independent reviewers. The sessions chose different settings and used different amounts of compute. Another run can differ.

[Drag the comparison slider](https://haoming9527.github.io/realistic/#demo) · [View Codex logs](https://github.com/Haoming9527/realistic/releases/tag/station-logs-v1) · [All benchmarks](benchmarks/)

For large spaces, [share dimensions and split up the build](skills/realistic/references/large-scenes.md). The installed mesh helpers make editable parts, link them to separate collections and batch repeated pieces.

## What happens during a build

1. **Shape the subject.** Set scale and framing. Match the outline, support and [one distinctive section](skills/realistic/references/construction.md#shape-the-subject) before dressing the background. A folded metal edge catches light differently from a solid block.
2. **Place the light.** [Predict where a shadow lands](skills/realistic/references/staging.md) before spending samples. For the workshop shot, [check the whole move](skills/realistic/references/staging.md#test-a-moving-camera). A tool rack can hide the shadow halfway through even when both endpoints work.
3. **Give surfaces different responses.** [Expose steel under worn paint](skills/realistic/references/surfaces.md#worn-paint-on-a-moving-handle) and keep dust in the recesses as the object turns. For the tram stop, follow a reflection across a submerged joint and [check where it breaks](skills/realistic/references/sightline.md#does-the-boundary-read) at the water's edge.
4. **Get a blind critique.** Each round uses one fresh, independent sub-agent. It sees only the finished pictures and a neutral question. [One command](skills/realistic/references/review-log.md#get-the-neutral-question) prepares both. The reviewer explains where the illusion breaks, suggests a physical fix and says how to check it.
5. **Repair and check again.** Keep the strongest details intact. [Track what improved and what regressed](skills/realistic/references/learning.md). Stop on the first unanimous pass. There is no fixed round limit.

Photographs and films share the same geometry, materials and light checks. A photograph gets one finished image per review round. For films, only two or three fixed stills are rendered per round. The complete sequence renders once after those views pass together. Motion, sound and encoding get separate checks. If independent review is unavailable or a budget runs out, approval stays pending and the full film stays on hold.

## Check the setup without rendering

From a clone, [inspect Blender](skills/realistic/references/preflight.md) for available Python packages, denoising support and shader inputs. Then run the installed examples test. It checks whether a post hides a shadow between two clear frames and whether the material examples produce editable nodes and masks.

```sh
blender -b --factory-startup --disable-autoexec -t 1 --python-exit-code 2 -P skills/realistic/scripts/preflight.py -- --sockets
python3 -m unittest discover -s tests -p test_skill.py -v
```

These checks verify specific behavior. Only the independent review judges the finished picture. Results depend on the agent, scene, assets and time available.

## Try a small scene

The [window light example](skills/realistic/references/starter.md) builds an editable Blender set from local scripts. A sprig casts its shadow on limewashed plaster. A ceramic vase catches the same sun in its fluted glaze. Remove the subject with `--empty` to light your own object.

From a clone of this repository, build the scene and check the light without rendering a picture.

```sh
blender -b --factory-startup --python-exit-code 1 -P skills/realistic/scripts/starter.py -- --output window.blend
blender -b window.blend --disable-autoexec --python-exit-code 2 -P skills/realistic/scripts/blocking.py -- --subject '^Vase' --light 'Afternoon sun'
```

Open `window.blend` or try the [optional 594 × 396 framing preview](skills/realistic/references/starter.md#optional-framing-preview) before spending time on a finished photograph. If you used the installer, replace `skills/realistic` with the installed skill directory.

## Requirements

- A coding agent that supports skills. Blind review requires independent sub-agents with image input. Visual judgments can vary.
- Blender 4+ with Cycles and AgX for the included set. The [interactive workflow](skills/realistic/references/interactive.md) also works with an existing browser renderer.
- Python 3.9+ for the standalone helpers. Image and media checks use FFmpeg and ffprobe. The install command installs the skill only.

[Skill instructions](skills/realistic/SKILL.md) · [Photographs](skills/realistic/references/photograph.md) · [Films](skills/realistic/references/film.md) · [Blind review](skills/realistic/references/blind-review.md) · [Tool guide](skills/realistic/references/tools.md)

Run the offline tests from the repository root with `python3 -m unittest discover -s tests`. Check the summary for skipped tests if Blender or FFmpeg is missing.
