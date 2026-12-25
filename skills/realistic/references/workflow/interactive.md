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

Use [blind review](../review/blind-review.md) on two or three repeatable views from the real application, including an approach and an off-axis view. Use exactly one fresh independent reviewer each round. By default, fix visible defects and repeat until all views and the set pass. If you [ask the user to review those views](../review/blind-review.md#ask-for-human-review), wait for their decision. Even after acceptance, check controls and continuity in motion.

## Check the walk in a real browser

1. Walk with real controls. Look down, turn back, approach a bright opening and stray from the planned route. Watch for shimmer, exposure pumping and sliding shadows. Save the failing pose, facing direction and movement that revealed it.
2. Replay the route with project tests or a **development-only** pose setter. Lock time, seed and exposure. Disable sway, grain and jitter. Wait for assets and verify that the requested pose has rendered. Keep debug controls out of the shipped build.
3. For a doorway blink, place the camera a tiny distance to either side of the threshold with orientation fixed. Repeat the pair facing back. A distant wall should change little more than in two captures from one pose. Isolate room culling, reflected visibility, fog and probe blending. Save the regression test and repeat the actual crossing with effects restored.
4. Test touch on a target device, resize, pause, resume and reload cold. Show a useful view while loading and log asset or console errors. Exercise recovery for missing files, context loss and an unsupported graphics backend. Test and label any still or video fallback.
