# Fast scene setup in Blender

Use [blender_kit.py](../../scripts/blender_kit.py) inside Blender 4+ with Cycles. [Check the project](preflight.md) before choosing a helper. For a reference match, solve the camera and check the silhouette before adding texture. For an existing scene, keep the user's lights, camera, exposure and materials unless a repair calls for a change.

## Follow the missing effect

Pick the first uncertain step. The geometry checks below use the active camera without rendering. Use object name patterns for meshes and the exact light object name for lamps. On a moving shot, [check between the endpoints](staging.md#test-a-moving-camera) with the same evaluated camera motion.

| What you see | First check | Act on the result |
| --- | --- | --- |
| Subject hidden or cut off | [blocking.py](blocking.md) `--subject "$SUBJECT"` | Inspect `subject_blockers`. With no confirmed obstacle, check framing, clipping and sampling before moving anything. |
| Light misses a visible patch | [lightpath.py](lightpath.md) `--receiver "$RECEIVER" --light "$LIGHT"` | If the camera misses the receiver, check visibility first. Separate backfaces and beam aim from occlusion. For partial shade under a broad lamp, compare coverage at a finer `--area-grid` setting. Recheck an area that should stay dark. |
| Missing reflected shape | [glints.py](glints.md) `--surface "$SURFACE" --light "$LIGHT"` for an area lamp, [sightline.py](sightline.md) `--subject "$SUBJECT" --reflector "$SURFACE"` for a mesh | Check alignment and obstructions before roughness. If only the reflection belongs in view, use `--min-direct 0` with sightline. Open rays still need visible contrast. |
| Surface detail swims or sparkles | For aligned maps, use [pbr_maps.material](pbr-maps.md) with a named `uv` on moving parts. Reserve world-space `meters` for static surfaces without tangent normals. | For procedural detail, [size the grain](#size-the-grain-for-the-camera) in local units. If a mark falls below a pixel, carry its effect with broader polish variation. Preserve the silhouette. |

Optional command pattern for the geometry checks. Set `R` to the installed skill, `SCENE` to a trusted working copy and `SUBJECT` to the required mesh pattern. Substitute the script and flags from the chosen row. Use `--frame` for a specific time.

```sh
blender -b --factory-startup --disable-autoexec "$SCENE" --python-exit-code 2 \
  -P "$R/scripts/blocking.py" -- --subject "$SUBJECT"
```

## Decide where bounce belongs

For a Cycles still or film, let the integrator trace indirect light. Adding a second copy as a lightmap can wash out contact. For a Three.js handoff, [bake indirect diffuse](bake-indirect.md) on static matte receivers with non-overlapping lightmap UVs. Keep direct light, moving shadows and gloss live. Use [probes](../three/hybrid.md) for moving receivers. Recompute cached light when a contributing source, blocker or surface changes.

When controlled captures are available, use [validate_scene.py](../scene/validation.md) with `--plan bounce`. Fill the manifest with matched views at fixed exposure. After a hidden donor changes from blue to red and lighting updates, a shaded receiver should gain red and lose blue while an isolated control holds steady. Skip this experiment if it needs extra frames outside the preview budget.

The setup examples below are optional. Derive all settings from the shot.

## An outdoor floor

Put the installed skill's `scripts` directory first on `sys.path`. Use a **new, empty scene** with no lights or assigned world for this example. One Blender unit represents one metre. Set the render format before positioning the camera.

```python
import bpy
import blender_kit as kit
import daylight

scene = bpy.context.scene
scene.render.engine = "CYCLES"
daylight.agx(scene)
sun, sky = kit.light(scene, "morning", toward_sun=(-1, .7, .35))
slate = kit.surface("Slate", "stone", (.18, .20, .23), wet=.68,
                    wet_edge=("X", -.5, 2.1))
tiles, bed = kit.paving("Terrace", center=(0, 1, 0), size=(5, 6),
                        tile=(.55, .36), material=slate, gap=.004)
```

The floor top is at the supplied Z. Set the subject's contact points there. Edges are beveled, terminal tiles are cut to fit, and the bed sits 4 mm below the tops. Use `stagger=0` for aligned rows. The helper batches tiles into one mesh. Keep only the visible stretch detailed and use larger sections farther away.

Here the terrace is exposed up to X = −0.5 m and sheltered by X = 2.1 m. Set `wet_edge=(axis, exposed, dry)` to match an eave or doorway in **local metres**. Swap the last two numbers when rain comes from the opposite side. Omit the edge in the open. Use one continuous mesh across a doorway so the patches share a coordinate system.

Check the reflection of an actual bright opening or column at a shallow angle. Follow it down across several joints. Its outline should sharpen in deep patches and fade under cover. For a missing reflection, check the reflected sightline, the renderer's glossy bounces and the **Water coverage** node first. Gray or black there means a thin film or dry pores. A white mask with indistinct reflections calls for checking the coat normal, roughness and the object being reflected. Preserve the original camera and exposure.

| Sky | Useful cue | First adjustment |
| --- | --- | --- |
| `morning` | Warm direct light and cool open shade | Aim through an actual opening. Follow the shadow to its receiver. |
| `overcast` | Broad shadows and muted color contrast | Place a real overhang or nearby dark surface to shape highlights. |
| `late` | Low amber key and deep sky fill | Rotate the source until the ground reflection misses the subject's outline. |

These are editable artistic starting points. The simple sky gradient follows the Sun. It does not add clouds, terrain or a backdrop. `toward_sun` points **from the scene toward the source**. For a locked sky, skip `light` entirely.

## A close subject by a window

```python
oak = kit.surface("Oiled oak", "wood", axis="X")
brass = kit.surface("Brass fitting", "brass")
window = kit.area(scene, "Tall window", (-1.35, .3, 1.6), (0, 0, .35),
                  size=(1, 2), watts=85, kelvin=5300)
```

Assign the materials with [parts.py](../../scripts/parts.py) or the mesh's material slots. Align the area source with the opening that admits the light. A long white reflection on the curved brass should describe the shape of that window. If the window already lets in enough light, skip the emitter. Position and size determine the highlight's location and width. Power changes brightness.

## Preserve the shape in reflection

On polished metal, trace reflection rays from the near edge, middle and far edge with [the staging tools](staging.md). If all three return the same bright sky, look for a darker part of the surroundings the metal could reflect. In a studio setup, a narrow flag outside the frame can break up the bright band. Check that the reflection describes curvature at normal viewing size. Reduce wear if scratch marks read before the shape.

On clear droplets or glass, inspect what the camera can see through the material. Check wall thickness, normal orientation, contact, transmission bounces and the shadow path to the supporting surface. A dark spot under a clear bead can indicate a blocked light path. Compare against a nearby dry patch. Preserve the reflection at the rim while restoring detail beneath the center.

## Choose the finish

- Use `stone`, `plaster`, `wood`, `paint`, `steel` or `brass`. An optional third positional argument sets **linear RGB**. Give painted metal a dielectric paint finish. Assign the metal to exposed hardware.
- Use applied object scale. For timber, choose the long local axis of the board (`axis="X"` by default). Growth bends affect color, polish and relief together. Cycles varies grain across objects and disconnected mesh islands. Check a moving object for texture swimming and a row of similar parts for visible repetition.
- Steel and brass start as turned metal. Use the lathe axis (`axis="Z"` for cylinders built by `parts.cyl`). For a flat sheet, use `kit.surface("Sheet", "steel", brush="linear", axis="X")` with the local axis along the brush strokes. Inspect a grazing highlight for fine striations. If they shimmer at delivery size, lower the grain frequency and reduce bump strength.
- Start near `wet=.55` for isolated patches, `wet=.72` for a rain-soaked surface or `dust=.3` for an undisturbed shelf. Both options take 0–1 and use world slope to favor upward faces. Higher wetness floods more of the procedural hollows. The value controls a threshold, so the covered fraction varies with the geometry and scale. Author a [specific mask or water volume](surfaces.md) when drainage, foot traffic or a waterline matters.
- Inspect one representative section at final viewing distance within the allowed preview budget. Preserve the strongest edge and contact shadow. Fix slope, scale or light direction before increasing samples. Check another angle for missing thickness if the shot permits movement.

## Size the grain for the camera

Override just the properties you measured. Omitted values keep the preset.

```python
brass = kit.surface("Turned collar", "brass", grain_mm=.5, relief_mm=.012,
                    roughness=.24, variation=.15)
stone = kit.surface("Damp limestone", "stone", grain_mm=18, relief_mm=1.2, wet=.65)
```

| Control | Effect |
| --- | --- |
| `grain_mm` | Positive length of the fine noise in millimetres, measured across the grain. This is an approximate texture scale. The broad pattern stays unchanged. |
| `relief_mm` | Peak-to-valley bump span in millimetres before strength and wetness. Zero leaves the mesh normal intact. |
| `roughness` | Dry base from 0 to 1. The polish pattern ranges from 0.10 below to 0.15 above that value, clipped to 0–1. Water has its own finish. |
| `variation` | Fractional color variation from 0 to 1. At `.15`, dry color ranges from 85% to 115% of the base. Zero keeps color uniform while preserving polish and relief. |

Estimate how wide a mark of that size appears with [detail.py](../../scripts/detail.py). This example measures a horizontal stroke facing a 60 mm lens from one metre away.

```sh
python3 "$R/scripts/detail.py" - --width-mm .5 --normal 0 -1 0 <<'JSON'
{"size":[1440,960],"sensor_width_mm":36,
 "anchors":{"start":[-0.03,1,0],"end":[0.03,1,0]},
 "frames":[{"frame":0,"eye":[0,0,0],"target":[0,1,0],"lens_mm":60}]}
JSON
```

The 0.5 mm mark spans **1.2 pixels**. At two metres it spans just 0.6 pixels. If the grain disappears, let a broader change in polish or mineral color carry the surface detail. Increasing bump depth on subpixel marks can add sparkle. Use the [actual surface normal, focus and delivery size](../scene/detail.md) for your shot.
