# Direct one photograph

## The first decision

Set a familiar dimension, eye height and working distance. Read the horizon, overlaps, brightest area and shadow direction from a comparable photograph. Position the camera for the overlap, then use the lens for the crop. Keep a locked camera fixed. For a short deadline, [reserve time for review and delivery](local.md#leave-time-for-a-repair) now.

Build the subject, its support, a light and the geometry that receives or blocks it. For a tabletop scene, an optional [empty window set](../blender/starter.md) provides a starting point.

| What must read | Before spending samples | In the picture |
| --- | --- | --- |
| Place and scale | Frame a familiar object beside the subject, such as shears on a tailor's bench. | Can you still recognize the handles and estimate the subject's size after cropping and defocus? |
| Weight | [Check the joint](../scene/assembly.md#can-the-camera-see-the-join) under load and from the lens. | Follow a short contact shadow into the support. |
| Light through a gap | [Project both ends and the middle](../blender/staging.md) onto the real receiver. | Locate the distinctive outline inside the lit patch, clear of other shadows. |
| Reflection | [Trace through the finite opening](../blender/blocking.md) to the reflected object. | Follow a recognizable edge to where the surface changes. |
| Worn finish | Model chips that change the silhouette. [Layer the material](../blender/surfaces.md) using the physical cause of wear. | Check that a reflection changes width or breaks at the exposed surface. |

## Spend one preview well

For uncertain framing on an unrestricted still, try [one inexpensive preview](../blender/starter.md#optional-framing-preview) in a separate process. Keep the light, camera and view transform. Skip this for a one-render limit, films and locked review sets. Another preview needs a specific unanswered question the current pixels or geometry cannot resolve.

Look at the existing picture about 360 pixels wide. Without rereading the prompt, identify the main event and the place. What makes the hour and scale clear? Keep the strongest cue. If a bright background cuts the subject in two, adjust the overlap or put a contrasting surface behind it. A plausible prop in the middle distance can establish both use and size. Follow the key light onto an adjacent wall return or another receiver. Check that distant forms have shading of their own before using haze to separate them.

When glare hides part of a reflection, trace the reflected source. Check the reflecting patch, its surroundings and the brightest object directly lit by that source. For a rough patch, change its normals or coverage. For a clipped highlight, test highlight roll-off. Dimming every source risks losing the time of day. Check the whole picture again after a local repair.

At actual size follow a highlight across the most recognizable feature. A smooth tube with a dark stripe where two pieces should turn away from each other needs a modeled return. Fine grain alone cannot split that highlight.

Before the final render, compare two surfaces that occupy much of the image under the same light. Cover their colors mentally. Can you distinguish them by the width of the highlights, edge construction and where the wear collects? If they share the same blotchy texture, separate the material causes. Give a polished edge a narrow highlight, let wetness pool in low spots, or put real depth behind an opening. Check a repeated row for identical reflections, wear or silhouette. Preserve regular spacing where the construction calls for it.

## Finish and review

Restore the delivery settings. Save the editable scene and one complete image. For a display-ready sRGB PNG, prepare anonymous pixels and the question together.

```sh
python3 "$R/scripts/review.py" prepare private/photo.json --still finished.png --brief
```

Send only the returned `brief` and anonymous picture to one fresh independent reviewer. [Record the actual verdict](../review/review-log.md#one-photograph). Stop at the first pass unless the user requested sign-off. On failure, apply the repair below. Reserve [human review](../review/blind-review.md#ask-for-human-review) for a genuine choice or requested checkpoint.

For requested changes, target the user's concern. For other repairs, address the strongest visible cause first, then the remaining findings. Keep the composition. Compare the repaired region and one successful detail in the same view. Send the revision for one fresh blind review. Verify the accepted pixels and reopen the scene before handoff.
