# Unreal Engine 5

Open the `.uproject` with its matching Unreal Editor. Use the project's supported graphics backend and work in a copy of the requested map. Preserve existing art direction, exposure and camera choices unless the brief calls for a change.

The [shot helper](../../scripts/unreal/ue_stage.py) supports offline projection. Its `Rig` uses Editor Python for actors and captures. The native test ran in Unreal Editor 5.8.4 on Linux ARM64 with Vulkan. Check the installed engine's Python stub for version changes. To use the rig, enable the Python Editor Script Plugin and Editor Scripting Utilities in the test project. Open a **Lit**, real-time perspective viewport with a working graphics device. For a packaged experience, implement gameplay and controls in Blueprints or C++.

## Inspect a saved level through MCP

When an authorized Unreal MCP connection is available, open a copy of the saved map and confirm its package path. Start with read-only queries. In Epic's Unreal 5.8.4 plugin the top-level tools may be just `list_toolsets`, `describe_toolset` and `call_tool`. Use the first two to discover the editor toolset and its argument schema. If it advertises the following operation, invoke `call_tool` with this object.

```json
{"toolset_name":"EditorToolset.EditorAppToolset","tool_name":"GetVisibleActors","arguments":{}}
```

Check the returned actor references against the expected map. Look for the intended mesh types, lights and other scene elements. The list may include editor helpers and omit hidden actors. One actor can contain thousands of parts. Pair this inventory with a viewport capture and sightline test before judging scale, lighting or framing. If the connection is absent, use Editor Python below. Keep any temporary server on loopback and close it after inspection.

## Frame a native preview

Use the intended subject, framing and delivery resolution. Preserve an existing Cine Camera Actor and Sequencer timing for a locked shot. For a separate preview, `Shot(eye, target, resolution, focal_mm, sensor_mm)` takes global positions in meters along UE axes (+X forward, +Y right, +Z up), pixel dimensions, focal length and sensor width in millimeters. It assumes square pixels and no roll. The rig converts positions to UE centimeters and derives sensor height from the aspect ratio.

For an existing Z-up track, use [Shot.from_track(track, frame)](../camera/director.md#unreal-engine-5) at an exact recorded frame. It converts the camera axes. Apply `from_blender((x, y, z))`, which returns `(y, x, z)`, to matching source landmarks. Check a known point to catch double conversion by an importer. For [surveyed coordinates](../scene/geography.md), this mapping applies to local east, north and up in meters when north points along UE +X and east along +Y. For shared daylight or material values see [scene inputs](../scene/schemas.md).

Use `rig = Rig(shot)` to stage a transient camera. Pass the subject actor, named world points in meters and the project's visibility trace channel to `rig.inspect(subject, anchors, channel)`. Choose landmarks that test the composition, including an edge where occlusion matters. An out-of-frame point has no trace result. The ray ignores the subject itself. Collision shapes can disagree with foliage, transparent surfaces, Nanite detail or the visible silhouette. Check the actual image for occlusion and missing materials even when all slots report paths.

For `rig.capture(output_path)`, use an idle, unlocked viewport with Exact Camera View enabled, no piloted camera and Sequencer paused. Queue one capture per rig and leave the viewport active until the task finishes. Return control to the editor between checks. Then verify `rig.result()` and release the transient actors with `rig.close()`.

### Optional native smoke test

This example checks editor integration in a disposable level. In a fresh lit level, place an axis-aligned one-meter cube centered at UE location (0, 0, 50) cm with a floor at zero. Select just the cube. Verify which trace channel maps to visibility and substitute it below. Run the following in the editor Python console or a script using its persistent interpreter. Supply the absolute skill path and an unused writable output path.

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

Return control to the editor. The screenshot task pilots the camera until the engine processes the request. After the viewport draws, run `print(task.is_task_done())` in a separate command. Never block the editor thread with a polling loop. Once done, run the following.

```python
try:
    print(rig.result())
finally:
    rig.close()
```

The rig owns a transient camera and optional light. If setup after creating the rig fails, close it once any capture has ended. Keep the level open until cleanup. The PNG check verifies dimensions and the end marker. Decode the PNG and check the framing. With the example settings, the cube's center projects to the middle of the image and its corners span about 81% of the image height. Check for selection outlines, unexpected bars or blank images. Missing files or an unavailable viewport leave the editor test pending.

If the test level has no lighting, try `Rig(shot, sun=(214, 35, 6))` for this diagnostic. Check that the main cube's three visible faces show different tones. A solid white square can pass a foreground contrast check while losing all surface detail. To test occlusion, place a second one-meter cube that blocks the chosen trace channel at `(-1.5, -0.6, 1.075)` meters. Repeat the inspection with the first cube as subject. The center trace should switch from clear to blocked.

### Unattended captures

For unattended captures, pass `-ExecutePythonScript="ABSOLUTE_SCRIPT_PATH"` to the full editor. Add `-RenderOffscreen` only when the installed build and graphics backend support it. Otherwise use a visible editor viewport. A commandlet or `-nullrhi` cannot supply the lit viewport. Keep the script alive with `unreal.EditorPythonScripting.set_keep_python_script_alive(True)`. Use a Slate post-tick callback to wait for the viewport, configure Exact Camera View, queue the shot once, then check both the task and the written file on later ticks. Set a timeout, unregister the callback and release the keep-alive flag on exit. Never sleep on the editor thread. Check the renderer log for the device actually used.

## Choose a lighting path

For lighting comparisons, use `shot.patch(point, size)` to propose square pixel regions for [validate_scene.py](../../scripts/validate_scene.py). Choose world points on the affected surface and on a stable control. Confirm that each square fits its surface in the actual screenshot. Lock exposure, white balance and streaming state while comparing. Restore the project's settings afterward. If the experience uses eye adaptation, test transitions in both directions.

- **Daylight.** Keep the project's directional light where supplied. For a new daylight study without one, use `Rig(shot, sun=(azimuth_deg, elevation_deg, lux))`. Derive the angles and intensity from the intended conditions. Azimuth points toward the sun from +X toward +Y. Elevation must be above zero and at most 90 degrees. Supply positive direct normal illuminance in lux. The rig rotates a movable directional light to the incoming rays. Match sky lighting, atmosphere and exposure independently. For a vertical feature on flat ground, its shadow should point away from the sun and measure roughly its height divided by the tangent of the elevation.
- **Indirect light.** Preserve the project's lighting mode. To test Lumen GI, identify a lit surface that bounces light onto a shaded receiver. Change only the reflecting surface's color in the test copy, allow indirect light to settle and [check the receiver against a control](../scene/experiments.md). At a leak inspect blocker thickness and the Lumen Scene and Surface Cache views before adding fill. For baked levels use nonoverlapping lightmap UVs, rebuild static lighting after moving blockers and check movable objects against the volumetric lightmap.
- **Materials.** Import albedo as color, roughness, metalness and occlusion as linear data, and normals as normal maps. Verify channel packing against the source. Check green-channel convention under grazing light. To isolate roughness, increase it on a test instance. The reflected highlight should broaden without changing the pattern of the base color.

## Review and deliver

Keep two or three locked film or interactive views per round. Use one finished image for a still. Check temporal accumulation and exposure after shader compilation and asset streaming. Use [blind review](../review/blind-review.md). Editor screenshots are previews. For final cinema, bind persistent cameras to Sequencer camera cuts, lock frame rate, shutter, focus and output transform, allow temporal warm-up and render the approved sequence once in Movie Render Queue. For interactive work, test the intended controls, resolution and frame time in the running build. Where users can walk, check collisions and return crossings. Record engine version, map, renderer, scalability settings and active plugins. Retain editable project assets and credits. Treat offline projections or mocked tests as preparation only.
