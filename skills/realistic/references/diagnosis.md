# Trace a visible defect to its cause

During [blind review](blind-review.md), use only the one finished photograph or the two or three selected production stills per round. Inspect numbers between rounds. No extra views, diagnostic renders or animation before a pass. Preserve any locked camera and focus choices.

## Materials and light

**Brushed metal turns glossy after import.** Read a known texel before filtering or shader remapping. In [glTF](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#materials), green carries roughness and blue carries metalness. With unit factors, green byte 128 should give 0.502. A reading near 0.216 suggests accidental sRGB decoding. Bind the packed map as linear data and check both channels again.

**A lamp loses its pool of light between engines.** A normalized [Blender point light](https://docs.blender.org/manual/en/latest/render/lights/light_object.html#power-of-lights) uses radiant watts. [Three.js PointLight](https://threejs.org/docs/pages/PointLight.html) takes intensity in candela. For a bulb rated at 800 lumens, set `light.power = 800` in Three.js. Test falloff separately in the shader math. For an unobstructed point source with no cutoff and equal incidence, doubling distance from 1 to 2 m should leave one quarter of the direct irradiance. If the ratio fails, inspect decay and range before changing exposure.

**A chair casts a detached shadow.** Measure the actual floor gap first. If the feet touch, compare their width with a directional shadow map’s texel size. A 40 m orthographic span across 1024 texels gives 39 mm per texel. Tighten the span around relevant casters and receivers if a leg is smaller than a texel. If well-resolved contacts still float, reduce excessive [normal bias](https://threejs.org/docs/pages/LightShadow.html). Check for both contact and self-shadow speckles at grazing angles.

## Camera and motion

**An off-center eye goes soft.** For an untilted [thin lens](https://pbr-book.org/4ed/Cameras_and_Film/Projective_Camera_Models), compare focus distance with `dot(eye_position − camera_position, unit_forward)`. A target 3 m across and 4 m forward belongs on the 4 m focus plane. A range calculation gives 5 m. Correct the focus driver if permitted and recheck the subject at both ends of the move.

**A boot slides on a moving deck.** During full plant, transform the contact point into the deck’s local coordinates at each sample. Measure tangential drift separately from penetration. Match stride to root travel, then constrain the foot to the deck during contact. Recheck peak drift in millimeters. Switch anchors as weight rolls from heel to toe.

**A moving sleeve trails a ghost in an interactive view.** Compare the motion vector on a visible patch against its projected displacement in pixels. Match sign, jitter convention and resolution. If the wall agrees but the sleeve fails, include previous bone transforms. If the error occurs only on teleport, reset temporal history there. Repeat the same turn and teleport separately.
