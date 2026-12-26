# Choose a technique for a visible problem

Start from one observable failure or a needed effect. The commands below illustrate separate searches. Use terms from the brief. Read only the most relevant results. Use the engine the scene actually runs on. A name in this index does not mean a specific build, GPU or browser supports the feature.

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

1. Predict a visible change and specify a nearby detail that should stay intact. Use scene units, pixels, time or a visual relationship the shot can reveal.
2. Test a cause before changing the finish. For a contact problem, measure the gap in the support’s coordinates and check whether sliding, clearance or a fixed connection is intended.
3. Choose a compatible method. For example, a reflection that needs offscreen content may require traced rays, a planar pass or a local probe. Account for each contribution once. Keep the display transform fixed through the comparison.
4. Measure again, save the before and after values, and inspect the result. For a live-action film, respect [the blind review](../review/blind-review.md). Use data, shader math and existing passes between rounds. Confine new pictures to the two or three selected frames. Interactive tests are for the running experience.
5. Check the result at viewing size. If the measurement passes but the defect remains visible, [isolate the next cause](field-checks.md) before changing the effect again.
