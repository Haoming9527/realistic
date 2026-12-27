# Direct the eye with light and color

Start with the first thing a viewer should notice at thumbnail size. Name a second cue that gives it meaning. A bright instrument face can lead to a hand in shadow. A dark ridge can lead to a strip of daylight beneath the clouds. In a low-key interior, a subtle edge may matter more than a brighter subject.

Choose an approved [target](reference.md#set-the-target-before-building) for this relationship. Record the intended light source, which side it reaches and where its effect should stop. Preserve deliberate differences in weather, palette and composition. Without a suitable image, sketch the order of light and dark in words and check it visually.

## Follow the light in the picture

If a source should reveal a surface, cover just the source on the displayed image. Look for the lit side of a form, a turn into shade and a shadow or reflection that places it. Use the existing picture. No extra render is needed. When the light itself is the subject, preserve its prominence and check its effect on the surroundings instead.

| What you see | What to test | What to keep |
| --- | --- | --- |
| The source draws the eye but its target is unreadable | Check the emitting face, beam direction, falloff and blockers together. A visible fixture and a separate light can point different ways. Aim or shield them together where appropriate. | The motivated spill and the surrounding light that establishes time or place |
| A shadow looks cut out | Check caster geometry, source extent and the gap to the receiver. For a broad source, widen the penumbra with distance while keeping contact tight. | Contact shadows and intentional hard light |
| Highlighted details dissolve into clutter | Follow one continuous contour through an overlap to its attachment. Test silhouette, depth and local light before multiplying small parts. | Meaningful occlusion and legible negative space |

On the next permitted view, compare the changed area and a second area reached by the same light. For an ambiguous tonal edge, optionally [sample both at viewing size](../review/patches.md#check-an-edge-at-viewing-size). Color alone can separate forms of similar brightness.

## Compare existing pictures

For each selected view, reuse the existing SDR image from Blender, Three.js, Unreal Engine or Godot. Keep camera, exposure, display transform and time fixed between repairs. Use flattened, upright sRGB images. An 8-bit PPM needs only Python. PNG and JPEG require local FFmpeg. Use an existing opaque frame from an HDR pipeline after its intended display transform.

Build a comparison manifest from the two pictures. Use the actual paths, feature names and regions. Compare similar materials away from edges and glare. This example tests the direction of the key on two sides of one form.

```json
{
  "reference": "assets/target.png",
  "capture": "previews/locked.png",
  "focus": "lit face",
  "regions": {
    "lit face": [0.35, 0.35, 0.08, 0.12],
    "turned face": [0.46, 0.35, 0.08, 0.12],
    "background": {
      "reference": [0.75, 0.3, 0.07, 0.15],
      "capture": [0.8, 0.4, 0.07, 0.15]
    }
  }
}
```

Use fractions `[left, top, width, height]` from the upper left. The focus needs at least one separate comparison area. Use paired boxes for matching features at different positions. For an exact rebuild, [measure framing drift](reference.md#measure-framing-error) separately.

Set `REGIONS_FILE` to the manifest path. Add `--sheet` with a fresh output path for a side-by-side comparison.

```sh
python3 "$R/scripts/art_direction.py" "$REGIONS_FILE"
```

Image paths resolve beside the manifest. The optional sheet needs a fresh path in an existing directory relative to the working folder. The reference appears on the left. Use the small previews for layout and the originals for detail. Keep the sheet and JSON private. Give the [blind reviewer](../review/blind-review.md) only the anonymous finished views and neutral question. Stay within the existing frame budget.

## Decide what to change

The [helper](../../scripts/art_direction.py) measures original pixels. JSON reports mean display RGB and luma on a 0–255 scale. All deltas subtract the reference from the capture. Small changes can come from compression or sampling. Compare them against a nearby uniform region before acting.

- Read `focus_minus_region_luma` in order of absolute change. A shift from +45 to −15 means the focus went from brighter to darker than that region. Check a moved shadow or misplaced fill before changing the whole exposure.
- If `delta_luma` is similar everywhere and separation holds, check exposure and output transforms. For a single drifting patch, trace that light path.
- `delta_color_rgb` subtracts the luma change from each channel change. A positive red residual and negative blue one suggest a warmer patch. A shared shift suggests checking white balance. A local shift suggests checking tint, material or nearby bounce.

Pick the largest **unintended** difference. Make one physical correction and check the same areas on the next permitted view. Preserve the strongest original cue. Region averages can hide a wrong shadow edge or silhouette. They cannot establish light direction, fidelity or photorealism on their own.
