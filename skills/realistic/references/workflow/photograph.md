# Direct one photograph

## The first decision

Set the scale, camera height and working distance from the brief and [photographic references](../scene/reference.md#find-evidence-for-what-the-camera-sees). Read the overlaps, brightest area, shadow direction and any visible horizon from a comparable photograph. When the viewpoint is free, position the camera for the overlap, then use the lens for the crop. Keep a locked camera fixed. For a short deadline, [reserve time for review and delivery](local.md#leave-time-for-a-repair) now.

For a scene with several important features, find the hardest pair to show together. Use the camera projection or the first allowed preview to check their outer contours, the space between them and a cue for the setting. A visible center can hide a cropped connection. If a free camera turn just trades one lost feature for another, try changing the sightline or working distance before widening the lens. Preserve any intended close crop.

Build the subject and the surroundings that shape its light, shadows and reflections. For a tabletop scene, an optional [empty window set](../blender/starter.md) provides a starting point. Choose the checks that apply to the intended picture.

| What must read | Before spending samples | In the picture |
| --- | --- | --- |
| Place and scale | Find a recognizable feature of known size, such as a handle on the subject. | Can you still use it to estimate size after cropping and defocus? |
| Light revealing form | [Check source direction and spill](../scene/art-direction.md#follow-the-light-in-the-picture) against the actual surfaces. | Can you follow a lit edge into a turn, recess or cast shadow with the source itself covered on screen? |
| Weight and movement | Identify what carries the load at this instant. [Check the joint](../scene/assembly.md#can-the-camera-see-the-join) from the lens. | Can you distinguish [contact from a deliberate gap](../scene/validation.md#check-the-interaction-in-the-existing-view) and see where pressure acts? |
| Light through a gap | [Project both ends and the middle](../blender/staging.md) onto the real receiver. | Locate the distinctive outline inside the lit patch, clear of other shadows. |
| Reflection | [Trace the path](../blender/blocking.md) to the reflected object, checking any openings along the way. | Follow a recognizable edge to where the surface changes. |
| Worn finish | Model chips that change the silhouette. [Layer the material](../blender/surfaces.md) using the physical cause of wear. | Check that a reflection changes width or breaks at the exposed surface. |

If the user requests a still test with an image generator, save the prompt privately and use the same blind review below. Separately check the subject, action and framing against the brief. Label the generated image on delivery. Its pixels cannot verify geometry or replace a requested editable scene.

## Spend one preview well

For uncertain framing on an unrestricted still, try [one inexpensive preview](../blender/starter.md#optional-framing-preview) in a separate process. Keep the light, camera and view transform. Skip this for a one-render limit, films and locked review sets. Another preview needs a specific unanswered question the current pixels or geometry cannot resolve.

Look at the existing picture at the intended viewing size. Describe the subject and conditions you see before rereading the prompt. Compare that first impression with the brief and keep the strongest cue. If a bright background cuts the subject in two, check whether the overlap or lighting can change within the brief. Follow the key light onto a nearby surface. Check that distant forms have shading of their own before using haze to separate them.

When glare hides part of a reflection, trace the reflected source. Check the reflecting patch, its surroundings and the brightest object directly lit by that source. For a rough patch, change its normals or coverage. For a clipped highlight, test highlight roll-off. Dimming every source risks losing the time of day. Check the whole picture again after a local repair.

At actual size check how light reveals the shape of the most recognizable feature. For example, if a highlight continues across a painted seam where two pieces should turn away from each other, model the return. Fine grain alone cannot split that highlight.

If two materials should read differently under the same light, compare highlight width, edge construction and any visible wear. [Diagnose repeated patterns or missing depth](../scene/look.md#check-the-first-view) while the first preview is still useful.

## Finish and review

Restore the delivery settings. Save the editable scene and one complete image. For an optional way to anonymize a display-ready sRGB PNG, set `STILL` to the image and `LOG` to its private review path. Prepare anonymous pixels and the question together.

```sh
python3 "$R/scripts/review.py" prepare "$LOG" --still "$STILL" --brief
```

Send only the [photograph question](../review/blind-review.md#neutral-reviewer-brief) and anonymous picture to one fresh independent reviewer. [Record the actual verdict](../review/review-log.md#one-photograph). Stop at the first pass unless the user requested sign-off. On failure, apply the repair below. Reserve [human review](../review/blind-review.md#ask-for-human-review) for a genuine choice or requested checkpoint.

For requested changes, target the user's concern. Otherwise address the strongest visible cause first, then the remaining findings. Keep the composition. Compare the repaired region and a successful detail affected by the same change. If a fault recurs, [trace its cause](diagnosis.md#when-the-same-complaint-returns) before adding detail. Send the revision for one fresh blind review. Verify the accepted pixels and reopen the scene before handoff. Only claim a reproduced view if you actually recaptured and compared it.
