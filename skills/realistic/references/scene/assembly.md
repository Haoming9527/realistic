# Check how parts fit

Use this when a join floats, a sliding panel clips or a moving character pulls clothing out of shape. These checks use geometry and require no render.

## Can the camera see the join?

Follow the load from the subject into its support. A convincing connection usually has a readable bearing face, an overlap or a short shadow. Look for the same evidence in the first permitted picture.

Choose a point where two **surfaces** should meet. For Blender, set `SCENE` to the project file, `PART` and `SUPPORT` to mesh name patterns and `X`, `Y`, `Z` to the expected contact in world coordinates.

```sh
blender -b --disable-autoexec "$SCENE" --python-exit-code 2 -P "$R/scripts/sightline.py" -- \
  --subject "$PART" --beside "$SUPPORT" --joint "$X" "$Y" "$Z" --columns 48 --min-direct 0
```

The [camera check](../blender/sightline.md) aims at this world point and reports how close each mesh comes to it and how much of each object is visible nearby. Use the results to choose a repair.

| Evidence | Next move |
| --- | --- |
| A surface misses the chosen point | Check the coordinates, evaluated pose, scale and intended clearance. Measure along the contact normal before moving anything. |
| Both surfaces reach the point, but one is hidden | Inspect the nearest visible surfaces in the report. Show a plausible edge, bearing plate or fixing from the locked camera when appropriate. |
| Both are visible, yet the subject looks weightless | Inspect the [contact shadow](../blender/lightpath.md#does-the-shadow-show-up-in-the-picture), local bounce and [detail width](detail.md). A wider cast shadow can remain visible when the tiny contact blurs away. |

Check an intentional clearance as a control. A swinging panel needs room to travel. Preserve the gap at its free edge while giving the hinge a credible attachment.

## Plan the assembly

From [matched references](reference.md), record each part's dimensions, attachment, pivot or travel, and intended clearance. Calibrate front and side views to the same known dimension. Mark inferred depths and generated proportions as estimates. Check the assembled size against a measurement left out of the fit.

Check each interface separately. For a sliding panel, the span covering its full sweep is its width plus its travel along that axis. A support may need flush contact at the mount and clearance along the moving edge.

For a quick check across renderers, [export the relevant parts](geometry-check.md) at the poses that risk collision. Use actual surface measurements for a curved or sloping interface.

## Measure the moving gap in Blender

For flat, overlapping horizontal faces, select two meshes in Object Mode and make the upper one active. Check the scene scale against a known length. Run this in Blender's Text Editor on an editable copy. It measures the vertical gap at the current pose. For a moving joint, set `frames` to the frame numbers at risk.

```python
import bpy
from math import floor

scene = bpy.context.scene
units = scene.unit_settings
if units.system == 'NONE':
    raise ValueError("Establish the scene scale before measuring millimeters")
mm_per_unit = 1000 * units.scale_length
original = scene.frame_current, scene.frame_subframe
upper = bpy.context.active_object
parts = bpy.context.selected_objects
if len(parts) != 2 or upper not in parts or any(obj.type != 'MESH' for obj in parts):
    raise ValueError("Select two meshes and make the upper one active")
lower = next(obj for obj in parts if obj != upper)
frames = [original[0] + original[1]]

def edge_z(source, extreme, graph):
    obj = source.evaluated_get(graph)
    mesh = obj.to_mesh()
    try:
        return extreme((obj.matrix_world @ v.co).z for v in mesh.vertices)
    finally:
        obj.to_mesh_clear()

try:
    for frame in frames:
        scene.frame_set(floor(frame), subframe=frame % 1)
        graph = bpy.context.evaluated_depsgraph_get()
        gap = edge_z(upper, min, graph) - edge_z(lower, max, graph)
        print(frame, gap * mm_per_unit, "mm")
finally:
    scene.frame_set(original[0], subframe=original[1])
```

Compare the console values with the intended clearance. Positive means separation. A negative value indicates overlapping vertical extents. Check the footprints before inferring penetration. For slopes, channels or protrusions, sample locally along the contact normal. Verify render-only modifiers and instances separately. Sample between keys near contact.

## Check deformation and recovery

- On a rigged asset, compare the rest pose with a reach or long step. Track paired seam vertices and their separation in millimeters. Check unintended bone weights before smoothing across a garment boundary.
- If an import times out, inspect object names, counts, dimensions and dependencies before retrying. Reuse completed parts and recover only missing work.
