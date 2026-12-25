# Unreal Engine 5

Open the `.uproject` with its matching Unreal Editor on the current machine. Use the project's supported graphics backend and work in a copy of the requested map. Preserve the existing art direction and exposure.

The [shot helper](../../scripts/unreal/ue_stage.py) uses Editor Python. Its native test ran in Unreal Editor 5.8.4 on Linux ARM64 with Vulkan. Keep the local editor and device settings when working on another platform. Check the installed engine's Python stub for version changes. Enable the Python Editor Script Plugin and Editor Scripting Utilities in the test project. Open a **Lit**, real-time perspective viewport with a working graphics device. This tool needs the editor for actors and captures. For a packaged experience, implement gameplay and controls in Blueprints or C++.

## Inspect a saved level through MCP

When an authorized Unreal MCP connection is available, open a copy of the saved map and confirm its package path. Start with read-only queries. In Epic's Unreal 5.8.4 plugin the top-level tools may be just `list_toolsets`, `describe_toolset` and `call_tool`. Use the first two to discover the editor toolset and its argument schema. If it advertises the following operation, invoke `call_tool` with this object.

```json
{"toolset_name":"EditorToolset.EditorAppToolset","tool_name":"GetVisibleActors","arguments":{}}
```

Check the returned actor references against the expected map. Look for the intended mesh types, lights and other scene elements. The list may include editor helpers and omit hidden actors. One actor can contain thousands of parts. Pair this inventory with a viewport capture and sightline test before judging scale, lighting or framing. If the connection is absent, use Editor Python below. Keep any temporary server on loopback and close it after inspection.

## Frame a native preview

For an existing Z-up camera track use [Shot.from_track](../camera/director.md#unreal-engine-5) at an exact frame. For shared daylight or material values see [scene inputs](../scene/schemas.md).

Use meters in UE axes, +X forward, +Y right and +Z up. The helper converts to UE centimeters and sets the horizontal filmback in millimeters. For an imported [camera track](../camera/director.md), use `Shot.from_track(track, frame)` on a recorded Z-up pose. Match the set and all anchor conversions with `from_blender((x, y, z))`, which returns `(y, x, z)`. Check a real landmark to catch double conversion from an importer. Preserve an existing Cine Camera Actor and Sequencer timing for locked shots.

**Native smoke test.** In a fresh lit test level, place a standard one-meter cube at UE location (0, 0, 50) cm, with floor at zero. Select just the cube. Use an unlocked viewport with Exact Camera View enabled. Stop any active camera pilot and pause Sequencer. Run the following in the editor Python console or a script using its persistent interpreter. Supply the absolute skill path and an unused writable output path.

```python
import sys, unreal
from pathlib import Path
R = Path(r"ABSOLUTE_SKILL_DIRECTORY")
sys.path.insert(0, str(R / "scripts" / "unreal"))
from ue_stage import Rig, Shot
editor = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
subject, = editor.get_selected_level_actors()
shot = Shot((-3, -1.2, 1.65), (0, 0, 0.5), (1280, 720), focal_mm=40)
rig = Rig(shot)
channel = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
probe = rig.inspect(subject, {"center": shot.target, "rim": (-0.5, 0.45, 1)}, channel)
print(probe)
assert probe["anchors"]["center"]["in_frame"]
task = rig.capture(Path(r"ABSOLUTE_OUTPUT_DIRECTORY") / "cube-A.png", delay=2)
```

Return control to the editor. Keep the same viewport active and queue only one capture at a time. The screenshot task pilots the camera until the engine processes the request. After the viewport draws, run `print(task.is_task_done())` in a separate command. Never block the editor thread with a polling loop. Once done, run the following.

```python
try:
    print(rig.result())
finally:
    rig.close()
```

The rig owns a transient camera and optional light. If setup after creating the rig fails, close it once any capture has ended. Keep the level open until cleanup. The PNG check verifies dimensions and the end marker. Decode the PNG and confirm the cube is centered, occupies roughly half the image height and has no selection outline. Missing files, blank images, unexpected bars or an unavailable viewport leave the editor test pending.

For a blank map with no lighting, try `Rig(shot, sun=(214, 35, 6))` for this diagnostic. With the framing above, a one-meter cube centered at `(-1.5, -0.6, 1.075)` should block the center trace. Remove it and repeat. Check that the main cube's three visible faces show different tones. A solid white square can pass a foreground contrast check while losing all surface detail. Calibrate exposure before switching to daylight values.

For unattended captures, pass `-ExecutePythonScript="ABSOLUTE_SCRIPT_PATH"` to the full editor. Add `-RenderOffscreen` only when the installed build and graphics backend support it. Otherwise use a visible editor viewport. A commandlet or `-nullrhi` cannot supply the lit viewport. Keep the script alive with `unreal.EditorPythonScripting.set_keep_python_script_alive(True)`. Use a Slate post-tick callback to wait for the viewport, configure Exact Camera View, queue the shot once, then check both the task and the written file on later ticks. Set a timeout, unregister the callback and release the keep-alive flag on exit. Never sleep on the editor thread. Check the renderer log for the device actually used.

Inspect the actual render for missing materials even when all mesh slots report paths. To test sightlines, move a second opaque cube into the center ray. The center check should switch from clear to blocked. Verify which project trace channel maps to visibility first. The ray ignores the subject itself. Collision meshes can disagree with transparent surfaces, foliage, Nanite detail or the visible silhouette. Compare at least one rim point and inspect the image.

For [surveyed coordinates](../scene/geography.md), convert local east, north and up in meters with `from_blender` when north points along UE +X and east along +Y. For lighting tests, use `shot.patch(point, size=16)` to propose pixel regions for [validate_scene.py](../../scripts/validate_scene.py). Choose different world points on the affected surface and on a stable control. Confirm their projections on the actual screenshot before using the regions. Lock exposure, white balance and streaming state while comparing. Re-enable eye adaptation for the final walk and test in both directions.

## Choose a lighting path

- For a new daylight study **without** a directional key, use `Rig(shot, sun=(120, 24, 18000))`. Values are azimuth toward the sun from +X toward +Y, elevation in degrees and direct normal illuminance in lux. The rig rotates a movable directional light to the incoming rays. Match sky lighting, atmosphere and exposure to the reference independently. A vertical post's shadow on flat ground should point away from the sun and measure roughly its height divided by the tangent of the elevation.
- For moving light in a supported project, test Lumen GI and reflections with a diffuse wall just out of direct light. Change only the floor color, allow indirect light to settle and [check the receiver against a control](../scene/experiments.md). At a leak inspect wall thickness and the Lumen Scene and Surface Cache views before adding fill. For baked levels use nonoverlapping lightmap UVs, rebuild static lighting after moving blockers and check movable objects against the volumetric lightmap. Preserve the project's lighting mode.
- Import albedo as color, roughness, metalness and occlusion as linear data, and normals as normal maps. Verify channel packing against the source. Check green-channel convention under grazing light. Use a material instance on a test copy to compare two roughness values. The reflected highlight should broaden without changing the pattern of the base color.

## Review and deliver

Keep two or three locked film or interactive views per round. Use one finished image for a still. Check temporal accumulation and exposure after shader compilation and asset streaming. Use [blind review](../review/blind-review.md). Editor screenshots are previews. For final cinema, bind persistent cameras to Sequencer camera cuts, lock frame rate, shutter, focus and output transform, allow temporal warm-up and render the approved sequence once in Movie Render Queue. For interactive work, check collisions, return crossings, resolution and frame time in the running build. Record engine version, map, renderer, scalability settings and active plugins. Retain editable project assets and credits. Treat offline projections or mocked tests as preparation only.
