"""Exercise the installed helper with tiny local maps in headless Blender."""

import shutil
import subprocess
import unittest
from math import isclose
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPT = Path(__file__).resolve().parents[1] / "skills/realistic/scripts/surfaces.py"
FIXTURE = Path(__file__).parent / "fixtures/blender_surfaces.py"
BLENDER = shutil.which("blender")


@unittest.skipUnless(BLENDER, "Blender unavailable")
class Surfaces(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copy2(SCRIPT, self.root)
        shutil.copy2(FIXTURE, self.root)
        shutil.copy2(__file__, self.root)

    def blender(self, action):
        result = subprocess.run(
            [
                BLENDER,
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "--threads",
                "1",
                "--python-exit-code",
                "1",
                "-P",
                self.root / FIXTURE.name,
                "--",
                action,
            ],
            cwd=self.root,
            check=False,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(f"Verified {action}", result.stdout)

    def test_packed_materials_without_source_maps(self):
        self.blender("build")
        shutil.rmtree(self.root / "maps")
        self.blender("reopen")

    def test_invalid_inputs_leave_existing_material_intact(self):
        self.blender("invalid")

    def test_dry_layers_survive_reopen_without_images(self):
        self.blender("layers")

    def test_invalid_dry_layers_leave_graph_intact(self):
        self.blender("invalid-layers")

    def test_wave_crests_focus_light_onto_the_bed(self):
        self.blender("caustics")


def near(actual, expected):
    assert isclose(actual, expected, rel_tol=1e-6), (actual, expected)


def source(node, key):
    (link,) = node.inputs[key].links
    assert link.is_valid
    return link.from_socket


def shader(mat):
    (output,) = (n for n in mat.node_tree.nodes if n.type == "OUTPUT_MATERIAL")
    bsdf = source(output, "Surface").node
    assert bsdf.type == "BSDF_PRINCIPLED"
    return bsdf


def check_layers(bpy):
    obj = bpy.data.objects["Cube"]
    scene = bpy.context.scene
    scene.frame_set(12)
    near(obj.location.x, 7)
    scene.frame_set(1)
    near(obj.location.x, 0)
    tree = obj.active_material.node_tree
    output = tree.get_output_node("ALL")
    assert source(output, "Volume").node.type == "VOLUME_ABSORPTION"
    assert source(output, "Displacement").node.type == "DISPLACEMENT"
    assert not any(n.type == "TEX_IMAGE" for n in tree.nodes)

    def unpack(mix, attribute, rgb, roughness, metallic):
        assert mix.type == "MIX_SHADER"
        clamp = source(mix, 0).node
        assert clamp.type == "CLAMP"
        near(clamp.inputs["Min"].default_value, 0)
        near(clamp.inputs["Max"].default_value, 1)
        mask = source(clamp, "Value")
        assert mask.name == "Fac" and mask.node.attribute_name == attribute
        layer = source(mix, 2).node
        assert layer.type == "BSDF_PRINCIPLED"
        rgba = layer.inputs["Base Color"].default_value
        for actual, expected in zip(rgba, (*rgb, 1)):
            near(actual, expected)
        near(layer.inputs["Roughness"].default_value, roughness)
        near(layer.inputs["Metallic"].default_value, metallic)
        return source(mix, 1).node, layer

    wear, dust = unpack(
        source(output, "Surface").node, "Sheltered dust", (0.25, 0.19, 0.14), 0.82, 0
    )
    paint, metal = unpack(wear, "Wear", (0.55, 0.56, 0.57), 0.34, 1)
    assert source(tree.nodes["Original finish"], "Surface").node == paint
    assert source(paint, "Roughness").node.type == "VALUE"
    assert not metal.inputs["Normal"].is_linked
    bump = source(dust, "Normal").node
    assert bump.type == "BUMP" and bump != source(paint, "Normal").node
    assert not bump.inputs["Normal"].is_linked
    near(bump.inputs["Distance"].default_value, 0.003)
    grain = source(bump, "Height")
    assert grain.name == "Fac" and grain.node.type == "TEX_NOISE"
    assert source(grain.node, "Vector").name == "Generated"


def check_invalid_layers(bpy, s):
    check = unittest.TestCase()
    mat = s.water()
    tree = mat.node_tree
    new = tree.nodes.new
    shader_node = shader(mat)
    output = tree.get_output_node("ALL")
    surface = output.inputs["Surface"]
    value = new("ShaderNodeValue").outputs[0]
    foreign = s.water().node_tree.nodes.new("ShaderNodeValue").outputs[0]
    hidden = new("ShaderNodeMix")
    hidden.data_type = "RGBA"

    def snapshot():
        return (
            [(n.as_pointer(), tuple(n.location)) for n in tree.nodes],
            [(link.as_pointer(), link.is_muted) for link in tree.links],
        )

    def reject(mask=value, **kwargs):
        before = snapshot()
        opts = {"color": (0.1, 0.2, 0.3), "roughness": 0.8, **kwargs}
        with check.assertRaises(ValueError):
            s.dry_layer(mat, mask, **opts)
        assert before == snapshot()

    for invalid in (
        None,
        0.5,
        foreign,
        shader_node.inputs["Roughness"],
        shader_node.outputs[0],
        new("ShaderNodeRGB").outputs[0],
        new("ShaderNodeTexCoord").outputs["Generated"],
        hidden.outputs[0],
    ):
        reject(invalid)
        reject(height=invalid, depth=0.001)
    for bad_color in (None, 0.2, (0.1,), (0, 0, 0, 1), (True, 0, 1), (0, 0, 1.1)):
        reject(color=bad_color)
    reject(roughness=float("nan"))
    reject(metallic=-0.1)
    reject(height=value)
    reject(height=value, depth=0)
    reject(height=value, depth=float("inf"))
    value.link_limit = 1
    reject(height=value, depth=0.001)
    value.link_limit = 4095
    for target in ("EEVEE", "CYCLES"):
        output.target = target
        reject()
    output.target = "ALL"
    second = new("ShaderNodeOutputMaterial")
    second.target = "CYCLES"
    reject()
    tree.nodes.remove(second)
    surface.links[0].is_muted = True
    reject()
    tree.links.new(value, surface)
    reject()
    tree.links.remove(surface.links[0])
    reject()
    tree.nodes.remove(output)
    reject()
    mat.use_nodes = False
    reject()


def check_graphs(materials):
    box, damp, dry, water = [
        shader(materials[name]) for name in ("Box", "Damp", "Dry", "Clear water")
    ]
    for bsdf in (box, damp, dry):
        textures = [n for n in bsdf.id_data.nodes if n.type == "TEX_IMAGE"]
        coords = source(textures[0], "Vector")
        for t in textures:
            assert source(t, "Vector") == coords
            assert t.image.packed_file and tuple(t.image.size) == (2, 2)
            assert t.image.colorspace_settings.name == (
                "sRGB" if t.label == "Color" else "Non-Color"
            )
            if bsdf == damp:
                assert t.projection == "FLAT" and coords.node.uv_map == "Stones"
            else:
                assert t.projection == "BOX" and coords.node.operation == "MULTIPLY"
                assert source(coords.node, 0).name == "Position"
                near(t.projection_blend, 0.23 if bsdf == box else 0.18)
                scales = (0.005, 0.005, 0.00455) if bsdf == box else (0.02,) * 3
                for value, expected in zip(coords.node.inputs[1].default_value, scales):
                    near(value, expected)
    assert source(box, "Base Color").node.image == source(dry, "Base Color").node.image
    assert Path(source(box, "Roughness").node.image.filepath).name == "rough.png"
    near(dry.inputs["Roughness"].default_value, 0.62)
    assert not dry.inputs["Coat Weight"].is_linked
    for bsdf, distance, strength in ((box, 0.2, 0.69), (damp, 0.3, 0.65)):
        bump = source(bsdf, "Normal").node
        assert bump.type == "BUMP"
        assert Path(source(bump, "Height").node.image.filepath).name == "height.png"
        near(bump.inputs["Distance"].default_value, distance)
        near(bump.inputs["Strength"].default_value, strength)
    tangent = source(source(damp, "Normal").node, "Normal").node
    assert tangent.space == "TANGENT" and tangent.uv_map == "Stones"
    direct = source(shader(materials["Direct"]), "Normal").node
    assert direct.type == "NORMAL_MAP"
    assert source(tangent, "Color").node.image == source(direct, "Color").node.image
    assert source(damp, "Roughness").name == "Green"
    assert source(damp, "Metallic").name == "Blue"
    split = source(damp, "Roughness").node
    assert split == source(damp, "Metallic").node and not split.outputs["Red"].is_linked
    dye = source(damp, "Base Color").node
    assert source(dye, 1).node.image == source(dry, "Base Color").node.image
    assert source(split, 0).node.image != source(dye, 1).node.image
    assert dye.blend_type == "MULTIPLY" and tuple(dye.inputs[2].default_value) == (
        0.75,
        0.75,
        0.75,
        1,
    )
    factor = source(damp, "Coat Weight")
    assert source(dye, 0) == factor and factor.node.type == "CLAMP"
    assert Path(source(factor.node, "Value").node.image.filepath).name == "wet.png"
    near(damp.inputs["Coat IOR"].default_value, 1.333)
    near(damp.inputs["Coat Roughness"].default_value, 0.085)
    assert source(damp, "Coat Normal").node.type == "NEW_GEOMETRY"
    film = shader(materials["Runoff"])
    assert source(film, "Normal").node.type == "BUMP"
    assert source(film, "Coat Normal").node.type == "BUMP"
    assert source(film, "Coat Normal") != source(film, "Normal")
    assert source(film, "Base Color").node.type == "TEX_IMAGE"
    assert source(source(film, "Coat Weight").node, "Value").node.type == "VALUE"
    near(film.inputs["Coat Roughness"].default_value, 0.06)
    assert tuple(water.inputs["Base Color"].default_value) == (1, 1, 1, 1)
    for socket, value in (
        ("IOR", 1.333),
        ("Roughness", 0.035),
        ("Transmission Weight", 1),
        ("Metallic", 0),
    ):
        near(water.inputs[socket].default_value, value)


def check_invalid(bpy, s, maps):
    check = unittest.TestCase()
    color = maps / "color.png"
    mat = s.water()
    other = s.water()
    bsdf = shader(mat)
    before = list(bpy.data.images)
    bad = maps / "bad.png"
    bad.write_bytes(b"broken")
    with check.assertRaises(ValueError):
        s.channels(mat, color=None, meters=1)
    for options in (
        {},
        {"meters": 1, "uv": "UV"},
        {"uv": " "},
        {"uv": 1},
        {"meters": (1, 2)},
        {"meters": True},
        {"meters": (1, 0, 1)},
        {"meters": float("inf")},
        {"meters": 1, "normal": color},
        {"meters": 1, "roughness": color, "orm": color},
        {"meters": 1, "blend": -1},
        {"meters": 1, "roughness": bad},
    ):
        with check.assertRaises(ValueError):
            s.channels(mat, color=color, **options)
    for options in (
        {"height": color},
        {"depth": 1},
        {"height": color, "depth": 0},
        {"wet": maps},
        {"wet": bad},
        {"darkening": -1},
        {"dry_roughness": float("nan")},
    ):
        with check.assertRaises(ValueError):
            s.scan("Rejected", color=color, meters=1, **options)
    with check.assertRaises(FileNotFoundError):
        s.scan("Rejected", color=color, meters=1, wet=maps / "missing.png")
    for opts in ({"ior": 1}, {"ior": float("nan")}, {"roughness": 2}):
        with check.assertRaises(ValueError):
            s.water("Rejected", **opts)
    value = mat.node_tree.nodes.new("ShaderNodeValue").outputs[0]
    for socket in (
        None,
        bsdf.inputs["Normal"],
        bsdf.outputs[0],
        other.node_tree.nodes.new("ShaderNodeValue").outputs[0],
    ):
        with check.assertRaises(ValueError):
            s.relief(mat, bsdf, socket, depth=0.001)
        with check.assertRaises(ValueError):
            s.wet_coat(mat, bsdf, socket)
    for opts in ({"normal": value}, {"roughness": 2}, {"darkening": -1}):
        with check.assertRaises(ValueError):
            s.wet_coat(mat, bsdf, value, **opts)
    with check.assertRaises(ValueError):
        s.wet_coat(mat, shader(other), value)
    bsdf.inputs["Coat Weight"].default_value = 0.1
    with check.assertRaises(ValueError):
        s.wet_coat(mat, bsdf, value)
    with check.assertRaises(ValueError):
        s.relief(mat, shader(other), value, depth=0.001)
    for opts in ({"depth": 0}, {"depth": 1, "strength": 1.1}):
        with check.assertRaises(ValueError):
            s.relief(mat, bsdf, value, **opts)
    mat.use_nodes = False
    with check.assertRaises(ValueError):
        s.channels(mat, color=color, meters=1)
    assert "Rejected" not in bpy.data.materials
    assert list(bpy.data.images) == before
    assert len(mat.node_tree.nodes) == 3 and shader(mat) == bsdf


if __name__ == "__main__":
    unittest.main()
