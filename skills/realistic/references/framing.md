# Keep every requested subject in frame

Before drawing a Three.js view, name every required object, including secondary subjects and parts that extend beyond the main shape. Use a group for an assembly. Check each requested pose at its actual aspect ratio. For a deliberately cropped view, test only the parts that need to remain whole.

Copy [framing.mjs](../scripts/three/framing.mjs) into the project. This example uses an existing Three.js namespace, a perspective camera and two scene objects. Set the pose and lens first.

```js
import { frameSubjects } from './framing.mjs';
const width = 1280, height = 720;
camera.aspect = width / height;
const framing = frameSubjects(THREE, camera, { main, secondary }, {
  width, height, margin: 24
});
for (const [name, part] of Object.entries(framing)) {
  if (!part.fits) console.warn(name, part.warnings, part.bounds);
}
```

Bounds are left, top, right and bottom in pixels measured from the top left. Values can extend past the viewport. The margin is a minimum inset on every side. A depth cut, offscreen placement, crop or margin violation sets `fits` to false. Missing or hidden objects and objects entirely outside the depth range have null bounds.

When an edge clips, first try shifting the camera or reducing the push-in. If the camera is locked, adjust only permitted staging. Recheck after every change and at narrow display sizes. For a moving shot, [seek the camera](director.md) and check each sample without rendering.

The helper projects a conservative world-axis box after clipping to the camera’s depth range. Rotated and widely spaced parts can trigger false alarms. Check smaller groups separately. Refresh geometry or instance bounds after edits. Occlusion, transparent materials, shader displacement and readability still require [browser inspection](browser-check.md).
