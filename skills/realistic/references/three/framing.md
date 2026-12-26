# Keep every requested subject in frame

Before drawing a Three.js view, name every required object, including secondary subjects and parts that extend beyond the main shape. Use a group for an assembly. Check each requested pose at its actual aspect ratio. For a deliberately cropped view, test only the parts that need to remain whole.

Copy [framing.mjs](../../scripts/three/framing.mjs) into the project. This example uses an existing Three.js namespace, a perspective camera and two scene objects. Set the pose and lens first. Supply your viewport dimensions, required objects and margin.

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

Pick a few points along the connection the viewer needs to see. For example, a post can hide a cable wound around it even when both objects fit in frame. Here the cable is a tube built from `path` with a 1 cm radius at unit scale. Sample its centerline in the mesh's local coordinates and allow just over one radius in world units for the nearest facing surface.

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

The first surface hit must belong to the specified mesh and fall within tolerance of the point. `other mesh` identifies a different first hit by name or UUID. `wrong surface` can mean another turn of the same cable is in front. If the view is adjustable, try a sideways camera move and recheck. For thin fittings, sample an exposed surface near the join with a smaller tolerance.

This tests sightlines through opaque mesh geometry. It cannot prove physical contact or judge legibility. Confirm the result, including any transparency and shader displacement, in the [browser](browser-check.md).

## Check a missing shadow

Choose a world point on a visible receiving surface inside the expected shadow. Use a directional light and a caster mesh or group. Pass the renderer to check its shadow map switch too.

```js
import { inspectShadow } from './framing.mjs';
const check = inspectShadow(THREE, camera, scene, {
  light: sun, receiver: floor, point: new THREE.Vector3(0, 0, 0), caster: railing, renderer
});
if (!check.ok) console.warn(check.warnings, check.mask);
```

The light ray checks caster geometry, shadow flags and shadow camera coverage. The camera ray names a possible mask such as a reflection plane. Temporarily hide that mesh to confirm. This assumes opaque geometry in metres and flags unlit basic receivers. Verify transparency, custom shaders, shadow bias and map resolution in the browser.

## Measure what survives occlusion

Use the actual scene and camera before spending time on finishes. Name the meshes or groups that must be visible in this shot. The example checks a subject, its support and the view outside. This runs in Node when scene construction is separate from DOM and WebGL setup.

```js
import { visibleCoverage } from './framing.mjs';
const result = visibleCoverage(THREE, camera, scene, { subject, support, exterior }, {
  columns: 32, rows: 18, through: [clearPane]
});
console.log(result.counts, result.samples, result.background, result.other);
```

Remove `through` unless you have a clear pane. Each count measures first hits on the named mesh or group. A mesh can belong to multiple named groups. Unlabelled geometry counts as `other` and rays missing geometry count as `background`. A backdrop can register as unlabelled geometry.

Compare permitted layouts with the same grid. If an important feature gets few hits, identify the obstruction and reopen the view. A small but distinct object can be enough. Avoid maximizing area. Scale the grid to the aspect ratio. Thin parts can fall between rays, so use [exact points](#check-the-visible-connection) for a small fitting. This opaque mesh estimate ignores shader displacement, transparency, lines and post effects. Inspect the actual output.

## Place a reflection

Choose a point on the visible surface of the subject in world coordinates. Predict where its mirror image must appear on a plane. For a flat floor at y = 0 use the following.

```js
import { reflectionPoint } from './framing.mjs';
const floorPlane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
const { point, inFrame } = reflectionPoint(THREE, camera, featureWorld, floorPlane);
console.log(point, inFrame);
```

The perspective camera and feature must lie on the same side of the plane. Check that the hit falls inside the actual reflective patch, both paths are clear and the highlight survives surface roughness. The calculation only tests projection on an infinite plane. For a moving camera, sample the route before placing the patch.
