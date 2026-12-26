# Isolate a light path or a visibility change

Choose a test only if its effect matters to the brief and controlled captures are permitted. Adapt the geometry, source, motion and control regions to the project. **For a film under [blind review](../review/blind-review.md), skip all extra captures**, including controls, alternate views and diagnostic passes. Use only the same two or three production stills and one fresh independent blind review agent per round. Repeat after fixes with no fixed round limit. Stop at the first full pass. If a user decision is pending, wait. Render the requested film once after approval.

## Can the hidden surface light the wall?

This optional color-bleeding test works for any illuminated donor and receiving surface. Use the project’s own light source. The example uses daylight.

Choose a sunlit matte donor outside the camera frustum, a shaded neutral receiver facing it, and a similar control behind a divider. Check the sun can reach the donor and the receiver can see it. Keep both sampled patches away from edges, reflections, clipping and direct light.

Lock camera, lights, exposure, white balance, seed and display transform. Disable bloom, grain and adaptation. Save a lossless SDR baseline. Change only the donor's diffuse color from muted blue to red at similar linear luminance. Recompute the affected transport, including any bake or cached probes. Run from your project folder. Measure the rectangles in pixels from the top left.

```sh
python3 "$R/scripts/world.py" compare blue.png red.png \
  --receiver 10 30 80 60 --control 120 30 80 60 --expect red --threshold 3
```

Calibrate the threshold above the variation in repeated unchanged captures. The numbers here are illustrative. Look for more red on the receiver relative to the control. Check the raw patch deltas too. A moving control can produce a misleading pass. Repeat the color swap with the indirect contribution disabled or a blocker between donor and receiver. The relative shift should collapse. Direct sun patches should keep their positions. A persistent shift suggests a leak, stale bake, color correction or a second path. [The comparison guide](../tools.md) explains the displayed RGB measurement.

## Does the doorway blink?

Use this test for an unexpected discontinuity at a boundary, such as a change in visibility, level of detail or lighting. The example uses a doorway in a browser. Adapt the boundary and capture method to the target renderer.

Save the doorway plane, direction of approach, eye height, lens and bad pose in the project's browser test. Use the real visibility update. Freeze simulation time, seed, exposure, viewport and pixel ratio. Disable grain, camera bob, motion blur and temporal jitter. Let assets load and use identical warm-up steps. Wait for each requested pose to be rendered before saving its lossless canvas image.

1. At a point `p` on the opening with unit normal `n`, face into the next room. Step from `p − εn` to `p + εn` with orientation held fixed. For example, use **10 µm total** separation if the position precision permits. In meters start with ε = 0.000005. Check the actual camera positions and room IDs. Increase ε if precision or collision handling collapses the two poses.
2. Turn around and capture the return trip from the plus side to the minus side. Keep that new heading fixed within the pair. Swapping the first two files would miss direction-dependent faults.
3. Measure identical-pose repeats and an equal step wholly inside one room. Use both controls to set tolerances for noise and legitimate parallax. Start in report mode, then save calibrated limits alongside the pose. Run again after fixing the cause.

```sh
python3 "$R/scripts/media/continuity.py" repeat-a.png repeat-b.png
python3 "$R/scripts/media/continuity.py" inside-a.png inside-b.png --threshold 3
python3 "$R/scripts/media/continuity.py" enter-a.png enter-b.png \
  --reverse leave-a.png leave-b.png --threshold 3 \
  --max-fraction 0.001 --max-tile-pixels 12
```

Each pixel scores its largest absolute 8-bit RGB channel difference. A score **above** the threshold counts as changed. JSON gives the mean, peak and its location, changed fraction and busiest 32 × 32 tile. A small flash can exceed the tile limit even when the whole view looks stable. Add `--region X Y W H` to restrict both pairs to one crop. Tiles start at the crop origin and coordinates refer to the original image. Run pairs separately for different crops. Use the same crop for calibration.

Use single, equal-size SDR images up to 64 megapixels. Python 3.9+ reads 8-bit P3 or P6 PPM directly. Other formats such as PNG use local FFmpeg. Exit 0 means report only or within limits, 1 means either direction exceeded a supplied limit, and 2 indicates invalid input or a decode error.

Inspect the reported location. For a reflection dropping out, check what the mirrored camera sees through the portal. For a light shaft popping, check room culling and fog path lengths on both sides. For square holes in a highlight, check overlapping faces and depth precision. Isolate one cause at a time and retain the failing crossing as a regression test. A quiet pair only establishes continuity at the sampled poses.
