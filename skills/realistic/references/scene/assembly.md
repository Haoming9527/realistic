# Check how parts fit

Use this when a join floats, a sliding panel clips or a moving character pulls clothing out of shape. These checks use geometry and require no render.

## Can the camera see the join?

Follow the load from the subject into its support. A convincing connection usually has a readable bearing face, an overlap or a short shadow. Look for the same evidence in the first permitted picture.

If the connection looks wrong, choose a point where two **surfaces** should meet. For a chair on a floor, use the front of a foot at floor height. In a trusted Blender scene, substitute the mesh names and world coordinates.

```sh
blender -b --disable-autoexec room.blend --python-exit-code 2 -P "$R/scripts/sightline.py" -- \
  --subject '^Front foot' --beside '^Floor' --joint 0.32 -0.18 0 --columns 48 --min-direct 0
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

For example, a 900 mm wide sliding door travels 850 mm at a ferry shelter. A flat threshold under its whole sweep needs at least 1,750 mm of length. The door leaf should clear it by 3 ± 1 mm in this design. A mounting plate may require flush contact. Check each interface separately.

For a quick check across renderers, [export the relevant parts](geometry-check.md) at the poses that risk collision. Use actual surface measurements for a curved or sloping interface.

## Measure the moving gap in Blender

Run this in Blender's Text Editor on an editable copy. Set the mesh names and frames to the closed, middle and open poses. Check that the scene's unit scale matches a known length. With Z up, the test measures the lowest point of the evaluated leaf above the highest point of the threshold in world space.

```python
import bpy

scene = bpy.context.scene
units = scene.unit_settings
if units.system == 'NONE':
    raise ValueError("Establish the scene scale before measuring millimeters")
mm_per_unit = 1000 * units.scale_length
original = scene.frame_current, scene.frame_subframe

def edge_z(name, extreme, graph):
    obj = bpy.context.view_layer.objects[name].evaluated_get(graph)
    mesh = obj.to_mesh()
    try:
        return extreme((obj.matrix_world @ v.co).z for v in mesh.vertices)
    finally:
        obj.to_mesh_clear()

try:
    for frame in (1, 13, 25):
        scene.frame_set(frame)
        graph = bpy.context.evaluated_depsgraph_get()
        bottom = edge_z("DoorLeaf", min, graph)
        top = edge_z("Threshold", max, graph)
        gap = round((bottom - top) * mm_per_unit, 3)
        print(frame, gap, "mm", "PASS" if 2 <= gap <= 4 else "CHECK")
finally:
    scene.frame_set(original[0], subframe=original[1])
```

Read the results in Blender's system console or the launching terminal. With the leaf directly over the flat threshold, `13 -1.0 mm CHECK` means 1 mm of penetration at frame 13. Check that the footprints overlap first. Slopes, channels and protruding hardware need local samples along the contact normal. The viewport may omit render-only modifiers or unrealized instances. Three poses can miss an excursion. Sample the full travel, including subframes near contact, when needed.

## Check deformation and recovery

- On a rigged asset, compare the rest pose with a reach or long step. Track paired seam vertices and their separation in millimeters. Check unintended bone weights before smoothing across a garment boundary.
- If an import times out, inspect object names, counts, dimensions and dependencies before retrying. Reuse completed parts and recover only missing work.
