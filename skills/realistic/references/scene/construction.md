# From a place to a set

## Shape the subject

From the working lens, compare the intended silhouette with the model. Locate a characteristic turn, gap or overlap. Use the relevant cross-section to decide which details need geometry.

- **A rolled rim** turns back underneath. A bevel on a slab misses the hollow edge of a pressed tray. Follow where a window highlight narrows and turns.
- **A broken edge** exposes volume. Join both sides of the break with fracture faces. If the core differs from its coating, give it its own [roughness and fine relief](../blender/surfaces.md). A flush stain needs no missing volume.
- **A tear** changes section along its length. Where a skin lifts from a porous core, trace the lip out to its tip and back along its underside. Join that profile to flatter sections where the tear closes. Span a few cavities with thin webs attached on both sides. A height field can deepen a trench but cannot bridge air. Look for a narrow lit edge over separate pockets of shadow.
- **Imprints** follow the material. Press grooves into the surface before deforming it. Let them spread under tension, flatten under load and end at a tear. Preserve even spacing on a rigid molded part.
- **A deposit** follows flow and shelter. Find where material settles and where it washes away. Model a raised ridge if it catches the light or changes the outline.

For Blender examples, see the turned profile in [ceramic.py](../../scripts/window_study/ceramic.py) or the changing sections in [sprig.py](../../scripts/window_study/sprig.py). Adapt the construction to your subject. When a feature disappears, check [size, defocus and motion](detail.md) before adding more subdivisions.

## Solve the view

Where parallel edges are visible, use them to recover vanishing directions. Distinguish a sloping surface from camera tilt. Fit known dimensions at different depths when available. Hold a measurement or silhouette back as a check. Account for cropping, lens shift or panorama projection before changing the geometry. A single picture rarely fixes both focal length and distance.

For a city block, subtract a nearby origin before converting geodata to floats. Document axis order, units, vertical reference and map north. Mark steps and curb heights on a section along the path. Distinguish a facade projection, ground footprint and distance along an angled wall. If scene and web coordinates differ, transform test points on all three axes and confirm handedness and normals.

With a photographic reference, keep a small ledger of the important observations. Record the feature, source and date, dimension or relationship, confidence and permissible use. When a canopy is visible but its back is not, model a plausible return and mark the depth as an estimate. Reuse the observation. Avoid baking a reference image into the shot.

## Spend detail where it survives

For a feature approximately parallel to the image plane, estimate pixels with

    pixels ≈ size_m × focal_mm × width_px / (depth_m × active_sensor_width_mm)

Use forward depth and the **active** film gate. For shifted, oblique or grazing features, project both ends with the actual camera matrix. A 10 mm recess at 5 m through a 45 mm lens on a 36 mm gate spans about 4.8 pixels at 1920 wide. At 80 m it spans 0.3. Near the eye, build the lip and return. Far away, keep rhythm, average reflectance and a filtered shadow break. Test specular edges even below one pixel.

Sample the route at endpoints, bends and midpoints. Union the visible footprints and extend them for shadows, mirrors, blur and the direction of travel. Hold detail constant for a shot. In real time, introduce a transition band and hysteresis. Preserve distinctive silhouettes beyond the visible street. An empty space behind the camera can erase an entire window reflection.

## Construct by cause

**Facades.** Match setbacks and floor spacing before repeating bays. Cut wall courses around openings. Continue the lining into each reveal. At an oblique angle, follow the view past the frame to whatever lies behind the glass. Let actual room use determine which windows are lit or shaded.

**Interiors.** Trace the action through the plan. Can the occupant reach the handle and clear the door swing? Follow light through any opening. Build its depth, the view beyond and any hidden support that affects occlusion.

**Vegetation.** Shape the whole crown from asymmetric growing conditions, then vary large limbs before shaping smaller sprays. Taper, branch and seat smaller limbs into their parents. Let weight bend distal ends. Leave gaps that admit sky. Connect wind to a shared moving field with lag by stiffness. For distant needles and luminous tips, preserve coverage and energy across distance. Independent random points per frame boil.

**Moving subjects.** Match stride or wheel rotation to distance traveled. Check planted contacts relative to the support. Allow sliding during a glide and preserve clearance during flight. Inspect paths for collisions between keys and check silhouettes where subjects overlap.

**Wet surfaces.** Trace where liquid collects from slope, edges and shelter. Compare roughness, relief and diffuse response across any wet boundary. Look along the surface for gaps. Check what the liquid reflects as the viewpoint changes.

## Turn a profile in Blender

For a surface of revolution, trace the section in `(height, radius)` metres along the object's axis. Use the actual profile, origin and material. This optional bowl example runs with the skill's `scripts` directory on the Python path. The section goes up the outside and back down the inside, leaving 7 mm between the poles.

```python
import parts

glaze = parts.mat("Celadon", (.23, .39, .33), rough=.22)
profile = [(0, 0), (0, .042), (.015, .076), (.060, .095),
           (.060, .090), (.017, .072), (.007, .040), (.007, 0)]
bowl = parts.lathe("Bowl", (0, 0, 0), profile, glaze, sides=64)
```

Each zero-radius end becomes one pole. For a hollow barrel, repeat the first positive-radius pair at the end and set `axis=(1, 0, 0)` to aim along X. Other positive-radius ends stay open. Turns of 45° or more create sharp shoulders by default. Add intermediate points for a rounded lip, or adjust `sharp_angle` in radians.
