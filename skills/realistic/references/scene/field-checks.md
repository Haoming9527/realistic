# Check what the camera sees

Test the visible consequences of the intended scene. Preserve deliberate gaps and unusual motion. Check that lighting, occlusion and surrounding surfaces respond consistently. Inspect the existing views at delivery size. Keep the camera fixed across repairs. Run geometry checks without extra renders.

| Visible fault | What to inspect | What should change |
| --- | --- | --- |
| A moving joint looks molded shut | Identify the rigid parts, the pivot and the flexible cover. Measure the projected gap at full bend. | The cover folds around the pivot while the rigid parts keep their shape. |
| A boot slides or sinks | Sample the lowest point on the evaluated sole or blade in the support’s coordinates. Track clearance separately from sideways drift. | A planted heel stays put until weight rolls forward. A gliding blade follows its intended path through the turn. |
| Independent movers form a parade | Compare speed, spacing and turns along each path. Check clearance at the closest approach and at boundaries. | Each mover accelerates or yields for a visible reason. Preserve deliberate formations. |
| Wear forms an even border | Compare busy crossings, braking zones and sheltered strips. Trace marks to the parts that make contact. | Wear follows traffic and stops where the surface is protected. |
| A room protrudes through a wall | Compare interior bounds with the wall returns. Cast rays from the exposed side toward fixtures and partitions. | Opaque cladding hides the interior except through intended openings. |
| Water pours like a rigid rod | Follow the stream from its exit velocity through the scene’s gravity field. Check its cross-section, breakup and point of impact. | The receiving surface responds where and when the stream arrives, even if the water falls upward. |

## When the geometry passes and the photograph still fails

**Windows look flat.** Trace the first opaque hit through the top and bottom of adjacent panes. Measure depth along the facade normal. If one partition blocks every oblique view, check its position against the room layout. Look for visible separation between blinds, furniture and the far wall at viewing size.

**Fixtures look copied.** Align matching frames in local coordinates, including any intended mirror. Check which fasteners, loose wires and stains coincide within a fastener width. Keep manufactured spacing. Route each cable from its anchors and each streak from its source.

**Bright points leave their surroundings dark.** Compare a surface facing a source, one turned away and a gap behind a blocker. Check distance, angle and visibility. For many fixed lamps, bake the local diffuse response once and avoid adding it again at runtime. Keep glossy highlights responsive to the viewpoint.

**Glass shows duplicate lights.** Trace glossy rays to both meshes and emitters. If a helper light approximates diffuse spill from a visible lamp, exclude that duplicate from glossy paths. Verify the lamp still appears in the glass and nearby objects stay lit.

**A trail detaches from its source.** Sample the loaded edge after rigging, including its offset from the joint. Interpolate with the subject’s animation keys. Reveal marks only during contact. Measure the screen distance from the edge to the newest mark and check that the trail breaks when the tool lifts.

## When a physical repair disappears on camera

**A groove vanishes.** Compare its [projected width](detail.md) with defocus and motion *across* the groove during exposure. Sample the centerline, a strip on each side and an untouched path. Look for a dark trough and a bright lip of displaced material. If the cut is too narrow to resolve, check the wider disturbance around it before widening the cut.

**A repair erases nearby detail.** Compare [local contrast](../review/patches.md) in the repaired area and an intact patch at the same scale. If both lose texture, inspect shared filtering and denoising. If only the target changes, check the edit mask. Verify the surface still reads at viewing size.

**A sleeve still pulls at the waist.** Check whether the mesh joins the sleeve to the torso below the armhole. Inspect seams at rest, at full bend and between keys. Use a [strain check](../blender/fabric.md) for stretching. Check pinning and self-intersection separately.

## Check lookalikes in camera space

In a [camera track](../camera/motion.md#measure-framing-without-rendering), anchor the features that look alike. Update moving anchors at each sample and use `null` for known occlusions. Supply a JSON object mapping each measured anchor ID to a list of its visible traits. Use the project’s IDs and tag only traits worth comparing.

Set `TRACK` and `TAGS` to the two input files and `RADIUS` to a search radius in pixels based on the feature’s apparent size.

```sh
python3 "$R/scripts/repeats.py" "$TRACK" "$TAGS" --within-px "$RADIUS"
```

For features of similar physical size, use `--max-depth-ratio` to narrow the search to similar apparent sizes. Inspect the reported positions for occlusion, visible similarity and intentional repetition before making changes.

## When different actions still look alike

Compare silhouettes across the whole frame at viewing size. Look at the gaps between elbow and waist, head and shoulder, or free foot and ground. Change the action that creates the outline. A person lifting a crate braces underneath it while someone opening the door reaches for the handle. Verify both grips through the motion. Check the new pose against distant figures as well as neighbors.

Let gaze follow the task. If faces must stay hidden, vary posture and occlusion without turning every head the same way. Check the full shutter interval. Keep synchronized gestures where the action calls for them.

## Look for a repeated outline

Compare the upper edges of two groups of plants, buildings or people. Look for repeated spacing and height changes, including a reversed sequence. Keep intended symmetry.

In Blender, select both groups with one object name pattern. Set [camera rectangles](../blender/sightline.md) around corresponding spans, allowing for perspective and leaving space above both edges. Substitute the actual frame, names and rectangles.

```sh
blender -b scene.blend --disable-autoexec --python-exit-code 2 -P "$R/scripts/outlines.py" -- \
  --frame 42 --subject '^(Shrub|Hedge)' --columns 120 \
  --first .12 .42 .28 .57 --second .69 .45 .83 .61
```

[The outline check](../../scripts/outlines.py) finds two consecutive visible hits down each column. It skips missing and top-clipped columns, applies a five-column median and removes overall tilt. `same_direction` compares left to right. `mirrored` reverses the second edge. A correlation near +1 locates matching rises and falls. Flat edges or insufficient overlap give no correlation.

Check paired columns, height variation and grid spacing. A coarse grid can miss thin tips. Inspect the actual silhouettes for clipping, occlusion and lighting before changing the shapes. Compare them again at the same framing. Never optimize the correlation.
