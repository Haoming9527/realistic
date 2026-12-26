# Author a new camera move

Use [rail.py](../../scripts/rail.py) when the brief calls for a new path through timed poses. For a locked shot, keep the evaluated motion and [check it against its baseline](motion.md). A fixed camera can stay fixed.

## Choose the keys from the action

1. Decide what changes in the frame and when the viewer should see it. Derive the key times from the edit, performance or interaction. Keep the project’s frame rate and time origin.
2. Record the camera position, aim, lens and optional up vector at each turning point or hold. For a translation with fixed aim direction, move the eye and target by the same vector. For tracking, aim at the evaluated subject position. Use the shot’s actual dimensions.
3. Pick landmarks that will reveal an error in the intended move. A change in separation can measure parallax. A change in aim may be better measured by drift from the intended screen position. Include only cues that matter for this shot.

Save the keys in the [camera track format](../../schemas/camera-track.schema.json). Store the exact playback rate alongside the track. Set `KEYS`, `POSES` and `REPORT` to the project input and two **new**, distinct output paths.

```sh
python3 "$R/scripts/rail.py" "$KEYS" > "$POSES" &&
python3 "$R/scripts/projection.py" "$POSES" > "$REPORT"
```

Inspect the [framing measurements](motion.md#measure-framing-without-rendering) at and between keys. A projected point says nothing about silhouette width or occlusion. Check actual geometry at the closest approach and confirm the intended event in a permitted view. Keep the source keys editable.

## Timing and limits

- Use increasing nonnegative integer frame numbers. Read JSON from a file or `-` for stdin. The sampler writes JSON to stdout and exits 2 on invalid input.
- Every key is preserved. A `"cut": true` starts a new shot. No samples fill a gap before a cut. One key gives one frame. Two keys give linear travel. Repeat a pose at a later frame to hold and ease into or out of it.
- Each eye, target and up component and the lens use a shape-preserving cubic Hermite curve (PCHIP). Tangents account for the spacing in frames and vanish at reversals and holds. Each value stays between adjacent key values. Check speed, acceleration, angular motion and obstacle clearance separately.
- A coincident eye and target, zero up vector or up parallel to the sight line fails at a sampled frame. A flip or collision can still occur between frames. For large turns or rolls, author orientation in the host rig and inspect subframes through the shutter interval.
- Landmark overrides apply only at their exact keyed frames. Merge evaluated positions into the dense track for moving subjects. Check the renderer's evaluated poses again after import, especially if it adds easing.
