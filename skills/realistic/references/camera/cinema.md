# Two ways into a live-action brief

Use one of the paths below. Aim for a world the camera could visit from any side. For a new offline project, Blender with Cycles and AgX is a practical starting point. Preserve an existing pipeline that already delivers the requested result. A choice of engine or display transform alone cannot establish realism.

## Build a new place

1. Pick a real measurement that constrains the rest. For a railway platform, use the local track gauge or a known train dimension. Record uncertainty. Fit one near landmark, the subject and at least one distant edge in the same metric space. Compare several real views of the site or of comparable construction.
2. Block simple volumes and the route first. Set the sensor, eye level, lens, shot boundaries, focus target, intended speed and foreground crossings. Check sampled transforms, occlusion, clearances and screen travel. A low-cost layout can be judged in the editor. During a stills-only review, spend **all** render work on the two or three selected frames. Keep paths editable through the end.
3. Finish the set in depth. Provide returns behind walls, true recesses, believable interiors, undersides, backs, rails and supports. Give masonry thickness, glass two faces where refraction matters, fabric folds at contact and moving foliage a point of attachment. Use scans or UV maps to describe surfaces. No camera-bound scenery, panorama of the subject, stitched facades, forced perspective or painted-on shadows. Reserve a distant sky for light and distant atmosphere.
4. Distinguish deliberate repetition from incidental variation. A tower has a structural bay rhythm. Its rooms differ in depth, occupancy, blinds, reflected light and use. An evergreen has a growth habit. Each bough differs in weight, droop, tip density and gaps. Resolve round silhouettes and highlights with sufficient geometry. Avoid visibly faceted people, wrapping paper skin and identical copies.
5. Choose one recent event and one long-term process. Trace each to where the evidence should survive. A skater pushes off on one blade, leaves an arc and sends ice chips toward the boards. A brass handrail shines on the grip and darkens below the fasteners. Let shelter, slope and maintenance interrupt the pattern. People are optional.
6. Test practical lights, shadow penumbra, bounce, weather, materials and optics together on the intended shots. Follow [look.md](../scene/look.md). Freeze the camera and use [blind-review.md](../review/blind-review.md) before committing to the movie.

## Refine an existing sequence

1. Keep the source editable and preserve the original edit. Record resolution, frame rate, frame range, cuts, camera transforms at subframes, focal length, horizon, focus, subject positions, light direction and any intentional softness. For video alone, track several depths and persistent silhouettes. Report an approximate match when the original camera data are unavailable.
2. Select the same two or three revealing instants for every comparison. Tie each defect to a place and a cause. If the figure appears to float, check sole height, weight transfer, bounce and the contact shadow. If the facade appears to glow uniformly, trace an actual window from room to pane to reflected receiver. Keep story, staging, camera and pace locked.
3. Correct geometry, surface response, light transport and exposure in that order when those causes apply. A different lens, fog, crushed shadows, heavy grain or a new crop can hide a failure. Keep details visible enough for the reviewer to judge. Where an established shot is intentional, preserve it.
4. Check the same frame numbers and compare projected landmarks against the baseline. Confirm the edit and camera transforms numerically. Run [blind review](../review/blind-review.md) on each revision. If further work is needed, make a visible correction. Repeated findings call for replacing the failing method.

## Camera and display checks

- Work in scene-linear light. Decode albedo and color images with the correct input transform. Treat normal, displacement, roughness and mask data as numeric. Keep highlight headroom in the working file and apply the view transform once. Check the actual encoded pixels.
- Set focus by distance. Let field of view, pupil size, depth and shutter account for blur. At 24 fps a 180° shutter integrates about 1/48 second. Sample motion inside each shot, retaining contacts and direction through the exposure. Keep depth cues restrained and motivated by air and light along the path.
- Compare one real camera image under similar conditions. Study shadow density, bright edges, falloff, reflections, material response at grazing angles and distant contrast. Add scatter or texture only where the comparison warrants it. Keep a clean grade available.

## Handoff

For a cinematic build, deliver the editable scene alongside the movie and a concise review log. In Blender, pack permitted textures, preserve named objects and animation, bind shot markers, save the intended frame range, and reopen in a fresh process to check cameras, assets and settings. Supply external grade, simulation caches or build instructions where the scene alone cannot reproduce the result. State missing dependencies and any distribution limits.

Record each round in plain language. Include the detailed evidence, explanation, suggested action and acceptance check from the reviewer. Then report the actual fix and any remaining uncertainty. Reuse existing frames for crops. Never count a self-check as the independent review.

| Round and frames | Verdict per view and overall | Up to five visible findings and locations | Change and evidence in next review |
| --- | --- | --- | --- |
| Example, 24 and 168 | A passes, B fails. Set fails. | B, lower left. A hard white strip replaces the railing reflection. | Model the actual fixture behind the glass. Check the broken reflected edge on B in the next round. |

Include the first passing round if any, final scene revision, render count and technical verification. Record [user acceptance](../review/blind-review.md#ask-for-human-review) separately from the blind verdict. While approval or a user decision is pending, state that the full movie is on hold. Keep private paths, secrets and unlicensed references out of a shared log.
