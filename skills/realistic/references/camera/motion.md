# Read movement from the shot

For an existing edit, preserve the move and its timing. For new work, decide where attention starts, what redirects it and where it lands. Use a fixed camera if motion adds nothing to the brief.

Watch for a change of scale, an interruption of a sight line or the instant the motion settles. Separate camera movement, lens changes and subject movement. A zoom changes image scale. Translating the camera changes the view around obstructions. Keep focus, subject and camera curves independently editable on the project clock.

## Choose measurements that fit the move

- **Translation.** For sideways travel Δx at fixed aim direction, a point at depth Z shifts by approximately −focal_length_in_pixels × Δx / Z pixels. Compare shifts at different depths to predict parallax.
- **Tracking.** Compare the subject’s screen position with its intended path. Check contact in the support’s coordinates only during planted intervals. Check relative motion for free, suspended or sliding subjects.
- **Rotation or lens change.** Measure drift at the aim point and edges. Follow projected size, horizon and focus through the change. A fixed aim point can hide excessive edge speed.
- **Visibility change.** Follow the actual silhouette and the closest approach between keys, including the shutter interval. Measure when the intended feature becomes visible.

## Measure framing without rendering

Export the evaluated [camera track](../../schemas/camera-track.schema.json) and at least one landmark that matters to the shot. Use the project’s own landmark IDs. Match delivery dimensions, the effective horizontal sensor width after cropping and the actual lens. Positions use metres. Choose right-handed coordinates with Z up or supply an explicit `up` vector. For shifted, distorted, non-square-pixel or anamorphic imagery, use the renderer’s own projection.

Set `TRACK` to the exported file. For a new path, [sample its keys](rail.md) first.

```sh
python3 "$R/scripts/projection.py" "$TRACK"
```

Coordinates start at the top left and increase right and down. Declare anchors once and override moving positions in each frame. Use `null` for a missing observation. A cut resets travel. Offscreen points retain coordinates. Check visibility separately in the actual scene.

For a locked edit, pass the original track to `--baseline` with matching sizes, frames and cuts. Derive `--max-drift-px` from the allowed framing error at delivery size. Exit 1 flags missing or unprojectable points and exceeded limits. Exit 2 means invalid input.

## Find a jolt between keys

Sample every frame within each shot. Set `--max-step-px` and `--max-accel-px` from the intended pace, frame rate and output size. Look for changes in direction as well as speed. Equal steps in opposite directions can reveal a jolt even when each step alone looks reasonable.

Read `first_accel_issue` for the anchor, three frames and incoming and outgoing velocities. Inspect the middle frame first. If several fixed landmarks lurch together, check the camera keys and lens. If only one subject stutters, check its pose interpolation or cache rate. Preserve intended turns and holds.

`accel_px_per_frame2` is the magnitude of the difference between consecutive 2D steps. A cut, gap or unprojectable point breaks the measurement. Fewer than three consecutive frames give no acceleration sample.

## Inspect at the actual clock

Before review, compare curves and any contact points numerically. Verify that the scene, simulation caches, nested clips and camera evaluate at the intended times. Respect the stills-only render limit.

After encoding, check playback at speed. Locate the first unexpected change, compare neighboring timestamps and inspect the corresponding source keys. Use the [cadence check](../tools.md#locate-held-images) on a suspect region of an existing encode. Distinguish an authored hold from a duplicated frame or a repeated timestamp.
