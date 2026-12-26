# Keep a grip or foot plant through skeletal motion

Use forward kinematics for a freely swinging chain. Animate the parent, then let the child follow with a delay that fits its mass. Use inverse kinematics (IK) for a point that must stay in contact as the body moves. Mark the first loaded frame and release frame. A rigid door only needs a hinge at its pivot.

## Work with the skeleton

- **Existing rig** · Inspect the rest pose, scale, active action, constraints and IK controls in a copy. Pose the intended controls. Stacking another solver on the deform bones can double the motion. At an IK/FK switch, match both poses in the same space and key the switch and controls together. Check the frames on either side for a pop.
- **New rig** · Place joints at the observed rotation centers. Parent connected bones from the body outward with a small bend in the intended direction. Place the elbow or knee pole off the line from the root to the target. Calibrate its angle to the bone roll. For an unreachable target, move the shoulder, spine or pelvis within the support of the feet. Preserve limb lengths and plausible joint ranges.
- **Deformation** · Bind the mesh with an Armature modifier and vertex groups named after the deform bones. Normalize weights, blend neighboring influences through the bend and check the flexed and extended silhouettes. Inspect elbow volume, forearm twist, seams and stray weights. Parent rigid pieces to individual bones.
- **Contact** · For a grip, attach the target to the contacted surface while the grip lasts. Offset it from the surface by the wrist-to-palm displacement and key hand orientation. For a step, track the loaded heel, then the ball of the foot during toe-off, in the support's coordinates. Check the actual [shoe or blade contact](../scene/field-checks.md) for sliding and penetration. A stationary ankle can still leave a sliding toe.

## Test a two-bone reach in Blender

This optional diagnostic uses a two-bone arm in a separate scratch project. To run it, save the snippet as `reach.py`. The shoulder travels 12 cm sideways while the wrist stays at a fixed world target. One Blender unit represents one meter. This tests the skeleton without rendering or writing a scene.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 2 -P reach.py
```

```python
import math
import bpy

scene = bpy.context.scene
bones = bpy.data.armatures.new("Reach")
rig = bpy.data.objects.new("Reach", bones)
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
upper = bones.edit_bones.new("Upper")
upper.head = (0, 0, 0)
upper.tail = (0, 0.30, -0.08)
lower = bones.edit_bones.new("Forearm")
lower.head = upper.tail
lower.tail = (0, 0.58, 0)
lower.parent = upper
lower.use_connect = True
bpy.ops.object.mode_set(mode="OBJECT")


def control(name, position):
    obj = bpy.data.objects.new(name, None)
    scene.collection.objects.link(obj)
    obj.empty_display_size = 0.04
    obj.location = position
    return obj


wrist = control("Wrist", (0, 0.50, 0))
pole = control("Elbow", (0, 0.25, -0.5))
ik = rig.pose.bones["Forearm"].constraints.new("IK")
ik.target = wrist
ik.pole_target = pole
ik.chain_count = 2
ik.use_stretch = False
ik.pole_angle = -math.pi / 2  # Specific to this rest pose and bone roll.

for frame, x in [(1, 0), (13, 0.12), (25, 0)]:
    rig.location.x = x
    rig.keyframe_insert(data_path="location", frame=frame)


def sample(frame):
    scene.frame_set(frame)
    graph = bpy.context.evaluated_depsgraph_get()
    pose = rig.evaluated_get(graph)
    arm = pose.pose.bones["Forearm"]
    tip = pose.matrix_world @ arm.tail
    goal = wrist.evaluated_get(graph).matrix_world.translation
    elbow = pose.matrix_world @ arm.head
    return (tip - goal).length * 1000, elbow.z


errors = []
for frame in range(1, 26):
    error_mm, elbow_z = sample(frame)
    if elbow_z >= 0:
        raise ValueError(f"Elbow lost its downward bend at frame {frame}")
    errors.append((error_mm, frame))
worst_mm, worst_frame = max(errors)
print(f"Peak wrist error {worst_mm:.3f} mm at frame {worst_frame}")
```

Expect less than 1 mm of wrist error in this exercise. Move the target beyond the combined bone lengths to confirm that the miss becomes measurable. For a real shot, choose tolerances from the object scale and projected contact size. Measure the evaluated mesh at contact and between keys, then inspect deformation in the [locked film frames](../workflow/film.md#review-just-two-or-three-stills). When exporting, bake the solved transforms if the destination lacks the constraints, and compare the same contact samples after import.
