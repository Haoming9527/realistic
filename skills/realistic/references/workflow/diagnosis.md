# Trace a visible defect to its cause

## Start a repair

Work on a copy. Lock the camera, crop, timing, focus and grade unless a change is requested. Inspect the supplied view at delivery size. Name the relationship that fails and one successful cue to preserve. With only a picture, separate observations from guesses. With only a scene, inspect evaluated geometry, materials and light paths first.

Take the premise as given. Hold its visible consequences to the same standard in every style. For a grounded chair, [check the join](../scene/assembly.md#can-the-camera-see-the-join) before darkening the shadow. For deliberate levitation, preserve the gap. In either case, a nearer opaque railing should hide the seat where they overlap, and the chair should block light from the same source as its neighbors.

If limited to one render, reserve it for the correction and report the review outcome. During [blind review](../review/blind-review.md), use only the finished photograph or the two or three locked frames or poses per round. No extra views, diagnostic renders or animation while approval or a [user decision](../review/blind-review.md#ask-for-human-review) is pending.

## When the same complaint returns

Compare the actual views with the [strongest saved version](../review/repairs.md#keep-the-strongest-version) at matching crop and scale. Before adding detail, find what changed and what persisted.

1. **Find where the fault stops.** Follow the feature across neighboring surfaces or available poses. If the grain vanishes on one wood panel while the adjacent panel stays sharp at the same depth, compare their texture coordinates. If both panels and nearby lettering soften together, check focus or filtering first.
2. **Check what reached the picture.** Follow the active material, masks and finishing steps. In a ray tracer, [compare hits](../blender/sightline.md) in the faulty area and a similar intact area. Account for lens distortion and motion across the shutter. Follow the second hit for reflections. Hit counts locate contributors but cannot measure brightness.
3. **Test one explanation.** Predict a visible difference that separates the causes. If excess tiling shrinks the grain below a pixel, restore the intended scale on the first panel alone. [Compare both areas](../review/patches.md) in the next permitted view. Expect grain to return on the first panel with its neighbor unchanged. If both change, trace the shared mapping. If neither changes, verify the edit reached the view before testing another cause.

## Materials and light

**A polished surface stays dull beside a bright lamp.** [Trace the reflection into the lamp](../blender/glints.md) before adjusting roughness. A source can light the room while a visibility flag hides it from glossy rays. Restore that path and look for a highlight at the predicted reflection point. Preserve the diffuse light.

**A detail changes in the mesh but keeps repeating in the picture.** Inspect the larger groups at viewing size. For example, changing bulb spacing may leave bright bands if entire strands follow identical paths. If the bands are unintended, vary the paths while keeping the spacing along each strand. Recheck at the same exposure.

**Brushed metal turns glossy after import.** Read a known texel before filtering or shader remapping. In [glTF](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#materials), green carries roughness and blue carries metalness. With unit factors, green byte 128 should give 0.502. A reading near 0.216 suggests accidental sRGB decoding. Bind the packed map as linear data and check both channels again.

**A lamp loses its pool of light between engines.** A normalized [Blender point light](https://docs.blender.org/manual/en/latest/render/lights/light_object.html#power-of-lights) uses radiant watts. [Three.js PointLight](https://threejs.org/docs/pages/PointLight.html) takes intensity in candela. For a bulb rated at 800 lumens, set `light.power = 800` in Three.js. Test falloff separately in the shader math. For an unobstructed point source with no cutoff and equal incidence, doubling distance from 1 to 2 m should leave one quarter of the direct irradiance. If the ratio fails, inspect decay and range before changing exposure.

**A chair casts a detached shadow.** Measure the actual floor gap first. If the feet touch, compare their width with a directional shadow map’s texel size. A 40 m orthographic span across 1024 texels gives 39 mm per texel. Tighten the span around relevant casters and receivers if a leg is smaller than a texel. If well-resolved contacts still float, reduce excessive [normal bias](https://threejs.org/docs/pages/LightShadow.html). Check for both contact and self-shadow speckles at grazing angles.

**Contact is dark yet the person still seems to float.** Separate contact at the shoe, the larger cast shadow and the [visible reflection](../blender/sightline.md). A low lens may see only a boot and shin reflected. Compare strips beneath and beside the foot. Which lights can the leg block? If opposite fill washes out the shadow, redirect it where permitted. Preserve the sheen on scuffs. A raised foot makes a useful control.

**A glove looks like skin.** Check the material on the glove. A proximity mask on a scanned person may include anything held near the cheek. Separate parts before applying skin scattering. Recheck the grip and wrist together.

**Fabric still looks cylindrical after adding folds.** Compare the lip and shadowed side of each fold at its projected width. If both receive nearly the same light, test an existing side source across the fabric. Protect the seams and the shape beneath the fabric. If [motion and focus blur](../scene/detail.md) hide the fold, work on broader tension lines first.

**Different actions look synchronized.** Compare [individual silhouettes across the whole frame](../scene/field-checks.md#when-different-actions-still-look-alike). Check contact and balance through the motion after changing the gesture.

## Camera and motion

**An off-center eye goes soft.** For an untilted [thin lens](https://pbr-book.org/4ed/Cameras_and_Film/Projective_Camera_Models), compare focus distance with `dot(eye_position − camera_position, unit_forward)`. A target 3 m across and 4 m forward belongs on the 4 m focus plane. A range calculation gives 5 m. Correct the focus driver if permitted and recheck the subject at both ends of the move.

**A boot slides on a moving deck.** During full plant, transform the contact point into the deck’s local coordinates at each sample. Measure tangential drift separately from penetration. Match stride to root travel, then constrain the foot to the deck during contact. Recheck peak drift in millimeters. Switch anchors as weight rolls from heel to toe.

**A moving sleeve trails a ghost in an interactive view.** Compare the motion vector on a visible patch against its projected displacement in pixels. Match sign, jitter convention and resolution. If the wall agrees but the sleeve fails, include previous bone transforms. If the error occurs only on teleport, reset temporal history there. Repeat the same turn and teleport separately.
