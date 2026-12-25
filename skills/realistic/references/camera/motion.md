# Borrow movement from a reference

For a new sequence, describe where attention starts, what redirects it and where it lands. Try two ideas in words before building. The sound of a departing train might draw the eye past a post, or the post might briefly hide the train and reveal an empty platform. For an existing composition, preserve its move.

Watch the first interruption of a sight line, the largest change of scale and the moment a move settles. Record times, eye height relative to known objects, what moves against what, the direction of focus and any sound crossing the cut. Separate subject motion from camera motion. A zoom scales the picture. A dolly changes what the viewer can see behind an obstruction.

Save each useful move as a short editable recipe with a descriptive name such as `pass-platform-post`. Store start and end transforms, lens and sensor, speed or easing, world target, shutter, lead-in, lead-out and a visual check. Keep focus, subject and camera curves separately editable on the same clock. Reuse the measured relationships with new geometry. Keep private reference files out of the library.

## Three useful moves

**Pass a foreground edge.** Set a distant landmark and a nearer doorway, trunk or pillar. Track the landmark with a small lateral offset. For pure sideways travel Δx at fixed aim direction, a point at depth Z shifts by −focal_length_in_pixels × Δx / Z pixels. Subtract the shifts at the two depths to estimate the reveal. Check the closest approach as well as the endpoints.

**Follow a moving subject.** Record the speed on the ground first. Preserve the visible contact and vary the camera's speed relative to the subject so the distance changes deliberately. Allow the near edge to drift faster than the skyline. Lock the root trajectory before adding arm swing, head turns, clothing or secondary motion. Check planted feet or loaded blades at subframes, including the shutter interval.

**Lift over a railing.** Start at a known eye height with a near parapet. Animate height and forward travel together, passing a specific rail height on a chosen beat. Aim at a landmark with enough headroom. Check the near occluder's silhouette through the lift and ensure it cannot intersect the camera. Keep the horizon stable as the aim changes.

## Measure framing without rendering

Export evaluated camera poses and named landmarks in metres. Save this example as `walk.json`. Use right-handed coordinates with Z up by default. Supply each pose's `up` vector for roll or a different axis. The centered pinhole model assumes square pixels and the effective **horizontal** sensor width after cropping. For shifted, distorted or anamorphic optics use the renderer's own projection.

```json
{
  "size": [1000, 500], "sensor_width_mm": 36,
  "anchors": {"post": [0, 2, 1.6], "spire": [0, 20, 1.6]},
  "frames": [
    {"frame": 1, "eye": [0, 0, 1.6], "target": [0, 10, 1.6], "lens_mm": 36},
    {"frame": 2, "eye": [0.02, 0, 1.6], "target": [0.02, 10, 1.6], "lens_mm": 36},
    {"frame": 3, "eye": [0.04, 0, 1.6], "target": [0.04, 10, 1.6], "lens_mm": 36},
    {"frame": 4, "eye": [0.4, 0, 1.6], "target": [0.4, 10, 1.6], "lens_mm": 36, "cut": true}
  ]
}
```

Run `python3 "$R/scripts/projection.py" walk.json --max-step-px 10` from the project folder containing `walk.json`. Coordinates start at the top left, increasing right and down. The post moves 10 px left and the spire 1 px left on frame 2. The cut starts a new shot and resets travel. Override individual `anchors` inside a frame for moving subjects. A missing point can be marked `null`.

For a locked edit, add `--baseline original.json --max-drift-px 1` with the original input at matching size, frames and cuts. Sparse keys give average displacement per frame between samples. Step and acceleration limits require every frame within each shot. Exit 1 flags missing or unprojectable points and exceeded limits. Exit 2 means invalid input. Offscreen points retain coordinates. The [helper](../../scripts/projection.py) cannot detect occlusion or assess appearance.

## Find a jolt between keys

Run `python3 "$R/scripts/projection.py" walk.json --max-step-px 10 --max-accel-px 2`. The post moves 10 px left twice, so its acceleration at frame 2 is zero. Try returning both the eye and target to their frame 1 positions on frame 3. Each step is still 10 px, but the reversal changes screen velocity from −10 to +10 px/frame. The acceleration is 20 px/frame².

Read `first_accel_issue` for the anchor, three frames and incoming and outgoing velocities. Inspect the middle frame first. If several fixed landmarks lurch together, check the camera keys and lens. If only the moving subject stops and restarts, check its pose interpolation or cache rate. Preserve intended turns and holds. Set limits from the intended move at delivery resolution and frame rate.

Each `accel_px_per_frame2` is the magnitude of the change between two consecutive 2D steps, recorded on their shared frame. A cut, gap or unprojectable point breaks the measurement. A shot shorter than three frames has no acceleration sample.

## Inspect at the actual clock

Before a stills-only review, inspect curves and the positions of contact points numerically. Ensure the scene, simulation cache, nested clips and camera evaluate at the output frame rate. An element can update at a slower rate while the camera masks the stutter. Avoid rendering an extra motion test under a stills-only constraint.

After encoding, watch once for the journey and once for the timing. Record the first frame or timestamp of each hesitation, direction reversal, sliding contact or missed sound cue. Make each note testable. “At frame 84 the post clears the door three frames after the latch clicks” identifies both tracks to check. Scrub the neighbors. If one element holds while the view changes, use the local [cadence check](../tools.md) on its region, then inspect the source keys. An intentional hold, static surface or cut is valid. A repeated decode timestamp and a held pose are different defects.
