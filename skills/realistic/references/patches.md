# Did the repair erase nearby wear?

Use two existing, aligned stills of the **same frame**. Hold the camera, exposure, lighting, focus, grade, sampling and noise seed fixed. Pick a target around the broad mark you meant to soften and a separate control around fine wear you want to keep. Avoid silhouettes and cast shadow edges that could dominate both measurements.

Run [patches.py](../scripts/patches.py) from the installed skill directory. Replace the example rectangles with yours.

```sh
python3 scripts/patches.py before.png after.png \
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
