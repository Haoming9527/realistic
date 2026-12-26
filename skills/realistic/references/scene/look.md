# A light path you can test

For a film under [blind review](../review/blind-review.md), use the permitted views and numerical checks only. Keep other experiments for interactive work or unrestricted stills.

## Establish exposure before dressing

Work in scene-linear light. Decode color textures once, treat normals, roughness, occlusion and height as data. Check a neutral surface, dark recess and bright specular at the same exposure. Keep the high range until the output transform. Use one display transform and disclose SDR versus actual HDR delivery. A bright SDR movie can come from a linear HDR render.

Start with a source that belongs in the scene. A clear afternoon has a shared sun direction across sky, shadows, glass and highlights. Check for a second sun inside the environment. An overcast sky has broad directional structure and occlusion under awnings. At night, group lamps into families with different color and throw. A window needs room depth or parallax, a luminous interior, and reflected street light at grazing angles. A tiny source can be visible to camera and reflection rays while a matched area source supplies local spill. Avoid counting that energy twice. Distinguish this approximation from traced illumination.

Use a surface's real scale. Separate body color, micro-normal and roughness. Test glancing angles and rotate the light. A stationary painted highlight on a wet floor gives away the material. Put dust on horizontal ledges, drips below joints and handling marks around a latch. Reserve high contrast for a few edges and contact zones. Do not apply ambient occlusion a second time to a fully traced scene.

## Static or live

- Fixed lights and geometry can use traced indirect light, a UV bake or a spatial probe field. Cover the route including under overhangs. Space probes close enough to stay on the correct side of dividers. Pad UV charts and keep a consistent world-to-bake transform. Recompute affected lighting when emitters, occluders, openings or albedo change.
- View-dependent highlights and reflections, carried lights and moving shadows need a response during motion. A planar mirror view needs a reflected eye and target, a correct clipping plane and exclusion of the mirror from its own pass. A local cube probe should fall back gracefully beyond its volume. Screen-only reflections lose anything just outside the frame.
- For a small [diffuse bounce approximation](../three/bounce.md), divide a sunlit patch into area elements. Let incident irradiance be E, linear reflectance r, outgoing diffuse radiance L = E r / π. Add to a receiver's irradiance L times the two positive facing cosines times element area divided by squared distance, only along visible paths. Subdivide large or near patches. Multiply by the receiver's own r / π for outgoing radiance. Test against a traced sample. This one-bounce model omits glossy transport and further bounces.

## Prove an effect

See [experiments.md](experiments.md) for the test procedure and a two-way threshold check. Choose a shaded matte patch reached indirectly and a nearby control with a different light path. Disable auto-exposure, temporal jitter, bloom and changing noise. Hide the donor from the crop. Save a baseline, then change just the donor from muted blue to red at similar luminance. Recompute indirect light. Compare **only the shaded receiver** and control with [the crop tool](../tools.md). The receiver should shift red relative to the control. Also inspect a blocked receiver or disable the indirect channel. If both patches move together, suspect grading or a fill. One A/B result supports the specific path. It cannot certify a renderer.

Test a reflection by moving sideways until its bright source leaves the screen. Its reflection should still follow the geometry. Move the source separately. For adaptation, pan from bright sky into shadow and record a short strip. Highlights should settle quickly on entry to brightness and shadow detail should return gradually after turning away. Keep adaptation off for comparisons.

## Check the first view

Use the existing preview at the requested crop. Pick only rows that apply. Check the revision on the same view before adding detail elsewhere.

| Visible symptom | Check the cause | What should survive the repair |
| --- | --- | --- |
| Identical stains or a checkerboard of highlights | Compare neighboring pieces at similar depth. Does each local coordinate system restart the same mask? Drive shared exposure, runoff and puddle height in a common physical space. Keep cut grain and edge damage local. | A reflection can cross a joint and break at a real ridge. Designed spacing stays regular. |
| Wear looks like camouflage | Compare mark widths to a familiar nearby feature. If fine grain competes with a seam or fastener at phone size, check scene units, texture filtering and color contrast. Let roughness or small normal changes carry fine texture. | The surface reads as a material from a distance. Scratches and creases appear close up, concentrated where the object is handled. |
| A row of openings reads as painted dots | Follow one near and one oblique sightline through the recess. Check thickness, shadow, the reflected environment and whatever lies behind the opening. Include only what the light permits. | The view changes with angle. A legitimately dark interior can still have a rim and a reflected edge. |
| Every fitting has the same bright outline | Trace a highlight back to its source. Look for missing overlaps, supports and cast shadows. Check roughness separately from base color. | Nearby parts interrupt the reflection. The featured surface still catches the key light. |
| Lights turn the surroundings into a second subject | Squint at the existing frame. Compare the brightest reflected patch with the intended subject. Check fixture aim, beam spread and the receiver's roughness before changing exposure. | The eye returns to the subject while the direction and time of day remain clear. |

Keep the original settings for a matched comparison. If changes improve one region but erase a stronger cue, restore the stronger version and narrow the repair. Do not spend another round on the same settings.

## Read the failure

| What you see | Isolate before changing the look |
| --- | --- |
| Glass looks painted black | Toggle the outside reflection, pane transmission, then the room behind it separately. Check face normals and layer depth. |
| A seam shows sky or a bright line | Check a silhouette and depth pass, bevel coverage, clip range and coplanar surfaces. Inspect a slightly offset camera. |
| A bulb disappears or twinkles | Compare linear peak, projected diameter, sample variance and the encoded pixel. Integrate a small emitter's footprint before clipping its energy. |
| Stone looks miniature | Compare course and joint widths to a known feature. Test the same wall with the normal map off, then with a grazing key. |
| The distant city looks pasted on | Check atmospheric separation, depth-dependent motion, setbacks, exposure and what appears behind the foreground during travel. |
| A still passes but the move crawls | Disable temporal filters, hold seeds, inspect neighboring crops. Separate stochastic noise from undersampled detail and level changes. |

**A white patch can come from very few samples.** Inspect the existing linear image before denoising and glare. Compare the median, upper tail and maximum in the affected patch, plus a nearby textured surface and an intended light source. In one ice reflection the median stayed near 0.26 but a few values exceeded 4,000. After glare, most of the patch displayed as white. Darkening the entire picture would have cost the rest of the shot.

Check the size, aim and power of the source and the surface normals first. Distinguish a persistent reflected light from rare, extreme contributions. Where more samples cannot fit the budget, a per-sample limit in the renderer can reduce variance at the cost of energy. Choose it from the actual exposure. Check the intended bright sources and shadows again. In the same shot, the affected patch recovered its texture while the 95th percentile of a tree's lights stayed at 217 on a 0–255 scale. A stable still cannot establish temporal stability.

Add restrained glare from bright energy, depth of field from an actual focus distance, and motion blur from the shot clock. Compare the clean frame before accepting any lens effect. A camera treatment cannot supply missing geometry.
