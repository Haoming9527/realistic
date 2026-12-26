# A place to explore

Describe what the visitor can do and what they should see. Choose a free walk, constrained path or guided orbit to suit the brief. Label a panorama tour clearly. These checks apply to an interactive deliverable. For film work under [blind review](../review/blind-review.md), keep to the selected stills and skip additional views and test passes.

> Walk from a sunlit station platform under the canopy and turn around. Light off the paving reveals a route map in shade. Sidestep and watch the roof trusses slide across a puddle while the grit stays put.

For [Godot](../godot/guide.md) or [Unreal Editor](../unreal/guide.md), verify the native viewport first. Test the walk in a running build on the intended renderer. Apply the pose and return checks below with engine controls.

For Three.js, start with the [lighting and materials kit](../three/three-kit.md) and optional [walk controller](../three/walk.md). Before committing to a large scene, [project each requested subject](../three/framing.md) at both wide and close camera positions. Include small attachments and the base. [Trace important joins](../three/framing.md#check-the-visible-connection) from each camera. Compare sky, shadows and glossy surfaces when changing the environment. A separate sky dome can hide the light source still reflected in every surface. Then capture the working room with [browser_check.py](../three/browser-check.md). If a live preview fails, diagnose that first. A failed capture leaves review open.

## Walk one room before expanding

- Make one space navigable early. Set eye height and field of view against a familiar object. Include a close approach, a reverse view and a way back. Walk right up to an opening. The sliver of world beyond it may now fill the view. Share a working preview and let the first walk guide what to build next.
- Set step limits and sweep the body against floors and walls. Subdivide long time steps. Drive footfalls and subtle camera motion from grounded distance traveled **after collision resolution**. Pushing into a wall or turning in place should produce no strides. Offer reduced motion and start audio on user input.
- Support pointer or touch, keyboard alternatives and reset. Hand off a guided camera at its actual pose. Clear keys and drags on blur and clamp elapsed time after suspension.

## Divide the work

Set a frame budget on the target device. At 60 Hz the whole frame has 16.7 ms. Record actual render dimensions, cold load, shader warm-up and median and 95th percentile frame times along the route. Time GPU passes where supported. If the route misses its budget, [compare measurements](../scene/progress.md) for the same camera poses and device. Optimize the measured bottleneck. Check that distant silhouettes, reflections and authored variation survive the change.

Choose the split according to what changes. Use [look development](../scene/look.md) for light paths and material checks.

- **Fixed daylight.** For a sunlit plane facing a shaded wall, [bake a single diffuse bounce](../three/bounce.md). For larger scenes use [Three.js probes](../three/hybrid.md) for local indirect light or [bake in Cycles](../blender/bake-indirect.md) offline into lightmaps for architecture and irradiance probes for moving or unmapped objects. Keep direct sun and sky separate from bounce. At fixed exposure, disabling bounce should dim the route map while leaving direct shadow boundaries intact. If the sun moves or openings change, plan how to refresh the affected light.
- **Moving light and shadow.** Cache visibility for fixed lights and blockers. Update shadows for moving casters and carried lights. If a handheld beam needs bounce, sample lit surfaces near the beam and check visibility to each receiver. Test the far side of a thin wall for leaks.
- **Changing viewpoint.** Keep shine and shadows out of base color. Use shader normals and roughness to distinguish intact glaze, chips and grout. Sample local reflection probes for broad gloss. A sharp reflection in still water may warrant a planar pass from a mirrored camera. Cull from each pass's viewpoint so an offscreen truss can still appear in water or cast a shadow.
- **Clear water.** Show a submerged cue through one transmitting interface. Reflections gain strength at grazing angles. Disturb the surface normals around an impact point, fade wave amplitude with distance and keep the splash connected to the falling stream. Check that the waterline meets the container and that a submerged object changes appearance across it.
- **Display.** Preserve linear HDR values through lighting and apply one output transform. Test tone-mapped SDR and verify HDR output on supported hardware before claiming it. If the route crosses large brightness changes, meter the scene so a passing glint cannot darken the room. Adapt quickly into brightness and more slowly into shade.

## Review the actual world

Choose two or three repeatable views in the application at release display settings. Include an approach and an off-axis view. If the crop changes on a narrow screen, use one of those views for that layout. Record pose, field of view, viewport and pixel ratio. With [`prepare --view`](../review/review-log.md#prepare-a-film-or-interactive-set), keep the numbers, order and each picture’s own dimensions fixed through repairs.

Submit the set together for [blind review](../review/blind-review.md) to one fresh independent reviewer per round. By default, repair and repeat until every view and the set pass. If you [ask the user to review those views](../review/blind-review.md#ask-for-human-review), wait for their decision.

## Check the release build

1. Revisit the approved poses on the target device. [Compare framing and materials](delivery.md#match-the-approved-views) at each recorded size. For responsive layouts, resize or rotate. Check that the subject stays visible and any separate image, depth or mask layers stay aligned.
2. Start cold at each target size. Verify which assets the release build or deployed page actually loads. For browser images check `currentSrc`. For rendered scenes inspect texture dimensions and render buffer size. Watch for a preview left in place after loading or a low-resolution fallback stretched on a dense display.
3. Use real controls. Look down, turn back, approach a bright opening and stray from the route. Watch for shimmer, exposure pumping, sliding shadows and abrupt detail changes. Save the failing pose and movement.
4. Isolate a glitch with project tests or a **development-only** pose setter. Lock time, seed and exposure. Disable sway, grain and jitter. Wait for assets and verify the rendered pose. For a doorway blink, compare a tiny step across the threshold with a stationary pair. Repeat facing back. Check culling, reflections, fog and probe blending. Retest the crossing with effects restored. Keep debug controls out of the shipped build.
5. Test touch, pause, resume and reload. Show a useful view while loading and log errors. Exercise recovery for missing files, context loss and an unsupported graphics backend. Test and label any still or video fallback.
