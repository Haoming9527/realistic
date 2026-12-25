# Mountain

Scroll through the [opening arch](https://haoming9527.github.io/realistic/). One Blender render supplies the mountain in the doorway and the full panorama. As the camera moves in, the warm tint fades and more of the range comes into view. The texture, width and depth cues of the central ridge stay fixed. Wind carries mist between the nearer slopes. This is a showcase built with Realistic, separate from the paired benchmarks.

## Mist in the browser

[depth.py](depth.py) exports two small maps from the Blender project. The first records the distance along the camera axis to the nearest visible rock. The second records the elevation at which each part of the valley first sees the sun. Both use the camera and light direction in [range.py](range.py).

[air.js](../../web/air.js) samples a moving volume of suspended droplets in WebGL 2. Each ray ends when it reaches rock. The sunlight map keeps the deeper folds in shadow as thinner wisps pass in front of them. The simulation uses a simplified wind field over the cloud bank rendered in Cycles. The page stops drawing the mist when the valley goes out of view. Visitors who prefer reduced motion or use a browser without WebGL 2 see the still.

## Source and reconstruction

Terrain and aerial survey ©swisstopo. The build uses 28 matching squares of [swissALTI3D 2019](https://www.swisstopo.admin.ch/en/height-model-swissalti3d) and [SWISSIMAGE 2018](https://www.swisstopo.admin.ch/en/orthoimage-swissimage-10) at 2 m spacing. Two 204.8 m square samples from the finer SWISSIMAGE grid supply the texture of exposed rock and loose stone. See the [terms of use](https://www.swisstopo.admin.ch/en/terms-of-use-free-geodata-and-geoservices).

The pass is fictional. [ridge.py](ridge.py) measures the skyline and the illuminated diagonal ridge in the [original doorway](../../web/media/arch.png). It uses the lighter rock bands to estimate where the face projects, integrates the relief along each elevation, and tapers it into the shadowed flank. Depth is an artistic estimate from a single view. The editable mesh carries the exposed rock and grain as material attributes.

[erosion.py](erosion.py) samples the north face of the Eiger along a set of parallel lines. The build adjusts each profile to match the original skyline through the arch and uses local contrast from the aerial imagery to vary the stone. It extracts the smaller rock formations from several other parts of the survey by subtracting each area's average slope. Simulated runoff collects in recessed channels. Below the central shoulder, the build fits a plane to another oblique strip of terrain and uses the height above or below that plane to retain connected gullies and ledges. [alpine.py](alpine.py) constructs the surrounding slopes from surveys of the Eiger and Mönch area. It uses the snow in the aerial survey to identify sheltered terrain where sediment collects.

[chutes.py](chutes.py) cuts branching channels through the lower wall and side slopes. It redistributes survey samples along the bent surfaces so a single long face cannot span a whole ledge. [bench.py](bench.py) breaks up the folded shelf below the eastern pass. [deposits.py](deposits.py) measures slope and shelter to collect sediment and snow on protected ledges. On the higher, more distant peaks, drifts bridge small depressions between exposed rocks.

[stone.py](stone.py) removes broad lighting differences from the two samples and packs their local contrast into the Blender file. [mineral.py](mineral.py) applies them across three axes, uses Realistic’s surface tools for small-scale relief and builds a single cloud volume across the pass. Cycles traces light through the cloud and the compositor filters the scattered light separately to keep the rock edges sharp. [talus.py](talus.py) groups angular fragments on the near slopes, with larger blocks on gentle shelves. It cuts intersecting joints below the two nearest crests. On four slopes it casts rays onto exposed ledges, chips the corners of larger blocks and scatters smaller fragments downhill. The build keeps the blocks below the summit outlines. A few chips project into the lower ravine. [sky.py](sky.py) puts the visible disk along the direction of the Cycles sun.

## Rebuild

Run from the repository root with [uv](https://docs.astral.sh/uv/) and Blender 4.0 with NumPy. Use a fresh output folder. The first command downloads the survey tiles, verifies each assembled grid and removes the temporary tile copies.

```sh
uv run --with numpy --with pillow python showcase/mountains/terrain.py ./out
blender -b --factory-startup --python-exit-code 1 -P showcase/mountains/range.py -- ./out
```

Append `--cuda` to the Blender command on a CUDA build with a supported GPU. It writes an editable project and one 1920 × 1460 PNG. To encode the same pixels for the web and check registration against the [arch](../../web/media/arch.png), run

```sh
ffmpeg -i out/mountains.png -c:v libwebp -lossless 1 -compression_level 5 out/mountains.webp
blender -b out/mountains.blend --python-exit-code 1 -P showcase/mountains/depth.py -- out/mountains-depth.png out/mountains-sun.png
uv run --with pillow python showcase/mountains/check.py out/mountains.webp --match-relief
```

Copy the WebP and both maps together into `web/media/` and serve `web/` over HTTP. All three files must come from the same build.

The registration check compares the solar disk and 526 points along the skyline. `--match-relief` checks the center, thickness, contrast and groove pattern of the diagonal ridge at 17 cross sections. It allows the color to change. Add `--match-palette` if you also want to test against the colors of the original illustration.
