# Choose a technique for a visible problem

Start from one observable failure or a needed effect. Read only the most relevant results. Use the engine the scene actually runs on. A name in this index does not mean a specific build, GPU or browser supports the feature.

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

## Apply the result

1. Write a prediction in scene units, pixels, time or a visible relationship. For example, with a rigid blade planted on level ice, the lowest steel point stays at ice height while the cuff follows the shin. A glide allows horizontal travel. A planted walking foot should stay fixed relative to its support.
2. Check the inputs before changing a shader. Inspect the mounting gap and the evaluated joint transforms at rest and under load. A contact shadow cannot fix a hovering sole.
3. Choose one compatible method. In a path tracer, trace a reflection of an off-camera lamp. In a browser, a planar pass or a local probe can supply missing offscreen content. Account for each source once. Use one display transform, and keep that transform fixed through a lighting test.
4. Measure again, save the before and after values, and inspect the result. For a live-action film, respect [the blind review](../review/blind-review.md). Use data, shader math and existing passes between rounds. Confine new pictures to the two or three selected frames. Interactive tests are for the running experience.
5. Record what was enabled, what was measured, observed limitations and which tempting alternatives were excluded. Promote a repeatable finding to a [field check](field-checks.md).
