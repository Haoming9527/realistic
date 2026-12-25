# Mountain

Scroll through the [opening arch](https://haoming9527.github.io/realistic/). The camera starts on the original illustration. A Blender still reveals the rock and snow while the summit and solar disk coincide with the illustration. As the opening expands, a single transform carries the entire landscape. This is a showcase built with Realistic, separate from the paired benchmarks.

## Source and reconstruction

Terrain and aerial survey ©swisstopo. The build uses 28 matching squares of [swissALTI3D 2019](https://www.swisstopo.admin.ch/en/height-model-swissalti3d) and [SWISSIMAGE 2018](https://www.swisstopo.admin.ch/en/orthoimage-swissimage-10) at 2 m spacing. See the [terms of use](https://www.swisstopo.admin.ch/en/terms-of-use-free-geodata-and-geoservices).

The pass is fictional. The central mountain uses terrain from the Eiger, and surrounding peaks include terrain from the Mönch. [alpine.py](alpine.py) turns the elevation grid into separate mountain meshes and adjusts their position, aspect, height and profile for the composition. It estimates ice coverage and small-scale rock variation from the registered survey. [mineral.py](mineral.py) uses those estimates, surface slope and fractures to distribute rock and snow. [sky.py](sky.py) places the disk along the same direction as the Cycles sunlight.

## Rebuild

Run from the repository root with [uv](https://docs.astral.sh/uv/) and Blender 4.0 with NumPy. Use a fresh output folder. The first command downloads the survey tiles, verifies each assembled grid and removes the temporary tile copies.

```sh
uv run --with numpy --with pillow python showcase/mountains/terrain.py ./out
blender -b --factory-startup --python-exit-code 1 -P showcase/mountains/range.py -- ./out
```

Append `--cuda` to the Blender command on a CUDA build with a supported GPU. It writes an editable project and one 1920 × 1460 PNG. To encode the same pixels for the web and check registration against the [arch](../../docs/media/arch.png), run

```sh
ffmpeg -i out/mountains.png -c:v libwebp -lossless 1 -compression_level 5 out/mountains.webp
uv run --with pillow python showcase/mountains/check.py out/mountains.webp
```

The registration check measures the skyline at 526 positions and compares the solar center and diameter. The first view shows the original warm illustration. The revealed alpine scene has a different palette, including blue shadows and snow. To measure the color difference as well, add `--match-palette`. That stricter check is intended for a recreation of the original illustration.
