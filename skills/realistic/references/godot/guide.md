# Build and check a Godot scene

Use the project's renderer and import settings. Save the source scene, scripts, textures and import overrides together with `project.godot`. Work on a copy for material or camera comparisons. The helpers target Godot 4.5 and were exercised with Compatibility. Test Forward+ or Mobile separately on the deployment device.

## Set up a view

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
