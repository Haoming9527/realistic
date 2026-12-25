# Author a new camera move

Use [rail.py](../../scripts/rail.py) to turn a few timed poses into an editable camera track. For a locked shot keep the evaluated motion and [check it against its baseline](motion.md).

## Reveal a distant spire

At 24 fps, hold to frame 7, slide 30 cm to the right over one second and settle at frame 31. Move the aim point with the eye to keep the view level and facing straight ahead. Save this as `pass-post.json`.

```json
{
  "size": [1000, 500], "sensor_width_mm": 36,
  "anchors": {"post": [0, 2, 1.6], "spire": [0, 20, 1.6]},
  "frames": [
    {"frame": 1,  "eye": [-0.15, 0, 1.6], "target": [-0.15, 10, 1.6], "lens_mm": 36},
    {"frame": 7,  "eye": [-0.15, 0, 1.6], "target": [-0.15, 10, 1.6], "lens_mm": 36},
    {"frame": 31, "eye": [0.15, 0, 1.6], "target": [0.15, 10, 1.6], "lens_mm": 36},
    {"frame": 36, "eye": [0.15, 0, 1.6], "target": [0.15, 10, 1.6], "lens_mm": 36}
  ]
}
```

Run from the project folder containing `pass-post.json`.

```sh
python3 "$R/scripts/rail.py" pass-post.json > poses.json
python3 "$R/scripts/projection.py" poses.json --max-step-px 10 > framing.json
```

Both landmarks cross the center at frame 19. The post travels 150 pixels left and the spire travels 15. Check that the post clears the spire on the intended beat in the scene. Projection measures the two points and cannot see the width of the post. Save the sparse keys, playback rate and this check together as a reusable move.

## Timing and limits

- Use the [projection format](motion.md) with strictly increasing, nonnegative integer frame numbers at delivery rate. Use `-` for stdin. The sampler writes JSON to stdout and exits 2 on invalid input.
- Every key is preserved. A `"cut": true` starts a new shot. No samples fill a gap before a cut. One key gives one frame. Two keys give linear travel. Repeat a pose at a later frame to hold and ease into or out of it.
- Each eye, target and up component and the lens use a shape-preserving cubic Hermite curve (PCHIP). Tangents account for the spacing in frames and vanish at reversals and holds. Each value stays between adjacent key values. Speed, acceleration, angular motion and obstacle clearance still need checks.
- Use consistent unit up vectors for small changes of roll. A coincident eye and target, zero up vector or up parallel to the sight line fails at a sampled frame. A flip or collision can still occur between frames. For large turns or rolls, author orientation in the host rig and inspect subframes through the shutter interval.
- Landmark overrides apply only at their exact keyed frames. Merge evaluated subject positions into the dense track before measuring moving subjects. Check the renderer's evaluated poses again after import, especially if it adds easing.
