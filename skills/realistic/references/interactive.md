# A place to explore

Decide how the visitor gets around. A free walk, a constrained path and a guided orbit imply different obligations. Respect the brief. Keep a continuous ground plane, depth and coherent lighting wherever the visitor can go. If supplying a tour of panoramas, describe it as such.

## Get to the first view

- Start with an eye at a plausible height and a lens that can see both a human-scale object and its surroundings. Keep vertical lines stable unless the viewer looks up. A first-person route needs a standing surface, ground clearance, walls, step limits, and a way back out. Sweep the camera body against geometry across a time step. At low frame rates, subdivide motion rather than tunneling.
- Choose a reachable close subject, a way to look back and a visible continuation at the boundary. Spend the first pass on one space with these properties. Give the user a working preview early enough for the first walk to influence the rest.
- Prefer direct touch or pointer input, keyboard alternatives and an obvious reset. Stop a guided camera before handing over control, ease from the actual pose and avoid a jump when returning. Clamp huge deltas after tab suspension. Clear active keys and drags on blur. Support reduced motion and keep sound user-initiated.
- Draw a useful first image while heavier assets load. Report real progress where available. Provide recovery for a missing file, a graphics context failure and a device without the chosen backend. An image or video fallback can still deliver a visit if clearly labeled.

## Divide the work

Profile the target device before choosing a rendering path. Inspect the installed engine version. For Three.js, check the scene's unit scale, color-space annotations, light units, shadow bounds and the final pass. Verify that a post chain does not duplicate tone mapping. Test a standard display before enabling an HDR path. Provide fallbacks for optional features.

Keep static structure, local irradiance and immediate responses distinct. Instance repeated objects with stable seeds. Batch architecture by material and location. Recompute a reflection when its contents or observer change. Keep camera-hidden contributors to reflection and shadow passes. Start with good silhouettes and shadow contact. Reduce reflection resolution, work per visible region and pixel ratio before sacrificing the cue the brief depends on. Measure the cost in frame times at a stated viewport and device, including loading and shader warm-up.

## Check the walk in a real browser

Use the project's existing tests or expose a small **development-only** interface to set pose, time, fixed exposure, random seed and individual lighting contributions. Wait for an explicit assets-ready and rendered state. Verify a requested pose was applied. Capture the same camera after disabling one contribution. Do not ship a remote execution or debug console.

Check the route with actual keys or touch as well as any scripted poses. Inspect the starting frame, a glance down, the brightest point, a seam approached from each direction, the view back, and one unexpected viewpoint. Resize to a phone, pause and resume, and try a cold reload. Record console and asset failures. A good desktop capture does not verify touch input. Check motion across a seam, shadows during movement, steps against a wall, temporal shimmer and exposure pumping. Save a reproducible bad pose before fixing it.
