# Replay one camera across four engines

For a new shot, choose a small change in viewpoint that reveals something about the subject. Orbit a workbench to separate its silhouette from a doorway, or [author a rail](rail.md) to travel through the doorway. Preserve an existing camera unless the user requests a change.

## Make a track

From your project folder, generate a five-second move at 24 fps, easing in and out at a constant radius. The offset is in metres. This example starts five metres from the subject in plan and turns 18 degrees around its vertical axis.

```sh
python3 "$R/scripts/director.py" --eye 0 -5 1.6 --target 0 0 1 --frames 120 --degrees 18 > shot.json
python3 "$R/scripts/projection.py" shot.json > framing.json
```

The target stays centred. Add a named foreground point and a background point to the JSON `anchors` to measure their [relative travel](motion.md). Check collisions on the actual set. For a custom path, generate `shot.json` with `rail.py` instead. Keep each shot separate across cuts.

## Blender

Run inside a new Blender scene with the skill’s `scripts` folder on `sys.path`. The adapter creates a new camera and keys its position, orientation and lens. Sparse keys use the same interpolation as `rail.py`.

```python
import bpy, director, json
from pathlib import Path
track = json.loads(Path("shot.json").read_text())
scene = bpy.context.scene
scene.render.resolution_x, scene.render.resolution_y = track["size"]
scene.render.fps, scene.render.fps_base = 24, 1.0
scene.frame_start, scene.frame_end = track["frames"][0]["frame"], track["frames"][-1]["frame"]
scene.camera = director.blender_camera(scene, track)
scene.frame_set(scene.frame_start)
```

## Three.js

Copy [director.mjs](../../scripts/three/director.mjs) and the dense track into your project. Use a fresh unparented perspective camera with square pixels, unit zoom and the same aspect. The adapter converts Blender coordinates `(x, y, z)` to Three.js `(x, z, -y)`. Apply the same conversion to landmarks. Update camera aspect on resize.

```js
import { director } from './director.mjs';
const track = await fetch('./shot.json').then(r => r.json());
const seek = director(THREE, camera, track, 24);
seek((61 - track.frames[0].frame) / 24);
renderer.render(scene, camera);
```

Pass elapsed seconds from a single clock into `seek` before each draw. Use the same time for animation and sound. Freeze camera controls while directing. Seek clamps at either end. At 24 fps, frames 1, 61 and 120 sample times 0, 2.5 and 119/24 seconds. Lock only two or three [review views](../review/blind-review.md), including any diagnostics. Check subframes separately if shutter blur matters. The two adapters match at sample times and can interpolate rotation slightly differently between them.

## Godot 4

For a fixed view, load the same track with `JSON.parse_string`. Copy [kit.gd](../../scripts/godot/kit.gd) into the project. Use a Node3D already in the tree and match the viewport aspect to the track. The helper creates a current Camera3D at one exact frame and returns null on error.

```gdscript
var track = JSON.parse_string(FileAccess.get_file_as_string("res://shot.json"))
var camera = preload("res://kit.gd").camera_from_track(self, track, 1)
```

## Unreal Engine 5

In [Editor Python](../unreal/guide.md), load the track as a dictionary and use `shot = ue_stage.Shot.from_track(track, 1)`. The adapter converts the coordinates to Unreal axes in metres. Pass the shot to the rig for placement in centimetres.

Godot and Unreal sample one exact key and support the default Z-up horizon. For a shot shared by all four engines, use one dense sequence without cuts or roll. Run `python3 "$R/scripts/projection.py" shot.json --portable` and check the same named landmark at an authored frame before comparing renders.
