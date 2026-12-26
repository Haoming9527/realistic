# Cycles material and lighting checks

Run from the repository root with Blender 4.0+ on the path. Use a fresh output folder for each revision. Append `--cuda` to the Blender command on a machine with a compatible device.

```sh
for subject in telescope cloister; do
  for mode in before after; do
    blender -b --factory-startup --python-exit-code 1 \
      --python tests/visual/blender/study.py -- "$subject" "$mode" .work/quality/replay/blender
  done
done
```

Each run renders `start.png` and `detail.png` in `.work/quality/replay/blender/<subject>/<mode>/` at 1280 × 720 with Cycles, AgX, up to 128 samples, a fixed seed and no denoiser. The geometry, transforms, camera, focus and resolution are shared across each pair. Small rounding differences are possible across devices and runs.

- **Telescope** — Photograph a vintage brass telescope on a walnut workbench in a warm window light, with the knurled pivot and eyepiece in close-up. Both use the same area lights. Compare the existing procedural Principled materials in `parts.mat` against `blender_kit.surface`. Watch for grain direction, brass highlights that follow the eyepiece curve and a legible dial edge.
- **Cloister** — Photograph a vaulted stone arcade after rain, with warm morning sunlight entering through open arches and reflecting on wet tiles. Both use the same paved mesh and sun direction. Compare procedural stone, a glossy pavement and a warm Sun with cool ambient fill against the surface helpers, a patchy wet coat that dries toward the sheltered wall and the morning sky preset. Check whether reflections follow the arcade without obscuring paving joints.

Use [matched-view review](../../../skills/realistic/references/review/regression.md) in still mode with `--views start detail` on each subject. This measures the rendering helpers on controlled assets. It cannot determine whether an agent using the whole skill beats an independent unassisted agent.
