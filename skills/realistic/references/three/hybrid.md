# Bake indirect light for a small static set

Use [hybrid.mjs](../../scripts/three/hybrid.mjs) for an alcove, courtyard or room where diffuse color must travel through several surfaces. Keep direct sunlight, moving shadows and glossy reflections in the renderer. For one known patch of sunlight and one wall, [a single bounce](bounce.md) is cheaper.

## Attach a lightmap and a local probe

Copy the module beside the entry point. This example uses Three.js WebGLRenderer and standard materials. The emitter represents a luminous ceiling. The floor receives the light and bounces it onto a moving object. The actor can cross the space without lighting the static set twice.

```js
import * as T from 'three';
import { bakeHybrid, probeMaterial } from './hybrid.mjs';

const floor = new T.Mesh(new T.PlaneGeometry(4, 4),
  new T.MeshStandardMaterial({ color: 0x984437 }));
floor.rotation.x = -Math.PI / 2;
const panel = new T.Mesh(new T.PlaneGeometry(2, 2),
  new T.MeshStandardMaterial({ color: 0, emissive: 0xffead1, emissiveIntensity: 4 }));
panel.rotation.x = Math.PI / 2;
panel.position.y = 3;
scene.add(floor, panel);

const gi = bakeHybrid(T, {
  surfaces: [{mesh: floor, size: [16, 16]}, {mesh: panel}],
  probes: [-1, 0, 1].map(x => new T.Vector3(x, .5, 0)),
  bounces: 2, samples: 64, probeSamples: 512
});
floor.material.lightMap = gi.maps.get(floor);
floor.material.lightMapIntensity = 1;
floor.material.needsUpdate = true;
const sh = new T.SphericalHarmonics3();
const actor = new T.Mesh(new T.SphereGeometry(.5, 32, 16),
  probeMaterial(T, new T.MeshStandardMaterial(), sh));
scene.add(actor);
const at = new T.Vector3();
function update(seconds) {
  actor.position.set(Math.sin(seconds), .5, 0);
  gi.sample(actor.getWorldPosition(at), sh);
  // Render after updating the probe.
}
```

- Add `sun: rig.sun` for directional sunlight. Only its indirect contribution enters the bake. Emissive panels contribute directly and via diffuse paths by default. Set `includeDirectEmission: false` if a live lamp represents the panel. This removes first-hit emission from maps and probes while retaining its bounce off other surfaces.
- Set `size` on each receiving rectangular PlaneGeometry with unchanged UV0. Use separate materials for each lightmap. Any ordinary static mesh can bounce light without a map. Supply `albedo` for textured or metallic meshes and `emission` for mapped emitters as hex integers or linear THREE.Color values. Represent diffuse reflectance only. A pure metal has zero diffuse albedo.
- Orient front faces into the room. Back faces block rays. Include static occluders once, either in `surfaces` or as unlit meshes in `blockers: [partition]`. Use simple opaque proxies for glass frames, stairs or dense sets. No transparency, deforming objects, specular paths or sky in the bake. The dynamic subject cannot block baked light.
- Place probes in open air along the subject's route. The sampler combines visible probes by inverse distance squared. It returns black without a visible probe. Add samples near abrupt visibility changes, such as both sides of a doorway, and check the return crossing. Each moving subject needs its own harmonics and material. The shader hook targets standard WebGL materials on Three.js r180. Check shader compilation after upgrades.
- Start with 16 × 16 maps and a few probes. Work scales with texels × samples plus probes × probeSamples, multiplied by path depth and intersection cost. Increase samples before resolution for noisy or banded gradients. This synchronous CPU helper is for small sets. Bake outside the frame loop. Rebuild after changing geometry, reflectance, emission or sun. Detach old maps, call `gi.dispose()` and dispose the cloned actor material when finished.

## Combine with a Cycles set

Use [Cycles EXRs](../blender/bake-indirect.md) on unwrapped GLB meshes. These store white diffuse radiance and require lightMapIntensity π. Maps from this module already store irradiance and use intensity 1. Assign only one map per receiver. With the standard glTF axis conversion, Blender coordinates (x, y, z) become (x, z, −y) in Three.js. Check world positions after applying node transforms.

For a moving subject in a Cycles-baked room, use the exported opaque meshes as donors, omit `size` entirely and provide `probes`. Match the virtual sun and surface reflectances. Use `includeDirectEmission: false` with live practical lights. The probe bake approximates the indirect field separately from the EXRs. It omits bounced sky, so compare a matte test object with a nearby static surface under the same direct light before relying on the match.

## Check transport

For a diagnostic bake in a test copy, lock the camera and exposure. Change the color of one lit surface and rebake. In the example, changing the floor from red to blue should tint the lower side of the sphere while direct light stays stable. A temporary partition between donor and receiver can reveal leaks. For paths that require two bounces, compare one bounce with two.

Restore the authored materials and geometry before the final bake. Check the moving subject along its route with the [browser tool](browser-check.md), especially where light or visibility changes.
