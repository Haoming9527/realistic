# Check the geometry before shading

Choose the few spatial relationships that would spoil this shot if wrong. A chair foot should meet its floor. A suspended instrument needs a gap. A sliding panel should clear the handle throughout its travel. Declare only the intended relationships. The checker leaves every other pair alone.

## Capture world bounds

Export the evaluated objects at the frame or pose under test. Use distinct, stable IDs and world-axis-aligned boxes in metres, ordered X, Y, Z with Z up. Transform all eight corners of each local box before taking axis minima and maxima. Include parent transforms and native unit scaling. Prefer tight boxes around each bearing surface or moving part. A whole chair's bounds can conceal one short leg.

Use one adapter below, or supply equivalent JSON. Export to a fresh file in a private review folder. Reuse IDs and the same coordinate basis when comparing poses. The adapters read in-memory geometry and transforms. Verify any skinning, subdivision, particle or shader effects that change the visible silhouette beyond those bounds.

### Blender and Unreal Engine

Set the environment variable `R` to the installed skill folder and `BOUNDS_FILE` to a new absolute filename ending in `bounds.json` before launching the editor. Run this in the active editor's Python environment with only the intended parts selected. The [Python adapters](../../scripts/scene_bounds.py) use evaluated Blender mesh names or Unreal actor labels as the keys in this example. Substitute an explicit ID-to-object mapping for repeated labels or comparisons between engines.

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

For Y-up projects copy [scene-bounds.mjs](../../scripts/three/scene-bounds.mjs) alongside a Node scene script. With the current Three.js namespace `T` and the selected object references in scope, write a new file. For browser scenes return the same `sceneBounds` result from the application to your capture harness and write JSON on the host.

```js
import {writeFileSync} from "node:fs";
import {sceneBounds} from "./scene-bounds.mjs";

const bounds = sceneBounds(T, {worktop, case: caseMesh, wall}, 1);
writeFileSync("bounds.json", JSON.stringify(bounds), {flag: "wx"});
```

The adapter measures each root including descendants. Exclude unrelated nodes by selecting the actual mesh. Both Three.js and Godot map (X, Y, Z) to (X, −Z, Y). Replace `1` with the number of metres per engine unit.

### Godot 4

Copy [scene_bounds.gd](../../scripts/godot/scene_bounds.gd) into an unused project path and match the preload path. Call this function with three live `MeshInstance3D` references. Use the printed path to locate the file. The adapter reads transformed mesh resource bounds.

```gdscript
func export_bounds(worktop, case_mesh, wall):
    var adapter = preload("res://scene_bounds.gd")
    var parts = {"worktop": worktop, "case": case_mesh, "wall": wall}
    var bounds = adapter.measure(parts, 1.0)
    var path = "user://bounds.json"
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

A minimal `bounds.json` for a worktop, a case and a wall looks like this.

```json
{"objects":[
  {"id":"worktop","min":[-1,-0.6,0.8],"max":[1,0.6,0.8]},
  {"id":"case","min":[-0.3,-0.2,0.8],"max":[0.3,0.2,1.1]},
  {"id":"wall","min":[-1,0.55,0],"max":[1,0.65,3]}
]}
```

Set tolerances from the assembly scale, measurement precision and visible error budget. Keep them fixed across revisions. Put the requirements in a separate `checks.json`.

```json
{"checks":[
  {"kind":"contact","a":"case","b":"worktop","axis":"z","tolerance":0.001,"min_coverage":0.9},
  {"kind":"dimension","a":"case","axis":"z","target":0.3,"tolerance":0.002},
  {"kind":"alignment","a":"case","b":"worktop","axis":"x","edge":"center","tolerance":0.01},
  {"kind":"clearance","a":"case","b":"wall","minimum":0.25}
]}
```

```sh
python3 "$R/scripts/geometry_check.py" bounds.json checks.json
```

The [checker](../../scripts/geometry_check.py) also exposes `check_geometry(bounds, plan)` for decoded JSON. Either file may use `-` for standard input. Exit 0 means all declared bounds checks passed, 1 means at least one missed its target, and 2 means the evidence or plan was invalid. Missing objects invalidate the plan.

## Interpret the report

- **Contact** compares A's minimum to B's maximum on the chosen axis. A positive `gap_m` indicates separation and a negative value indicates overlapping extents. Swap A and B for a ceiling attachment. Both other axes must have positive overlap. A negative `overlap_m` gives the lateral gap. `coverage` is the fraction of A's projected box face covered by B. Set `min_coverage` between 0 and 1 when the footprint matters. Flat faces are valid.
- **Dimension** measures one world-axis span. `resize_by_m` gives the signed change to reach the target. Verify the orientation before scaling.
- **Alignment** compares matching `min`, `center` (default) or `max` positions. `shift_a_m` is the signed movement of A to align exactly with B.
- **Clearance** compares the shortest 3D box distance to a positive minimum. Zero distance includes touching and intersecting boxes. A shortfall calls for a closer inspection.

Bounds can overlap across empty space in an arch, rotated mesh or hollow object. Confirm questionable contacts against the actual surfaces with a native ray or [joint inspection](assembly.md), then check the approved view. Repeat measurements at critical poses and swept extremes. Passing a sampled pose cannot certify the entire motion or settle the blind review.
