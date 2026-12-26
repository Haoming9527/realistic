# Protect a successful detail during refinement

Use this optional check when a later edit might undo a result the user likes, or a slower preview needs investigation. Keep the chosen baseline intact. Work from existing evidence only. A photograph has one view per round. Use the same two or three locked frames or poses for films and walkthroughs. Never request extra renders for this check.

## Choose evidence for the current decision

- **Layout.** Check a defining gap, silhouette or contact using [landmark drift](reference.md#measure-framing-error) or [assembly measurements](geometry-check.md). Record the measured quantity in each view with units in the name.
- **Light.** If changing a key light, protect a patch outside the intended change. Choose a tight box around a detail the user wants to keep, such as a readable engraving. For a changed reflection use an existing [physical check](validation.md) instead of penalizing moving pixels.
- **Finish.** Compare the same views with an earlier accepted version at matched settings. Inspect any lost detail at delivery scale. If the brief changes, choose a new baseline for that direction.

## Compare two rounds

Save a private JSON record beside each round's images. These fictional values illustrate a format. Supply actual measurements and omit unavailable fields.

```json
{
  "settings": {"engine": "Cycles", "size": [1280, 720], "samples": 16, "device": "GPU-A"},
  "resources": {"capture_s": 12.8, "peak_mib": 740},
  "views": {
    "close": {
      "camera": "rig-v2-frame-48",
      "image": "close.png",
      "regions": {"engraving": {"box": [0.2, 0.4, 0.1, 0.05]}},
      "measurements": {"edge_contrast": 42}
    }
  }
}
```

For the current record, update measurements, settings and paths honestly. Keep matching view names. Change the camera identifier if the lens, crop, transform or frame changes. Record all relevant controls under `settings`, including exposure, device, display transform, seed, capture method and warmup where applicable. Additional settings are compared exactly. The tool relies on these declarations.

Set `BASELINE` and `CURRENT` to the corresponding record paths.

```sh
python3 "$R/scripts/progress.py" "$BASELINE" "$CURRENT"
```

- `resources` holds nonnegative measurements for the same work, such as elapsed render time or peak memory reported by Blender. For Three.js, Godot or Unreal use available profiler readings from the same route and device, such as median frame time or draw calls. Compare like units and sampling intervals. Leave out any estimated savings.
- `measurements` holds named numeric observations specific to each view. Image paths are optional for numeric checks. For protected regions, give each view its own existing image relative to its record. Supply `regions` in the baseline. Use fractional `[left, top, width, height]` from the upper left. FFmpeg reads display-ready PNGs. RGB PPM files need only Python.
- Read `incomparable` first. Changed settings suppress all deltas. Missing views, shifted cameras or mismatched image sizes suppress run-wide resource comparisons. Comparable views remain available. Missing metrics stay unknown.
- `delta` means current minus baseline. `rgb_mae` measures mean absolute per-channel change in displayed RGB on a 0–255 scale. Check the pictures for causes such as noise or movement. An unchanged region can still look artificial.

Only if the user specifies a tolerance, add it to the baseline. For example, alongside `measurements`, add `"tolerances": {"edge_contrast": {"drop": 3}}`. Alongside `resources`, use `"tolerances": {"capture_s": {"rise": 2}}`. A region may include `"max_rgb_mae": 4` beside `box`. Only a change exceeding the specified allowance sets `inspect` to true. The report never approves, rejects or alters a scene. Keep it separate from [independent review](../review/blind-review.md).
