# Wire local PBR maps in Blender

Use [pbr_maps.material](../../scripts/pbr_maps.py) in Blender 4+ with permitted, aligned texture files. Export `R` as the installed skill directory. Run from the project folder with a UV-mapped mesh selected and a free active slot. Replace the filenames and measured depth with yours.

```python
import os
import sys
from pathlib import Path
import bpy

sys.path.insert(0, str(Path(os.environ["R"]).absolute().parent))
try:
    from realistic.scripts import pbr_maps
finally:
    sys.path.pop(0)

obj = bpy.context.object
uv = obj.data.uv_layers.active.name
maps = Path("assets/panel").resolve()
finish = pbr_maps.material(
    "Printed panel", uv=uv, color=maps / "color.png",
    orm=maps / "orm.png", normal=maps / "normal.png", normal_strength=0.8,
    height=maps / "grain.png", depth=0.00006, bump_strength=0.6,
    emission=maps / "lit.png", emission_strength=2,
)
obj.active_material = finish
```

The helper returns a new, unassigned material. Use one named UV set for moving parts or directional detail. For static surfaces, replace `uv=uv` with `meters=0.4` for a 40 cm world-space box repeat, or pass three XYZ lengths. Omit tangent normals for box projection.

| Input | Meaning |
| --- | --- |
| `color`, optional `emission` | sRGB files. Use an unlit base color and black outside luminous areas. Emission strength defaults to 1. |
| `roughness`, `metallic` | Grayscale files or values from 0 to 1. Defaults are 0.5 and 0. White means rough or metallic respectively. |
| `orm` | Replaces both inputs. Green drives roughness and blue drives metallic. Red occlusion stays available on the splitter to avoid baking shadows into color. |
| `normal`, `height` | OpenGL tangent +Y normal and grayscale height. Convert DirectX normals first. Supply height with peak-to-valley `depth` in metres. The bump node preserves the normal. Both strengths default to 1. |
| `opacity` | Grayscale file or 0–1, default 1. White is opaque. For embedded coverage use `use_color_alpha=True` instead. |
| `transmission`, `ior` | Grayscale file or 0–1 weight, default 0. IOR defaults to 1.5. For clear glass keep full opacity, set transmission to 1 and metallic to 0, and model the thickness. |

All other maps use Non-Color. Reusing a file across color and data creates separate image records. Check the UV seam, repeat size and relief direction. If the normal already contains the same grain, omit the height to avoid doubling it. Model changes to the silhouette. For dust or a film of water see [surface layers](surfaces.md). Pack permitted files and verify links after reopening a copy.

## Silhouette displacement

Use bump for fine grain. If the profile or cast shadow should change, use a tessellated mesh and Cycles displacement. For a 1 m square UV-mapped quad with 4 cm ridges, add a Simple Subdivision Surface modifier with six render levels for 64 segments per side. Check the mesh budget first. Each level quadruples the face count on a quad grid. The helper leaves topology and render settings untouched.

```python
stone = pbr_maps.material(
    "Paving", uv=uv, color=maps / "color.png",
    height=maps / "grain.png", depth=0.008, displacement_midlevel=0.5,
)
```

Assign `stone` to the subdivided surface. A linear grayscale value of 0.5 keeps the surface in place. Black moves it 4 mm inward and white moves it 4 mm outward along the normal. Use 0 as the midlevel if black is the base. Prefer 16-bit height data. Leave `bump_strength` at its default. A separate tangent normal can supply finer detail. Inspect a raking view in Cycles for broken seams, gaps at contacts and faceted shadows. Viewport mesh measurements alone miss render-time relief.

## Alpha masking

Use a cutout for leaf edges, lace or a perforated screen seen at a distance. For a separate grayscale mask use the following material.

```python
leaf = pbr_maps.material(
    "Leaf", uv=uv, color=maps / "color.png",
    opacity=maps / "mask.png", alpha_cutoff=0.5,
)
```

Values above the cutoff are opaque. For embedded alpha replace `opacity=...` with `use_color_alpha=True`. Omit the cutoff for soft coverage. Extend edge colors beneath transparent pixels and check both the outline against the sky and holes in the cast shadow. Use geometry when a close view reveals thickness.
