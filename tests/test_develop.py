"""Exercise the still compositor in a clean Blender process without rendering."""

import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

BLENDER = shutil.which("blender")
SCRIPT = (
    Path(__file__).resolve().parents[1] / "skills/realistic/scripts/media/develop.py"
)


def _check_graphs():
    import bpy

    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).parent))
    import develop

    check = unittest.TestCase()

    def fresh():
        scene = bpy.data.scenes.new("Still")
        scene.render.engine = "CYCLES"
        scene.view_settings.view_transform = "AgX"
        scene.view_layers[0].name = "Beauty"
        scene.cycles.use_denoising = True
        return scene

    def tree(scene):
        if hasattr(scene, "compositing_node_group"):
            return scene.compositing_node_group
        return scene.node_tree

    def nodes(scene):
        return {n.bl_idname: n for n in tree(scene).nodes}

    def upstream(node, key):
        return node.inputs[key].links[0].from_node

    output = (
        "NodeGroupOutput"
        if hasattr(bpy.context.scene, "compositing_node_group")
        else "CompositorNodeComposite"
    )

    scene = fresh()
    scene.camera = bpy.context.scene.camera
    scene.camera.lock_location = (True, True, True)
    scene.view_settings.exposure = 0.75
    previous = (scene.render.filepath, scene.camera, scene.cycles.samples)
    with (
        patch.object(
            sys.modules["_cycles"], "with_openimagedenoise", False, create=True
        ),
        check.assertWarnsRegex(UserWarning, "Keeping raw"),
    ):
        mode = develop.setup(
            scene,
            threshold=1.7,
            strength=0.06,
            distortion=0.002,
            dispersion=0.0007,
            denoise=True,
        )
    assert mode == "raw"
    assert not scene.cycles.use_denoising
    assert not scene.view_layers[0].cycles.denoising_store_passes
    assert scene.view_settings.view_transform == "AgX"
    assert scene.view_settings.exposure == 0.75
    assert previous == (scene.render.filepath, scene.camera, scene.cycles.samples)
    assert all(scene.camera.lock_location)
    graph = nodes(scene)
    source = graph["CompositorNodeRLayers"]
    assert source.scene == scene and source.layer == "Beauty"
    glare = graph["CompositorNodeGlare"]
    lens = graph["CompositorNodeLensdist"]
    assert upstream(glare, "Image") == source
    if "Type" in glare.inputs:
        assert glare.inputs["Type"].default_value == "Fog Glow"
    else:
        assert glare.glare_type == "FOG_GLOW"
    if "Strength" in glare.inputs:
        check.assertAlmostEqual(glare.inputs["Threshold"].default_value, 1.7)
        check.assertAlmostEqual(glare.inputs["Strength"].default_value, 0.06)
        assert upstream(lens, "Image") == glare
        assert len(tree(scene).nodes) == 4
    else:
        check.assertAlmostEqual(glare.threshold, 1.7)
        assert glare.mix == 1
        add = graph["CompositorNodeMixRGB"]
        assert add.blend_type == "ADD" and not add.use_clamp
        check.assertAlmostEqual(add.inputs[0].default_value, 0.06)
        assert upstream(add, 1) == source and upstream(add, 2) == glare
        assert upstream(lens, "Image") == add
        assert len(tree(scene).nodes) == 5
    check.assertAlmostEqual(lens.inputs["Distortion"].default_value, 0.002)
    check.assertAlmostEqual(lens.inputs["Dispersion"].default_value, 0.0007)
    assert upstream(graph[output], "Image") == lens
    assert tree(bpy.context.scene) is None

    # Simulate build metadata only. All sockets and pass updates are native.
    scene = fresh()
    with patch.object(
        sys.modules["_cycles"], "with_openimagedenoise", True, create=True
    ):
        assert develop.setup(scene, denoise=True) == "oidn"
    assert not scene.cycles.use_denoising
    assert scene.view_layers[0].cycles.denoising_store_passes
    graph = nodes(scene)
    guided = graph["CompositorNodeDenoise"]
    assert upstream(graph[output], "Image") == guided
    for name in ("Normal", "Albedo", "Image"):
        link = guided.inputs[name].links[0]
        assert link.from_node == graph["CompositorNodeRLayers"]
        assert link.from_socket.enabled
        assert link.from_socket.name == (
            "Image" if name == "Image" else "Denoising " + name
        )

    scene = fresh()
    for kwargs in ({"strength": float("nan")}, {"threshold": -1}, {"dispersion": 2}):
        with check.assertRaises(ValueError):
            develop.setup(scene, **kwargs)
    scene.view_settings.view_transform = "Standard"
    with check.assertRaisesRegex(ValueError, "AgX"):
        develop.setup(scene)
    assert scene.view_settings.view_transform == "Standard"
    scene.view_settings.view_transform = "AgX"
    scene.render.image_settings.color_management = "OVERRIDE"
    with check.assertRaisesRegex(ValueError, "color management"):
        develop.setup(scene)
    scene.render.image_settings.color_management = "FOLLOW_SCENE"
    scene.view_layers[0].use = False
    with check.assertRaisesRegex(ValueError, "enabled layer"):
        develop.setup(scene)
    scene.view_layers[0].use = True
    scene.view_layers.new("Masks")
    with check.assertRaisesRegex(ValueError, "one view layer"):
        develop.setup(scene)
    scene.render.use_compositing = False
    with check.assertRaisesRegex(ValueError, "disabled"):
        develop.setup(scene)
    assert tree(scene) is None and scene.cycles.use_denoising

    scene = fresh()
    assert develop.setup(scene) == "raw"
    assert len(tree(scene).nodes) == 2 and len(tree(scene).links) == 1
    tree(scene).nodes.new("CompositorNodeGlare").label = "Artist"
    scene.cycles.use_denoising = True
    before = tuple(tree(scene).nodes), tuple(tree(scene).links)
    for enabled in (True, False):
        if not hasattr(scene, "compositing_node_group"):
            scene.use_nodes = enabled
        with check.assertRaisesRegex(ValueError, "existing compositor"):
            develop.setup(scene, strength=0.1)
        assert before == (tuple(tree(scene).nodes), tuple(tree(scene).links))
        assert scene.cycles.use_denoising
    tree(scene).nodes.clear()
    with check.assertRaisesRegex(ValueError, "existing compositor"):
        develop.setup(scene)
    assert len(tree(scene).nodes) == 0
    print("Checked still compositor")


@unittest.skipUnless(BLENDER, "Blender unavailable")
class DevelopTests(unittest.TestCase):
    def test_graphs(self):
        with TemporaryDirectory() as folder:
            shutil.copy2(SCRIPT, folder)
            result = subprocess.run(
                [
                    BLENDER,
                    "-b",
                    "--factory-startup",
                    "--disable-autoexec",
                    "-t",
                    "1",
                    "--python-exit-code",
                    "2",
                    "-P",
                    shutil.copy2(__file__, folder),
                ],
                cwd=folder,
                check=False,
                capture_output=True,
                text=True,
                timeout=45,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("Checked still compositor", result.stdout)


if __name__ == "__main__":
    if "bpy" in sys.modules:
        _check_graphs()
    else:
        unittest.main()
