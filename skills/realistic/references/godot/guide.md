# Build and check a Godot scene

Use the project's renderer and import settings. Save the source scene, scripts, textures and import overrides together with `project.godot`. Work on a copy for material or camera comparisons. The helpers target Godot 4.5. Test the selected renderer on the deployment device.

## Choose a check for the view

Start with the first visible failure. Use the existing scene where possible. To use a `Kit` function, copy [kit.gd](../../scripts/godot/kit.gd) into the project and preload it as `Kit` at its actual path. The examples use `res://kit.gd`.

| What you see | What to use | What to verify |
| --- | --- | --- |
| A joint floats or a part looks out of scale | Export live MeshInstance3D bounds with [scene_bounds.gd](../scene/geometry-check.md#godot-4). Check MultiMesh instances and shader displacement separately. | Inspect contact at the same pose. Bounds can overlap across a real gap. Preserve intentional clearance. |
| A surface looks flat under moving light | Use `Kit.surface` for imported UV maps or `Kit.finish` for local triplanar microdetail. Model edges that change the outline. | Highlights should move while marks stay attached. Keep smooth areas smooth. |
| A lit region has no clear source | For a new sky and sun use `Kit.daylight`. For a focused fixture use `Kit.spot`. Trace the path through off-camera blockers. | Enable the source for a `lighting` check or add a blocker for `shadow`. Preserve sheltered contrast. |
| Shadows lack reflected color | For fixed contributors bake LightmapGI in the editor. Keep changing light out of the static bake. | For `bounce`, change a hidden lit surface from blue to red and rebake. Check that shade picks up the color without moving the direct shadow. |
| A polished surface misses its surroundings | Test probe support below before adding `Kit.room_probe` to a static box-shaped space. It captures once. A moving mirror needs a view-dependent solution. | Check the reflected landmark from the intended views. For a controlled `reflection` test, lock the camera, move the bright feature and refresh the capture. |
| A boundary flashes during motion | Replay a small crossing in both directions using [matched viewport captures](#capture-the-actual-viewport). | For `continuity`, compare against equal steps on one side. Keep genuine parallax. |

For the named pixel checks, use [validate_scene.py with an explicit plan](../scene/validation.md). Use matched SDR images, fixed exposure and an unaffected control patch for lighting and reflection tests. During film review, skip separate fixtures and extra captures. Inspect the active settings and locked stills. Report unverified support.

## Check the engine before building

Resolve the installed binary with `godot --version` or the local executable path. Confirm the requested display, engine and driver on the target machine. Use the graphical startup log to identify the actual adapter. A driver environment variable alone does not identify the adapter. Headless imports do not test rendering.

**Optional reflection test.** If the shot relies on a local probe, put [check_renderer.gd](../../scripts/godot/check_renderer.gd) and [kit.gd](../../scripts/godot/kit.gd) beside a minimal `project.godot` in a scratch directory. Run the test there with the project's rendering method. This example tests Forward+.

```sh
godot --rendering-method forward_plus --audio-driver Dummy --script res://check_renderer.gd
```

The test puts a red panel behind the camera and measures its reflection in a sphere before and after adding a probe. Check the reported adapter and method. Exit 2 requires a display. Exit 3 means the reflected panel failed to register within 48 frames. Check probe support before choosing an alternative such as a measured environment map. Respect locked settings. A pass verifies this fixture only. In the actual scene, keep the probe origin in free space, check capture layers and lit surroundings, and wait for reflections to settle.

## Start with the surfaces the camera will resolve

Preserve supplied maps, rigging and transforms. For new procedural meshes, set dimensions in the mesh and leave node scale at one. Model bevels, recesses and joints where the reference shows a change in contour, highlight or shadow.

Under perspective, a feature of height h parallel to the image plane at depth d occupies roughly h × viewport height / (2 × d × tan(vertical FOV / 2)) pixels. Filter subpixel patterns. Spend geometry on resolved contours, contacts and gaps.

For mapped surfaces use `Kit.surface(tint, roughness, metalness, repeat_uv, color_map, rough_map, normal_map)`. Supply imported Texture2D resources, linear roughness in red and an OpenGL tangent-space normal map. Match the UV repeat count to the physical sample size. Assign the material to the intended surface. A material override replaces every surface of one mesh instance.

### Replace a flat primitive

**Optional example.** This script adds a machined panel to a Node3D with a view and lighting already set up. Use either helper separately where appropriate. Choose dimensions, edge radius and finish from the asset.

```gdscript
extends Node3D
const Kit = preload("res://kit.gd")

func _ready() -> void:
    var part := MeshInstance3D.new()
    part.mesh = Kit.rounded_box(Vector3(0.8, 0.18, 0.04), 0.004)
    part.material_override = Kit.finish(Color("998573"), 0.34, 0.85,
        Vector3(0.45, 0.035, 0.12), 0.09, 0.18, 42)
    add_child(part)
```

`rounded_box(size_m, radius_m, steps)` preserves the outside dimensions. Use a radius below half the shortest dimension. The UVs span each face independently.

`finish(tint, rough, metal, pitch_m, variation, relief, pattern_seed)` builds seamless mipmapped roughness and normal textures. A longer tile axis stretches the pattern in that local direction. Use near-equal axes for isotropic grain. Variation is the maximum roughness offset. Relief controls normal strength without changing the silhouette. Supply actual maps for identifiable grain, lettering and large marks.

Call `Kit.room_probe(self, room_center, room_size)` after building the surroundings. Use a world-space center in free space, dimensions aligned to the parent axes and a parent at unit scale. Keep highlights out of the base color.

### Build connected structures

For straight members, pass pairs of parent-local endpoints to `Kit.members`. Reuse the connection coordinates where parts meet. Follow the actual joint design. If draw calls become expensive, compare spatial batching against the original capture and frame time.

**Optional example.** This Node3D script batches two segments that meet at `Vector3.UP`. Replace the endpoints, radius and material with values from the project.

```gdscript
extends Node3D
const Kit = preload("res://kit.gd")

func _ready() -> void:
    var points := PackedVector3Array([Vector3.ZERO, Vector3.UP, Vector3.UP, Vector3.RIGHT])
    Kit.members(self, points, 0.012, Kit.surface(Color("86888d"), 0.36, 0.8))
```

For repeated assemblies, use the closest view the camera reaches to decide which connections need geometry. Filter distant markings. Where the subject includes layers of terrain, vapor or cloud, vary altitude, density and self-shadowing according to the reference. Check that highlights and shadows agree with their sources at the final crop.

### Review the cause

At thumbnail size, check whether the intended subject and light read. At full size, trace a cue that matters to this view, such as a highlight crossing an edge or a shadow starting at a contact. Compare the same camera pose through repairs. If a fault survives blind review, investigate its physical cause before polishing. A missing reflection may need an off-camera object or a change to probe coverage. Record unresolved issues when requesting human review.

## Set up a view

For an existing Z-up camera track use [camera_from_track](../camera/director.md#godot-4) at an exact frame. For shared daylight or material values see [scene inputs](../scene/schemas.md).

The helpers use metres, Y up and cameras looking down local −Z. Keep the project's camera and environment for locked shots. For a new view, choose the eye, target and lens from the intended framing. Check for an existing WorldEnvironment before adding another.

**Optional daylight example.** Attach this script to a Node3D in a test scene with geometry near the target and no existing environment or camera. Substitute the shot's sun direction, energy, fill and camera parameters.

```gdscript
extends Node3D
const Kit = preload("res://kit.gd")

func _ready() -> void:
    Kit.daylight(self, Vector3(-1, 0.72, 0.63), 2.0, 0.45)
    Kit.camera(self, Vector3(2, 1.4, 4), Vector3(0, 0.5, 0), 42.0)
```

- `daylight` adds a sky environment with a shadow-casting sun. Its vector points **toward** the sun. Match brightness, shadow direction and scale. Cover the farthest important shadow with the directional shadow distance. Global sky fill can leak into closed spaces. Where necessary, use local lighting or baked bounce.
- For a focused source, use `Kit.spot(self, source, target, tint, energy, reach_m, half_angle_deg)`. Use global positions and a reach in metres greater than the source-to-target distance. If a housing shapes the beam, match the cone to its opening. The examples assume default light units. In physical-unit projects match the real source specifications.
- `camera` accepts global eye and target, then focal length and sensor height in millimetres. A 20.25 mm gate height matches a 36 mm wide gate at 16:9. At other aspect ratios check horizontal framing. For a moving view animate the same Camera3D. Keep a reproducible start pose and time.
- For baked indirect lighting, give fixed meshes clean second UVs, mark them static for GI, fit a LightmapGI node and bake in the editor. Rebuild after any change to the geometry or baked lighting. Keep direct lighting dynamic where shadows must move and check for doubled energy. Verify the actual renderer's feature support and test reflections across the intended views.

## Capture the actual viewport

Copy [capture.gd](../../scripts/godot/capture.gd) into the project. Set the viewport and window to the target size. Choose an unused absolute PNG path in an existing directory outside the import tree. The helper also writes a sibling `.png.json` record.

**Optional capture examples.** From the project root, import assets and capture the selected packed scene. The examples use `res://main.tscn`, 60 fixed frames per second, six drawn frames and seed 12. Substitute the local executable, project paths, timing and seed.

```sh
godot --headless --import
godot --audio-driver Dummy --fixed-fps 60 --script res://capture.gd -- \
  res://main.tscn "$PWD/../view.png" 6 12
```

Use `--headless` for import only. Capture in a graphical session with a working renderer. On Linux with X11, a virtual display such as `xvfb-run -a` is another option. In PowerShell, with the executable path in `$Godot`, capture after import using

```powershell
$out = Join-Path (Split-Path -Parent $PWD.Path) 'view.png'
& $Godot --audio-driver Dummy --fixed-fps 60 --script res://capture.gd -- res://main.tscn $out 6 12
```

The two trailing integers select the number of drawn frames to wait and the global random seed. Allow enough frames for the intended view to load and settle. Fix independent random generators, animation time, streaming and exposure separately. Match engine, renderer, aspect ratio and frame count across revisions. Include transitions or interface elements only when they belong in the requested view. For SDR comparisons use a standard non-HDR root viewport.

Inspect errors and the PNG alongside its JSON record. The helper checks for an active root camera and sampled luminance spread. A blank wall or sky gradient can still fool this check, and an intentionally uniform frame may be rejected. Check composition, contact, reflection shifts and continuity in the actual images. For interactive scenes, repeat a relevant movement in both directions and [compare the same surface patches](../scene/experiments.md). For film stay within the two or three locked views per round. Follow [blind review](../review/blind-review.md) before final production.
