# Light shafts and subsurface scattering

Use [scattering.py](../../scripts/scattering.py) inside Blender 4+ Cycles with the installed skill's `scripts` directory on `sys.path`. The examples use one metre per Blender unit. Convert the distances to match your geometry. Keep the camera, exposure and existing lights fixed while judging these effects.

## Volumetric lighting through a window

Use a local medium when the reference shows visible dust or mist. Place one closed box around the illuminated air. Keep its edges behind walls or outside the shot and avoid overlap with other fog.

```python
import parts
import scattering

mist = scattering.haze("Workshop air", distance=5, transmittance=.90, anisotropy=.3)
room = parts.box("Air inside workshop", (0, 0, 1.5), (6, 5, 3), mist)
room.display_type = "WIRE"
```

The [Volume Scatter](https://docs.blender.org/manual/en/latest/render/shader_nodes/shader/volume_scatter.html) material has no surface. This example leaves 90% of direct light after 5 m and about 81% after 10 m in the same medium. Light scattered into view also affects pixel brightness. A positive anisotropy favors forward scattering, which is strongest when looking toward the light.

Check a ray from inside the shaft and one from the adjacent shadow toward the [source](luminaires.md). Identify the actual occluder that blocks the second ray. Check the opening, light angle and shadow settings before increasing density. If the foreground loses contrast, shorten the region or raise transmittance toward 1. Skip haze in clear air.

## Backlit wax

Choose the intended [Principled BSDF](https://docs.blender.org/manual/en/latest/render/shader_nodes/shader/principled.html) on a closed, nonmetallic mesh with consistent normals. Use a private material copy for a shared asset. The following example creates one new wax material. Assign it to the candle body alone.

```python
import bpy
import scattering

wax = bpy.data.materials.new("Beeswax")
wax.use_nodes = True
shader = next(n for n in wax.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
shader.inputs["Base Color"].default_value = (.82, .54, .25, 1)
scattering.subsurface(shader, radii=(.003, .0016, .0008))
```

These illustrative RGB distances are 3, 1.6 and 0.8 mm. The helper factors them into Radius and Scale, with full subsurface weight by default. It refuses linked subsurface controls and leaves the existing scattering method, base color, roughness and normal maps intact. For an existing shader, inspect animated inputs before editing.

Use a thin rim beside a thicker section in the next permitted view. Backlight should soften the rim more than the core while preserving the surface highlight. If the whole object glows, verify thickness and internal faces before reducing the distances. For clear liquids, use [transmission](surfaces.md) instead.
