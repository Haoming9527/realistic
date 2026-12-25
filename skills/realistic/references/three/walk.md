# Walk a level surface

For a new Three.js walkthrough on a flat floor, copy [walk.mjs](../../scripts/three/walk.mjs) into the project. Use one metre per unit and an upright camera with no parent. Keep an existing controller for stairs, sloping terrain, physics, XR or custom navigation.

Start from the authored view, after positioning the camera and calling `lookAt`. For the example the floor is a 6 × 10 metre rectangle centered at the origin. A round post at (1, −2) has a 15 cm radius. Replace these bounds and obstacles with the same dimensions used to build the rendered geometry.

```js
import { walk } from './walk.mjs';

camera.position.set(0, 1.58, 3);
camera.lookAt(0, 1.55, 0);
const controls = walk(camera, renderer.domElement, {
  allow(x, z, r) {
    return Math.abs(x) <= 3 - r && Math.abs(z) <= 5 - r &&
      Math.hypot(x - 1, z + 2) >= r + 0.15;
  }
});
let last;
renderer.setAnimationLoop(ms => {
  const travel = controls.update((ms - (last ?? ms)) / 1000);
  last = ms;
  // Advance footsteps by travel in metres, including zero at a wall.
  renderer.render(scene, camera);
});
```

Use WASD to walk, drag or use the arrow keys to look, and press R to reset. On touch screens use the leftmost 42% to walk and the rest to look around. Use `controls.setEnabled(false)` during a guided shot and `controls.dispose()` before replacing the canvas. No camera sway is applied.

[Check the route](browser-check.md) from the start and after a forward step. Test a diagonal approach to a wall, release the controls and reset. A visible gap must stay navigable if it is wider than the body. Use a physics sweep for thin, moving or irregular barriers.
