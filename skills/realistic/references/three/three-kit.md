# Lighting and surfaces for Three.js

Start with the project's renderer, camera and lighting. Copy only the module needed for the visible problem. The examples below are optional. Use the scene's own measurements, materials and controls.

## Choose a test before adding an effect

| What looks wrong | First action | Check the result |
| --- | --- | --- |
| A detail disappears in motion | At the failing pose, check [frameSubjects](framing.md) for clipping, then [visibleCoverage](framing.md#measure-what-survives-occlusion) for obstruction. For a thin feature use [inspectJoints](framing.md#check-the-visible-connection) at the actual join. | Check the first hit and the same detail in the browser. Preserve intentional crops. |
| A shadow vanishes | Run [inspectShadow](framing.md#check-a-missing-shadow) with the directional light, caster and a world point on the receiver. | Check coverage and any masking mesh before increasing map size or adding contact shade. |
| A finish looks painted on | Use [pbrMaterial](pbr-maps.md) for supplied maps or [surface](#give-each-surface-a-history) for a procedural finish. | Move sideways. Grain should stay attached while highlights travel. |
| A wet surface reflects only the sky | Use [reflectionPoint](framing.md#place-a-reflection) to check that the reflected sightline crosses the actual patch before adding a [planar pass](puddles.md). | Check the nearby subject from an offset view. Preserve ground shadows. |
| Camera sway continues against a wall | Call [response.step(linearLuminance, dt, metres)](../camera/adaptation.md#threejs) with elapsed seconds and distance walked **after** collision. For a new level floor, [walk](walk.md) returns this distance from `controls.update(dt)`. Keep existing terrain or physics controls. | Walk into a barrier. Distance should reach zero and sway should settle, even with input held. |

## Decide what can stay baked

- **One fixed sunlit plane colors another.** Pass the donor, receiver, directional sun and opaque blockers to [bakeBounce](bounce.md). Supply diffuse `albedo` for mapped donors. Both planes need their original UVs.
- **Several surfaces exchange light in a small fixed set.** Use [bakeHybrid](hybrid.md) for directional sunlight or emissive surfaces. Supply diffuse `albedo` for mapped or metallic surfaces. Request maps on rectangular planes with original UVs. For a moving subject, call `gi.sample(actor.getWorldPosition(at), sh)` before drawing with its own `probeMaterial`. Check probe visibility on both sides of a transition. Keep shadows and reflections live.
- **The set relies on spotlights, point lights or curved receivers.** Neither CPU baker traces those lamp types or writes maps for those shapes. Use the project's baker or [Cycles indirect maps](../blender/bake-indirect.md) on unwrapped static geometry if that handoff is permitted.
- **A moving source or blocker must change the bounce.** A moving probe sample still reads a fixed field. Exclude changing paths from the bake. Use the project's real-time indirect lighting if available, otherwise report the limitation. Keep both CPU bakers outside the frame loop.

To test diffuse transfer, lock exposure and camera, change only the donor's diffuse color in a test copy and recompute. Check the shaded receiver for a matching tint and protect an unrelated patch. Restore the original and rebuild the bake. For interactive WebGL2, use [browser_check.py](browser-check.md) with the same two or three poses and `--baseline` after a repair. Stay within the agreed capture budget.

## Set up the lighting kit

For a new rig or procedural finish, copy [kit.mjs](../../scripts/three/kit.mjs) beside the application entry point. Pass the project's existing Three.js namespace. The module needs no loader or texture downloads. It targets WebGLRenderer, standard materials, metres, Y up and UV-mapped geometry. Tested with Three.js r180.

### TypeScript

Use the same `.mjs` import in JavaScript and TypeScript. For typed projects copy the matching declaration next to each module, for example [kit.d.mts](../../scripts/three/kit.d.mts) beside `kit.mjs`. Keep the original names. Use the project's matching Three.js types and an ESM-aware resolver such as NodeNext or Bundler. The published helpers already contain executable JavaScript.

```ts
import { surface, type SurfaceOptions } from './kit.mjs';
import * as T from 'three';

const finish = { kind: 'brass', roughness: 0.32 } satisfies SurfaceOptions;
const material = surface(T, finish);
```

Run the project's type check before rendering. Type checking catches unknown options and malformed tuples. Check numeric ranges and actual geometry at runtime. For inputs from other engines, check the [shared schemas](../scene/schemas.md) before passing values to the scene.

## Start with the light path

Choose a preset by the source of the light. Set the direction from the subject **toward** the light. Match any openings and keep the shot's brightest feature in the right place. Use one rig at a time. Preserve locked lighting and save a baseline view before replacing existing lights or an HDR environment. The example pairs the rig with wet concrete. Use the geometry and finish the brief calls for.

```js
import * as T from 'three';
import { lightScene, surface } from './kit.mjs';

// Use your scene, renderer and camera. This example makes a 6 m apron.
const rig = lightScene(T, renderer, scene, {
  look: 'overcast', cloudCover: 1, radius: 6, target: [0, 1, 0], sun: [-1, 0.9, 0.3]
});
const paving = surface(T, {
  kind: 'concrete', color: 0x888680, tile: [3, 3],
  wet: 0.55, wear: 0.3, seed: 27
});
const floor = new T.Mesh(new T.PlaneGeometry(6, 6), paving);
floor.rotation.x = -Math.PI / 2;
floor.receiveShadow = true;
scene.add(floor);
// Set castShadow and receiveShadow on appropriate opaque subject meshes.
```

| Look | Light behavior | What to check |
| --- | --- | --- |
| morning | Warm oblique key with cooler sky fill | A cool shadow still carries material color |
| overcast | Broad grey sky with a weak directional break | A raised object still has a contact shadow |
| dusk | Low amber key against blue overhead light | The sky retains color around the brightest region |
| interior | Rectangular studio reflection with a warm key | The window highlight moves across a curved vessel |

### Match the weather

For unbroken overcast set `cloudCover: 1` on an outdoor look. A continuous grey layer softens the bright region around `sun`, reduces direct light and tints the horizon haze. At `0` the original preset is unchanged. Intermediate values blend the two lighting conditions. Explicit `sunPower` and `skyPower` still take priority. A directional light still casts a sharp shadow. Set `sunPower: 0` if no direct shadow is visible and supply separate contact shading.

With cloud cover enabled, keep the generated 1024 × 512 map visible. It supplies the same cloud pattern, direction and intensity to the background, diffuse light and reflections. A separate sky dome can hide this sky while shiny surfaces continue to reflect it. The rig resets rotations on the maps it replaces and restores them on disposal. `background: false` leaves an existing backdrop untouched.

Check how existing surfaces respond to the sky. A matte face toward the bright cloud should lift gently. A broad reflection should turn across a curved metal edge and leave the darker side readable. On damp weathered iron, keep the oxide rough and restrict the wet sheen to exposed areas with `wetMask`. If the light direction is adjustable, change `sun` and rebuild the rig so the sky moves with the light.

The rig generates one scene-linear HDR environment for diffuse and glossy light. Three prefilters it at first use. This is a lighting approximation. The sky cannot see local blockers, reflect nearby geometry or calculate bounce inside a room. To carry color from a fixed sunlit floor onto a shaded wall, [bake that path](bounce.md). Use a local probe for the room, a planar reflection for the floor or baked lighting for indirect shadows when those dominate. For interiors, place actual walls and openings and set `background: false` to keep the exterior view.

`radius` sets the shadow camera's half-width about `target`. Include the subject, nearby occluders and the shadow endpoint. Tighten coverage before increasing `shadowSize` (default 2048). Override `sunPower`, `skyPower`, `haze` (inverse metres) and `exposure` (linear multiplier) only against a fixed reference view. The rig sets ACES filmic tone mapping for direct display. Keep a single output transform if using post-processing. Call `rig.dispose()` before replacing it to restore the previous settings.

### Ground a support in diffuse light

When the sky fills a real contact with too much light, place a soft patch under each foot. Check that the geometry actually touches first.

```js
import { contactShade } from './kit.mjs';
// A 24 cm diameter post on a level floor. All dimensions are metres.
const shade = contactShade(T, {
  point: [1, 0, -2], radii: [0.12, 0.12], spread: 0.08, opacity: 0.38
});
scene.add(shade);
```

`point` is the centre of contact. Match `radii` to the footprint along X and Z. `spread` is the extra distance beyond the foot where the shade fades out. For a slope, pass the outward `normal`. The patch sits 0.25 mm above the plane. Keep it within one flat, opaque surface. It cannot follow steps, calculate occlusion or cast a directional shadow. Avoid doubling baked shading. Dispose of the geometry and material when done.

## Give each surface a history

Choose `stone`, `concrete`, `wood`, `iron`, `paint` (painted steel), `metal`, `brass`, `terracotta` or `glaze`. Override the dry `color` (sRGB), `metalness`, `roughness` and `bump` (metres). Color and relief are generated independently of illumination. Number pairs in `tile` repeat the surface along UV. Align wood grain to U. Fit repeats to physical size and break up identical boards with a small pool of distinct seeds.

- Set `variation` from 0 to 1 for the strength of the base pattern. Lower it when broad mottling competes with the subject.
- Set `wet` from 0 to 1 for local darkening, less relief and sharper reflections in depressions. Use `wetMask(u,v)` returning 0–1 to restrict dampness to an exposed patch.
- Set `wear` from 0 to 1. Painted steel and iron expose rough oxide. A rope rubbing the middle of a post can use `wear: 0.85, wearMask: (u,v) => Math.max(0, 1 - Math.abs(v - 0.5) * 6)`. Masks repeat with each tile. Use a single UV island for one localized mark.

Create these maps once per finish, share them across meshes and avoid rebuilding per frame. Each material uses two RGBA textures at `size: 256` by default. The second map stores bump height, roughness and metalness in RGB. Call `material.dispose()` when all users are done. It frees both textures.

Inspect the finish along the [actual route](../workflow/interactive.md). Compare dry and damp patches if both occur. As the view changes, reflections should slide while grain and wear stay on the object. Check for smeared UVs, visible tiling, detached shadows and lost silhouettes before adding detail.
