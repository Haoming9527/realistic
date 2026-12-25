# Lessons from the rink

Use these checks where the same problem occurs. Let the current evidence decide which ones matter. Keep the same camera when comparing a fix. Numerical tests can run between reviews without generating an extra picture.

| Visible failure | Physical repair | Check |
| --- | --- | --- |
| A moving subject looks like a molded toy | Separate components that transmit different forces. A figure skate has a thin runner, gaps between its mounts, a heel, a stitched upper and cord under tension. Give the layers different roughness. | Pick the closest subject. Estimate projected widths at delivery size. Inspect the support, edges and material transitions on that frame. Use evaluated joint transforms to measure height over the ground during contact. |
| A group repeats one gesture | Give people separate reasons to be there. One takes the photo while the others watch, talk or turn toward it. Vary gaze, weight, silhouette and height within each group. | Look for identical neighbors, especially hands and profiles against a bright background. Count repeated poses inside each group, even when clothes differ. |
| Movers form a parade | Keep the principal action intact. Give extras varied paths, intervals between pushes, steering, glides and credible speed changes. | Sample trajectories over time. Check separation, distance from boundaries, stops and spikes in heading velocity. Inspect an overhead layout numerically or in the editor before committing to the fixed views. |
| Wear looks like evenly distributed decoration | Trace wear to traffic and maintenance. On ice, cut fine marks with the loaded blade, spread rougher patches where people brake and bank loose shavings along the boards. | Measure wear beside the boards and at the center separately. Look for interrupted reflections and quiet areas. A distance map alone produces an equally artificial border. |
| Repeated bright panes reveal a shallow facade | Build behind the opening. Set sills, returns, ceilings, fixtures and partitions at real depths. Vary blind travel and occupation by tenant. | For a low camera, trace a line through the top of a window to see which part of the ceiling the lens sees. Compare neighboring rooms. A repeated dark silhouette behind every pane usually means the room lacks depth. |
| People look distinct in the plan and identical at screen size | Compare projected gestures, hat profiles and dominant hues across neighboring clusters. Vary base shape and activity first. | A spatial index should include neighboring cells. Project pairs into each selected view and rank repeated silhouettes by pixel distance. Changing only their color will leave the gesture. |
| A room appears outside the building | Return the wall past every ceiling, blind and luminous panel. Include sill, soffit and top cap. | Compare the deepest interior bound with the wall extent. Cast rays from the exposed side toward the back of lit rooms. They should hit opaque cladding first. |
| Water pours like rigid rods | Fit the trajectory to nozzle velocity and gravity. Change cross-section and break up the falling sheet. Make the receiving surface respond to each impact. | Evaluate positions at release and impact numerically. Locate each surface disturbance at its impact time and point. Check it under the locked shutter in the chosen frames. |
| A boot bends like a solid block | Keep the sole rigid. Blend cuff and upper around the ankle. Position stitching and laces against the actual surface at rest. | Measure cord clearance from the tongue as the shin turns. During contact sample the lowest support point after all modifiers, including the raised heel or blade. |

## When the geometry passes and the photograph still fails

**A window can be deep and look flat.** A repeated partition can intercept every oblique ray before the eye sees a single desk. Trace the first opaque hit through the top and bottom of several adjoining panes. Record the object and its distance behind the glazing, measured along the facade normal. In one test the camera saw virtually the same wall about 1.6–1.9 m back in each room. Grouping the workspaces across multiple bays exposed blinds, monitors and a corridor at depths from 0.24 to 5.14 m. Look for those differences at normal viewing scale. A larger depth range does not guarantee readable contrast.

**Matching frames can carry different histories.** Keep factory profiles identical where appropriate. Route loose wires, cable ties, fabric and rain streaks from each actual anchor. To catch a copied detail, transform the landmarks of the first object into the second object's coordinates, including any intended mirror. For each landmark measure the distance to the nearest counterpart. Compare the fraction within a fastener width with what the same installation process would plausibly repeat. Preserve intentional symmetry in rigid parts. Test the irregular details separately.

**Light points can crowd out their own receiver.** Check a spray of leaves at the canopy edge, a partly hidden lamp and an unlit gap. Look for light falling across the nearest surfaces, dimmer on a leaf turned away. If thousands of small lamps are impractical to sample, bake the short-range diffuse response onto the local surfaces with distance, angle and visibility. Keep reflections and occlusion responsive to viewpoint. Vary the power of one cluster as a control where additional tests are allowed. Count clipped highlights and compare nearby dark surfaces in the existing frames. Avoid washing them out with a second contribution from the same light.

**Tracks need a time of contact.** Measure the evaluated edge after rigging, including the offset from the ankle to the blade. The path of a foot bone alone can leave a trail beside the actual boot. Keep the contact intervals, interpolate between the same animation keys as the subject, and reveal each segment when it is cut. Check the distance in pixels between the loaded edge and the end of the mark. Inspect the change in luminance and roughness across that path and a parallel quiet strip. Correct registration alone cannot make the effect visible.

## When a physical repair disappears on camera

A cut in ice can exist in the mesh and remain invisible from a low, moving camera. In one 1920-pixel-wide shot a 4 mm mark projected to 0.19 px across at a specific blade position. The camera moved the point 10.57 px during exposure, with 0.36 px of that travel crossing the mark. The estimated defocus diameter was 1.03 px. Turning the same mark toward the lens increased its width to 0.58 px and the motion across it to 5.64 px.

Use [detail.md](detail.md) to measure the actual orientation. Preserve the narrow cut. Look for material displaced on the loaded side, a wider polished trough or a spray of loose granules. Test whether the *group* of changes is legible under the same lighting. A clean white stripe in the color map is unlikely to read as a fine physical cut.

**Check what a repair took away.** In one rink shot the broad marks were distracting. After thinning the marks, [local contrast](../review/patches.md) in a 302 × 138 pixel patch of blue ice fell from 7.53 to 2.69. A fixed rail stayed near 8.6. The next blind review picked out the missing fine wear. More cuts brought the ice back to 3.87, yet the reviewer still saw broad strokes near the feet. Use the number to locate a loss. Restoring it with noise or sharpening would miss the physical problem.

For the next check, project the recent path of the blade into the finished frame. Follow it with parallel sampling strips on both sides. Gather the luma profile across the strips and compare it with a nearby untouched path. A cut can have a dark trough at the measured contact and a bright sliver of displaced frost a few pixels to one side. If the relief is in the right place but the mark vanishes, compare its projected width with motion **across** the cut. Verify which material the denoiser actually processed before changing its settings.

**Check what the camera sees in glass.** Two distant windows had identical bright discs. The reflections came from large auxiliary lights used for the diffuse spill of small lamps. Trace the reflected ray and check for emitters as well as meshes. Keep the physical lamp and its reflection. If a second emitter only approximates diffuse bounce, exclude that duplicate from glossy paths. Confirm the nearby branches remain lit and that reflections of actual sources still cross the glass.

In clothing, an elbow crease too fine to survive exposure can coexist with an obvious silhouette error. Check whether the mesh joins a sleeve directly to the waist. Verify seams at the rest pose, full bend and between keys. A [strain check](../blender/fabric.md) can distinguish a moving fold from a stretching texture. A low strain value alone cannot rule out self-intersection or a pinned arm.

When a new defect recurs, save the smallest transferable check with its conditions, limits and a way to disprove the diagnosis. A change remains provisional until the next independent judgment. Keep production details and private assets out of shared examples.

## Check lookalikes in camera space

A crowd generator can enforce separation on the floor and still put identical outfits in neighboring pixels. Use the [camera track format](../camera/motion.md) with world anchors on heads, flag centers, window displays or props. Include enough samples to cover occlusions and turns. Override moving anchors at each sample. A separate JSON file assigns labels for visually distinctive shared traits, for example a particular pose or combination of hat and collar. Use the two anchors from the camera example to test the tool.

```json
{"post": ["striped-cap"], "spire": ["striped-cap"]}
```

Save as `tags.json` beside `walk.json` in your project folder.

```sh
python3 "$R/scripts/repeats.py" walk.json tags.json --within-px 25
```

The first two projected centers coincide in frame 1. Frame 2 separates them by 9 pixels. The third frame separates them by 180. The tool reports one pair and two matching samples. Use `--max-depth-ratio 1.4` to narrow the search to similar apparent sizes for equally tall assets. Choose a search radius from their size on screen. The ten closest pairs appear by default. Use `--limit` to see more and `--fail-on-hit` to enforce a specific project rule.

The tool checks anchor visibility inside the frame bounds. It cannot infer occlusion, appearance, limb pose, or whether repetition is intentional. Check the named locations in the existing picture. If a pair is visible, vary the underlying stance, silhouette or use. Compare the same coordinates on the next permitted review. Use `null` for a known occluded anchor in that frame.

## When different actions still look alike

Two people on opposite sides of the frame can read as copies even when they follow different paths. Check the whole frame at the size it will be seen. Cover the colors mentally and look for the same negative spaces between elbow and waist, head and shoulder, and the free foot and ground. Repeat the check across the frame after changing one person. A new pose can match a different neighbor.

Give each person a reason to move. In a rink scene, lowering one skater into a push distinguished them from the upright skater beside them, but echoed a second crouch across the rink. Having the adult guiding a child straighten and look down at their hands separated those outlines. Check the handhold over time and keep the blade paths fixed. Let a synchronized team move together when the story calls for it.

**Watch what a good local fix does to the group.** A turn toward a landmark can keep an incidental visitor’s face private and draw attention to the setting. In one shot, repeating that direction across a crowd left every head facing at least 130° away from the lens. The hats looked choreographed. Keep a mix of believable activities, such as someone checking their footing, another talking to a companion and a third looking up. Hats and scarves can conceal identities in profile when appropriate. Check the entire shutter interval for a brief exposure of a face. If the brief requires no faces, keep that constraint throughout.

## Look for a repeated outline

A row of plants can have thousands of unique branches and still repeat the same seven crown heights. Keep a formal planter's matches in scale and spacing. Change the pruning, direction of growth and order of the crowns when those should differ. Look for similar problems in rooflines or crowds.

In Blender, compare the two **upper edges** from the working camera. Give both groups a common name prefix or a regular expression that selects both. Use [camera rectangles](../blender/sightline.md) in the same left-to-right order as the picture. Match the span of each row, allow for perspective and leave space above both. Use the actual frame, object names and rectangles from the shot.

```sh
blender -b scene.blend --disable-autoexec --python-exit-code 2 -P "$R/scripts/outlines.py" -- \
  --frame 42 --subject '^(Shrub|Hedge)' --columns 120 \
  --first .12 .42 .28 .57 --second .69 .45 .83 .61
```

[The outline check](../../scripts/outlines.py) looks for the first two consecutive visible hits down each column. It skips missing and top-clipped columns, takes a five-column median, and removes each line's overall tilt. `same_direction` compares left to right. `mirrored` reverses the second outline. Both report the number of paired columns, the remaining height variation in pixels and its correlation. Values near +1 indicate matching rises and falls. A flat edge or insufficient overlap gives no correlation. Check clipping, coverage and relief against the grid spacing before interpreting it. A coarser grid may miss thin tips or limbs.

In the planter example, 140 columns across each group gave a same-direction correlation of −0.04 and a mirrored correlation of +0.79. Keeping the same set of heights but changing their order, lean and pruning brought the mirrored value to +0.16. The visible green edge in the two pictures changed from +0.78 to +0.18. The second measurement helped confirm that the difference survived lighting and focus.

Use this as a way to locate a pattern, never a score to optimize. Deliberately matching architecture may be correct. Misaligned rectangles, a passing occluder or lighting that hides detail can change the conclusion. Check the silhouettes in the permitted pictures, then repeat the measurement at the original framing after a repair.
