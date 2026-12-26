# Break up a floor reflection

For shallow puddles on a level surface, keep the lit, opaque base with `receiveShadow` enabled. Fit one horizontal [puddle overlay](../../scripts/three/puddles.mjs) just above the wet area. The example assumes an 8 × 6 m floor. Use the Three.js WebGL Reflector addon from the same release as the renderer.

```js
import * as THREE from 'three';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { puddles } from './puddles.mjs';

// Existing floor at y = 0, centred on the origin. Dimensions in metres.
const water = puddles(new Reflector(new THREE.PlaneGeometry(8, 6), {
  color: 0xffffff, textureWidth: 512, textureHeight: 512, multisample: 0
}), { size: 1.5, coverage: 0.5, feather: 0.08, strength: 0.32, seed: 7 });
water.rotation.x = -Math.PI / 2;
water.position.y = 0.001;
scene.add(water);
```

The XZ pattern stays fixed in world space. Set `size` to the broad patch scale in metres and `seed` to shift the pattern. Coverage runs from dry (0) to fully wet (1) and controls a threshold, not an exact area. Feather (0 to 0.5, excluding zero) softens and blurs puddle edges. Strength (0 to 1) limits opacity at grazing angles. Compare with the overlay hidden. If contact shadows or highlights disappear, reduce strength.

A Reflector costs an extra view of the scene. Use one per plane, limit its extent to plausible low ground and dispose of it and its geometry at teardown. This approximation assumes a flat floor and does not simulate drainage.
