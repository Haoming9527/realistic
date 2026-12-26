# Recover geometry from photos

With calibrated views, use [reconstruct.py](../../scripts/reconstruct.py) to locate static landmarks in metres. Start with the structure that controls depth, such as corners of a machine housing or a ledge against a cliff. Recover supports and openings before adding trim, reflections or wear. A moving highlight or a contour that slides across a curved object cannot identify a fixed point.

## Establish scale

Use measured camera positions, orientations and effective horizontal field of view. Reserve an independent view or measured distance to catch scale errors. Keep existing cameras locked. An uncalibrated photograph alone cannot establish absolute depth. Without reliable poses, match [framing and silhouette ratios](reference.md#match-a-prop-from-two-views), label inferred geometry and leave it editable.

Use a local right-handed frame with Z up. Enter square-pixel, centred, undistorted pinhole views with the actual crop size. `target` is any point on the optical axis ahead of `eye`. Set the optional `up` vector for roll or overhead shots. Use the effective horizontal sensor width after cropping. Given horizontal FOV, set `lens_mm = sensor_width_mm / (2 * tan(FOV / 2))` with FOV in radians. Rectify distortion and lens shift first or use native camera rays. Do not mix projections.

## Recover and cross-check

Record the calibrated views and visible landmarks from your photographs. Use [screen fractions](reference.md#measure-framing-error) from the top left. Omit hidden points. The example combines a point on a surveyed plane with a joint visible from two camera positions. A third view checks both.

```json
{
  "views": {
    "front": {
      "size": [1000,500], "sensor_width_mm": 36, "lens_mm": 36,
      "eye": [0,0,1], "target": [0,1,1],
      "anchors": {"foot": [0.5,0.9], "joint": [0.5,0.3]}
    },
    "right": {
      "size": [1000,500], "sensor_width_mm": 36, "lens_mm": 36,
      "eye": [1,0,1], "target": [1,1,1],
      "anchors": {"joint": [0.3,0.3]}
    },
    "check": {
      "size": [500,250], "sensor_width_mm": 36, "lens_mm": 36,
      "eye": [-1,0,1], "target": [-1,1,1], "check_only": true,
      "anchors": {"foot": [0.7,0.9], "joint": [0.7,0.3]}
    }
  },
  "planes": {"foot": {"point": [0,0,0], "normal": [0,0,1]}}
}
```

Set `OBSERVATIONS` to the measured JSON file and `MAX_ERROR_PX` to the allowed reprojection error in each view’s pixels.

```sh
python3 "$R/scripts/reconstruct.py" "$OBSERVATIONS" --max-error-px "$MAX_ERROR_PX"
```

The example returns `foot = [0,5,0]` and `joint = [0,5,1.5]` in `anchors`. Use the accepted points from your own measurements in a [camera track](../camera/motion.md#measure-framing-without-rendering). A known plane needs only one view. The helper intersects the steepest available ray with the plane. Otherwise it chooses two rays with the strongest crossing angle from distinct camera positions and takes the midpoint of their closest approach. It reprojects into every observation. A `check_only` camera never participates in fitting.

- Check `fit_views`, `angle_deg` and the stereo `ray_gap_m`. The angle is the acute crossing angle between lines or between a ray and a plane. Weak angles amplify marking errors. Use a wider baseline or less grazing view. Set `--min-angle-deg` to adjust the default 2-degree minimum.
- `one_px_shift_m` reports the largest position change from perturbing one selected mark by one pixel horizontally or vertically in either direction. Compare that scale with the feature being built. This measures sensitivity with fixed calibration. It cannot bound systematic errors. A singular or backwards perturbation fails the anchor.
- Inspect `reprojection` for disagreement in each view's own pixels. Check feature identity, crop and calibration before moving geometry. A ray intersecting a plane always fits its own source view. Verify that plane independently. Exit 1 flags unresolved landmarks, exit 2 indicates bad input. Only accepted landmarks enter `anchors`.

## Rebuild in layers

Place editable markers first. To export accepted `native.positions` alongside the canonical `anchors`, append `--engine blender`, `--engine threejs`, `--engine godot` or `--engine unreal` to the command. For a metre-scale Blender scene the tool uses `(x,y,z)`. In Three.js and Godot with one unit per metre it uses `(x,z,-y)`. For native Unreal centimetres it emits `100 * (y,x,z)` componentwise. The [Unreal shot helper](../unreal/guide.md#frame-a-native-preview) takes UE metres and handles scaling itself. Transform the camera and geometry consistently, then verify one known marker using the engine's own projection.

Build primary volume, support contacts and openings, then test their projected edges before modeling details. Check reverse views numerically for missing backs and impossible depths. Leave hidden construction documented as inferred. Compare finished views to the photos separately from [blind review](../review/blind-review.md). Stay within the existing preview budget.
