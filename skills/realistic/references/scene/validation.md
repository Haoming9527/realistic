# Test the behavior the scene depends on

Identify what should change, where it should be visible and what should stay put. Use [validate_scene.py](../../scripts/validate_scene.py) with existing controlled captures from any renderer. Respect the render allowance. Skip checks that require extra frames during film review.

Choose one or more behaviors directly with `--plan`. No particular object or scene is required. For example, if changing a light source should brighten one region, use `--plan lighting`. For two independent sources, make separate plans. Derive the expected response from the scene.

| Behavior | Optional aliases | Controlled change | Expected evidence |
| --- | --- | --- | --- |
| `lighting` | `window`, `lamp` | Enable a source or unblock a path | The receiving patch brightens |
| `shadow` | `occluder` | Block light outside the sampled camera rays | The predicted patch darkens |
| `bounce` | `indirect`, `color-bleeding` | Change a hidden donor from blue to red at similar luminance and refresh any cached transport | A shaded receiver gains red and loses blue |
| `reflection` | `mirror`, `wet-floor` | Move a reflected bright feature with the camera locked | Its old reflection darkens and its destination brightens |
| `continuity` | `doorway`, `lod-boundary` | Cross a boundary a small distance in each direction | Both directions stay within noise and parallax limits |

Alternatively, use `--brief` or `--prompt-file` for suggestions from common English terms. Check for negation and ambiguity. In an existing manifest, supply either `cues` or a `brief`, never both. Unknown text does not establish a pass. For effects outside this table, define a project-specific test and evaluate it separately.

Set `BEHAVIOR` to one relevant test and `PLAN` to a new manifest path. Fill in capture paths, measured regions and tolerances before running the second command.

```sh
python3 "$R/scripts/validate_scene.py" --plan "$BEHAVIOR" > "$PLAN"
# After completing the manifest
python3 "$R/scripts/validate_scene.py" "$PLAN"
```

Use matched lossless SDR frames, the same viewport and color transform. Freeze time, seed, exposure, grain and temporal jitter. PNG decoding uses local FFmpeg. 8-bit PPM needs only Python 3.9+. Resolve file paths from the manifest folder. Keep the input manifest and JSON result together.

## Check the interaction in the existing view

- **Weight.** If a grip or support looks loose, trace the load across the joint. Check which edge disappears behind the other and where the surfaces meet. Seat a rigid part against its stop. Show compression only where the force and material justify it.
- **Clearance.** Before closing a gap, check the phase of the action. A release needs separation. Trace the cast shadow onto the receiving surface under the actual light. A small distant source can keep the shadow sharp even across a gap.
- **Light.** If a bright feature looks painted on, establish whether it emits light or reflects it. For a source, compare a nearby surface facing it with a similar patch behind a blocker. Check the direct light path before adding glow. Preserve the difference between exposed and sheltered areas.

## Light and reflection checks

Use non-overlapping rectangles `[left, top, width, height]` in pixels from the top left. Sample `receiver` at the predicted effect and `control` at a similar surface shielded from the change. Keep clear of clipping, moving edges and direct views of the changed source. For reflections, use the old highlight as `receiver` and its new position as `arrival`. Keep both outside the moving object's silhouette.

Example for a divided wall in a 400 × 200 viewport with a blue and red donor pair.

```json
{
  "cues": ["indirect"],
  "captures": {
    "bounce": {
      "before": "blue.png", "after": "red.png",
      "receiver": [60, 90, 80, 90], "control": [260, 90, 80, 90],
      "min_signal": 12, "max_drift": 1
    }
  }
}
```

Calibrate `max_drift` from the largest absolute RGB channel mean change in unchanged repeats. Choose a larger `min_signal` for the smallest useful response. Both raw and control-subtracted signals must reach that minimum. Values are 8-bit display differences. Light, shadow and reflection checks use luma. Bounce checks both color channels separately. For stronger evidence, [block the indirect path](experiments.md#can-the-hidden-surface-light-the-wall) and confirm the color response disappears.

## Crossings and results

For continuity, follow [the two-way crossing procedure](experiments.md#does-the-doorway-blink). Fill `before`, `after` and two independent `reverse` paths. Set `threshold`, `max_fraction` and `max_tile_pixels` from repeat and same-side controls. Inspect the returned worst tile and peak location before adjusting a transition.

A completed check exits 0 when all selected responses pass, 1 for failed measurements and 2 for missing or invalid evidence. A pass covers only the measured response at these views. Verify geometry, attribution of the effect and the whole image independently.
