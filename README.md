<h1 align="center"><img src="web/favicon.svg" width="30" height="30" alt=""> Realistic</h1>

<p align="center">Build a world. <em>Step inside.</em></p>

<p align="center">
  <a href="https://www.npmjs.com/package/realistic"><img alt="npm version" src="https://img.shields.io/npm/v/realistic?style=flat-square&amp;color=7057dc"></a>
  <a href="https://www.npmjs.com/package/realistic"><img alt="Monthly npm downloads" src="https://img.shields.io/npm/dm/realistic?style=flat-square&amp;color=4078ff"></a>
  <a href="https://github.com/Haoming9527/realistic/stargazers"><img alt="GitHub stars" src="https://img.shields.io/github/stars/Haoming9527/realistic.svg?style=flat-square&amp;label=stars&amp;color=de9100"></a>
</p>

<p align="center">
  <a href="README_zh-CN.md">Simplified Chinese</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#benchmarks">Benchmarks</a> ·
  <a href="#try-a-prompt">Prompts</a> ·
  <a href="skills/realistic/SKILL.md">Guide</a>
</p>

**Realistic** gives your coding agent tools for 3D lighting, materials, camera moves and blind visual review. Build editable 3D scenes for photorealistic stills, films and interactive walkthroughs.

```sh
npx realistic install
```

Run this in your project with Node.js 22.20 or later. Choose your agent in the Skills CLI, then start a new session. Use `$realistic` in Codex, `/realistic` in Claude Code or select the skill in Cursor.

<details>
<summary><strong>More ways to install</strong></summary>

[Choose an install method](https://haoming9527.github.io/realistic/#install) or use one of these.

- **Your agent** · Ask your coding agent to install [Realistic](https://github.com/Haoming9527/realistic/tree/main/skills/realistic) into its project skills folder and check that it can find the scripts.
- **Direct copy** · Run `npx github:Haoming9527/realistic install` in your project with Node.js 18+. It copies the skill to `.agents/skills/realistic` and leaves existing installs intact.
- **Codex** · Paste `$skill-installer install https://github.com/Haoming9527/realistic/tree/main/skills/realistic` in Codex. Restart Codex and start your prompt with `$realistic`.
- **Claude plugin** · In Claude Code, run `/plugin marketplace add Haoming9527/realistic` and then `/plugin install realistic@realistic`. Run `/reload-plugins` if needed. Invoke `/realistic` in a fresh session.

Each installation uses the same [skill folder](skills/realistic/). The [installation tests](tests/integration/) check the installed files for all three hosts and native discovery in Codex and Claude Code. Independent visual review requires a host that can start a fresh reviewer with image input.

The [npm shortcut](tools/npm/) passes options through to the Skills CLI. To target one agent, run `npx realistic install -a codex`, replacing `codex` with `claude-code` or `cursor` as needed.

</details>

## How it works

Realistic turns your prompt into an editable 3D scene. Your agent can [choose a check](skills/realistic/references/tools.md#choose-one-check) based on the renderer, the output and what looks wrong. Each suggestion explains which tool to try first and what to look for in the result.

[Explore the 3D model](https://haoming9527.github.io/realistic/#mountains) · [Download the terrain mesh](web/media/mountain.glb) · [Rebuild the scene](showcase/mountains/) · ©swisstopo

A window reflection painted onto a glazed jug can look photorealistic in a still. Walk past it and the illusion breaks. The reflection should slide across the glaze while the speckles stay put.

1. **Build an editable scene.** The agent uses references to set scale, framing, light and [physically based materials](skills/realistic/references/scene/look.md#choose-the-visible-surface). For difficult effects, it can [research current techniques](skills/realistic/references/scene/reference.md#research-a-rendering-method) and test what fits your renderer and budget.
2. **Test what should change.** The agent [checks the scene](skills/realistic/references/workflow/interactive.md) from repeatable views. For the jug, it moves the camera and checks that the reflection moves independently of the surface texture.
3. **Get a second opinion.** Each round, one [independent reviewer](#how-the-review-works) sees the renders without the prompt or build history. The agent fixes the most visible flaws and checks the same views again until they pass or you approve them.

## Benchmarks

Each pair uses the same one-line prompt and GPT-6.3 Astra Low. Only the right side uses Realistic.

<table>
  <thead>
    <tr>
      <th width="50%" align="center">Without the skill</th>
      <th width="50%" align="center">With Realistic</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td align="center"><a href="https://haoming9527.github.io/realistic/#departure"><img src="web/media/without.png" width="640" alt="Steam train beside a green carriage at sunrise"></a></td>
      <td align="center"><a href="https://haoming9527.github.io/realistic/#departure"><img src="web/media/gallery/station-with.webp" width="640" alt="A brass clock above two worn suitcases between a steam locomotive and a red carriage at sunrise"></a></td>
    </tr>
    <tr>
      <td align="center"><a href="https://haoming9527.github.io/realistic/#departure"><strong>The 6:18 departure ↗</strong></a></td>
      <td align="center">Blender</td>
    </tr>
    <tr>
      <td align="center"><a href="https://haoming9527.github.io/realistic/#harbor"><img src="web/media/gallery/pier-v2/without.webp" width="640" alt="Turquoise boat behind a mooring bollard"></a></td>
      <td align="center"><a href="https://haoming9527.github.io/realistic/#harbor"><img src="web/media/gallery/pier-v2/with.webp" width="640" alt="A rusted iron bollard and braided rope on a damp quay facing a blue fishing boat"></a></td>
    </tr>
    <tr>
      <td align="center"><a href="https://haoming9527.github.io/realistic/#harbor"><strong>Harbor ↗</strong></a></td>
      <td align="center">Three.js</td>
    </tr>
    <tr>
      <td align="center"><a href="https://haoming9527.github.io/realistic/#night-shift"><img src="web/media/gallery/night-shift/without.webp" width="640" alt="Boeing 747-400 beside service platforms"></a></td>
      <td align="center"><a href="https://haoming9527.github.io/realistic/#night-shift"><img src="web/media/gallery/night-shift/with.webp" width="640" alt="A 747 with amber work lights on the open engine, service stairs and cones on a reflective hangar floor"></a></td>
    </tr>
    <tr>
      <td align="center"><a href="https://haoming9527.github.io/realistic/#night-shift"><strong>Night Shift ↗</strong></a></td>
      <td align="center">Unreal Engine 5</td>
    </tr>
    <tr>
      <td align="center"><a href="https://haoming9527.github.io/realistic/#iss"><img src="web/media/gallery/iss/without.webp" width="640" alt="International Space Station with golden solar arrays above Earth’s blue horizon"></a></td>
      <td align="center"><a href="https://haoming9527.github.io/realistic/#iss"><img src="web/media/gallery/iss/with.webp" width="640" alt="Sunlight catches paired solar arrays around the ISS above a blue arc of Earth"></a></td>
    </tr>
    <tr>
      <td align="center"><a href="https://haoming9527.github.io/realistic/#iss"><strong>ISS at sunrise ↗</strong></a></td>
      <td align="center">Godot 4</td>
    </tr>
  </tbody>
</table>

[Drag the divider ↗](https://haoming9527.github.io/realistic/#departure) · [How we ran the comparisons](benchmarks/#how-to-compare) · [Download the logs](https://github.com/Haoming9527/realistic/releases/download/logs-v1/logs.zip)

## Try a prompt

**Photograph · Blender**

> Use Blender to photograph a vast 1930s railway station at sunrise. Steam drifts above a locomotive under a glass roof. A brass clock reads 6:18. Two worn suitcases sit on the wet platform between the trains.

**Film · Blender**

> Make a six-second Blender tracking shot inside a bicycle workshop at sunrise. Move past a tool rack as a turning wheel casts spoke shadows across the floor.

**Walkthrough · Three.js**

> Build a walkable pottery studio in Three.js. As I pass a glazed jug, the window reflection slides across it while the speckles in the glaze stay put.

**Repair · Existing scene**

> The chair looks like it floats. Fix the contact with the floor. Keep the camera and the pattern of sunlight on the wall.

## How the review works

In the workshop shot, the wheel’s shadow can look perfect at both ends of the move and disappear behind the tool rack halfway through. Realistic helps the agent [check that sightline](skills/realistic/references/blender/staging.md#test-a-moving-camera) before rendering the film.

1. **Frame the shot.** Use a reference to set the scale, camera and light. Choose a visible detail that will show whether the effect works.
2. **Check the image.** For a still, review one finished picture. For a film, check two or three fixed frames. For a walkthrough, [capture the view](skills/realistic/references/three/browser-check.md) as the camera moves.
3. **Get a blind review.** Each round, one fresh reviewer sees only the images and a [neutral question](skills/realistic/references/review/review-log.md#get-the-neutral-question). The reviewer describes the visible evidence before giving a verdict. For each inconsistency, they explain where it occurs, how to fix it and what to check afterward.
4. **Check the repair.** [Keep the strongest version](skills/realistic/references/review/repairs.md#keep-the-strongest-version). Compare the fault and one detail you want to keep. Repeat on the same views until the set passes or [you approve it](skills/realistic/references/review/blind-review.md#ask-for-human-review). For films, render the full sequence once, then check motion, sound and encoding.

**Would this look like a photograph taken there?** The reviewer accepts the scene’s premise, however unusual. They judge the whole frame, the weakest detail on the main subject and a separate revealing area. Each concern needs visible evidence at that location. A picture can obey the laws of physics and still look like a game. If that impression persists anywhere, the picture fails. Unresolved doubt leaves the review pending. Confidence never decides the result.

The optional [review helper](skills/realistic/references/review/review-log.md) uses Python to verify the anonymous pictures and check the reviewer’s report. It blocks approval if a view lacks evidence or the verdict conflicts with a finding. Films and walkthroughs also need a continuity check.

## What the agent can check

A glass sculpture hangs above a staircase. How high is it, does it clear the rail, and will a lighting change erase its outline? The agent can answer each question from different evidence.

- [Reconstruct landmarks](skills/realistic/references/scene/reconstruction.md) from calibrated views and check the result from a third angle.
- [Measure the gap](skills/realistic/references/scene/geometry-check.md) between the sculpture and the rail in the actual scene.
- [Compare light and color](skills/realistic/references/scene/art-direction.md) where the glass meets the background.
- [Check a revision](skills/realistic/references/scene/progress.md) for unintended changes to a detail you liked.

These checks work with Blender, Three.js, Godot and Unreal Engine. The agent chooses the checks relevant to your scene.

## Renderer guides

| Renderer | Tools in the skill |
| --- | --- |
| [Blender](skills/realistic/references/blender/blender-kit.md) | Cycles scenes, camera moves, materials and [indirect light export](skills/realistic/references/blender/bake-indirect.md) |
| [Three.js](skills/realistic/references/three/hybrid.md) | Multi-bounce lighting for static sets, local probes, reflections and browser capture |
| [Godot 4](skills/realistic/references/godot/guide.md) | GDScript camera and lighting setup, surface controls and repeatable viewport captures |
| [Unreal Engine 5](skills/realistic/references/unreal/guide.md) | Editor Python camera staging, visibility and material checks, and a native capture procedure |

The [site importer](skills/realistic/references/scene/geography.md) and [adaptive camera](skills/realistic/references/camera/adaptation.md) target Blender and Three.js. The [image checks](skills/realistic/references/scene/validation.md) can use captures from any renderer. See the individual guides for requirements and test coverage.

## Tools and setup

The [shared schemas](skills/realistic/references/scene/schemas.md) describe camera tracks, daylight and PBR materials, object bounds and geometry checks across all four engines. Blender and Three.js can play camera moves. Godot and Unreal can sample an exact frame.

<details>
<summary><strong>TypeScript and schema validation</strong></summary>

Use the [Three.js helpers](skills/realistic/references/three/three-kit.md#typescript) directly in JavaScript. In TypeScript projects, copy the matching `.d.mts` file alongside each `.mjs` module. Both use the project's Three.js installation. No build step is needed to use the skill.

To change a helper in a repository checkout, edit the [TypeScript source](src/), then rebuild and test with Node.js 18+.

```sh
npm ci --ignore-scripts
npm run build
npm test
```

Check a JSON file from the repository root with `npm run validate -- camera-track shot.json`. The other schema names are `scene-look`, `scene-bounds` and `geometry-checks`. The [Python tools](skills/realistic/references/scene/schemas.md) check values against the scene, including relationships that JSON Schema alone cannot verify.

</details>
<details>
<summary><strong>Lighting, materials and camera tools</strong></summary>

| Task | What the agent can use |
| --- | --- |
| Light a Blender scene | [Sun, sky and window lights](skills/realistic/references/blender/blender-kit.md), [aimed fixtures, IES profiles and HDRI lighting](skills/realistic/references/blender/luminaires.md) |
| Use supplied PBR textures | Connect color, packed roughness and metalness, and relief maps in [Blender](skills/realistic/references/blender/pbr-maps.md) or [Three.js](skills/realistic/references/three/pbr-maps.md) |
| Build a Three.js world | [Light rigs, contact shading and weathering](skills/realistic/references/three/three-kit.md), [puddle reflections](skills/realistic/references/three/puddles.md), [one diffuse bounce between two planes](skills/realistic/references/three/bounce.md), [walking controls](skills/realistic/references/three/walk.md) and [framing checks](skills/realistic/references/three/framing.md) |
| Match framing across engines | [One camera track](skills/realistic/references/camera/director.md) with repeatable framing and a [check for sudden changes in screen velocity](skills/realistic/references/camera/motion.md#find-a-jolt-between-keys) using `--max-accel-px` |
| Check a revision | [Capture real browser views](skills/realistic/references/three/browser-check.md) and [compare anonymized frames](skills/realistic/references/review/regression.md) |

[Reproduce four visual tests](tests/visual/) to see what the lighting and surface tools change at fixed camera positions. These tests are separate from the gallery.

</details>
<details>
<summary><strong>Project layout</strong></summary>

The agent follows an existing project’s structure. For a new scene the [project helper](skills/realistic/scripts/project.py) adds any missing folders without replacing work. From a clone, run `python3 skills/realistic/scripts/project.py my-scene`.

```text
my-scene/
  source/         Editable scenes and code
  assets/         Inputs and credits
  previews/       Intermediate pictures
  reviews/        Private review packets and findings
  deliverables/   Packed scenes, finished media or a site build
```

</details>
<details>
<summary><strong>Build a small Blender scene</strong></summary>

The [window light example](skills/realistic/references/blender/starter.md) builds an editable Blender set from local scripts. A sprig casts its shadow on limewashed plaster. A ceramic vase catches the same sun in its fluted glaze. Remove the subject with `--empty` to light your own object.

From a clone of this repository, build the scene and check the light without rendering a picture.

```sh
blender -b --factory-startup --python-exit-code 1 -P skills/realistic/scripts/starter.py -- --output window.blend
blender -b window.blend --disable-autoexec --python-exit-code 2 -P skills/realistic/scripts/blocking.py -- --subject '^Vase' --light 'Afternoon sun'
```

Open `window.blend` or try the [optional 594 × 396 framing preview](skills/realistic/references/blender/starter.md#optional-framing-preview) before spending time on a finished photograph. If you used the installer, replace `skills/realistic` with the installed skill directory.

</details>
<details>
<summary><strong>Requirements and compatibility</strong></summary>

- A coding agent that supports skills. Blind review requires independent sub-agents with image input. Visual judgments can vary.
- Blender 4+ with Cycles and AgX for the included set. The [interactive workflow](skills/realistic/references/workflow/interactive.md) also works with an existing browser renderer.
- The optional Three.js helpers use the project’s Three.js installation. Browser checks require Chromium, Playwright and Pillow. The offline JavaScript tests use Node.js 18+ and the Three.js version pinned in the repository.
- Python 3.9+ for the standalone helpers. Image and media checks use FFmpeg and ffprobe. The install command installs the skill only.

Use the engine and graphics backend supported by your machine. The [setup guide](skills/realistic/SKILL.md#keep-each-project-together) covers POSIX shells and PowerShell. The [portability tests](https://github.com/Haoming9527/realistic/actions/workflows/portability.yml) check the package and standalone helpers on Windows, macOS and Linux.

</details>
<details>
<summary><strong>Run the checks</strong></summary>

From a clone, [inspect Blender](skills/realistic/references/blender/preflight.md) for available Python packages, denoising support and shader inputs. Then run the installed examples test. It checks whether a post hides a shadow between two clear frames and whether the material examples produce editable nodes and masks.

```sh
blender -b --factory-startup --disable-autoexec -t 1 --python-exit-code 2 -P skills/realistic/scripts/preflight.py -- --sockets
python3 -m unittest discover -s tests -p test_skill.py -v
```

These checks verify specific behavior. Only the independent review judges the finished picture. Results depend on the agent, scene, assets and time available.

From the repository root, install test dependencies once with `npm ci --ignore-scripts`. Then run the offline tests with `python3 -m unittest discover -s tests`. Check the summary for skipped tests if Blender or FFmpeg is missing.

</details>

## Deploy the website

Publish [`web/`](web/) as a static directory at any root or subpath. No build is required. To preview it locally, run `python3 -m http.server 8000 --directory web` and open [localhost:8000](http://localhost:8000/).

GitHub Pages deploys this directory automatically. For a different domain, update the social preview URL (`og:image`) in `web/index.html`.

## Star history

<a href="https://www.star-history.com/#Haoming9527/realistic&amp;Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=Haoming9527/realistic&amp;type=Date&amp;theme=dark">
    <img alt="GitHub stars over time for Realistic" src="https://api.star-history.com/svg?repos=Haoming9527/realistic&amp;type=Date" width="100%">
  </picture>
</a>

---

[Skill instructions](skills/realistic/SKILL.md) · [Photographs](skills/realistic/references/workflow/photograph.md) · [Films](skills/realistic/references/workflow/film.md) · [Blind review](skills/realistic/references/review/blind-review.md) · [Tool guide](skills/realistic/references/tools.md) · [MIT License](LICENSE) · [Licensing and credits](NOTICES.md)
