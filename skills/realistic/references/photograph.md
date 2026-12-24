# Direct a single photograph

Think like a location photographer before building the scene. A request for a photograph in Blender means the photograph is the rendered view of a real 3D set. Keep all visible construction and light paths in that set. Follow the requested tools even for reference and materials.

## When the user sets a deadline

Check the clock and decide how much time is left for a complete cycle of building, rendering, finishing and review. Save a coherent first candidate early enough to act on a critique. Choose a sustainable output resolution before the first review. On a close deadline, spend the pixels on the subject and the surfaces that tell the story.

- Time a cheap composition render on the actual device. Separate scene loading from time spent sampling. Estimate the next sampling cost from the ratio of pixel counts and samples, then allow for competing jobs, noise reduction, file writes and independent review. Recheck the estimate after the first few samples. A render-time limit may exclude scene loading and finishing.
- Inspect a dark patch and a bright reflection at full size. Colored points that cluster only around reflected light suggest unresolved samples. Fix light sampling or trade excess resolution for cleaner shading. Confirm the denoiser actually runs on the device. Inspect fine highlights and seams after denoising.
- Keep each complete image with its matching scene, settings and finishing steps. Launch the reviewer as soon as the finished pixels are ready. Avoid replacing the submitted image while a verdict is pending. If time expires, identify the last reviewed version and the status of any newer one. Stop on time. An unfinished sample remains useful evidence.

## Find a moment worth photographing

Keep the user's subject and conditions. Imagine the observer arriving in the middle of a small event. Pick one physical trace that explains what happened. A tide has just turned, the caretaker has opened one shutter, or a passenger has set down a heavy case and picked it up again. Leave out the person unless the brief calls for one. Keep the image quiet enough to see the trace.

Decide where an actual photographer could stand. Work out a camera height, distance, lens and a foreground edge that clarify the hard part of the brief. A low view can make a grazing reflection visible. A higher view can show where runoff collects. If the reflection matters, imagine the reflected subject below the reflecting plane. A ray from the eye to that virtual subject must meet a visible part of the plane. A vertical frame may fit the pair better. Choose a layout that lets the viewer see the cause and the effect together.

## Make the light do something specific

Describe the source, the obstruction and the receiver in order. An opening clips a shaft of sunlight. The shadow changes direction where it crosses a step. A colored surface returns a weaker, softer tint into shade. Keep cool skylight in the shadow if it is open to the sky. A distant bright opening may lose some detail. Expose for the subject. Let some of the outer frame fall quiet or dark.

Separate the state of neighboring materials. Where water reaches porous stone it darkens the pores. A deeper pool holds a coherent virtual image, broken at exposed high points. Polished metal returns a sharp edge while oxidized metal scatters it. Carry one of these differences through to the reflection or shadow. Check that an obstruction in one view actually permits the other light path.

When one source should appear on two surfaces, test each path against the same source. A curved panel compresses and bends the image. A shallow pool reflects a virtual object below the street. Test a landmark such as the end of one letter on both surfaces and check that the pavement interrupts the wet reflection. Count rays reaching that landmark, then look at the actual contrast. A few successful hits on the roof leave a request for a hood reflection unsatisfied. Restrict the receiver to the requested region before accepting a result.

### Inspect the hardest surface from both sides

- **Glass.** Place an exterior with a horizon, plausible sky and some distant structure. Check that looking through the glass reveals depth and reflections return the correct room. Model the frame thickness, reveals, gaskets and sill that interrupt the light. Vary condensation and dirt with edges, airflow and drainage. Let a few highlights clip if the exposure demands it. A bright panel repeated from sill to lintel rarely explains an entire street.
- **Water.** For a clear shallow layer, model the bed, the waterline and a separate transmitting dielectric interface. Start around IOR 1.33. Give the rays enough transmission bounces to reach the bed. Leave a readable submerged detail at the near edge and a coherent reflection at grazing angles. Use moving normals or geometry at a scale appropriate to the wind or disturbance. If silt is essential, indicate the change with depth and deposits. An opaque mirror hides both the distance and the submerged detail.
- **Familiar surfaces.** Prioritize a measured or licensed scan for the largest close material when accessible. Keep color data separate from roughness and relief. Model the actual break at a missing piece, reveal its thickness, interrupt the edge highlight and put the fallen material where gravity would take it. Flat lines across every seam rarely resemble a structural crack.

For each relevant item point to a visible boundary, name what the ray hits beyond it and predict what would change if that surface were removed. Check the exposed and shaded parts together. If a test counts successful rays but an observer could mistake one material for another, the construction still needs work.

## Give the subject an individual history

Use construction to locate wear. Decide how the object is held together, what carries weight, which surfaces people touch and which stay sheltered. A restored patch may have a different grain direction or sheen. Ground the image with detail at three distances, from a recognizable silhouette through a working joint to one close surface clue. Let the rest recede naturally. Identical distress around every edge makes even a detailed surface look procedural.

## Frame the shot

Put the camera where the photograph would be made. Use the actual sensor and focal length. Check near and far framing before finishing the set. Favor a candid, location-specific photograph with an imperfect but plausible exposure, natural edge contrast and a deliberate viewpoint. For an unconstrained brief, avoid the stock combination of a centered catalog view, perfect symmetry, orange haze, a glossy floor and heavy background blur. Follow explicit user styling over any default.

For example, a user asks for a photo of a fishing shed after a storm. The view could be from just inside a waist-high workbench, with one wet rope dropping over its lip into the foreground. A missing roof panel admits a narrow patch of gray sky. The rope leaves a darker curve on dry timber. The roof opening, shadow and wet curve explain the state of the room. Omit picturesque props that compete with them.

## Finish the picture

For a new unconstrained still, inspect an inexpensive first render at small size. Name the first thing the eye sees, the first implausible detail and the strongest requirement still missing. Reframe when the main physical effect is cropped, tiny or hidden. Check the shadow direction against the actual blocker. Trace the reflection to its source. In Blender, [count the direct and reflected sightlines](sightline.md) and check the largest occluders in the report. If it needs a higher lip or an obstruction, model it. Check fasteners against the thickness of what they hold and contact against the actual floor.

Inspect native detail in the selected frame. A procedural texture that follows the wrong axis or continues across independent parts can survive a thumbnail check. Give each material a physical scale, grain direction, varied finish and a specific cause for wear. If a mark vanishes at output size, [measure it](detail.md) before adding more noise. Place finer damage inside larger, physically motivated changes to the surface. A strong first image still deserves this inspection.

Correct the most consequential visible defects. Once the composition is set, send the finished view through [blind review](blind-review.md) with exactly one independent sub-agent per round. Use a fresh reviewer after each repair. Verify the [accepted pixels](review-log.md#one-photograph) and reopen the scene before handing it over. Keep the source editable. A picture alone cannot establish what is behind the camera.
