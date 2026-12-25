# Trace a visible defect to its cause

## Start a repair

Work on an editable copy. Lock the camera, crop, timing, focus and grade unless a change is requested. Inspect the supplied view first. Mark the faulty area and one detail to preserve. With only a scene file, inspect the evaluated meshes, materials and light paths before spending a render. With only a picture, separate visible facts from guesses about the missing set.

Try the smallest physical correction that addresses the evidence. A floating chair may have a gap, a hidden foot or a washed-out shadow. [Check the join](../scene/assembly.md#can-the-camera-see-the-join), then the light. Lower the chair only for a measured gap. If only one render is allowed, reserve it for the corrected result and report the review outcome.

During [blind review](../review/blind-review.md), use only the one finished photograph or the two or three selected production stills per round. Inspect numbers between rounds. No extra views, diagnostic renders or animation while approval or a [user decision](../review/blind-review.md#ask-for-human-review) is pending.

## When the same complaint returns

Locate the offending pixels in the **finished view**. Name the surface you think produced them, then try to prove yourself wrong before making another edit.

1. [Trace a narrow region](../blender/sightline.md) around the defect and another nearby region with the same underlying material. If an unexpected object dominates the first region alone, inspect that object. For reflected light follow the second hit and check the lights visible to glossy rays.
2. Check what the active shader and finish actually use. Follow the output connection upstream. For a masked operation, check the mask or pass index in the existing render. A material name in a script does not prove it contributed to the frame.
3. If exposure spans several pixels of motion, repeat the geometric test across the shutter. Account for lens distortion when converting display pixels back to rays. A surface hit rate can help locate a contributor, but it cannot measure its brightness.
4. Change the mechanism and [check the same areas](../review/patches.md). For example, four bright arcs on a textured ice floor looked painted. Roughly 70% of sampled rays through the marks hit separate raised ridges, compared with 9% nearby. Adding finer texture to the floor left the ridges in front of it.

## Materials and light

**A polished surface stays dull beside a bright lamp.** Check which source actually lights the surface and whether glossy rays can reach it. [Trace the reflection into the lamp](../blender/glints.md) before adjusting roughness. In one scene, the source lit the surroundings while a visibility flag removed it from the metal. Restoring the specular path and smoothing the rolled edge gave the instrument a narrow highlight. Preserve the original diffuse contribution.

**A detail changes in the mesh but keeps repeating in the picture.** Identify the size of the repetition. Changing the spacing between individual light bulbs may leave the same bright bands across a whole tree. Inspect a few large groups at viewing size, then vary the physical attachment paths across those groups. Keep intended order, such as regularly spaced lamps along one strand. Recheck at the same exposure.

**Brushed metal turns glossy after import.** Read a known texel before filtering or shader remapping. In [glTF](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#materials), green carries roughness and blue carries metalness. With unit factors, green byte 128 should give 0.502. A reading near 0.216 suggests accidental sRGB decoding. Bind the packed map as linear data and check both channels again.

**A lamp loses its pool of light between engines.** A normalized [Blender point light](https://docs.blender.org/manual/en/latest/render/lights/light_object.html#power-of-lights) uses radiant watts. [Three.js PointLight](https://threejs.org/docs/pages/PointLight.html) takes intensity in candela. For a bulb rated at 800 lumens, set `light.power = 800` in Three.js. Test falloff separately in the shader math. For an unobstructed point source with no cutoff and equal incidence, doubling distance from 1 to 2 m should leave one quarter of the direct irradiance. If the ratio fails, inspect decay and range before changing exposure.

**A chair casts a detached shadow.** Measure the actual floor gap first. If the feet touch, compare their width with a directional shadow map’s texel size. A 40 m orthographic span across 1024 texels gives 39 mm per texel. Tighten the span around relevant casters and receivers if a leg is smaller than a texel. If well-resolved contacts still float, reduce excessive [normal bias](https://threejs.org/docs/pages/LightShadow.html). Check for both contact and self-shadow speckles at grazing angles.

**Contact is dark yet the person still seems to float.** Separate the tiny interruption at the shoe, the larger cast shadow and the reflected body. On a glossy floor, [check which parts of the person can actually reflect](../blender/sightline.md) within the crop. A low lens may see only a boot and shin. Sample the same strip beneath the foot and on either side. Which lights can the leg block? A bright fill from the opposite side can erase a shadow. Try redirecting the permitted light before changing the floor. Keep the scattered light from scuffs and exposed grit. A foot off the ground is a useful control.

**The camera or glove looks like skin.** Check the material at a hit on the actual prop. Height and proximity masks on a scanned person can also select the camera, glasses, or a hand beside the cheek. Split those surfaces by part before applying skin scattering. Recheck the grip and the nearby wrist together. When a person is incidental, a natural turn toward the subject often tells the story more clearly.

**Fabric still looks cylindrical after adding folds.** Compare the illuminated lip and shadowed side of several folds at their actual projected width. If both sides receive nearly the same light, test an existing side source across the surface. On a denim garment, diagonal folds and a shielded side light at the railing revealed the relief while keeping the boot shadow intact. Protect the seams and the shape of the bent leg. For a fold smaller than the [motion and focus blur](../scene/detail.md), work on broader tension lines first.

**Different actions look synchronized.** Compare [individual silhouettes across the whole frame](../scene/field-checks.md#when-different-actions-still-look-alike). Check contact and balance through the motion after changing the gesture.

## Camera and motion

**An off-center eye goes soft.** For an untilted [thin lens](https://pbr-book.org/4ed/Cameras_and_Film/Projective_Camera_Models), compare focus distance with `dot(eye_position − camera_position, unit_forward)`. A target 3 m across and 4 m forward belongs on the 4 m focus plane. A range calculation gives 5 m. Correct the focus driver if permitted and recheck the subject at both ends of the move.

**A boot slides on a moving deck.** During full plant, transform the contact point into the deck’s local coordinates at each sample. Measure tangential drift separately from penetration. Match stride to root travel, then constrain the foot to the deck during contact. Recheck peak drift in millimeters. Switch anchors as weight rolls from heel to toe.

**A moving sleeve trails a ghost in an interactive view.** Compare the motion vector on a visible patch against its projected displacement in pixels. Match sign, jitter convention and resolution. If the wall agrees but the sleeve fails, include previous bone transforms. If the error occurs only on teleport, reset temporal history there. Repeat the same turn and teleport separately.
