# Build and check a Godot scene

Use the project's renderer and import settings. Save the source scene, scripts, textures and import overrides together with `project.godot`. Work on a copy for material or camera comparisons. The helpers target Godot 4.5 and were exercised with Compatibility. Test Forward+ or Mobile separately on the deployment device.

## Check the engine before building

Resolve the installed binary with `godot --version` or the local executable path. Confirm the requested display, engine and driver on the target machine. Use the graphical startup log to identify the actual adapter. A driver environment variable alone does not identify the adapter. Headless imports do not test rendering.

If local reflections are essential, put [check_renderer.gd](../../scripts/godot/check_renderer.gd) and [kit.gd](../../scripts/godot/kit.gd) beside a minimal `project.godot` in a scratch directory. From there run the following with the intended method.

```sh
godot --rendering-method forward_plus --audio-driver Dummy --script res://check_renderer.gd
```

The test puts a red panel behind the camera and measures its reflection in a sphere before and after a local probe is added. Check the reported adapter and method. Exit 2 requires a display. Exit 3 means the reflected panel was absent within 48 frames. If so, test the allowed alternative backend or use a measured environment map. Respect locked settings. Wait for reflections to settle before capture. A passing test verifies this fixture only. In the scene, keep the probe origin in free space, check layers and ensure the room contains lit surfaces.

## Start with the surfaces the camera will resolve

For a new scene copy [kit.gd](../../scripts/godot/kit.gd) into the project. Choose the largest visible surface, one light-catching contour and a joint that carries weight. Make each respond to the same physical light. If you have a supplied asset with authored maps or a working rig, keep it.

- **Light.** Pick a direction from the visible source. Trace one shadow and the matching highlight. For a backlit object, keep the facing side darker and color its fill from a nearby surface. Indoors, build the opening and the wall opposite it, even behind the camera. Use a local, bounded bounce approximation if a bake is unavailable. Avoid flooding an enclosed space with sky fill.
- **Shape.** Set dimensions in the mesh, leave node scale at one. Use real bevels where the highlight should wrap, recesses with visible sidewalls, and hardware at load points. Break up repeated silhouettes at a functional joint. When framing is free, let a near object overlap the middle distance without hiding that joint.
- **Material.** Work from the largest physical cause down. A wear track crosses many small scratches. Use a mask or separate surface for that track. Keep directional patterns aligned to how each part was made. Give glass and metals something specific to reflect. Leave smooth surfaces smooth.
- **Scale.** At depth d, a vertical feature of height h occupies roughly h × viewport height / (2 × d × tan(vertical FOV / 2)) pixels. Combine subpixel grids into filtered maps. Spend geometry on resolved contours, contacts and gaps.

### Replace a flat primitive

Example for a machined panel. The same functions work separately on other meshes. Adjust dimensions and finish to the subject.

```gdscript
const Kit = preload("res://kit.gd")

func panel() -> void:
    var part := MeshInstance3D.new()
    part.mesh = Kit.rounded_box(Vector3(0.8, 0.18, 0.04), 0.004)
    part.material_override = Kit.finish(Color("998573"), 0.34, 0.85,
        Vector3(0.45, 0.035, 0.12), 0.09, 0.18, 42)
    add_child(part)
```

`rounded_box(size_m, radius_m, steps)` preserves the outside dimensions. Use a radius below half the shortest dimension. The UVs span each face independently.

`finish(tint, roughness, metalness, tile_m, variation, relief, seed)` builds seamless mipmapped roughness and normal textures. A longer tile axis stretches the pattern in that local direction. Use near-equal axes on granular surfaces. Variation is the maximum roughness offset. Relief controls normal strength, without changing the silhouette. Match each finish to its surface and wear. Supply actual maps for identifiable grain, lettering and large marks.

For a static interior with a working probe backend call `Kit.room_probe(self, room_center, room_size)` after furnishing it. Use a world-space center in free space, an axis-aligned room and a parent at unit scale. Allow the probe to finish drawing. Check a reflected opening against the actual wall. If absent, check the renderer and capture layers. With no local probe support, use a suitable environment or a supported reflection technique. Avoid painting highlights into the base color.

### Build connected structures

For repeated braces, tubes, rails or wire runs, use paired local endpoints and shared connection coordinates. Give the joint a visible collar, fastener or transition in section. If draw calls become expensive, test spatial batching against the original capture and frame time.

```gdscript
var points := PackedVector3Array([Vector3.ZERO, Vector3.UP, Vector3.UP, Vector3.RIGHT])
var rails := Kit.members(self, points, 0.012, Kit.surface(Color("86888d"), 0.36, 0.8))
```

For large subjects, give repeated assemblies a smaller layer of functional detail around joints. Use filtered surface markings for distant repetitions. For layered terrain, vapor or cloud cover, separate altitude, density and directional self-shadowing. Avoid stretching a single noise field over the whole view. Use the same direction for the visible light, material highlights and cast shadows. Verify these cues at the final crop.

### Review the cause

Look at the final image at thumbnail size first. Can you tell two materials apart without their color? At full size, trace a highlight over a corner, a contact into its shadow and one repeated feature into the distance. Keep the camera fixed through repairs. If the same issue survives a blind review, change its physical cause before further polish. Repeated geometry may need a different profile, a reflection may need a missing wall, and a flat surface may need directional light. Record what remained unresolved when requesting human review.

## Set up a view

For an existing Z-up camera track use [camera_from_track](../camera/director.md#godot-4) at an exact frame. For shared daylight or material values see [scene inputs](../scene/schemas.md).

Copy [kit.gd](../../scripts/godot/kit.gd) to the project's resource root. Work in metres with Y up and cameras looking down local −Z. For a new daylight study, attach this script to the root Node3D of a furnished scene with a paved mesh called Ground. Run after the node enters the tree. Reuse existing cameras and lighting on a locked shot.

```gdscript
extends Node3D
const Kit = preload("res://kit.gd")

func _ready() -> void:
    Kit.daylight(self, Vector3(-1, 0.72, 0.63), 2.0, 0.45)
    Kit.camera(self, Vector3(2, 1.4, 4), Vector3(0, 0.5, 0), 42.0)
    $Ground.material_override = Kit.surface(Color("b6aba2"), 0.8)
```

- `daylight` adds a single sky environment with a shadow-casting sun. Its vector points **toward** the sun. Match visible brightness, shadow direction and scale first. Keep shadow distance just beyond the farthest important caster. Global sky fill can leak into closed buildings. For an interior, omit this rig and use the existing environment with local lighting.
- For a visible fixture add `Kit.spot(self, Vector3(0, 3, 0), Vector3.ZERO, Color("ffd6b2"), 8, 5)`. Set reach in metres past the receiver and keep the cone inside the housing opening. Model the fixture, bright emitter and obstruction separately. Energies in these examples assume default project units. In physical-unit projects match real source specifications.
- `camera` accepts global eye and target, then focal length and sensor height in millimetres. A 20.25 mm gate height matches a 36 mm wide gate at 16:9. At other aspect ratios check horizontal framing. For a moving view animate the same Camera3D. Keep a reproducible start pose and time.
- For mapped surfaces use `Kit.surface(Color.WHITE, 1.0, 0.0, Vector2(4, 2), color_map, rough_map, normal_map)`. Supply imported Texture2D resources, linear roughness in red and an OpenGL tangent-space normal map. Match the UV repeat count to the physical sample size. Use separate surfaces for mixed finishes. A material override replaces every surface of one mesh instance.
- For static indirect lighting, give fixed meshes clean second UVs, mark them static for GI, fit a LightmapGI node and bake in the editor. Rebuild after any change to the geometry or baked lighting. Keep direct lighting dynamic where shadows must move and check for doubled energy. Use a room-sized ReflectionProbe for interior specular detail where supported. Verify the actual renderer's feature support and test reflections from the return path.

## Capture the actual viewport

Copy [capture.gd](../../scripts/godot/capture.gd) into the project. From the project root set the viewport and window to the target size, import assets, then capture the selected packed scene. Substitute the local Godot executable name. Use an unused absolute output path outside the asset import tree.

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

The two trailing integers select the number of drawn frames to wait and the global random seed. Fix independent random generators, animation time, streaming and exposure separately. Keep the same engine, renderer, aspect ratio and frame count across revisions. Use a fixed, loaded review scene without startup transitions or HUD. For SDR comparisons use a standard non-HDR root viewport.

Inspect errors and the PNG alongside its JSON record. The helper checks for an active root camera and sampled luminance spread. A blank wall or sky gradient can still fool this check, and an intentionally uniform frame may be rejected. Check composition, contact, reflection shifts and shot-to-shot continuity on the actual images. For interactive scenes repeat a [doorway crossing](../scene/experiments.md) from both sides and measure the same patches. For film stay within the requested two or three locked views per round. Follow [blind review](../review/blind-review.md) before final production.
