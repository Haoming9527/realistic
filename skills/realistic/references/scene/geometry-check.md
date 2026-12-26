# Check the geometry before shading

Choose the few spatial relationships that would spoil this shot if wrong. A chair foot should meet its floor. A suspended instrument needs a gap. A sliding panel should clear the handle throughout its travel. Declare only the intended relationships. The checker leaves every other pair alone.

## Capture world bounds

Export the evaluated objects at the frame or pose under test. Use distinct, stable IDs and world-axis-aligned boxes in metres, ordered X, Y, Z with Z up. Transform all eight corners of each local box before taking axis minima and maxima. Include parent transforms and native unit scaling. Prefer tight boxes around each bearing surface or moving part. A whole chair's bounds can conceal one short leg.

Use one adapter below, or supply equivalent JSON. Export to a fresh file in a private review folder. Reuse IDs and the same coordinate basis when comparing poses. The adapters read in-memory geometry and transforms. Verify any skinning, subdivision, particle or shader effects that change the visible silhouette beyond those bounds.

### Blender and Unreal Engine

Before launching the editor, set `R` to the installed skill folder and `BOUNDS_FILE` to a fresh absolute output path. Select the parts to measure and run this in the editor's Python environment. The [Python adapters](../../scripts/scene_bounds.py) use Blender mesh names or Unreal actor labels as keys here. Supply an explicit ID-to-object mapping for repeated labels or comparisons between engines.

```python
import json, os, sys
from pathlib import Path

sys.path.insert(0, str(Path(os.environ["R"]) / "scripts"))
from scene_bounds import blender_bounds, unreal_bounds

try:
    import bpy
except ImportError:
    import unreal
    selected = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_selected_level_actors()
    parts = {a.get_actor_label(): a for a in selected}
    if len(parts) != len(selected):
        raise ValueError("Assign unique IDs to the selected actors")
    bounds = unreal_bounds(parts)
else:
    bounds = blender_bounds({o.name: o for o in bpy.context.selected_objects})

with Path(os.environ["BOUNDS_FILE"]).open("x", encoding="utf-8") as output:
    json.dump(bounds, output, allow_nan=False)
```

Blender uses the scene scale. Supply `metres_per_unit` explicitly for unitless scenes. Unreal uses centimetres and maps engine coordinates to (Y, X, Z) before scaling. Actor bounds include non-colliding components, so check for helper geometry inflating the extents.

### Three.js

For a Y-up Node scene, import [scene-bounds.mjs](../../scripts/three/scene-bounds.mjs) from its project location. Pass the Three.js namespace, a plain object keyed by part ID with scene objects as values, the scale and a fresh output path. In a browser return the same `sceneBounds` result to the host for writing.

```js
import {writeFileSync} from "node:fs";
import {sceneBounds} from "./scene-bounds.mjs";

function exportBounds(T, parts, metresPerUnit, outputPath) {
  const bounds = sceneBounds(T, parts, metresPerUnit);
  writeFileSync(outputPath, JSON.stringify(bounds), {flag: "wx"});
}
```

The adapter measures each root including descendants. Exclude unrelated nodes by selecting the actual mesh. Both Three.js and Godot map (X, Y, Z) to (X, −Z, Y). Supply metres per engine unit.

### Godot 4

Match the preload path to [scene_bounds.gd](../../scripts/godot/scene_bounds.gd) in the project. Pass a dictionary mapping IDs to live `MeshInstance3D` nodes, the scale and a fresh writable path. The adapter reads transformed mesh resource bounds.

```gdscript
func export_bounds(parts: Dictionary, metres_per_unit: float, path: String):
    var adapter = preload("res://scene_bounds.gd")
    var bounds = adapter.measure(parts, metres_per_unit)
    if bounds.is_empty() or FileAccess.file_exists(path):
        push_error("Check the meshes and choose a fresh path")
        return
    var output = FileAccess.open(path, FileAccess.WRITE)
    if output == null:
        push_error("Cannot open " + path)
        return
    output.store_string(JSON.stringify(bounds, "", true, true))
    output.close()
    print(ProjectSettings.globalize_path(path))
```

## Run the checks

Use the exported bounds and write checks only for relationships in the brief. The two examples below illustrate the formats with a case on a worktop near a wall.

```json
{"objects":[
  {"id":"worktop","min":[-1,-0.6,0.8],"max":[1,0.6,0.8]},
  {"id":"case","min":[-0.3,-0.2,0.8],"max":[0.3,0.2,1.1]},
  {"id":"wall","min":[-1,0.55,0],"max":[1,0.65,3]}
]}
```

In the separate checks file use the actual IDs, targets and axes. Set tolerances from the assembly scale, measurement precision and visible error budget. Keep them fixed across revisions.

```json
{"checks":[
  {"kind":"contact","a":"case","b":"worktop","axis":"z","tolerance":0.001,"min_coverage":0.9},
  {"kind":"dimension","a":"case","axis":"z","target":0.3,"tolerance":0.002},
  {"kind":"alignment","a":"case","b":"worktop","axis":"x","edge":"center","tolerance":0.01},
  {"kind":"clearance","a":"case","b":"wall","minimum":0.25}
]}
```

Set `BOUNDS_FILE` and `CHECKS_FILE` to the two project paths.

```sh
python3 "$R/scripts/geometry_check.py" "$BOUNDS_FILE" "$CHECKS_FILE"
```

The [checker](../../scripts/geometry_check.py) also exposes `check_geometry(bounds, plan)` for decoded JSON. Either file may use `-` for standard input. Exit 0 means all declared bounds checks passed, 1 means at least one missed its target, and 2 means the evidence or plan was invalid. Missing objects invalidate the plan.

## Interpret the report

- **Contact** compares A's minimum to B's maximum on the chosen axis. A positive `gap_m` indicates separation and a negative value indicates overlapping extents. Swap A and B for a ceiling attachment. Both other axes must have positive overlap. A negative `overlap_m` gives the lateral gap. `coverage` is the fraction of A's projected box face covered by B. Set `min_coverage` between 0 and 1 when the footprint matters. Flat faces are valid.
- **Dimension** measures one world-axis span. `resize_by_m` gives the signed change to reach the target. Verify the orientation before scaling.
- **Alignment** compares matching `min`, `center` (default) or `max` positions. `shift_a_m` is the signed movement of A to align exactly with B.
- **Clearance** compares the shortest 3D box distance to a positive minimum. Zero distance includes touching and intersecting boxes. A shortfall calls for a closer inspection.

Bounds can overlap across empty space in an arch, rotated mesh or hollow object. Confirm questionable contacts against the actual surfaces with a native ray or [joint inspection](assembly.md), then check the approved view. Repeat measurements at critical poses and swept extremes. Passing a sampled pose cannot certify the entire motion or settle the blind review.
