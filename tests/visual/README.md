# Visual checks for changes to Realistic

These small scenes exercise the rendering helpers directly. Compare the two versions of one scene at a time. Both use the same geometry, camera, subject and output size for the pair. Each scene has different lighting and material demands.

| Engine | Scene | Inspect both the wide and detail views |
| --- | --- | --- |
| [Cycles](blender/) | Brass telescope | Do machining lines wrap the tube and does the walnut grain run along the boards? |
| [Cycles](blender/) | Stone arcade | Do reflections follow the columns and fade where the rain cannot reach? |
| [Three.js](three/) | Pottery studio | Does the window appear in the glazed jug while raw clay stays diffuse? |
| [Three.js](three/) | Wet quay | Are rope fibers, worn paint, iron and damp concrete distinguishable? |

Follow the engine links to render each pair from the repository root. Keep images and ballots in a fresh local directory. Use the original full images, without crops or retouching. For example, after the Three.js run, prepare the pottery pair with

```sh
python3 skills/realistic/scripts/compare_views.py prepare .work/quality/three/studio .work/quality/vote-studio --mode walk --views start detail
```

Give one fresh independent reviewer the neutral scene request in the engine guide and only the files in the new `blind/` directory. Save the returned JSON in that directory as `vote.json`. Decode the preference only after scoring.

```sh
python3 skills/realistic/scripts/compare_views.py report .work/quality/vote-studio .work/quality/vote-studio/blind/vote.json
```

Use `--mode still` for Blender. Retain the first results, any losses, and the reason for each revision. Check the six scores and the protected details. If two versions of the same fixture change geometry or framing together, judge within each pair. Scores from different versions can move for reasons unrelated to the helper.

These comparisons isolate rendering changes in shared scenes. To evaluate agent behavior, run [independent sessions](../../skills/realistic/references/review/comparison.md) with the same brief and report each session’s tools and constraints. A preference between prototypes is separate from [production approval](../../skills/realistic/references/review/blind-review.md).
