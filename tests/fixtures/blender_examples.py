"""Run the skill's copyable Blender recipes together. Never create a picture."""

import os
import re
from pathlib import Path

import bpy


@bpy.app.handlers.persistent
def no_render(*args):
    os._exit(1)


bpy.app.handlers.render_init.append(no_render)
docs = Path(os.environ["R"]) / "references" / "blender"


def example(state, guide, heading=""):
    path = docs / f"{guide}.md"
    source = path.read_text(encoding="utf-8")
    if heading:
        source = source.split(f"## {heading}\n", 1)[1]
    section = source.split("\n## ", 1)[0]
    recipe = re.search(r"```python\n(.*?)\n```", section, re.DOTALL)
    assert recipe, (guide, heading)
    # Only the named, repository-owned examples from the isolated test install.
    exec(compile(recipe[1], f"{path} {heading}", "exec"), state)  # noqa: S102


bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.object.camera_add(location=(0, 0, 6))
scene = bpy.context.scene
scene.camera = bpy.context.object
bpy.ops.object.light_add(type="SUN", location=(0, 0, 4))
bpy.ops.mesh.primitive_plane_add(size=8)
bpy.context.object.name = "Floor"

state = {}
example(state, "staging", "Blender setup")
example(state, "staging")
post = state["cast"]["points"]["post"]
assert post["object"] == "Floor" and post["state"] == "clear"
assert all(abs(v - 0.5) < 1e-5 for v in post["uv"])

# Both endpoints are clear. A foreground block hides just the central sample.
scene.frame_start, scene.frame_end = 1, 3
for frame, x in ((1, -0.6), (3, 0.6)):
    scene.camera.location.x = x
    scene.camera.keyframe_insert("location", frame=frame)
bpy.ops.mesh.primitive_cube_add(size=0.1, location=(0, 0, 3))
block = bpy.context.object
block.name = "Post"
scene.frame_set(1, subframe=0.25)
example(state, "staging", "Test a moving camera")
assert state["misses"] == [(2, "post", "occluded", "Post")], state["misses"]
assert scene.frame_current == 1 and scene.frame_subframe == 0.25
block.location.y = 1
example(state, "staging", "Test a moving camera")
assert not state["misses"]

# A caster above the near clip is visible to shadow rays from the floor.
scene.frame_set(2)
bpy.ops.mesh.primitive_cube_add(size=0.1, location=(0, 0, 6.5))
bpy.context.object.name = "Rail"
bpy.context.object.scale = (5, 1, 1)
example(state, "staging", "Verify the real set")
assert state["patch"]["blocked"] > 0
assert state["patch"]["blockers"][0][0] == "Rail"

# A cylinder supplies the size and material the ceramic recipe expects.
bpy.ops.mesh.primitive_cylinder_add(radius=0.045, depth=0.1)
glaze = bpy.data.materials.new(name="Glaze")
glaze.use_nodes = True
bpy.context.object.data.materials.append(glaze)
example(state, "surfaces")
example(state, "surfaces", "Bare clay at the foot of a glazed cup")
clay = state["clay"]
assert clay.inputs["Normal"].is_linked
assert abs(clay.inputs["Roughness"].default_value - 0.78) < 1e-5
assert clay.id_data == glaze.node_tree

bpy.ops.mesh.primitive_cube_add()
mesh = bpy.context.object.data
paint = bpy.data.materials.new(name="Paint")
paint.use_nodes = True
mesh.materials.append(paint)
state.update(
    rub=[float(v.co.x < 0) for v in mesh.vertices],
    dust=[float(v.co.x > 0) for v in mesh.vertices],
)
example(state, "surfaces", "Worn paint on a moving handle")
assert state["steel"].id_data == paint.node_tree
assert state["powder"].id_data == paint.node_tree
assert state["steel"].inputs["Metallic"].default_value == 1
assert state["powder"].inputs["Metallic"].default_value == 0
for name, weights in (("Contact", state["rub"]), ("Recess", state["dust"])):
    assert [d.value for d in mesh.attributes[name].data] == weights
    attr = next(
        n
        for n in paint.node_tree.nodes
        if n.type == "ATTRIBUTE" and n.attribute_name == name
    )
    assert attr.outputs["Fac"].is_linked
print("Installed examples passed")
