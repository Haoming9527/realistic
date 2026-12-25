# realistic

An agent skill for building believable 3D scenes, still photographs, films and walkable places. It gives your coding agent a way to test what the camera sees, fix the physical cause of a problem and get a second opinion on the picture.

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

For an existing scene, attach the source and describe what needs to change.

> $realistic The chair in this Blender scene looks like it floats. Fix the contact with the floor. Keep the camera and the pattern of sunlight on the wall.

The skill checks whether the meshes meet, what the camera actually sees and whether light explains the contact. [Try the geometry check](skills/realistic/references/assembly.md#can-the-camera-see-the-join) without rendering.

## What happens during a build

1. **Place the camera.** Fix the scale, angle and action. For an existing film, keep the original framing, camera path and timing.
2. **Place the light or reflection.** Choose where it belongs in the picture. [Work back from that point](skills/realistic/references/staging.md) to find a possible position for a subject or an opening. [Check for obstructions](skills/realistic/references/blocking.md) before detailing the set.
3. **Make the difference visible.** A wet slab can reflect the tram too. Look for a reflection crossing a submerged joint and breaking at the edge of a puddle. [Build editable materials](skills/realistic/references/surfaces.md) and [check the transition](skills/realistic/references/sightline.md#does-the-boundary-read) in the saved frame.
4. **Get a blind critique.** Each round uses one fresh, independent sub-agent. It sees only the finished pictures and a neutral question. [One command](skills/realistic/references/review-log.md#get-the-neutral-question) prepares both. The reviewer explains where the illusion breaks, suggests a physical fix and says how to check it.
5. **Repair and check again.** Keep the strongest details intact. [Track what improved and what regressed](skills/realistic/references/learning.md). Stop on the first unanimous pass. There is no fixed round limit.

For films, only two or three fixed stills are rendered per round. The complete sequence renders once after those views pass together. Motion, sound and encoding get separate checks. If independent review is unavailable or a budget runs out, approval stays pending and the full film stays on hold.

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
