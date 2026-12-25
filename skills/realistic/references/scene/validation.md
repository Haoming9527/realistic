# Test the behavior the scene depends on

Use [validate_scene.py](../../scripts/validate_scene.py) with controlled captures from Blender, Three.js, Unreal or Godot. It reads existing files only. For film review, respect the two or three locked views per round. Skip tests that require additional captures and keep untested claims open.

Start with the user's brief. The planner matches common English terms, then selects one experiment per distinct behavior. Review the inferred cues against the actual scene, especially negations and ambiguous terms. A wet surface may have no measurable highlight. Use `--prompt-file prompt.txt` for a saved brief or `--plan window wet-floor` to specify the cues directly. If two lamps require independent checks, save a plan per lamp.

```sh
python3 "$R/scripts/validate_scene.py" --brief "Sunlight through a window onto wet tiles" > floor.json
# Fill in the paths, patches and tolerances for this setup.
python3 "$R/scripts/validate_scene.py" floor.json
```

For a project that already has a capture manifest, replace its `"cues"` field with `"brief": "your scene description"` to infer checks during execution. The checker requires matching evidence for every selected experiment. It never guesses patches or tolerances. Unrecognized briefs give an input error. Unmentioned phenomena remain untested.

| Scene cue | Change from before to after | Expected response |
|---|---|---|
| `window`, `lamp` | Open a blocked window or turn on one lamp | A surface reached by the light brightens |
| `occluder` | Insert a shadow caster outside the sampled camera rays | The predicted shadow patch darkens |
| `indirect`, `color-bleeding` | Change a hidden donor from blue to red at similar luminance and rebake | A shaded matte receiver gains red and loses blue |
| `mirror`, `wet-floor` | Move a bright reflected object with the camera locked | The old reflection darkens and the predicted destination brightens |
| `doorway`, `lod-boundary` | Cross a boundary a tiny distance in each direction | Both directions remain within the measured noise and parallax limits |

Use matched lossless SDR frames, the same viewport and color transform. Freeze time, seed, exposure, grain and temporal jitter. PNG decoding uses local FFmpeg. 8-bit PPM needs only Python 3.9+. Resolve file paths from the manifest folder. Keep the input manifest and JSON result together.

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

For continuity, follow [the two-way crossing procedure](experiments.md#does-the-doorway-blink). Fill `before`, `after` and two independent `reverse` paths. Set `threshold`, `max_fraction` and `max_tile_pixels` from repeat and within-room controls. Inspect the returned worst tile and peak location before adjusting a transition.

A completed check exits 0 when all selected responses pass, 1 for failed measurements and 2 for missing or invalid evidence. A pass covers only the measured response at these views. Verify geometry, attribution of the effect and the whole image independently.
