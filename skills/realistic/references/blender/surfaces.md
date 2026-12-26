# Build the surface at the scale of the photograph

Use [surfaces.py](../../scripts/surfaces.py) inside Blender 4.x to build editable shaders from nodes or local maps. Work on a copy. Export `R` as the absolute path to the installed `realistic` folder and import once.

```python
import os
import sys
from pathlib import Path
import bpy

sys.path.insert(0, str(Path(os.environ["R"]).absolute().parent))
try:
    from realistic.scripts import surfaces
finally:
    sys.path.pop(0)
```

## Bare clay at the foot of a glazed cup

Choose the boundary from the actual fabrication process. This optional example uses an upright 100 mm cup and its own glazed material. The potter leaves the bottom 3 mm unglazed to keep it from sticking to the kiln shelf. Use the cup's local height to locate that band. Fine clay grain affects only the exposed surface.

```python
mat = bpy.context.object.active_material
new, link = mat.node_tree.nodes.new, mat.node_tree.links.new
coords = new("ShaderNodeTexCoord")
axes = new("ShaderNodeSeparateXYZ")
foot = new("ShaderNodeMath")
grain = new("ShaderNodeTexNoise")
coords.location, axes.location = (-850, 600), (-630, 600)
foot.location, grain.location = (-410, 600), (-410, -460)
link(coords.outputs["Generated"], axes.inputs[0])
link(axes.outputs["Z"], foot.inputs[0])
foot.operation = "LESS_THAN"
foot.inputs[1].default_value = 0.03
link(coords.outputs["Generated"], grain.inputs["Vector"])
grain.inputs["Scale"].default_value = 160

clay = surfaces.dry_layer(
    mat, foot.outputs[0], color=(0.34, 0.15, 0.075), roughness=0.78,
    height=grain.outputs["Fac"], depth=0.00004,
)
```

`dry_layer` mixes the current Surface shader with a second Principled shader and returns the new node. Give it one connected material output and scalar outputs from that material. Coverage clamps to 0–1. Zero keeps the glaze, one exposes clay and gray gives partial coverage. Color is linear RGB. Omit both `height` and `depth` for the mesh normal alone. Here the bump span is 40 µm. Generated coordinates follow the cup when it moves. Use authored UVs for directional grain or a precise repeat.

## Worn paint on a moving handle

For a surface that changes with use, identify the actual contact regions. In this separate example, select a painted handle in Object Mode. Use a single-user mesh and its own painted material with one shared Cycles and Eevee output. Supply a list of weights from 0 to 1 per vertex for each process. Use hand contact for `rub` and sheltered recesses for `dust`. Check there are vertices across each transition. The second layer covers the first wherever their masks overlap.

```python
obj = bpy.context.object
mesh, mat = obj.data, obj.active_material

def mask(name, weights):
    if len(weights) != len(mesh.vertices) or name in mesh.attributes:
        raise ValueError("Use a fresh name and one weight per vertex")
    field = mesh.attributes.new(name, "FLOAT", "POINT")
    field.data.foreach_set("value", weights)
    attr = mat.node_tree.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = field.name
    return attr.outputs["Fac"]

steel = surfaces.dry_layer(mat, mask("Contact", rub), metallic=1,
                           color=(0.57, 0.59, 0.61), roughness=0.19)
powder = surfaces.dry_layer(mat, mask("Recess", dust),
                            color=(0.25, 0.19, 0.13), roughness=0.91)
```

Reopen a copy. At two frames check that a marked vertex moves in world space while its weights and connected material stay with the handle. For sparse geometry use a UV mask. In the allowed pictures, follow the highlight across the transition. Model any lifted flake that changes the outline.

## Paving with wet and dry areas

Use permitted maps, record their source and verify physical dimensions. Check for lighting baked into the scan. Pass your actual filenames, lengths and material slot. The moisture mask is black on sheltered stone, white at saturation and gray where moisture tapers off. For a pattern extending over many repeats on static paving, connect a separate world-space mask instead.

```python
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

## Focus sunlight through water

Use shadow caustics when a distinct source shines through a clear, rippled surface onto a visible bed. A reflection on the water and a moving band of light on the bed follow different paths. A uniformly flat boundary in parallel sun should leave an even patch. Skip the pattern for an opaque liquid, deep shade or a wet coat.

In Cycles, start with the [imports above](#build-the-surface-at-the-scale-of-the-photograph). Choose an existing Sun light with its own data, a smooth-shaded mesh with a transmitting water material, and a separate matte floor. Use actual waves in the mesh. Set the water depth before adjusting wave amplitude.

```python
objects = bpy.context.scene.objects
surfaces.shadow_caustics(objects["Sun"], objects["Water"], objects["Pool floor"])
```

This enables the light, caster and receiver flags. Other objects with those flags can also participate. The [Cycles solver](https://docs.blender.org/manual/en/4.4/render/cycles/object_settings/object_data.html) approximates refracted caustics inside the caster's shadow. It can miss paths outside that shadow or give inaccurate brightness on rough and curved surfaces. It does not handle reflected caustics.

In a permitted test, hold exposure and the light fixed. Start with flat water, then add broad ripples. Look for bright bands **and** darker gaps on the floor. Moving a crest should shift the bands. A dry or occluded patch should stay unchanged. Check the geometry, smooth normals and transmission path before increasing samples.
