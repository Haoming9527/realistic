# Build the surface at the scale of the photograph

Use [surfaces.py](../scripts/surfaces.py) inside Blender 4.x. It creates editable shader nodes with ordinary local image files. Keep the original scene safe. Choose maps with permission to use them, record the source and check their physical dimensions. Inspect the color map for lighting painted into the scan. Roughness, relief and highlights should follow the moving light.

## Paving with wet and dry areas

Set `skill_dir` to the installed `realistic` folder. Use a qualified import and restore the search path so that the helper names cannot shadow your project modules. Pass your actual filenames, lengths and material slot. The mask is black on sheltered stone, white at saturation and gray where moisture tapers off. It shares the texture coordinates. For a wetness pattern extending over many repeats, connect a separate world-space mask instead.

```python
import sys
from pathlib import Path
import bpy

sys.path.insert(0, str(Path(skill_dir).absolute().parent))
try:
    from realistic.scripts import surfaces
finally:
    sys.path.pop(0)

p = Path(asset_dir)
stone = surfaces.scan(
    "Sheltered limestone",
    color=p / "albedo.jpg",
    roughness=p / "roughness.png",
    height=p / "height.png",
    depth=0.002,
    meters=2.4,
    wet=p / "moisture.png",
)
bpy.data.objects["New paving"].data.materials.append(stone)
```

Here one tile of the scan covers 2.4 m. Height varies over a nominal 2 mm range and perturbs the normal. Model broken edges or wide joints in geometry. Adjust `darkening` for the absorbency of the substrate. The optional wet mask dims the substrate and blends a smooth coat over it. Use this on porous surfaces. Inspect the transition in a grazing highlight.

- **Static surfaces** use `meters` for box projection in world space. You can specify three repeat lengths along the axes. This mapping slides on moving objects. Repeating masonry across adjacent pieces can align joints unnaturally.
- **Moving or directional surfaces** use `uv="UVMap"` instead of `meters`. Make sure the UV map exists, follows the grain and is scaled to the intended size. Supply an OpenGL tangent-space map with `normal=...` if needed. A packed `orm=...` replaces `roughness=...`. Green drives roughness and blue drives metalness. Red occlusion stays available without doubling the shadows of traced geometry.
- **Existing shaders** can request `surfaces.channels(material, color=..., roughness=..., height=..., meters=...)`. It returns named sockets for custom layering. Use `surfaces.relief(material, shader, maps["height"], depth=0.002)` to add bump over an existing normal. The loader treats color as sRGB and scalar and normal maps as non-color data. Supply separate linear data for other encodings.

## A wet footpath with a missing reflection

Check the reflected path from the camera first. A rail can hide a shoe's entire reflection even when the shoe is in view. If the path reaches the shoe but the paving looks flat, trace the Normal input on the stone. Two stacked bumps can scatter a low reflection out of view. Water fills small grooves, so the top film can have a smoother normal than the material beneath it.

For an existing porous surface with an unused Principled coat, connect a scalar or color output from that material. A useful mask follows low spots and water tracked in from the street. Keep the base texture and its relief.

```python
surfaces.wet_coat(material, shader, mask_output, roughness=0.06, darkening=0.18)
```

The default water normal follows the mesh. Use `normal=runoff.outputs["Normal"]` for a separate shallow Bump node that bends the reflected image along larger slopes. Use this helper once. The `wet=` option on `scan` already applies it.

In the existing picture, compare the sole, the short shadow directly below it, the reflected upper and nearby uncovered stone. Check that dry areas keep their texture. At a second authorized angle the reflection should shift with the camera while the wet boundary stays on the paving.

## Standing water needs a bed

At viewing size, follow a reflected feature across a submerged groove to a raised edge. Its outline can cross the groove while the bottom remains faintly visible. At the exposed stone it breaks up. Keep another exposed joint legible beyond the water.

If every joint cuts through the reflection, check the actual water level and the path to the reflected subject. Separate the bed's relief from the free surface normal. If the water looks like black cutouts, inspect transmission and illumination underneath. Give the adjacent porous stone a wet margin without extending the mirror across it. [Measure the transition in the existing image](sightline.md#does-the-boundary-read) before and after a repair.

Give the modeled water boundary its own material with `surfaces.water(roughness=0.035)`. Check the surface normals, nonzero depth, shoreline, and transmission bounces. Put the wet material on the bed. Keep the two surfaces separated. Look for the bottom in a near, downward view and [a real reflection](sightline.md) at grazing angles. If the surface still reads as a mirror, check the lighting under the water and the object that blocks the transmitted rays.

Pack the permitted maps before handoff. Reopen a copy away from the original files and verify the image sizes, links and active material slots.
