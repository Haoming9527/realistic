# From a place to a set

## Shape the subject

Trace the outline in the reference. Match the widest point, a turn and a characteristic gap or overlap from the working lens. Build one recognizable feature in cross-section before repeating it.

- **A rolled rim** turns back underneath. A bevel on a slab misses the hollow edge of a pressed tray. Follow where a window highlight narrows and turns.
- **A broken edge** exposes volume. Cut a wedge from a porcelain skirt, connect both sides with fracture faces and continue the sheltered glaze underneath. Give the exposed ceramic its own [roughness and fine relief](../blender/surfaces.md). A flush stain on intact glaze needs no missing volume.
- **A tear** changes section along its length. Where a skin lifts from a porous core, trace the lip out to its tip and back along its underside. Join that profile to flatter sections where the tear closes. Span a few cavities with thin webs attached on both sides. A height field can deepen a trench but cannot bridge air. Look for a narrow lit edge over separate pockets of shadow.
- **Imprints** follow the material. Press grooves into the surface before deforming it. Let them spread under tension, flatten under load and end at a tear. Preserve even spacing on a rigid molded part.
- **A deposit** builds up where the environment allows. Pack silt on the sheltered side of a paddle's spine and taper it toward the blade. Keep part of the varnish visible. If the ridge would catch the light or change the outline, shape it in the mesh.

For Blender examples, see the turned profile in [ceramic.py](../../scripts/window_study/ceramic.py) or the changing sections in [sprig.py](../../scripts/window_study/sprig.py). Adapt the construction to your subject. When a feature disappears, check [size, defocus and motion](detail.md) before adding more subdivisions.

## Solve the view

Establish the ground plane, horizon and two vanishing directions using edges that are actually parallel. A sloping street, a converging roof and a tilted camera produce different clues. Fit a known height and a second dimension at a different depth. Hold a third measurement or silhouette back as a check. Account for a crop, shift lens or panorama before changing the building to fit. A single picture rarely fixes both focal length and distance.

For a city block, subtract a nearby origin before converting geodata to floats. Document axis order, units, vertical reference and map north. Mark steps and curb heights on a section along the path. Distinguish a facade projection, ground footprint and distance along an angled wall. If scene and web coordinates differ, transform test points on all three axes and confirm handedness and normals.

With a photographic reference, keep a small ledger of the important observations. Record the feature, source and date, dimension or relationship, confidence and permissible use. When a canopy is visible but its back is not, model a plausible return and mark the depth as an estimate. Reuse the observation. Avoid baking a reference image into the shot.

## Spend detail where it survives

For a feature approximately parallel to the image plane, estimate pixels with

    pixels ≈ size_m × focal_mm × width_px / (depth_m × active_sensor_width_mm)

Use forward depth and the **active** film gate. For shifted, oblique or grazing features, project both ends with the actual camera matrix. A 10 mm recess at 5 m through a 45 mm lens on a 36 mm gate spans about 4.8 pixels at 1920 wide. At 80 m it spans 0.3. Near the eye, build the lip and return. Far away, keep rhythm, average reflectance and a filtered shadow break. Test specular edges even below one pixel.

Sample the route at endpoints, bends and midpoints. Union the visible footprints and extend them for shadows, mirrors, blur and the direction of travel. Hold detail constant for a shot. In real time, introduce a transition band and hysteresis. Preserve distinctive silhouettes beyond the visible street. An empty space behind the camera can erase an entire window reflection.

## Construct by cause

**City.** Block setbacks and roof services before repeating bays. Establish a floor-to-floor rhythm interrupted by a lobby, corners and service entries. Cut wall courses around openings. Continue the lining into each reveal. Build a separate frame, gasket, pane, blind and shallow room. Give related rooms related occupancy, shades and color. A flat grid of random luminous rectangles reads as a texture. Break up long straight edges with believable drainage, joints, stains, cables and fasteners.

**Interior.** Trace how a person reaches a seat, turns a handle or opens a door. Start with an inhabitable floor plan. Let daylight enter through a real aperture with depth. Use a return wall or distant environment beyond it. Give a ceramic mug a hollow mouth, rolled rim, foot ring, inner glaze and a handle that joins twice. Check the gap at table level. Build hidden support where it affects occlusion.

**Vegetation.** Shape the whole crown from asymmetric growing conditions, then vary large limbs before shaping smaller sprays. Taper, branch and seat smaller limbs into their parents. Let weight bend distal ends. Leave gaps that admit sky. Connect wind to a shared moving field with lag by stiffness. For distant needles and luminous tips, preserve coverage and energy across distance. Independent random points per frame boil.

**People and traffic.** Keep proportions, articulation, clothing volume and stride credible. Use ground position to drive stance and distance to drive phase. Lock the sole while planted. For a skate, constrain the blade to the ice, push laterally, transfer weight, then coast. Measure contact from the finished motion, including in-between poses. Vary gait, direction, grouping and pause, and check paths for collisions. If people are background scale, keep them there. A badly resolved close face can dominate a frame.

**Water, ice and wet stone.** Define where water collects by slope, edge and shelter. Leave some dry roughness. Change normals, reflection width and diffuse response together. Skate cuts follow arcs and intersect. Puddles inherit the light, architecture and moving objects around them. Look along the surface for gaps under its boundary.

## Turn a profile in Blender

With the skill's `scripts` directory on the Python path, trace a bowl in `(height, radius)` metres. Start at the bottom center, move up the outside, cross the lip and return along the inside. The two poles give the base 7 mm of thickness.

```python
import parts

glaze = parts.mat("Celadon", (.23, .39, .33), rough=.22)
profile = [(0, 0), (0, .042), (.015, .076), (.060, .095),
           (.060, .090), (.017, .072), (.007, .040), (.007, 0)]
bowl = parts.lathe("Bowl", (0, 0, 0), profile, glaze, sides=64)
```

Each zero-radius end becomes one pole. For a hollow barrel, repeat the first positive-radius pair at the end and set `axis=(1, 0, 0)` to aim along X. Other positive-radius ends stay open. Turns of 45° or more create sharp shoulders by default. Add intermediate points for a rounded lip, or adjust `sharp_angle` in radians.
