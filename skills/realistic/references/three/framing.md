# Keep every requested subject in frame

Before drawing a Three.js view, name every required object, including secondary subjects and parts that extend beyond the main shape. Use a group for an assembly. Check each requested pose at its actual aspect ratio. For a deliberately cropped view, test only the parts that need to remain whole.

Copy [framing.mjs](../../scripts/three/framing.mjs) into the project. This example uses an existing Three.js namespace, a perspective camera and two scene objects. Set the pose and lens first.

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

When an edge clips, first try shifting the camera or reducing the push-in. If the camera is locked, adjust only permitted staging. Recheck after every change and at narrow display sizes. For a moving shot, [seek the camera](../camera/director.md) and check each sample without rendering.

The helper projects a conservative world-axis box after clipping to the camera’s depth range. Rotated and widely spaced parts can trigger false alarms. Check smaller groups separately. Refresh geometry or instance bounds after edits.

## Check the visible connection

Both objects can fit while a post hides the line wound around it. Pick a few points on the bend that the viewer should see. For a tube built from `path` with a 1 cm radius at unit scale, sample its centerline in the mesh's local coordinates. Allow just over one radius in world units for the nearest facing surface. Replace the sample fractions with positions on your bend.

```js
import { inspectJoints } from './framing.mjs';
const joints = inspectJoints(THREE, camera, scene, {
  entry: { mesh: cable, point: path.getPointAt(0.42), tolerance: 0.012 },
  turn:  { mesh: cable, point: path.getPointAt(0.50), tolerance: 0.012 },
  exit:  { mesh: cable, point: path.getPointAt(0.58), tolerance: 0.012 }
});
for (const [name, check] of Object.entries(joints)) {
  if (!check.visible) console.warn(name, check.reason, check.hit);
}
```

The first surface hit must belong to the specified mesh and fall within tolerance of the point. `other mesh` identifies a different first hit by name or UUID. `wrong surface` can mean another turn of the same cable is in front. Try a sideways camera move or adjust the route and recheck. For thin fittings, sample an exposed surface near the join with a smaller tolerance.

This tests sightlines through opaque mesh geometry. It cannot prove physical contact or judge legibility. Confirm the result, including any transparency and shader displacement, in the [browser](browser-check.md).
