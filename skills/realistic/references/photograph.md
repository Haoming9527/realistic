# Direct one photograph

## The first decision

Set a familiar dimension, eye height and working distance. Read the horizon, overlaps, brightest area and shadow direction from a comparable photograph. Position the camera for the overlap, then use the lens for the crop. Keep a locked camera fixed. For a short deadline, [reserve time for review and delivery](local.md#leave-time-for-a-repair) now.

Build the subject, its support, a light and the geometry that receives or blocks it. For a tabletop scene, an optional [empty window set](starter.md) provides a starting point.

| What must read | Before spending samples | In the picture |
| --- | --- | --- |
| Place and scale | Frame a familiar object beside the subject, such as shears on a tailor's bench. | Can you still recognize the handles and estimate the subject's size after cropping and defocus? |
| Weight | [Check the joint](assembly.md#can-the-camera-see-the-join) under load and from the lens. | Follow a short contact shadow into the support. |
| Light through a gap | [Project both ends and the middle](staging.md) onto the real receiver. | Locate the distinctive outline inside the lit patch, clear of other shadows. |
| Reflection | [Trace through the finite opening](blocking.md) to the reflected object. | Follow a recognizable edge to where the surface changes. |
| Worn finish | Model chips that change the silhouette. [Layer the material](surfaces.md) using the physical cause of wear. | Check that a reflection changes width or breaks at the exposed surface. |

## Spend one preview well

For uncertain framing on an unrestricted still, try [one inexpensive preview](starter.md#optional-framing-preview) in a separate process. Keep the light, camera and view transform. Skip this for a one-render limit, films and locked review sets. Another preview needs a specific unanswered question the current pixels or geometry cannot resolve.

Look at the whole image first. If the background reads before the subject, check the brightest edge, focus and silhouette overlap. Fix missing requirements now. At actual size follow a highlight across the most recognizable feature. A smooth tube with a dark stripe where two pieces should turn away from each other needs a modeled return. Fine grain alone cannot split that highlight.

## Finish and review

Restore the delivery settings. Save the editable scene and one complete image. For a display-ready sRGB PNG, prepare anonymous pixels and the question together.

```sh
python3 "$R/scripts/review.py" prepare private/photo.json --still finished.png --brief
```

Send only the returned `brief` and anonymous picture to one fresh independent reviewer. [Record the actual verdict](review-log.md#one-photograph). On failure, spend the next repair on the strongest visible cause first, then address the remaining findings. Keep the composition. Compare the repaired region and one successful detail in the same view. Stop at the first pass, verify those exact pixels and reopen the scene before handoff.
