# A static diffuse bounce in Three.js

Use [bounce.mjs](../../scripts/three/bounce.mjs) when a stationary, sunlit patch should cast colored light onto a shaded plane. Copy it beside your entry module. Choose the donor and receiver from your scene. The example uses terracotta paving and a pale courtyard wall. Keep dynamic direct shadows and reflections in the live renderer.

```js
import * as T from 'three';
import { bakeBounce } from './bounce.mjs';

// The +Z face of a PlaneGeometry points toward the lit side.
const donor = new T.Mesh(new T.PlaneGeometry(3, 2),
  new T.MeshStandardMaterial({color: 0x99422d}));
donor.rotation.x = -Math.PI / 2;
donor.position.z = 1.3;
const wall = new T.Mesh(new T.PlaneGeometry(4, 2),
  new T.MeshStandardMaterial({color: 0xb6b3ae}));
wall.position.y = 1;
scene.add(donor, wall);

// Use an existing directional light, e.g. rig.sun in the lighting kit.
// A light from [1, 1, -0.1] grazes the wall from behind.
const map = bakeBounce(T, {
  donor, receiver: wall, sun: rig.sun, blockers: [wall],
  size: [48, 24], samples: 12
});
wall.material.lightMap = map;
wall.material.lightMapIntensity = 1;
wall.material.needsUpdate = true;
```

- **Geometry.** Use rectangular PlaneGeometry with original UVs, transformed in world space. Orient the front normals toward one another. The donor's normal must also face the light. Give the receiver its own standard material with a free light map slot.
- **Light path.** The helper integrates the [two facing cosines and patch area](../scene/look.md) with inverse-square distance. It writes *incident irradiance* in linear half-float RGB on UV0. The renderer applies the receiver’s diffuse response. Keep any other indirect light from counting the same path twice.
- **Color.** The donor defaults to its material’s uniform color. For a mapped surface, including every material from [the kit](three-kit.md), you must pass a representative diffuse `albedo` as a hex sRGB color or a linear `THREE.Color`. This approximation ignores texture variation, glossy reflections, transparency, multiple bounces and other light sources.
- **Blockers.** Supply stationary, simple opaque meshes. Ray tests treat both faces as solid. They check the sun path at each donor sample and stop just short of each receiver texel. Include any wall that could shade the donor. The helper does not read the shadow buffer. Empty blockers assume unobstructed paths.
- **Cost.** The defaults use 32 × 32 texels and an 8 × 8 donor grid. Double `samples` near an edge and check for convergence. This quadruples the point pairs. Use small proxy boxes and keep the bake out of the animation loop. Recompute after moving either surface, changing the sun, altering the albedo or moving a blocker. Dispose the old texture when replacing it.

## Verify the cause

In a test copy, lock the camera and exposure. Change only the donor's albedo and rebake. The shaded receiver should change color while a control patch stays steady. A temporary opaque divider between the surfaces should stop that bounce in its shadow. If a bright band persists near a corner, check surface normals and overlaps and refine the grid. An unresolved contact region may require a traced bake. Use the original materials and geometry for the final bake.
