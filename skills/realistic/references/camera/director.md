# Replay a camera track

Keep the project’s renderer, timeline and existing camera unless the brief requests a change. Use the adapter for the target engine. Cross-engine replay is optional.

## Make a track

Take evaluated poses from the project or [sample a new path](rail.md). Use the [track schema](../../schemas/camera-track.schema.json) and keep the exact frame rate with the shot. Use a separate track per cut when replaying it. Confirm that positions, aspect, lens and time match the source.

For an orbit around a fixed point, [director.py](../../scripts/director.py) interpolates a constant-radius turn with easing. Set `--eye` and `--target` in metres, `--degrees` to the signed turn, `--frames` to the inclusive frame count, and `--size`, `--sensor` and `--lens-mm` to the intended camera. This generator numbers poses from 1. Map these to the project timeline before replay. Use the original poses for a fixed camera or a different move.

[Measure framing](motion.md#measure-framing-without-rendering) at the important instants. Check collisions in the actual scene. The adapters below take the project track as `track`.

## Blender

In a working copy, make the skill’s `scripts` directory importable. Use the existing frame rate and match the horizontal gate and output size. `blender_camera` creates a new unparented camera and keys its position, orientation and lens. It samples sparse keys like `rail.py`. Keep any approved camera intact.

```python
import director

shot_camera = director.blender_camera(scene, track)
```

Inspect the new camera at the intended frames before making it active. Verify cuts and subframe motion separately.

## Three.js

Import [director.mjs](../../scripts/three/director.mjs) for a dense track. Use an unparented perspective camera with square pixels, unit zoom and the intended aspect. It converts Z-up metres `(x, y, z)` to `(x, z, -y)`. Apply the same conversion to landmarks. Pass the actual frame rate, including any fractional part.

```js
import { director } from './director.mjs';
const seek = director(THREE, camera, track, fps);
seek((projectFrame - track.frames[0].frame) / fps);
renderer.render(scene, camera);
```

During playback, pass seconds since the start of this shot into `seek`. Suspend conflicting controls during directed playback. Match animation and audio to the same clock. Seeking clamps to the first and last poses. Rotation interpolation can differ from Blender between samples.

## Godot 4

Load the track with `JSON.parse_string`. Put [kit.gd](../../scripts/godot/kit.gd) at the project's chosen resource path. Given a Node3D already in the tree, call `kit.camera_from_track(parent, track, frame)` with an exact frame number. It creates a current Camera3D and returns null on error. Match the viewport aspect.

## Unreal Engine 5

In [Editor Python](../unreal/guide.md), load the track as a dictionary and use `shot = ue_stage.Shot.from_track(track, frame)` for an existing frame. The adapter converts the coordinates to Unreal axes in metres. Pass the shot to the rig for placement in centimetres.

Godot and Unreal sample exact keys with the default Z-up horizon. To transfer poses between all four engines, check a dense track without cuts or roll using `python3 "$R/scripts/projection.py" "$TRACK" --portable` with `TRACK` set to its path. Verify landmarks at the same times. Keep a shot with unsupported features in its original rig.
