"""Exercise the actual node graphs, lighting and topology with Blender 4+."""

import unittest

if __package__:
    from .test_lightpath import BLENDER, SCRIPT, blender
else:
    from test_lightpath import BLENDER, SCRIPT, blender


@unittest.skipUnless(BLENDER, "Requires Blender")
class BlenderKitTests(unittest.TestCase):
    def test_surface_controls(self):
        result = blender(
            f"import sys\nsys.path.insert(0, {str(SCRIPT.parent)!r})\n"
            """
import blender_kit as kit

def check(mat, rough, fine, depth, contrast):
    nodes = {n.label:n for n in mat.node_tree.nodes if n.label}
    def matches(label, port, expected):
        actual = nodes[label].inputs[port].default_value
        assert math.isclose(actual, expected, rel_tol=1e-6), (label, port, actual, expected)
    matches("Grain and pores", "Scale", fine)
    matches("Polish", "To Min", min(1, rough+.15))
    matches("Polish", "To Max", max(0, rough-.10))
    matches("Reflectance range", "To Min", 1-contrast)
    matches("Reflectance range", "To Max", 1+contrast)
    if depth:
        matches("Relief in scene units", "Distance", depth)
    else:
        assert not any(n.type == "BUMP" for n in mat.node_tree.nodes)
    assert all(link.is_valid for link in mat.node_tree.links)

for kind, (_, rough, _, _, fine, depth, contrast) in kit.FINISHES.items():
    check(kit.surface(kind, kind), rough, fine, depth, contrast)
    mat = kit.surface(kind, kind, grain_mm=2.5, roughness=.24, relief_mm=.06, variation=.35)
    check(mat, .24, 400, .00006, .35)

for rough in (0, 1):
    mat = kit.surface("Flat", "stone", wet=.7, relief_mm=0, variation=0, roughness=rough)
    check(mat, rough, 82, 0, 0)
    shader = next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    assert not shader.inputs["Normal"].is_linked
    assert shader.inputs["Coat Weight"].is_linked

for key in ("grain_mm", "relief_mm", "roughness", "variation"):
    invalid = [-1, True, "1", float("nan"), float("inf")]
    if key == "grain_mm":
        invalid.extend([0, 1e-40])
    if key in ("roughness", "variation"):
        invalid.append(1.01)
    for value in invalid:
        before = len(bpy.data.materials)
        try:
            kit.surface("Invalid", "stone", **{key: value})
        except ValueError:
            assert len(bpy.data.materials) == before
        else:
            raise AssertionError((key, value))
print("Verified surface controls")
"""
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Verified surface controls", result.stdout)

    def test_scene(self):
        result = blender(
            f"import sys\nsys.path.insert(0, {str(SCRIPT.parent)!r})\n"
            """
from mathutils import Vector
import blender_kit as kit

def rejects(factory):
    before = len(scene.objects), len(bpy.data.materials), scene.camera, scene.world
    try:
        factory()
    except ValueError:
        assert before == (len(scene.objects), len(bpy.data.materials), scene.camera, scene.world)
        return
    raise AssertionError("Accepted invalid setup")

rejects(lambda: kit.light(scene))
rejects(lambda: kit.area(scene, "Window", (1,0,3), (1,0,3)))
rejects(lambda: kit.paving("Floor", tile=(.001, .001), gap=.0001))
rejects(lambda: kit.paving("Floor", tile=(.2, 0)))
rejects(lambda: kit.paving("Floor", size=(.9, .75, .2), tile=(.5,)))
rejects(lambda: kit.surface("Tops", "steel", wet=.3, dust=.4))
rejects(lambda: kit.surface("Paint", "paint", color=(1.2, .2, .5)))
rejects(lambda: kit.surface("Grain", "wood", axis="F"))
rejects(lambda: kit.surface("Grain", "wood", brush="linear"))
rejects(lambda: kit.surface("Foil", "steel", brush="unknown"))
rejects(lambda: kit.surface("Floor", "stone", wet_edge=("Y", 0, 1)))
rejects(lambda: kit.surface("Floor", "stone", wet=.5, wet_edge=("Y", 1, 1)))
rejects(lambda: kit.surface("Floor", "stone", wet=.5, wet_edge=("A", 0, 1)))
rejects(lambda: kit.surface("Floor", "stone", wet=.5, wet_edge=("X", 0, float("nan"))))

camera = scene.camera
bpy.data.objects.remove(lamp, do_unlink=True)
scene.world = None
sun,sky = kit.light(scene, "morning", toward_sun=(-2,1,2))
soft = kit.area(scene, "Window", (2,-3,1.25), (0,0,.45), (1.2,2.5), 180, 5000)
assert camera == scene.camera and scene.world == sky
assert soft.data.type == "AREA" and soft.data.energy == 180
assert soft.data.node_tree.nodes.get("Blackbody").outputs[0].is_linked
bpy.context.view_layer.update()
aim = soft.matrix_world.to_quaternion() @ Vector((0,0,-1))
assert aim.dot((Vector((0,0,.45))-soft.location).normalized())>.9999
assert (sun.matrix_world.to_quaternion() @ Vector((0,0,1))).dot(Vector((-2,1,2)).normalized())>.9999

for kind in kit.FINISHES:
    m = kit.surface(kind, kind, axis="Y")
    shader = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    assert shader.inputs["Metallic"].default_value == int(kind in ("steel","brass"))
    assert all(shader.inputs[k].is_linked for k in ("Roughness","Base Color","Normal"))
    island = next(n for n in m.node_tree.nodes if n.label=="Mesh island")
    assert island.outputs["Random Per Island"].is_linked
    if kind=="wood":
        grain = next(n for n in m.node_tree.nodes if n.label == "Cut along Y")
        x,y,z = grain.inputs[1].default_value
        assert y < x == z
        assert grain.inputs[0].links[0].from_node.operation == "MULTIPLY_ADD"
    if kind in {"steel","brass"}:
        assert shader.inputs["Anisotropic"].default_value > .2
        tangent = shader.inputs["Tangent"].links[0].from_node
        assert tangent.direction_type == "RADIAL" and tangent.axis == "Y"
        tool = next(n for n in m.node_tree.nodes if n.label=="Tool travel along Y")
        x,y,z = tool.inputs[1].default_value
        assert x == z < y
        polish = shader.inputs["Roughness"].links[0].from_node
        assert polish.inputs["Value"].links[0].from_node.label=="Fine variation"

for kind, axis in (("steel", None), ("brass", "Y"), ("steel", "Z")):
    m = kit.surface("Sheet",kind,brush="linear",axis=axis)
    shader = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    tangent = shader.inputs["Tangent"].links[0].from_node
    assert tangent.vector_type=="VECTOR"
    assert tangent.convert_from=="OBJECT" and tangent.convert_to=="WORLD"
    index = "XYZ".index(axis or "X")
    assert tuple(tangent.inputs[0].default_value)==tuple(int(i==index) for i in range(3))
    assert shader.inputs["Anisotropic Rotation"].default_value==.25
    grain = next(n for n in m.node_tree.nodes if n.label=="Grain and pores")
    scales = grain.inputs["Vector"].links[0].from_node.inputs[1].default_value
    assert scales[index] < .1 and sum(v == 1 for v in scales)==2
    assert all(link.is_valid for link in m.node_tree.links)

for mode in (None, "turned"):
    m = kit.surface("Spindle","brass",brush=mode)
    shader = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    tangent = shader.inputs["Tangent"].links[0].from_node
    assert tangent.direction_type == "RADIAL" and tangent.axis == "Z"
    assert shader.inputs["Anisotropic Rotation"].default_value==0

cutoff = 0
for weather in [{"wet":.25}, {"wet":.52}, {"wet":.8, "wet_edge":("Y",1,-2)}, {"dust":.4}]:
    m = kit.surface("Stone","stone",**weather)
    tree = m.node_tree
    assert all(link.is_valid for link in tree.links)
    assert any(n.label == "Exposed tops" and n.outputs[0].is_linked for n in tree.nodes)
    if "wet" in weather:
        shader = next(n for n in tree.nodes if n.type=="BSDF_PRINCIPLED")
        assert shader.inputs["Coat Weight"].is_linked
        assert shader.inputs["Coat Normal"].is_linked
        assert abs(shader.inputs["Coat IOR"].default_value-1.333)<.001
        film = shader.inputs["Coat Roughness"].links[0].from_node
        assert film.inputs["To Min"].default_value > film.inputs["To Max"].default_value
        assert shader.inputs["Roughness"].links[0].from_node.label == "Saturated pores"
        assert shader.inputs["Normal"].links[0].from_node.inputs["Strength"].is_linked
        hollows = next(n for n in tree.nodes if n.label == "Damp hollows")
        assert hollows.inputs["To Min"].default_value == 1
        assert hollows.inputs["To Max"].default_value == 0
        assert hollows.inputs["From Min"].default_value > cutoff
        cutoff = hollows.inputs["From Min"].default_value
        if "wet_edge" in weather:
            assert hollows.inputs["Value"].links[0].from_node.label == "Sheltered hollows"
            cover = next(n for n in tree.nodes if n.label == "Under cover")
            assert cover.inputs["Value"].links[0].from_socket.name == "Y"
            assert cover.inputs["From Min"].default_value == 1
            assert cover.inputs["From Max"].default_value == -2
    else:
        assert tree.get_output_node("CYCLES").inputs[0].links[0].from_node.type == "MIX_SHADER"

top,bed = kit.paving("Patio", center=(.2,.3,.4), size=(1.2,.8),tile=(.6,.4),material=m)
assert len(top.data.vertices)==40 and len(top.data.polygons)==30
assert len(top.data.materials)==1 and top.data.materials[0] == m
assert abs(max(v.co.z for v in top.data.vertices)-.4)<1e-6
assert abs(max(v.co.z for v in bed.data.vertices)+bed.location.z-.396)<1e-6
assert max(abs(v.co.x-.2) for v in top.data.vertices)<.6
assert max(abs(v.co.y-.3) for v in top.data.vertices)<.4
print("Verified kit")
"""
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Verified kit", result.stdout)
