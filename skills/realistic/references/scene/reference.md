# Choose a view you can rebuild

For an existing shot, keep its subject, framing, camera path and timing locked. Use the original as the baseline. If the user supplies a target image, preserve it and identify which features they want matched.

## Find evidence for what the camera sees

Start with the user's references. One clear photograph may establish both scale and light for a simple object. When evidence is missing and browsing is available and allowed, search for a real example using the object or location, physical condition and viewpoint. Prefer documentary photographs, original field footage, museum collections or manufacturer detail shots with known provenance. Open the actual image. Search snippets, captions and generated concepts alone cannot establish how a surface looks. Keep private user images and details out of external searches.

Study the whole silhouette and a difficult visible junction. Use a second angle or close view when it resolves an uncertainty. Trace one light source to a shadow, reflection or patch of reflected color. Stop researching once the uncertain choice is resolved.

In the project's working notes, connect each source to a decision and a check. For example, a side view of a rain-soaked stone wall might show a dry strip below a projecting cap. Model the overhang, limit the wetness mask and check for that strip in the first preview. If the render disagrees, revisit the evidence before adding noise. Keep reference images and notes out of the blind packet. Respect the user's asset restrictions.

For a specific site, establish the year, side of the building and viewing direction. Verify one dimension and a second viewpoint. For an invented place, study comparable construction, climate and use.

| Question | Evidence to use |
| --- | --- |
| Which streets connect and where do buildings sit? | Start with [OpenStreetMap](https://www.openstreetmap.org/about) (OSM). Cross-check outlines and setbacks against dated plans or aerial photographs. |
| What breaks the skyline? | Check municipal 3D models such as Japan's [PLATEAU](https://www.mlit.go.jp/plateau/open-data/). Inspect the actual level of detail before trusting a roof shape. |
| How high is the roof above the entrance? | Use a survey or [LiDAR point cloud](https://www.usgs.gov/faqs/what-lidar-data-and-where-can-i-download-it). Compare roof returns with local ground at the entrance, rejecting trees and equipment. A bare-earth elevation model omits the roof. |

Align sources in [local metric coordinates](construction.md). Check a landmark you left out of the fit. Record source, date, permitted use and uncertainty for each important dimension. Resolve conflicting years or surfaces before combining measurements. If access is limited, label what you inferred.

## Build terrain from a survey

For large landforms, check whether a bare-earth height grid resolves the ridges, drainage and saddles visible in the shot. Estimate how many pixels one sample covers at the nearest and farthest surfaces. Check units, coordinate system, tile edges, north direction, missing values and vertical jumps. Preserve the original grid and record any deliberate changes to the geography.

A height grid has only one elevation per location. Where adjacent samples span a cliff, look for vertical streaks. Model ledges and use surface detail in world space on the steep faces. When using an aligned aerial image, extract evidence for material boundaries such as ice or sediment. Remove the original illumination before relighting. Check where deposits terminate against exposed rock.

Test the boundaries of any smoothing or displacement filter before rendering. Raise one edge of a flat test grid and check that the far edge stays flat. Wrapping a real survey can pull distant peaks into a cliff as long stripes. Supply neighboring tiles or extend the boundary locally. Wrap only intentionally repeating surfaces.

For a reveal through a window or doorway, measure the skyline and light source in the original opening. Keep those landmarks aligned while surface detail appears. Check the wider view for repeated shapes, cut edges and empty areas. Inspect the narrowest crop too. A landmark visible at both edges on desktop can disappear entirely on a phone.

## Match a prop from two views

Align front and side orthographic outlines of a chair at the floor and centerline. Scale both by its known 800 mm height. A front width of 400 mm and side depth of 480 mm give width/height and depth/height ratios of 0.50 and 0.60. A model at 0.55 and 0.60 is 40 mm too wide. Preserve its depth. Reserve the seat height as an independent check. A modeled seat at 430 mm sits 20 mm below a measured 450 mm seat.

With reliable object masks, count chair pixels inside the same fixed box in each aligned front view. Keep openings empty and exclude cast shadows and reflections. Occupancy of 38% versus 34% in the reference is four percentage points higher. Overlay the contours to locate the excess before changing the legs or back. Equal areas can hide different shapes. Skip the count if occlusion or uncertain edges could explain the difference.

## Set the target before building

Preserve the supplied view or original shot. Plan the composition from the evidence above. If real images are inaccessible, mark which shapes, scales and lighting relationships are inferred. When permitted and useful, a planning concept can explore aspect ratio, eye height, lens, foreground edge, subject, distant landmark, weather and light direction. Label generated concepts and keep their prompts. For Blender-only or no-generation work, keep generated images out of the project.

Use the concept for composition and atmosphere. Let measured evidence override invented geometry. Save the intended camera pose, crop, time, exposure and scene seed with a few observable anchors. For example, a fictional ferry shelter might have posts 3 m apart, the nearest post at 22% of frame width from the left, and a distant beacon just visible above the handrail. A wet sill reflects the sky while sheltered concrete stays matte.

For a reference chosen for its mood, [compare the light and color](art-direction.md) on equivalent surfaces while allowing a different layout. For an exact reconstruction with known camera poses, [recover landmark positions](reconstruction.md) before refining materials.

## Measure framing error

Before detailing, name a few precise points across the crop, such as the near post's top corner, a rail joint and the tip of the beacon. Save their intended positions as `target.json`. Use delivery dimensions and fractions `[x / width, y / height]` from the top left, increasing right and down.

```json
{"size":[1920,1080],"anchors":{"post":[0.22,0.18],"joint":[0.55,0.64],"beacon":[0.78,0.4]}}
```

Project the same points from the blockout. Save `actual.json` in the same format at the same crop and aspect ratio. Keep offscreen coordinates unclamped and mark unavailable points `null`. Choose a tolerance based on measurement uncertainty and the clearance the shot needs.

```sh
python3 "$R/scripts/reference_fit.py" target.json actual.json --max-error-px 8
```

With a [camera track](../camera/motion.md#measure-framing-without-rendering), replace `actual.json` with the track input and add `--frame 1` to select a sample. The [checker](../../scripts/reference_fit.py) reports actual minus target in delivery pixels. A post at 30% instead of 22% yields a horizontal `delta_px` of +153.6. If only the post drifts, check its placement. If everything shifts together, check the crop and camera export. Preserve locked cameras.

Exit 1 flags missing, behind-camera or offscreen points and distances beyond tolerance. Exit 2 means invalid input. Projection alone cannot detect occlusion. Check that the beacon clears the rail in the permitted view.

## Compare the model with the target

Place the target beside the 3D output at the intended pose and crop. Compare silhouettes, object counts and overlaps. Recheck landmark positions after repairs.

Compare light direction, the extent of the lit area and the pattern of color, light and dark. Inspect matching crops of a defining transition, such as the edge of a cast shadow. Record what matches, discrepancies and corrections separately from the photographic verdict. Recheck after repairs.

For one unrestricted photograph you can use a cheap framing preview before committing to the finished view. During [blind review](../review/blind-review.md), use one finished view per still round. For film work use only the same two or three representative stills per round, including any diagnostic renders. Use numerical projections to investigate other viewpoints. Keep references and notes away from the one fresh independent reviewer. After each verdict, follow the [human review and stopping rules](../review/blind-review.md#ask-for-human-review).
