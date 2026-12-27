# Unreal Engine 5

Open the `.uproject` with its matching Unreal Editor. Use the project's supported graphics backend and work in a copy of the requested map. Preserve existing art direction, exposure and camera choices unless the brief calls for a change.

Import `Shot` and `Rig` from [ue_stage.py](../../scripts/unreal/ue_stage.py) with the skill's `scripts/unreal` directory on the Python path. `Shot` works offline. `Rig` requires Editor Python. Check the installed editor's Python stub and enable the Python Editor Script Plugin and Editor Scripting Utilities in the test project. Use a **Lit**, real-time perspective viewport for captures. Implement packaged controls in Blueprints or C++.

## Choose the first check

| Problem | Check | Next decision |
| --- | --- | --- |
| Scale or spacing looks wrong | Export [actor bounds](../scene/geometry-check.md) and compare a known dimension and a clearance in meters. | If both agree, inspect the camera and lens before resizing assets. |
| A feature disappears or is cut off | [Project required contours together](#frame-a-native-preview) with `shot.framing(landmarks)`. Use `rig.inspect` for blockers. | Check the image against the trace. When only distant views fail, inspect streaming and detail transitions. |
| A practical light is bright but reveals little | [Check its housing, beam and receiver](#light-a-surface-from-a-visible-source) in the Lit viewport. | Protect local shadows and the surrounding light as you adjust aim. |
| A surface looks flat, leaks light or loses a reflection | [Isolate the light path](#choose-a-lighting-path) at the target device's quality settings. | Check the effective GI and reflection methods separately, including camera and post-process overrides. |
| A moving view flashes | Cross the boundary both ways with exposure locked and test [`continuity`](../scene/validation.md). | A persistent jump points to geometry, streaming or lighting. If it vanishes, restore adaptation and check exposure recovery on the same route. |

## Inspect a saved level through MCP

When an authorized Unreal MCP connection is available, open a copy of the saved map and confirm its package path. Start with read-only queries. In Epic's Unreal 5.8.4 plugin the top-level tools may be just `list_toolsets`, `describe_toolset` and `call_tool`. Use the first two to discover the editor toolset and its argument schema. If it advertises the following operation, invoke `call_tool` with this object.

```json
{"toolset_name":"EditorToolset.EditorAppToolset","tool_name":"GetVisibleActors","arguments":{}}
```

Check the returned actor references against the expected map. Look for the intended mesh types, lights and other scene elements. The list may include editor helpers and omit hidden actors. One actor can contain thousands of parts. Pair this inventory with a viewport capture and sightline test before judging scale, lighting or framing. If the connection is absent, use Editor Python below. Keep any temporary server on loopback and close it after inspection.

## Frame a native preview

Use the intended subject, framing and delivery resolution. Preserve an existing Cine Camera Actor and Sequencer timing for a locked shot. For a separate preview, `Shot(eye, target, resolution, focal_mm, sensor_mm)` takes global positions in meters along UE axes (+X forward, +Y right, +Z up), pixel dimensions, focal length and sensor width in millimeters. It assumes square pixels and no roll. The rig converts positions to UE centimeters and derives sensor height from the aspect ratio.

For a perspective viewport with known effective horizontal field of view, use `Shot.from_horizontal_fov(eye, target, resolution, fov_deg)`. Match the actual output aspect and axis constraint. For a vertical angle, convert using the effective image width and height first. Lens shift, roll, distortion or unusual projection require the project's projection.

Before locking the shot, pass `shot.framing(landmarks)` a dictionary of names and world points in meters. Include the outer edges of features that must read together, their junction and a cue for scale. Omit deliberately cropped parts. Each entry reports its pixel, depth, frame membership and crossed edges in `outside`. A point at or behind the eye has no pixel. When a free camera adjustment fixes one edge, check every required point again. Inputs are samples, so also inspect the silhouette and occlusion in the actual capture.

For an existing Z-up track, use [Shot.from_track(track, frame)](../camera/director.md#unreal-engine-5) at an exact recorded frame. It converts the camera axes. Apply `from_blender((x, y, z))`, which returns `(y, x, z)`, to matching source landmarks. Check a known point to catch double conversion by an importer. For [surveyed coordinates](../scene/geography.md), this mapping applies to local east, north and up in meters when north points along UE +X and east along +Y. For shared daylight or material values see [scene inputs](../scene/schemas.md).

Use `rig = Rig(shot)` to stage a transient camera. Pass the subject actor, named world points in meters and the project's visibility trace channel to `rig.inspect(subject, anchors, channel)`. Choose landmarks that test the composition, including an edge where occlusion matters. An out-of-frame point has no trace result. The ray ignores the subject itself. Collision shapes can disagree with foliage, transparent surfaces, Nanite detail or the visible silhouette. Check the actual image for occlusion and missing materials even when all slots report paths.

For `rig.capture(output_path)`, use an idle, unlocked viewport with Exact Camera View enabled, no piloted camera and Sequencer paused. The rig rechecks its transient camera pose, focal length, sensor dimensions and aspect constraint before inspection and capture. If they changed, restore the planned setup or stage a new rig for an authorized revision. Queue one capture per rig and leave the viewport and camera unchanged until the task finishes. Return control to the editor between checks. Then verify `rig.result()` and release the transient actors with `rig.close()`.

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

## Light a surface from a visible source

In the first permitted Lit view, check the [visible light path](../scene/art-direction.md#follow-the-light-in-the-picture) at the final exposure. Compare the emitting face with the light component's position and forward axis. When the fixture moves, keep the source aligned with it. Check whether an emissive surface already contributes indirect light before adding a second source.

- For a directed beam, inspect a Spot Light's inner and outer cones against the nearest and farthest parts of the receiver. For a broad luminous face consider a Rect Light. A Point Light shines behind the housing too. Check blockers, attenuation and shadow settings before compensating with more lights.
- For an abrupt bright patch, distinguish cone falloff or range from a cast shadow. Check source size and the active shadow method on the target renderer. If a change softens the patch but removes grounding elsewhere, restore shadow casting and adjust the responsible source or blocker locally.
- Check the saved result at the actual scalability and rendering backend. If a feature is unavailable, verify a simpler supported lighting path on the same surfaces. A loaded map or actor count alone cannot verify the rendered view.

## Choose a lighting path

Use [validate_scene.py](../scene/validation.md) when matched captures exist or the budget allows a controlled pair. Skip extra captures during film review. Run `--plan` with the behavior below. Fill in the capture paths, tolerances and regions, then run the completed manifest. Use `shot.patch(point, size)` on the receiver and an unaffected control. Check both squares in the actual frame. Lock the camera, exposure, white balance and streaming state, let temporal history settle and restore settings afterward.

- **Daylight.** Keep the project's directional light where supplied. For a new daylight study without one, use `Rig(shot, sun=(azimuth_deg, elevation_deg, lux))`. Derive the angles and intensity from the intended conditions. Azimuth points toward the sun from +X toward +Y. Elevation must be above zero and at most 90 degrees. Supply positive direct normal illuminance in lux. The rig rotates a movable directional light to the incoming rays. Match sky lighting, atmosphere and exposure independently. For a vertical feature on flat ground, its shadow should point away from the sun and measure roughly its height divided by the tangent of the elevation.
- **Direct light.** Use `lighting` to unblock a source or `shadow` to introduce a blocker outside the sampled sightlines. Check light mobility, shadow casting and the source's range if the predicted change is absent.
- **Indirect light.** Use `bounce` to change a hidden, lit donor from blue to red at similar luminance. A shaded receiver should gain red and lose blue. With Lumen GI let the update propagate. Inspect blocker thickness, Lumen Scene and Surface Cache coverage at leaks. For baked levels, check lightmap UV overlap and rebuild static lighting after changing the donor or static blockers. A camera move alone needs no rebake. Check movable objects against the volumetric lightmap.
- **Reflections.** For `reflection`, move a bright reflected feature with the camera fixed. Sample its old and new positions on the reflective surface as `receiver` and `arrival`. Projecting the feature itself would measure its direct image. Separately check whether the reflection disappears as the feature leaves the screen. Screen traces can lose it there. Inspect Lumen's off-screen representation when active. Static reflection captures suit fixed surroundings. A moving off-screen subject in a flat mirror may justify a planar reflection if the renderer and frame budget allow it.
- **Materials.** Import albedo as color, roughness, metalness and occlusion as linear data, and normals as normal maps. Verify channel packing against the source. Check green-channel convention under grazing light. To isolate roughness, increase it on a test instance. The reflected highlight should broaden without changing the pattern of the base color.

## Review and deliver

Keep two or three locked film or interactive views per round. Use one finished image for a still. Check temporal accumulation and exposure after shader compilation and asset streaming. Use [blind review](../review/blind-review.md). Editor screenshots are previews. For final cinema, bind persistent cameras to Sequencer camera cuts, lock frame rate, shutter, focus and output transform, allow temporal warm-up and render the approved sequence once in Movie Render Queue. For interactive work, test the intended controls, resolution and frame time in the running build. Where users can walk, check collisions and return crossings. Record engine version, map, renderer, scalability settings and active plugins. Retain editable project assets and credits. Treat offline projections or mocked tests as preparation only.
