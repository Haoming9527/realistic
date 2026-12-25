# Share scene inputs across engines

Use these files when a second engine, another contributor or a later revision needs to reproduce a measurement. Keep the native project editable. Choose only the inputs needed for this job.

| File | Shared JSON Schema | Check before rendering |
| --- | --- | --- |
| `shot.json` | [Camera track](../../schemas/camera-track.schema.json) | [Project named landmarks](../camera/director.md) and compare them at the same frame and aspect ratio |
| `look.json` | [Sun direction and materials](../../schemas/scene-look.schema.json) | Prepare native light coordinates and validate linear reflectance, roughness and metalness |
| `bounds.json` | [Scene bounds](../../schemas/scene-bounds.schema.json) | [Export the selected objects](geometry-check.md#capture-world-bounds) after evaluating world transforms |
| `checks.json` | [Geometry checks](../../schemas/geometry-checks.schema.json) | [Measure](geometry-check.md#run-the-checks) contact, clearance, alignment or size against the exported bounds |

Associate the draft-07 schemas with files in your editor settings. Keep the input objects free of editor metadata. The installed Python tools also check constraints that depend on relationships, such as unique IDs, valid sightlines and referenced objects. Run the relevant commands from your project directory.

```sh
python3 "$R/scripts/projection.py" shot.json --portable
python3 "$R/scripts/geometry_check.py" bounds.json checks.json
```

Use `--portable` for one shot shared across all four adapters. It checks for consecutive frames, cuts, unsupported roll, minimum lens and sensor sizes, target distance and vertical field of view. Omit the flag for engine-specific tracks. Confirm the viewport aspect ratio, lens limits and actual projected positions in each engine.

## Transfer daylight and materials

For example, give two engines the same direction toward the sun and a named brass finish. Supply either section or both. Write linear sRGB components in red, green, blue order. Use fractions from 0 to 1. The sun vector points from the subject to the source, with positive Z above the horizon.

```json
{
  "toward_sun": [2, -3, 6],
  "materials": {
    "brass": { "base_color": [0.8, 0.5, 0.2], "roughness": 0.31, "metalness": 1 }
  }
}
```

Save the example as `look.json`. Choose `blender`, `threejs`, `godot` or `unreal` for the target. Use a fresh output path. Keep the original Z-up file for future conversions.

```sh
python3 "$R/scripts/scene_look.py" threejs look.json > three-look.json
```

[The converter](../../scripts/scene_look.py) prepares values for the current project's shader and lighting code. It leaves the project untouched. Use the returned direction once. Set brightness in the target engine's units and check exposure with the same reference.

- **Blender** · Use `toward_sun` with [the daylight rig](../blender/blender-kit.md). Assign linear color with alpha 1 to Principled BSDF Base Color, then set Roughness and Metallic.
- **Three.js** · Pass `{sun: look.toward_sun}` to [lightScene](../three/three-kit.md). With `m = look.materials.brass`, set `material.color.fromArray(m.base_color)`, `material.roughness = m.roughness` and `material.metalness = m.metalness` on a standard material.
- **Godot 4** · Pass the three components of `toward_sun` as a Vector3 to [daylight](../godot/guide.md). Convert the linear color with `Color(r, g, b).linear_to_srgb()` for the standard material albedo. Use `roughness` and `metallic`.
- **Unreal Engine 5** · Supply `sun=(*look["sun_angles_deg"], lux)` to [Rig](../unreal/guide.md) with a positive illuminance in lux. Use a Linear Color vector and scalar parameters on the project's material instance.

The settings establish common inputs. A renderer's environment lighting, shading model, texture maps and tone mapping still affect the picture. Compare a lit edge, a shadow and a reflection in the target renderer.
