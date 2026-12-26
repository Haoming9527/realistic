# Did the repair affect nearby detail?

Use two existing, aligned stills of the **same frame**. Hold the camera, exposure, lighting, focus, grade, sampling and noise seed fixed. Pick a target around the intended change and a control around a detail that should survive. In this example the repair softens a broad mark while keeping nearby fine wear. Avoid unrelated silhouettes and shadow edges that could dominate both measurements.

Run [patches.py](../../scripts/patches.py) from your project folder. Replace the example rectangles with yours.

```sh
python3 "$R/scripts/patches.py" before.png after.png \
  --patch mark 120 180 360 320 --patch wear 400 180 640 320 \
  --radius 4 --downsample 1
```

Use equal-sized, non-interlaced 8-bit or 16-bit RGB or fully opaque RGBA PNGs. Each `--patch NAME LEFT TOP RIGHT BOTTOM` uses source pixels from the top left, starting at zero. Right and bottom are **excluded**. The example measures two 240 × 140 patches.

## Read the change

For each patch, JSON gives `before`, `after` and signed `delta` (after minus before). Luma uses displayed RGB weighted by 0.2126, 0.7152 and 0.0722 on a 0–255 scale. Both input depths retain fractional precision.

- `mean` and the nearest-rank percentiles `p05` and `p95` track tone and range. `shadows_pct` and `highlights_pct` give the percentage of samples at or below 16 and at or above 240. Their deltas are percentage points.
- `residual_rms` measures the root mean square of luma minus its local box average. `abs_residual_p95` measures the 95th percentile of the absolute difference. A radius of 4 uses a 9 × 9 window clipped to the patch. Use 2–32 sampled pixels. Choose patches several windows across.
- `luma_mae` compares corresponding samples directly. A texture can shift while its mean and local contrast stay unchanged.

If the mark softens and the wear also loses most of its residual contrast, inspect the control at full size. Try narrowing the edit to the mark. A stable mean alone can hide a completely flattened surface.

Compare the same rectangles again with `--downsample 2` to approximate half size. The tool averages 2 × 2 blocks from each patch origin before measuring. Partial edge blocks count as one sample each. Align rectangles to the block grid for a cleaner comparison. A checkerboard alternating 112 and 144 becomes a flat 128 at half size, so check that the control has measurable contrast at the scale you choose.

Motion, noise, sharpening and compression all change these readings. A few isolated scratches can fall outside the 95th percentile. Check the original pictures at delivery size. Exit 0 means the measurements ran. Exit 2 indicates an input error. The tool writes no pictures and makes no visual judgment.

## Check an edge at viewing size

Use one existing picture. Pick a few pairs of points across a silhouette or across a shadow and its receiver. Use a second edge that must stay readable. At 1440 pixels wide, a factor of four approximates a 360-pixel display.

```sh
python3 "$R/scripts/patches.py" previews/view.png \
  --edge handle 808 280 816 280 --edge rim 740 205 740 214 --downsample 4
```

Replace the coordinates with zero-based X and Y from the upper left. Each pair gives two displayed luma values and their signed difference at native and reduced size. Reduction averages blocks aligned with the image origin. If `same_pixel` is true, both points landed in one block. If separate samples merge in tone, inspect that edge at the intended size. Color can still separate equally bright regions. Try changing the background overlap, source size or fill before adding texture.

Optionally pass a second aligned PNG immediately after the first to check the change on both edges. Reposition samples if the subject moves. Avoid judging a noisy reflection from one pair of pixels. These readings identify places to inspect and cannot establish photorealism.

## Check for repeated wear

If the same scratches seem to appear on two panels, choose matching areas inside their borders in one PNG. Use the same viewing angle, scale and orientation. Keep seams, lettering and shadow edges outside both patches so the wear drives the comparison.

```sh
python3 "$R/scripts/patches.py" previews/view.png \
  --repeat 120 180 96 64 400 180 --radius 4
```

`--repeat X Y W H X2 Y2` places two patches of width W and height H at distinct upper-left corners (X, Y) and (X2, Y2). Use zero-based source pixels. Here each patch measures 96 × 64 pixels. Try `--downsample 2` to check what survives at half size.

Read `repeat.residual_rms` first. It gives local luma contrast for each patch in order. If either rounds to zero, `residual_correlation` is `null`. Otherwise it gives the normalized dot product of the signed residuals at corresponding pixels. A value near +1 means light and dark marks line up even if the panels differ in brightness. Near −1 the marks reverse polarity. Near zero there is little alignment at this offset. Even a small shift can hide a repeat.

Inspect a strong match at delivery size. Compare a third panel as a control if available. Manufactured grooves may repeat by design. If the same distinctive chip appears in several places, vary the wear mask while preserving the grooves.
