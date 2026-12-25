# Will a fine mark survive the shot?

Measure a short groove, painted stripe or seam on its supporting surface. Use the delivery raster and the [camera track format](../camera/motion.md). Mark the endpoints of the centerline in world metres. Save this example as `stroke.json`.

```json
{
  "size": [2000, 1000], "sensor_width_mm": 40,
  "anchors": {"start": [-0.05, 2, 0], "end": [0.05, 2, 0]},
  "frames": [
    {"frame": 0, "eye": [0, 0, 0.199], "target": [0, 2, -0.001], "lens_mm": 40},
    {"frame": 1, "eye": [0, 0, 0.200], "target": [0, 2,  0.000], "lens_mm": 40},
    {"frame": 2, "eye": [0, 0, 0.201], "target": [0, 2,  0.001], "lens_mm": 40}
  ]
}
```

Run [detail.py](../../scripts/detail.py) from the project folder containing `stroke.json`.

```sh
python3 "$R/scripts/detail.py" stroke.json --width-mm 4 --normal 0 0 1 --focus-m 2.5 --f-stop 4
```

The 4 mm score projects to **0.40 px** across at this grazing angle. Its center moves **1.98 px** across the line during exposure. Defocus adds a blur circle about **1.98 px** in diameter. Each blur is about five times the apparent width. Try focusing on the surface and shortening the exposure separately. If the view is editable, check a steeper angle. Preserve the physical width when it matters.

## Measure the cause

- Supply one central pose for a static check or three samples from **one exposure** at shutter open, middle and close. Frame numbers serve as ordered labels here. For moving geometry override both anchors in each pose. Use `--line A B` to select other anchor names.
- Give the mid-exposure surface normal in world coordinates. The default is Z up. The tool projects both edges at the physical midpoint and measures their separation perpendicular to the projected stroke. Check several short segments when depth or curvature varies. Offscreen centers retain coordinates.
- `motion_px` measures open-to-close midpoint displacement. `cross_motion_px` takes its component across the stroke. `cross_span_px` includes the middle sample to catch reversals. Rotation, changing shape and rapid movement between samples can still blur the ends.
- Supply `--focus-m` and `--f-stop` for `coc_px`, the thin-lens blur diameter at midpoint depth. Measure focus distance along the optical axis. Omit both when unknown. Unmeasured values are null.

Keep width, movement and defocus separate. Contrast, occlusion, antialiasing and compression also affect the result. No single pixel threshold predicts whether the viewer will see the mark. Exit 0 means the measurement succeeded. Exit 2 indicates an invalid input or undefined projection.
