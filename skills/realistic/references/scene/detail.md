# Will a fine mark survive the shot?

## Diagnose aliasing

Inspect a native crop and the intended display size. Trace the first version showing the fault through the available source, render buffers, post-processing, encode and display. Check actual buffer dimensions against the displayed area in device pixels. Correct accidental magnification, nearest sampling or a low-resolution pass there. Preserve deliberate pixel art. A smoothing pass cannot recover missing detail.

| Where the fault appears | First intervention | Protect |
| --- | --- | --- |
| Stepped geometry outlines | Check coverage samples on the target that draws the geometry. For stepped shadows check the shadow pass first. | Thin gaps and smooth curves |
| Crawling texture or moiré at a slant | Check mip levels and anisotropic filtering. Preserve coverage in cutout mips. | Near texture and distant silhouette density |
| Jagged lines drawn inside a shader | For an isolated threshold, smooth across the screen footprint of the continuous input using derivatives where supported. For repeated lines narrower than a pixel, integrate their coverage or use a prefiltered pattern. | Line weight and average brightness |
| Sparkling glossy detail | Check whether unresolved normal variation makes a highlight flicker. Filter normals into roughness at coarse levels where supported. | Intentional glints and crisp nearby highlights |
| Trails behind motion | Check motion vectors, newly revealed regions and history resets at cuts before increasing temporal accumulation. | Moving edges and the background they reveal |

Use the active render path. In **Blender Cycles**, inspect pixel filter width and sample convergence separately. In **Three.js**, check the drawing buffer and any offscreen target's size and `samples`. Canvas antialiasing alone does not configure those targets. In **Godot 4**, check viewport 3D antialiasing and renderer support for roughness limiting. In **Unreal Engine 5**, inspect screen percentage and the active AA method. For detailed normal maps, check Normal to Roughness support.

Compare the same crop and a nearby sharp feature. For interactive work, move, stop and reverse on the target device and check frame cost. For films use only locked stills and existing data until approval. A still cannot establish temporal stability.

## Estimate projected width

Use the shot’s delivery raster and [camera track](../camera/motion.md#measure-framing-without-rendering). Mark the endpoints of a short groove, painted stripe or seam in world metres. This optional example shows three samples within one exposure at a grazing angle.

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

Set `TRACK` to the track path. Run [detail.py](../../scripts/detail.py) with the measured width, surface normal and camera settings. The values below illustrate a 4 mm groove.

```sh
python3 "$R/scripts/detail.py" "$TRACK" --width-mm 4 --normal 0 0 1 --focus-m 2.5 --f-stop 4
```

Here the groove spans **0.40 px**. Motion across the groove and the defocus diameter each reach **1.98 px**, about five times its width. If the shot allows changes, test focus and exposure time separately. For a locked camera check whether surrounding relief reveals the mark at its real width.

## Measure the cause

- Supply one central pose for a static check or three samples from **one exposure** at shutter open, middle and close. Frame numbers serve as ordered labels here. For moving geometry override both anchors in each pose. Use `--line A B` to select other anchor names.
- Give the mid-exposure surface normal in world coordinates. The default is Z up. The tool projects both edges at the physical midpoint and measures their separation perpendicular to the projected stroke. Check several short segments when depth or curvature varies. Offscreen centers retain coordinates.
- `motion_px` measures open-to-close midpoint displacement. `cross_motion_px` takes its component across the stroke. `cross_span_px` includes the middle sample to catch reversals. Rotation, changing shape and rapid movement between samples can still blur the ends.
- Supply `--focus-m` and `--f-stop` for `coc_px`, the thin-lens blur diameter at midpoint depth. Measure focus distance along the optical axis. Omit both when unknown. Unmeasured values are null.

Keep width, movement and defocus separate. Contrast, occlusion, antialiasing and compression also affect the result. No single pixel threshold predicts whether the viewer will see the mark. Exit 0 means the measurement succeeded. Exit 2 indicates an invalid input or undefined projection.
