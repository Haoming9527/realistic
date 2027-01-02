# Choose a technique for a visible problem

Start from one observable failure or a needed effect. These optional commands illustrate separate searches. Use terms from the brief. Read only the most relevant results. Use the engine the scene actually runs on. A name in this index does not mean a specific build, GPU or browser supports the feature.

```sh
python3 "$R/scripts/techniques.py" --list
python3 "$R/scripts/techniques.py" "foot placement" --mode offline
python3 "$R/scripts/techniques.py" "wall light leak" --mode interactive --limit 2
python3 "$R/scripts/techniques.py" "Cloud Shadows" --json
```

The offline search matches terms, abbreviations, symptoms and test language. For a single family pass an exact heading, for example `--category Water`. Results are leads. Favor a direct match to the evidence. If a search misses, try a shorter term or browse the relevant file. Each tab-separated row gives the family, related names, applicable medium, symptom, intervention and check.

- [Lighting and shadows](../techniques/lighting.tsv)
- [Reflection, tracing, image stability and performance](../techniques/transport.tsv)
- [Materials and geometry](../techniques/surfaces.tsv)
- [Atmosphere, water, foliage, lenses and staging](../techniques/setting.tsv)
- [Animation, physical effects, interaction and audio](../techniques/movement.tsv)

## Match the effect to the shot

Translate a request for better graphics into an observable change. For example, “As the camera passes the pool, keep the tile pattern fixed, let the sunlit bands move with the ripples, and leave the dry coping in shade.” Choose only the rows the scene needs.

| Cue | Technique and starting point | Check in the shot |
| --- | --- | --- |
| Different surfaces all look plastic | [Choose the visible layer](look.md#choose-the-visible-surface) and check reflection coverage before adjusting roughness. | Paint retains its body color where exposed metal reflects the environment. |
| Pixelated edges or shimmering detail | [Locate the aliasing or resolution loss](detail.md#diagnose-aliasing) before choosing a filter. | The affected edge or pattern reads clearly without softening nearby detail. |
| Grain stretches or slides | Use **texture mapping** with measured repeats, aligned UVs and linear data maps in [Blender](../blender/pbr-maps.md) or [Three.js](../three/pbr-maps.md). | A knot stays fixed to the moving wood while its highlight shifts. |
| Leaf, lace or grille has a rectangular border | Use **alpha masking** in [Blender](../blender/pbr-maps.md#alpha-masking) or [Three.js](../three/pbr-maps.md#alpha-masking). Give close edges that reveal thickness real geometry. | Holes survive in the silhouette and shadow. There is no dark fringe against the sky. |
| Stone ridges should break the outline | Use **tessellation and displacement** in [Blender](../blender/pbr-maps.md#silhouette-displacement) or [Three.js](../three/pbr-maps.md#silhouette-displacement). Reserve bump or normal maps for finer relief. | The profile changes at grazing angles without cracks, floating objects or excessive triangles. |
| Light shafts in dusty air | Use [volumetric lighting](../blender/scattering.md#volumetric-lighting-through-a-window) with a bounded medium and shadowed light. | A shutter interrupts the beam. Clear foreground air retains contrast. |
| Light spreads inside wax or skin | Set [subsurface scattering](../blender/scattering.md#backlit-wax) distances in proportion to the asset. | Thin areas soften in backlight while thick areas hold contrast and glints stay sharp. |
| Pool floor under moving water | Use [refractive caustics](../blender/surfaces.md#focus-sunlight-through-water). A projected real-time approximation needs a submerged receiver mask, light visibility and the same wave phase. | The bands follow the waves and respect shadows. They stay on the bed when the camera moves. |
| A hand grips a moving handle | Bind to a [skeletal rig](../blender/rigging.md). Use inverse kinematics during contact and match the pose at release. | Measure grip drift relative to the handle. Check the elbow bend and the mesh between keys. |
| Repeated forks in a crown or flash | Use [fractal branching](../blender/branching.md) with a fixed seed. Taper limbs and shorten successive branches. Anchor a lightning channel at the strike. | Each child joins a parent. The crown keeps its shape and nearby objects catch the flash. |

For [Godot](../godot/guide.md) or [Unreal](../unreal/guide.md), apply the same checks using the project's renderer, materials and skeleton. Verify shadow masks, deformation and timing after import. Describe any baked or projected substitute and where it stops working.

## Apply the result

1. Predict a visible change and specify a nearby detail that should stay intact. Use scene units, pixels, time or a visual relationship the shot can reveal.
2. Test a cause before changing the finish. For a contact problem, measure the gap in the support’s coordinates and check whether sliding, clearance or a fixed connection is intended.
3. Choose a compatible method. For example, a reflection that needs offscreen content may require traced rays, a planar pass or a local probe. Account for each contribution once. Keep the display transform fixed through the comparison.
4. Measure again, save the before and after values, and inspect the result. For a live-action film, respect [the blind review](../review/blind-review.md). Use data, shader math and existing passes between rounds. Confine new pictures to the two or three selected frames. Interactive tests are for the running experience.
5. Check the result at viewing size. If the measurement passes but the defect remains visible, [isolate the next cause](field-checks.md) before changing the effect again.
