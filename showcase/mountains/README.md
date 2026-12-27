# Mountain

Scroll through the [opening arch](https://haoming9527.github.io/realistic/). One Blender render supplies the mountain in the doorway and the full panorama. As you scroll, [page.js](../../web/page.js) enlarges the view through the arch and fades the warm tint. The mountain and the moving mist share the same crop and zoom. This is a showcase built with Realistic, separate from the paired benchmarks.

The opening render is **3840 × 2920**. The extra height leaves room for the portrait crop. The arch and the full view share one responsive source. Compact touch screens have a smaller download at the same resolution. The standard desktop versions at 1920 × 1460 and 3840 × 2920 use lossless WebP.

## Explore the model

Drag across the [mountain](https://haoming9527.github.io/realistic/#mountains) to circle the summit in either direction. Drag down to rise above the ridge. On phones, swipe sideways to turn, pinch to zoom and drag vertically while zoomed in. Zoom out to 1× to scroll the page. The wheel and plus and minus keys change magnification up to 4×. Arrow keys turn and tilt, End shows the back, and Home, Escape or a double-click restores the opening shot.

The [Blender export](../../web/media/mountain.glb) records the original camera-facing terrain. [orbit_relief.py](orbit_relief.py) extracts the central crest and joins it to new slopes built from the Eiger and Mönch surveys. The reverse and surroundings are a fictional reconstruction. The height field keeps the top surface of overhangs. [orbit.py](orbit.py) packs elevation in decimetres and sunlight and sky exposure into a 2049 × 2049 grid and a 1025 × 1025 version. [orbit_stone.py](orbit_stone.py) derives a repeating detail texture from the SWISSIMAGE rock sample.

[model.js](../../web/model.js) controls a camera 5.3 km from the summit. [terrain.js](../../web/terrain.js) draws the landscape in WebGL 2 from that camera. Rock, snow, sunlight and fog use world coordinates. Turning reveals new faces and sight lines. Resetting returns to the original Blender render, which also serves as the fallback without WebGL 2.

The viewer loads one terrain grid on approach and prepares the GPU after the entrance. Compact screens, coarse pointers and devices reporting limited memory or bandwidth use the smaller grid. The renderer skips patches outside the camera, draws the closest ones first and reduces resolution and geometry if the GPU falls behind. After movement stops it draws one detailed frame at the device's quality limit. The orbit camera samples the valley fog up to the first visible slope. The original moving mist runs only in the opening view.

## Mist in the browser

[depth.py](depth.py) projects the scene triangles separately at both resolutions. Each depth map records the nearest rock in 50 m steps. Two overhead maps record ground height, the heights at which the sun and western sky clear the terrain, and the distance to the rock blocking the western light.

[air.js](../../web/air.js) moves droplets through a WebGL 2 volume at the top of the still cloud bank. Low wisps cross the western spur in front of a slower, higher layer. The shader samples nearby billows along the path to the bright sky so one can shade another. Where a pixel straddles a cliff, it weights the two light paths by the area on each side of the edge.

Where the two winds meet, dry air breaks the cloud into smaller lobes. One front folds back over the main bank. The shader takes shorter steps inside the fold and samples nearby droplets for fine shadows. A 3D texture stores the shape of each lobe and how it faces the bright sky. The central ridge hides the sun from this part of the valley, but diffuse light still reaches it through the western pass. The shader adds skylight, reflected light and direct sun in linear space and converts the result to sRGB once per pixel.

On large displays the mist starts at up to 2304 × 1752 with the 4K depth map. After two consecutive frames finish on time, the browser can raise the resolution to 3840 × 2920. If two successive checks find the GPU still busy on the same large frame, the browser returns to the initial limit. This changes only the mist. The mountain stays at full detail. The mist limit is 1920 × 1460 when the viewport is 760 CSS pixels wide or narrower, or the primary pointer is coarse.

The camera grain stays fixed as the droplets move. The shader adds a little luminance variation where thick mist would hide the grain of the underlying still. Returning to the opening camera resumes the live mist once scrolling settles. Drawing stops when the valley leaves the screen. Visitors who prefer reduced motion can move the camera manually without animated mist. Browsers without WebGL 2 display the still.

## Source and reconstruction

Terrain and aerial survey ©swisstopo. The build uses 28 matching squares of [swissALTI3D 2019](https://www.swisstopo.admin.ch/en/height-model-swissalti3d) and [SWISSIMAGE 2018](https://www.swisstopo.admin.ch/en/orthoimage-swissimage-10) at 2 m spacing. Six 2025 swissALTI3D tiles at 0.5 m spacing supply a closer view of the rock. Two 204.8 m square samples from the finer SWISSIMAGE grid supply the texture of exposed rock and loose stone. See the [terms of use](https://www.swisstopo.admin.ch/en/terms-of-use-free-geodata-and-geoservices).

The foreground uses Amal Kumar’s [Marble Cliff 05](https://polyhaven.com/a/marble_cliff_05) from Poly Haven ([CC0](https://polyhaven.com/license)). [stone.py](stone.py) packs ambient occlusion, filtered displacement and diffuse brightness into a single image called `Folds · marble`. Two sets of joints cross the rock at different angles, one at the scan’s original 20 m scale and one at 46.1 m. The same cracks affect surface relief and mineral staining. Sediment softens that detail in sheltered pockets.

The pass is fictional. The original doorway illustration was AI-generated for Realistic. [ridge.py](ridge.py) measures the skyline and the illuminated diagonal ridge in the [original doorway](../../web/media/arch.png). It uses the lighter rock bands to estimate where the face projects, integrates the relief along each elevation, and tapers it into the shadowed flank. Depth is an artistic estimate from a single view. The editable mesh carries the exposed rock and grain as material attributes.

[erosion.py](erosion.py) and [alpine.py](alpine.py) fit the larger landforms from the Eiger and Mönch area to the doorway. [chutes.py](chutes.py), [bench.py](bench.py) and [deposits.py](deposits.py) shape the channels, ledges and deposits that define the contours.

[escarpment.py](escarpment.py) samples the finer survey in sections tilted up the north wall. [face.py](face.py) fits those sections under the illuminated diagonal. Where fractures reach the skyline, broken limestone slabs project a few pixels above the measured profile. The summit stays fixed. Below the crest, runoff and debris move downhill through branching channels. Fine stone gathers on the banks and the shader darkens damp channels. [talus.py](talus.py) scatters loose stone on the finished central ridge. [ledge.py](ledge.py) breaks the eastern end of that ridge along inclined beds below the snowfield, outside the doorway.

Look just below the sun. This side of the shoulder faces away from it. Light from the western pass and the sky picks out pale calcite where wind has stripped the weathered surface. Six fractured blocks frame three clefts in the ridge. Three smaller ledges follow the slope of the shoulder. They break up the skyline without moving the highest point.

[firn.py](firn.py) builds a closed mesh of old snow on the central ridge. It traces a sheltered route from the upper basin down a gully, exposes rock ribs at the source and clips the snow to the rock along the melt line. A small isolated patch needs a supporting shelf near its lower edge. The mesh builder samples the horizon in 16 directions to estimate where dust collects. On distant peaks, [alpine.py](alpine.py) estimates snow cover from the aerial survey and [deposits.py](deposits.py) adjusts it for slope and shelter.

On the eastern summit, [cirque.py](cirque.py) fills gullies in the lee of rock ribs and banks snow against projecting ledges. Slides cut into the crust, leaving raised banks along the bends and a broader deposit at the foot of each run. The `Scoured ice` attribute exposes darker, smoother ice in the cut. The `Snow shelter` attribute measures how much of the surrounding surface rises above the snow. Meltwater cuts channels along the exposed edges. [moraine.py](moraine.py) seats fallen rocks in the thinning snow below an outcrop. Small notches in the skyline taper off within a few metres while the larger folds extend down the face.

[saddle.py](saddle.py) rebuilds `East shoulder` and `High saddle` on inclined grids. A continuous section of the surveyed cliff crosses the saddle. Overhangs expose the undersides of projecting beds and shade the rock below. Where the cliff folds through itself, the builder checks the triangulated mesh and separates the crossing surfaces. [rubble.py](rubble.py) fits broken ledges along that rim and casts rays to find support for fallen blocks. It checks the contact points beneath each block and fits smaller fragments into the gaps.

[spurs.py](spurs.py) builds the western spur and the two nearest crags from the finer survey. Fractures cut through the rim and extend down the face. A channel cuts across the rock beds on the southern ridge, widening into a debris fan. [blocks.py](blocks.py) cuts slabs along fracture planes and chips their corners. Each slab’s projected size in the 4K frame determines how finely to resolve its edges. Fissures can cross several faces of one stone. The foreground rock faces use the same mineral grain across the intact beds and the fallen blocks. On the blocks, the `Fracture` attribute exposes deeper pits in the newly split faces. Smaller fragments fill gaps where a slab meets the slope.

[aerial.py](aerial.py) estimates how much of the air between the lens and each vertex receives sunlight. The material uses the `Sunlit path` attribute to limit warm haze in the shadow of a ridge. The central wall and both distant peaks sample the horizon in eight directions. Their `Sky exposure` attribute controls moisture in rock and weathering in snow. Three rays toward the western pass test which parts of the limestone are exposed to wind. Abrasion leaves these surfaces paler than the sheltered joints.

[range.py](range.py) bakes the terrain attributes after placing the snow and loose stone. Area lights model sections of sunlit cloud across the eastern bowl and the near pass. Rock ribs interrupt that light and cast shadows across the drifts.

[stone.py](stone.py) removes broad lighting differences from the aerial samples and packs their local contrast into the project. [mineral.py](mineral.py) shades the rock and builds the valley cloud. Cycles traces light through the cloud and the compositor filters scattered light separately to preserve sharp rock edges. In dim light, the compositor averages color across adjacent samples while retaining each pixel’s luminance.

[sky.py](sky.py) aligns the visible disk with the Cycles sun. Filaments of ice cloud attenuate the disk and the glow around it together. Before exposure, the lens model spreads 1.7% of the incoming light across neighboring pixels. This lowers contrast on the ridge closest to the bright sky.

## Rebuild

Run from the repository root with [uv](https://docs.astral.sh/uv/), Python 3.10 or newer, Blender 4.0 and FFmpeg with `libwebp`. Blender’s own Python must be able to import NumPy. Use a fresh output folder. [terrain.py](terrain.py) downloads the survey tiles and three cliff maps, verifies the SHA-256 digest of each assembled grid and map, then removes the temporary tile copies.

```sh
uv run --with numpy --with pillow python showcase/mountains/terrain.py ./out
blender -b --factory-startup --python-exit-code 1 -P showcase/mountains/range.py -- ./out --snow --4k
```

Append `--cuda` on a CUDA build with a supported GPU. The website uses `--snow` for the editable `Ochre ridge · Firn` mesh, the limestone exposed along its rim and the detailed drifts on the eastern summit. Omit the flag for a bare central ridge and simpler distant snowfields.

Blender saves `out/mountains.blend` and renders `out/mountains.png` at 3840 × 2920. Omit `--4k` for a 1920 × 1460 preview with the same geometry and camera. For the website, encode the three images from the full render and export all four maps from its saved scene.

```sh
ffmpeg -i out/mountains.png -c:v libwebp -lossless 1 -compression_level 5 out/mountains-4k.webp
ffmpeg -i out/mountains-4k.webp -c:v libwebp -preset photo -quality 100 -compression_level 6 -frames:v 1 out/mountains-mobile-4k.webp
ffmpeg -i out/mountains.png -vf scale=1920:1460:flags=lanczos -c:v libwebp -lossless 1 -compression_level 5 out/mountains.webp
blender -b out/mountains.blend --python-exit-code 1 -P showcase/mountains/depth.py -- out/mountains-depth.png out/mountains-sun.png out/mountains-wind.png out/mountains-depth-4k.png
uv run --with pillow python showcase/mountains/check.py out/mountains-4k.webp --match-relief
uv run --with pillow python showcase/mountains/check.py out/mountains.webp --match-relief
```

For the interactive model, make NumPy and SciPy available to Blender's own Python. The [exporter](export_model.py) includes a local package setup example. Open only a trusted project and run

```sh
blender -b ./out/mountains.blend --python-exit-code 1 -P showcase/mountains/export_model.py -- ./out/mountain.glb
uv run --with numpy --with scipy --with pillow python showcase/mountains/orbit.py out/terrain.npy out/mountain.glb out/mountain-orbit.png
uv run --with numpy --with pillow python showcase/mountains/orbit_stone.py out/detail/rock.npy out/mountain-rock.jpg
```

Copy `mountain.glb`, the three WebPs, the four opening maps, both `mountain-orbit*.png` grids and `mountain-rock.jpg` into `web/media/` and serve `web/` over HTTP. Rebuild the scene and maps together after changing the terrain or lighting. The haze calculation, depth exporter and opening mist shader assume a level camera at the origin looking along +Y. Keep their projection in sync if you change the camera.

[check.py](check.py) compares the solar disk and 526 points along the skyline against the [original arch](../../web/media/arch.png). `--match-relief` checks the center, thickness, contrast and groove pattern of the diagonal ridge at 17 cross sections. It allows the color to change. Add `--match-palette` if you also want to test against the colors of the original illustration.
