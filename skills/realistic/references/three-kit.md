# Lighting and surfaces for Three.js

Copy [kit.mjs](../scripts/three/kit.mjs) beside the application entry point. Pass the project's existing Three.js namespace. The module needs no loader or texture downloads. It targets WebGLRenderer, standard materials, metres, Y up and UV-mapped geometry. Tested with Three.js r180.

## Start with the light path

Choose a preset by the source of the light. Set the direction from the subject **toward** the light. Match a real opening and keep the shot's brightest feature in the right place. Use one rig at a time. Save a baseline view before replacing existing lights or an HDR environment.

```js
import * as T from 'three';
import { lightScene, surface } from './kit.mjs';

// Use your scene, renderer and camera. This example makes a 6 m apron.
const rig = lightScene(T, renderer, scene, {
  look: 'overcast', radius: 6, target: [0, 1, 0], sun: [-1, 0.9, 0.3]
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

The rig generates one scene-linear HDR environment for diffuse and glossy light. Three prefilters it at first use. This is a lighting approximation. The sky cannot see local blockers, reflect nearby geometry or calculate bounce inside a room. To carry color from a fixed sunlit floor onto a shaded wall, [bake that path](bounce.md). Use a local probe for the room, a planar reflection for the floor or baked lighting for indirect shadows when those dominate. For interiors, place actual walls and openings and set `background: false` to keep the exterior view.

`radius` sets the shadow camera's half-width about `target`. Include the subject, nearby occluders and the shadow endpoint. Tighten coverage before increasing `shadowSize` (default 2048). Override `sunPower`, `skyPower`, `haze` (inverse metres) and `exposure` (linear multiplier) only against a fixed reference view. The rig sets ACES filmic tone mapping for direct display. Keep a single output transform if using post-processing. Call `rig.dispose()` before replacing it to restore the previous settings.

## Give each surface a history

Choose `stone`, `concrete`, `wood`, `iron`, `paint` (painted steel), `metal`, `brass`, `terracotta` or `glaze`. Override the dry `color` (sRGB), `metalness`, `roughness` and `bump` (metres). Color and relief are generated independently of illumination. Number pairs in `tile` repeat the surface along UV. Align wood grain to U. Fit repeats to physical size and break up identical boards with a small pool of distinct seeds.

- Set `variation` from 0 to 1 for the strength of the base pattern. Lower it when broad mottling competes with the subject.
- Set `wet` from 0 to 1 for local darkening, less relief and sharper reflections in depressions. Use `wetMask(u,v)` returning 0–1 to restrict dampness to an exposed patch.
- Set `wear` from 0 to 1. Painted steel and iron expose rough oxide. A rope rubbing the middle of a post can use `wear: 0.85, wearMask: (u,v) => Math.max(0, 1 - Math.abs(v - 0.5) * 6)`. Masks repeat with each tile. Use a single UV island for one localized mark.

Create these maps once per finish, share them across meshes and avoid rebuilding per frame. Each material uses two RGBA textures at `size: 256` by default. The second map stores bump height, roughness and metalness in RGB. Call `material.dispose()` when all users are done. It frees both textures.

Inspect a dry and damp patch in the [same walk](interactive.md). Strafe past a glancing highlight. The reflection must slide while grain and corrosion stay on the object. Check for smeared UVs, visible tiling, detached shadows and lost silhouettes before adding detail.
