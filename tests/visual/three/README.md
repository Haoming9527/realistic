# Three.js lighting and surface checks

The studio shows a glazed jug, unglazed clay and brushes in warm light from a divided window. The pier shows a bollard, rope and fishing boat beside wet concrete in overcast light. Each scene has a wide and a close view.

Run `npm ci --ignore-scripts` once in the repository root with Node.js 18 or newer. The runner stages the pinned Three.js modules and addons locally for Chrome or Playwright Chromium and keeps renders outside the tracked source.

```sh
uv run --with playwright --with pillow tests/visual/three/run.py --gpu require --out .work/quality/three
```

Use an unused output path. Omit `--gpu require` to allow labeled software rendering. The PNGs named `start` and `detail` are byte copies of the two browser views. Each report records the exact URL parameters, renderer, resolution and image hashes.

Each pair uses one seed, geometry, camera, light direction, palette and nominal material parameters. Both use antialiasing, shadow maps, ACES tone mapping, contact masks and the same water reflection shader where applicable. The baseline uses standard materials, a directional light, hemisphere fill and a gradient environment. The treatment uses the kit's lighting rig and mapped surfaces together. Neither condition contains a target photograph. This test measures the combined effect of the two helpers on fixed scenes. It does not measure how often an agent chooses them or how much each helper contributes.

For a repeatability check on the same browser and hardware, compare corresponding images across two runs.

```sh
uv run --with playwright --with pillow tests/visual/three/run.py --gpu require --baseline .work/quality/three --out .work/quality/repeat --max-change 0.001
```

A change threshold detects drift. Judge quality separately using anonymous full-size images. These scenes draw once, so the browser's animation callback timings do not measure sustained rendering speed.

## Neutral requests

- **Studio** — Show the workbench of a sunlit pottery studio, with a teal glazed jug, terracotta vessels and brushes in warm side light from a divided window.
- **Pier** — Show a working harbor on a damp overcast day, with an iron mooring bollard, thick coiled rope and a fishing boat beyond the wet quay.

## Check indirect light in isolation

The separate [divided wall test](bounce.html) places the sunlit floor below the camera crop. Switching the floor from blue to red should change the shaded left wall. An opaque partition shields the right side. The test checks both patches in real Chromium captures using the same light and exposure.

```sh
REALISTIC_BROWSER_TEST=1 uv run --with playwright --with pillow python -m unittest discover -s tests -p test_browser_check.py -k bleeding
```
