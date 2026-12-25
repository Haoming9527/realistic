# Mountain

The [opening view](https://haoming9527.github.io/realistic/) uses one Blender still throughout the passage through the arch. The arch is a separate foreground illustration. The landscape was built with Realistic and sits outside the paired benchmarks.

## Rebuild

From the repository root, run this command with Blender 4.0 and NumPy available in Blender's Python.

```sh
blender -b --factory-startup --python-exit-code 1 -P showcase/mountains/range.py -- ./out
```

Append `--cuda` on a CUDA build with a supported GPU. Use an empty output folder. The script saves the editable project and renders a 1920 × 1460 PNG. To encode the same pixels for the web, run

```sh
ffmpeg -i out/mountains.png -c:v libwebp -lossless 1 -compression_level 5 out/mountains.webp
```

## Match the doorway

The crest profile in [range.py](range.py) follows the central mountain in the [original arch](../../docs/media/arch.png). Six terrain meshes use fixed seeds for drainage and rock variation. A level camera places the low sun above the left shoulder of the high ridge. The frame extends beyond the opening on all sides.

[The page](../../docs/page.js) moves a clipped view of that frame as the arch passes the viewer. The sun and ridges share one transform. The page never needs to render the meshes or load Blender.
