# Where did the highlight go?

A lamp may illuminate a wall while staying invisible in polished brass. Before changing the material, check whether the camera can see the lamp in the surface. Use this test for a Blender **area light** and a known patch of metal, water, glass or ice. For a luminous mesh or another visible object, use the [reflected sightline check](sightline.md).

```sh
blender -b scene.blend --disable-autoexec --python-exit-code 2 -P "$R/scripts/glints.py" -- \
  --surface '^Brass' --light 'Window panel' --columns 96
```

Use the exact light object name and a case-insensitive pattern for the surface. For animation pass the frame you are checking to `--frame`. For a narrow strip add `--region .4 .5 .6 .7` using the left, top, right and bottom of the patch in fractions of the full picture. Increase sampling if the source is small.

- **No surface hits** means the first step is [checking what blocks the camera](blocking.md).
- **No aligned paths** means none of the sampled ideal reflections reached the emitting side within the light's spread. Check the surface normals, emitter size and orientation. The script accounts for the finite shape of rectangular, square, disk and elliptical sources.
- **Aligned, with few open paths.** Follow the named obstacles. A small break in a reflected strip of light can reveal contact. An unintended partition covering the entire source needs investigation. Only use `--through` for layers you can reasonably approximate as optically clear.
- **Open paths, disabled source.** Inspect render visibility, power, color and glossy visibility. If a light was excluded to avoid double lighting, restore just the missing reflection where appropriate. Confirm that diffuse illumination and other materials stay unchanged.
- **Open paths, enabled source.** Inspect the receiving shader, roughness, linked receivers, active light nodes, samples, optical blur and denoising on the next allowed picture.

## Place a reflection

Choose a small `--region` where a highlight should appear. If all sampled rays miss the fixture but one intersects its extended plane within the beam, `placement` reports where to center the lamp on that ray. It picks the shortest lateral move to center on a sampled point. The script leaves the scene untouched.

Read `blocker` first. A named object would still interrupt the proposed reflection. With a clear path and a movable source, keep the orientation and set the lamp's **world** position to `center_world` in Blender units. Respect fixed practicals, mounting limits and locks. Check the same patch again and confirm the new direct light and shadows suit the shot. A proposed position alone never counts as a hit.

## Limits

The script samples the active camera without rendering. It follows one ideal reflection about each geometric face normal, stopping at the lamp plane. It uses evaluated viewport geometry. It cannot establish brightness, see shader transparency, resolve light linking, or predict smooth shading, a normal map or a broad rough reflection. It reports a linked collection for manual verification. Scaled or sheared rigs and node-driven lights warrant a check in the actual renderer.

`ready` requires an open aligned path and an enabled source. A miss exits 1 and invalid input exits 2. Keep visual approval separate. One successful ray through a meter-wide panel says little about a highlight that must be readable in motion.
