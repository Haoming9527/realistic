# Window light in Blender

This optional demo shows how window light reveals contact and surface relief. It builds an editable tabletop set with an arched opening, plaster walls and a stone ledge. The sample subject is a fluted ceramic vase with an olive sprig. Use the set only when it fits the brief. For other settings, [work from the requested scene](build-and-replay.md).

## Make an editable set

Use Blender 4 or later with Cycles and AgX. Start a fresh background process, without an existing project open. Run from your project folder and choose a new filename for each scene.

```sh
blender -b --factory-startup --python-exit-code 1 -P "$R/scripts/starter.py" -- \
  --output window.blend
```

The script builds and saves the scene without rendering. The geometry and material nodes are generated locally. No downloads, external texture files, add-ons or API keys are needed.

For a subject that belongs on this ledge, omit the vase and sprig with `--empty`. Choose a new output file.

```sh
blender -b --factory-startup --python-exit-code 1 -P "$R/scripts/starter.py" -- \
  --output ledge.blend --empty --elevation 23
```

The ledge is at Z = 0 in metres. Start near X = −0.083, Y = 0. Seat the object on its real contact surface. For scale, the supplied vase is about 16 cm across and 22 cm high. The camera, architecture and subject live in separate collections. The sun elevation defaults to 17 degrees and accepts 1 through 70. At a high angle, the opening may cut off the light entirely.

## Read the light

On the full example, [check the visible vase and its direct sunlight](blocking.md).

```sh
blender -b window.blend --disable-autoexec --python-exit-code 2 -P "$R/scripts/blocking.py" -- \
  --subject '^Vase' --light 'Afternoon sun' --columns 64 --min-direct 100 --min-lit 60
```

Read the ratio of lit to visible samples. Try the same probe on `'^Back wall'`. Some rays should meet the window surround or the objects on the ledge. Turn the sun upward and check which paths close. A ray count can test placement before sampling expensive indirect light.

## Optional framing preview

Use this only when an extra framing preview is allowed for a single photograph. Skip it during film review and when the user allows one render. Start from a saved copy in a fresh process. Keep the same light, lens, crop and view transform. Choose a new output prefix.

```sh
blender -b --disable-autoexec window.blend --python-exit-code 2 \
  --python-expr "import bpy; s=bpy.context.scene; s.render.resolution_percentage=33; s.cycles.samples=8; s.cycles.use_adaptive_sampling=False" \
  -o //framing- -f 1
```

On the included set this produces a 594 × 396 framing check with at most 8 samples per pixel. Use it for silhouette, overlap and broad light. Fine surface noise and small highlights need the full picture. These overrides disappear when Blender exits. For other Cycles scenes, keep a lower existing sample count or resolution and check for compositor outputs before running.

## Make the photograph

```sh
blender -b --disable-autoexec window.blend -o //window-light- -f 1
```

This writes `window-light-0001.png` next to the scene. Use a fresh prefix to preserve earlier versions. Sampling time depends on the device. Look for a cast shadow that describes the opening, the thin unglazed foot meeting its own shadow and highlights that change as the glaze pools in each groove. Check the leaf silhouettes where the sprig turns toward the light.

For a finished photograph, [submit the single picture for independent review](../review/blind-review.md). A user changing the subject, light or camera creates a new picture to judge. A film uses its own [two or three locked keyframes](../workflow/film.md).
