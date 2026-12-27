# A place to explore

Describe what the visitor can do and what they should see. Choose a free walk, constrained path or guided orbit to suit the brief. Label a panorama tour clearly. These checks apply to an interactive deliverable. For film work under [blind review](../review/blind-review.md), keep to the selected stills and skip additional views and test passes.

Study [real views](../scene/reference.md#find-evidence-for-what-the-camera-sees) from a comparable eye height and distance. Choose a movement that tests the requested effect. For example, a sidestep should move a reflection across a wet surface while the surface marks stay put.

For [Godot](../godot/guide.md) or [Unreal Editor](../unreal/guide.md), verify the native viewport first. Test navigation in a running build on the intended renderer. Apply the pose and return checks below with engine controls.

In Three.js, keep the project’s own setup or adapt the [lighting and materials kit](../three/three-kit.md) and [walk controller](../three/walk.md) when useful. Before committing to a large scene, [project each requested subject](../three/framing.md) from representative positions visitors can reach. Include small features needed to recognize it. [Trace important joins](../three/framing.md#check-the-visible-connection) from each camera. Compare sky, shadows and glossy surfaces when changing the environment. A separate sky dome can hide the light source still reflected in every surface. Then capture the working view with the project’s tools or [browser_check.py](../three/browser-check.md). If a live preview fails, diagnose that first. A failed capture leaves review open.

## Test one interaction before expanding

- Make one part of the experience usable early. Check the camera height and field of view against a known dimension. Try the limits of the controls. A close approach can reveal the space beyond an opening, while an orbit can expose the back of the subject. Let the first working preview guide what to build next.
- For a walk, set step limits and sweep the body against obstacles. Subdivide long time steps. Drive any footfalls or camera bob from grounded distance traveled **after collision resolution**. Pushing into a wall or turning in place should produce no strides.
- Support the intended input devices, keyboard alternatives, reduced motion and reset. Start any audio on user input. Hand off a guided camera at its actual pose. Clear keys and drags on blur and clamp elapsed time after suspension.

## Divide the work

Set a frame budget on the target device. At 60 Hz the whole frame has 16.7 ms. Record actual render dimensions, cold load, shader warm-up and median and 95th percentile frame times along the route. Time GPU passes where supported. If the route misses its budget, [compare measurements](../scene/progress.md) for the same camera poses and device. Optimize the measured bottleneck. Check that distant silhouettes, reflections and authored variation survive the change.

Choose the split according to what changes. Use [look development](../scene/look.md) for light paths and material checks. For a repeatable defect, keep the smallest failing route and one nearby route that already works. Replay both after a repair and when adding a new area. A light that respects the original blockers can still leak through newly loaded geometry.

- **Fixed light paths.** In Three.js, [bake a single diffuse bounce](../three/bounce.md) between suitable planes or [use probes and maps](../three/hybrid.md) for small fixed sets. For complex static meshes, [Cycles can export indirect lightmaps](../blender/bake-indirect.md). Check the native lighting path in [Godot](../godot/guide.md#choose-a-check-for-the-view) or [Unreal](../unreal/guide.md#choose-a-lighting-path). At fixed exposure, disabling bounce should dim the surface it reaches while leaving direct shadow boundaries intact. Recompute affected transport when contributors change.
- **Moving light and shadow.** Cache visibility for fixed lights and blockers. Update shadows for moving casters and carried lights. If a handheld beam needs bounce, sample lit surfaces near the beam and check visibility to each receiver. Check for leaks behind any thin barriers.
- **Changing viewpoint.** Keep shine and shadows out of base color. Use shader normals and roughness for changes in surface finish. Sample local reflection probes for broad gloss. A sharp reflection in still water may warrant a planar pass from a mirrored camera. Cull from each pass's viewpoint so offscreen objects can still appear in reflections or cast shadows.
- **Clear water.** Check transmission against a feature below the surface and look for stronger reflections at grazing angles. If something strikes the water, start ripples at the impact point and let them weaken with distance. Where water meets a solid, follow the waterline and check how submerged detail changes across it.
- **Display.** Preserve linear HDR values through lighting and apply one output transform. Test tone-mapped SDR and verify HDR output on supported hardware before claiming it. For adaptive exposure, meter the scene so a passing glint cannot darken the whole view. To mimic eye adaptation, respond faster when entering bright light than when returning to shade.

## Review the actual world

Choose two or three repeatable views in the application at release display settings. Cover the main interaction and the angle or distance most likely to reveal a defect. If the crop changes on a narrow screen, use one of those views for that layout. Record pose, field of view, viewport and pixel ratio. With [`prepare --view`](../review/review-log.md#prepare-a-film-or-interactive-set), keep the numbers, order and each picture’s own dimensions fixed through repairs.

Submit the set together for [blind review](../review/blind-review.md) to one fresh independent reviewer per round. By default, repair and repeat until every view and the set pass. If you [ask the user to review those views](../review/blind-review.md#ask-for-human-review), wait for their decision.

## Check the release build

1. Revisit the approved poses on the target device. [Compare framing and materials](delivery.md#match-the-approved-views) at each recorded size. For responsive layouts, resize or rotate. Check that the subject stays visible and any separate image, depth or mask layers stay aligned.
2. Start cold at each target size. Verify which assets the release build or deployed page actually loads. For browser images check `currentSrc`. For rendered scenes inspect texture dimensions and render buffer size. Watch for a preview left in place after loading or a low-resolution fallback stretched on a dense display.
3. Use real controls. Try the main interaction, then test the limits of travel and any available return path. Watch for shimmer, exposure pumping, sliding shadows and abrupt detail changes. Save the failing pose and movement.
4. Isolate a glitch with project tests or a **development-only** pose setter. Lock time, seed and exposure. Disable sway, grain and jitter. Wait for assets and verify the rendered pose. For a doorway blink, compare a tiny step across the threshold with a stationary pair. Repeat facing back. Check culling, reflections, fog and probe blending. Retest the crossing with effects restored. Keep debug controls out of the shipped build.
5. Test pause, resume, reload and touch where supported. Show a useful view while loading and log errors. Exercise recovery for missing files, context loss and an unsupported graphics backend. Test and label any still or video fallback.
