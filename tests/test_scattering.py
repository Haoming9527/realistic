"""Verify editable Cycles volume and subsurface controls in a clean Blender scene."""

import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

BLENDER = shutil.which("blender")
SKILLS = Path(__file__).resolve().parents[1] / "skills"


def check_nodes():
    import sys
    from math import exp, isclose

    import bpy

    sys.path.insert(0, sys.argv[-1])
    from realistic.scripts import daylight, luminaires, parts, scattering

    def rejects(fn, *args, **kwargs):
        try:
            fn(*args, **kwargs)
        except ValueError:
            return
        raise AssertionError("Accepted invalid scattering controls")

    count = len(bpy.data.materials)
    for distance, transmission, g in [(0, 0.9, 0), (2, 1, 0), (2, 0.8, -1), (2, 0, 0)]:
        rejects(
            scattering.haze,
            "Air",
            distance=distance,
            transmittance=transmission,
            anisotropy=g,
        )
    assert len(bpy.data.materials) == count

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = False
    scene.render.resolution_x, scene.render.resolution_y = 96, 48
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "OPEN_EXR"
    scene.render.filepath = str(Path.cwd() / "probe.exr")
    daylight.camera(scene, eye=(0, -4, 0), subject=(0, 0, 0))
    scene.camera.data.type = "ORTHO"
    scene.camera.data.ortho_scale = 2

    def red_samples():
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(scene.render.filepath, check_existing=False)
        pixels = list(image.pixels)
        bpy.data.images.remove(image)
        return [
            sum(
                pixels[(96 * row + i) * 4]
                for row in range(20, 28)
                for i in range(x - 5, x + 5)
            )
            / 80
            for x in (24, 48, 72)
        ]

    mist = scattering.haze("Air", distance=5, transmittance=0.9, anisotropy=0.3)
    box = parts.box("Room", (0, 0, 0), (2.1, 1, 1.1), mist)
    output = box.active_material.node_tree.get_output_node("CYCLES")
    assert not output.inputs["Surface"].is_linked
    scatter = output.inputs["Volume"].links[0].from_node
    assert scatter.type == "VOLUME_SCATTER"
    assert tuple(scatter.inputs["Color"].default_value) == (1, 1, 1, 1)
    assert isclose(scatter.inputs["Anisotropy"].default_value, 0.3, rel_tol=1e-6)
    assert isclose(
        exp(-10 * scatter.inputs["Density"].default_value), 0.81, rel_tol=1e-6
    )

    beam = luminaires.spot(
        scene, "Beam", (0, 0, 1.2), (0, 0, 0), watts=200, beam_deg=20
    )
    left, center, right = red_samples()
    assert center > max(left, right) + 0.001
    box.hide_render = beam.hide_render = True

    wax = bpy.data.materials.new("Wax")
    wax.use_nodes = True
    tree = wax.node_tree
    shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    rgb = tree.nodes.new("ShaderNodeRGB")
    rgb.outputs[0].default_value = (0.8, 0.5, 0.2, 1)
    tree.links.new(rgb.outputs[0], shader.inputs["Base Color"])
    radii = (0.003, 0.0016, 0.0008)
    scattering.subsurface(shader, radii=radii)
    assert shader.inputs["Base Color"].links[0].from_node == rgb
    scale = shader.inputs["Subsurface Scale"].default_value
    for ratio, distance in zip(shader.inputs["Subsurface Radius"].default_value, radii):
        assert isclose(scale * ratio, distance, rel_tol=1e-6)

    # Compare 1 mm and 20 mm of the same wax in backlight.
    scene.camera.data.ortho_scale = 0.06
    parts.box("Thin", (-0.015, 0, 0), (0.024, 0.001, 0.04), wax)
    parts.box("Thick", (0.015, 0, 0), (0.024, 0.020, 0.04), wax)
    luminaires.sun(scene, "Backlight", (0, 1, 0), (0, 0, 0), strength=2)
    thin, _, thick = red_samples()
    assert thin > thick + 0.001

    rejects(scattering.subsurface, shader, radii=(1, float("nan"), 1))
    rejects(scattering.subsurface, shader, radii=radii, weight=1.1)
    tree.links.new(rgb.outputs[0], shader.inputs["Subsurface Radius"])
    rejects(scattering.subsurface, shader, radii=(1, 1, 1), weight=0.25)
    assert shader.inputs["Subsurface Weight"].default_value == 1
    assert shader.inputs["Subsurface Scale"].default_value == scale
    assert shader.inputs["Subsurface Radius"].is_linked
    print("Verified scattering")


@unittest.skipUnless(BLENDER, "Requires Blender")
class Scattering(unittest.TestCase):
    def test_nodes(self):
        with TemporaryDirectory() as folder:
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
                    Path(__file__).resolve(),
                    "--",
                    SKILLS,
                ],
                cwd=folder,
                capture_output=True,
                text=True,
                timeout=45,
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Verified scattering", result.stdout)


if __name__ == "__main__":
    import sys

    if "bpy" in sys.modules:
        check_nodes()
    else:
        unittest.main()
