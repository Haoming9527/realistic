# Find the first obstruction

Use this on an editable Blender set before refining fine surfaces. Name the required subject and the place where light should land. When both are meant to be visible, ask where each path stops. A foreground screen can hide a jug while an awning outside the frame shadows the counter.

Run from your project folder. Replace the example file, selectors, light and coverage limits with those for your shot. The check uses the active camera, changes no geometry and makes no pictures.

```sh
blender -b room.blend --disable-autoexec --python-exit-code 2 -P "$R/scripts/blocking.py" -- \
  --subject '^Jug' --receiver '^Counter' --light 'Window sun' \
  --columns 64 --min-direct 20 --min-lit 12
```

Use object name patterns for the subject and receiver. Use the exact name for a sun, point, spot or area light. For a large source, check [partial coverage and shadow edges](lightpath.md#broad-and-partly-hidden-lights). The receiver defaults to the subject. Omit the light and receiver to check only the sightline. Counts are sample centers on this grid. Choose minima that represent the intended coverage, not a universal quality threshold.

## Decide what to change

1. **Look at the subject first.** Each `subject_blockers` entry is the first surface hit on rays that also reach the subject behind it, within camera clipping. A large backdrop will never make this list simply by filling the view. A gap with no confirmed blockers suggests checking framing, clipping, scene visibility or sparse sampling. Move a permitted obstruction or restage an action. Do not delete a story element or alter a locked view. A second obstruction may remain.
2. **Follow the light.** The receiver must already be in view. Read `light_blockers` and the counts facing away or outside the beam. Check [how the light test works](lightpath.md). Keep intentional shade. If the wrong patch is lit, test the desired patch with `--region .3 .4 .7 .9` using normalized left, top, right, bottom from the upper left. Check source power separately from geometry.
3. **For a reflection**, add `--reflector '^Mirror' --min-reflected 6`. Use `--min-direct 0` if the subject belongs only in reflection. Compare the successful sample bounds against where the reflection should land. [Inspect the reflected directions](sightline.md) when they miss. Move the subject or reflector only when permitted. Roughness cannot redirect a misplaced mirror.
4. **Recheck the same frame and grid.** Record what gained coverage and what should stay in shade. Use the same region and thresholds. If the paths are open but the effect disappears at viewing size, investigate contrast, transmission and blur on the next allowed picture.

`ready` means the requested sample counts were reached and any required lamp has positive power and color. The script exits 0 for this result, 1 for unmet conditions and 2 for invalid input. It grants no visual approval. Call `blocking.inspect(scene, graph, subject, light=...)` from Blender Python to obtain the dictionary directly. The CLI also accepts `--frame`.

The helper uses evaluated viewport geometry, camera and shadow visibility flags, and one ideal specular bounce. It skips names matched by `--through` along each path. Use that only for genuinely clear layers. It does not evaluate shaders, indirect light, refraction, lens blur, render-only geometry or collection overrides. The camera probe looks through at most 48 layers behind a first obstruction and reports unresolved rays. Dense scenes and thin gaps may need a tighter test. Do the final inspection on the actual pixels.
