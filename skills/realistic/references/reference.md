# Choose a view you can rebuild

For an existing shot, keep its subject, framing, camera path and timing locked. Use the original as the baseline. If the user supplies a target image, preserve it and identify which features they want matched.

## Find evidence for what the camera sees

Start with the user's references. One clear photograph may establish both scale and light for a simple object. Look up another view when it resolves an uncertainty. A reverse angle can reveal the support behind a ledge. A close view can settle the contour of a rim. Trace one light source to a shadow, reflection or patch of reflected color.

For a specific site, establish the year, side of the building and viewing direction. Verify one dimension and a second viewpoint. For an invented place, study comparable construction, climate and use.

| Question | Evidence to use |
| --- | --- |
| Which streets connect and where do buildings sit? | Start with [OpenStreetMap](https://www.openstreetmap.org/about) (OSM). Cross-check outlines and setbacks against dated plans or aerial photographs. |
| What breaks the skyline? | Check municipal 3D models such as Japan's [PLATEAU](https://www.mlit.go.jp/plateau/open-data/). Inspect the actual level of detail before trusting a roof shape. |
| How high is the roof above the entrance? | Use a survey or [LiDAR point cloud](https://www.usgs.gov/faqs/what-lidar-data-and-where-can-i-download-it). Compare roof returns with local ground at the entrance, rejecting trees and equipment. A bare-earth elevation model omits the roof. |

Align sources in [local metric coordinates](construction.md). Check a landmark you left out of the fit. Record source, date, permitted use and uncertainty for each important dimension. Resolve conflicting years or surfaces before combining measurements. If access is limited, label what you inferred.

## Set the target before building

**For a new world without a supplied target, generate one concept image by default** when available and permitted. A simple object study or repair can start directly from the reference. For a concept specify aspect ratio, eye height, lens or field of view, foreground edge, subject, distant landmark, weather and light direction. Inspect the image, label it as a concept and save it with its prompt. For Blender-only or no-generation work, use a real photograph or written shot description and keep generated images out of the materials.

Use the concept for composition and atmosphere. Let measured evidence override invented geometry. Save the intended camera pose, crop, time, exposure and scene seed with a few observable anchors. For example, a fictional ferry shelter might have posts 3 m apart, the nearest post at 22% of frame width from the left, and a distant beacon just visible above the handrail. A wet sill reflects the sky while sheltered concrete stays matte.

## Compare the model with the target

Place the concept beside the actual 3D output at the intended pose and crop. Check projected landmarks and overlaps first. A post at 30% is about 154 pixels right of its target in a 1920-pixel image. If the beacon disappears, check rail height and sightline. Then compare light direction, shadow depth and highlights. Record the discrepancy, cause and correction. Pixel similarity alone cannot establish realism.

For one unrestricted photograph you can use a cheap framing preview before committing to the finished view. During [blind review](blind-review.md), use one finished view per still round. For film work use only the same two or three representative stills per round, including any diagnostic renders. Use numerical projections to investigate other viewpoints. Keep references and notes away from the one fresh independent reviewer. Repeat after corrections without a fixed round limit and stop at the first full pass.
