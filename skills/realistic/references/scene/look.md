# A light path you can test

For a film under [blind review](../review/blind-review.md), use the permitted views and numerical checks only. Keep other experiments for interactive work or unrestricted stills.

## Establish exposure before dressing

Work in scene-linear light. Decode color textures once, treat normals, roughness, occlusion and height as data. Check a neutral surface, dark recess and bright specular at the same exposure. Keep the high range until the output transform. Use one display transform and disclose SDR versus actual HDR delivery. A bright SDR movie can come from a linear HDR render.

Trace each important source through the view. For direct sun, match the sky direction to shadows and highlights. Check for an unintended duplicate in the environment. For broad sky light, compare open and sheltered surfaces. At a window, compare light coming through the pane with what it reflects at grazing angles. A tiny lamp can stay visible to camera and glossy rays while a matched area source supplies local spill. Count its energy once and disclose the approximation.

Set material scale from the object. Separate body color, fine normals and roughness. When the light or eye moves, check that a highlight shifts while a painted mark stays attached. Trace any wear to handling, weather or exposure. Avoid adding ambient occlusion where the lighting already accounts for it.

## Choose the visible surface

Start with the renderer's physically based material that best matches how the surface interacts with light. Identify what the camera sees at a boundary. Opaque paint on metal behaves as a dielectric. A chip can expose reflective metal. A transparent varnish contributes a separate reflection above the visible grain. Use a coverage mask for adjacent finishes and a layered shader for a coating over a base. Use transmission for a clear body and scattering where light spreads inside it.

Match the light source's apparent size and check what the surface can reflect before tuning roughness. Compare a broad face and a grazing edge under the same light. Preserve a clean finish where the reference is uniform. Add maps or procedural variation only for features that affect the view. If the outline changes, model that change in shape.

Check the actual map layout and scalar multipliers after import. For packed occlusion, roughness and metalness in red, green and blue respectively, [Blender](../blender/pbr-maps.md) leaves occlusion separate and [Three.js](../three/pbr-maps.md) uses the red channel for it. The [Godot helper](../../scripts/godot/kit.gd) reads roughness from red and takes scalar metalness. Split the maps or use native channel assignments for packed inputs. In [Unreal](../unreal/guide.md), trace the assigned instance through its parent material to verify the active masks. A slot name alone cannot establish the response.

## Static or live

- Fixed lights and geometry can use traced indirect light, a UV bake or a spatial probe field. Cover the route including under overhangs. Space probes close enough to stay on the correct side of dividers. Pad UV charts and keep a consistent world-to-bake transform. Recompute affected lighting when emitters, occluders, openings or albedo change.
- View-dependent highlights and reflections, carried lights and moving shadows need a response during motion. A planar mirror view needs a reflected eye and target, a correct clipping plane and exclusion of the mirror from its own pass. A local cube probe should fall back gracefully beyond its volume. Screen-only reflections lose anything just outside the frame.
- For a small [diffuse bounce approximation](../three/bounce.md), divide a sunlit patch into area elements. Let incident irradiance be E, linear reflectance r, outgoing diffuse radiance L = E r / π. Add to a receiver's irradiance L times the two positive facing cosines times element area divided by squared distance, only along visible paths. Subdivide large or near patches. Multiply by the receiver's own r / π for outgoing radiance. Test against a traced sample. This one-bounce model omits glossy transport and further bounces.

## Prove an effect

Where [controlled tests](experiments.md) are permitted, change one input that should affect a visible surface. Choose a nearby control with a different light path. For indirect light, change the color of a contributing surface at similar luminance and recompute the bounce. Compare the shaded receiver and control at fixed exposure. If both shift together, check for another light path or a shared display adjustment.

If a light moves offscreen but its image should remain in a mirror, check visibility from the mirrored eye. For exposure adaptation, follow a transition between light and shade. Compare the recovery of bright and dark detail with the intended timing.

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
| Glass looks painted black | Trace the outside reflection and transmission through the pane. Check face normals, layer depth and what lies behind the glass. |
| A seam shows sky or a bright line | Check the silhouette, existing depth data, bevel coverage, clip range and coplanar surfaces. Trace both sides of the seam. |
| A bulb disappears or twinkles | Compare linear peak, projected diameter, sample variance and the encoded pixel. Integrate a small emitter's footprint before clipping its energy. |
| Stone looks miniature | Compare course and joint widths with a known feature. Check normal map scale and shadow width against the geometry. |
| The distant city looks pasted on | Check atmospheric separation, depth-dependent motion, setbacks, exposure and what appears behind the foreground during travel. |
| A still passes but the move crawls | Compare neighboring frames when available. Separate stochastic noise from undersampled detail, temporal filtering and level changes. |

**A few extreme samples can wash out a whole patch.** Inspect the existing linear image before denoising and glare. Compare the median, upper tail and maximum with a nearby textured surface and an intended bright source. If a few isolated peaks spread into a white patch after glare, check their light paths before changing exposure.

Check source size, aim, power and surface normals. If rare outliers persist and sampling is limited, a per-sample cap can reduce variance at the cost of energy. Choose it from the actual exposure. Verify that texture returns and intended bright sources and shadows survive.

When the shot calls for lens effects, derive glare from bright energy, defocus from focus distance and motion blur from shutter timing. Check against the existing clean frame when available.
