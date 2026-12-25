"""Run the published example and another lighting setup on tiny calibration targets."""

import os
import runpy
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


@unittest.skipUnless(shutil.which("blender"), "Blender unavailable")
class Integration(unittest.TestCase):
    def test_day_and_practical(self):
        root = Path(__file__).resolve().parents[1] / "skills/realistic"
        recipe = (root / "references/blender/build-and-replay.md").read_text()
        snippet = recipe.split("```python\n", 1)[1].split("```", 1)[0]
        with TemporaryDirectory() as folder:
            Path(folder, "snippet.py").write_text(snippet)
            result = subprocess.run(
                [
                    "blender",
                    "-b",
                    "--factory-startup",
                    "--disable-autoexec",
                    "-t",
                    "1",
                    "--python-exit-code",
                    "1",
                    "-P",
                    str(Path(__file__).resolve()),
                    "--",
                    "calibration",
                ],
                cwd=folder,
                check=False,
                env={**os.environ, "R": str(root), "PYTHONDONTWRITEBYTECODE": "1"},
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=90,
            )
            self.assertEqual(result.returncode, 0, result.stdout[-2400:])
            for name in ("day", "practical"):
                self.assertIn(f"Checked {name}", result.stdout)


def calibration():
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    sys.path.insert(0, str(Path(os.environ["R"]) / "scripts"))
    import daylight
    import parts
    from media import develop

    for name, dimensions in [("day", (96, 64)), ("practical", (64, 96))]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s = bpy.context.scene
        r = s.render
        r.resolution_percentage = 100
        r.resolution_x, r.resolution_y = dimensions
        if name == "day":
            runpy.run_path("snippet.py")
            subject = (0, 0, 2)
            uv = (0.4, 0.46)
            parts.box(
                "Test block",
                subject,
                (1.1, 1.1, 1.1),
                parts.mat("Buff", (0.64, 0.44, 0.21)),
            )
        else:
            s.render.engine = "CYCLES"
            subject = (0.2, 0, 0.25)
            uv = (0.6, 0.57)
            daylight.agx(s)
            daylight.camera(
                s, eye=(0.35, -1.6, 0.68), subject=subject, lens_mm=53, uv=uv
            )
            parts.sphere(
                "Sample", subject, 0.25, parts.mat("Enamel", (0.055, 0.32, 0.42))
            )
            lamp = parts.link("Practical", bpy.data.lights.new("Practical", "POINT"))
            lamp.location = (-0.2, -0.65, 0.78)
            lamp.data.energy = 22.0
            develop.setup(s, strength=0, denoise=False)
            assert (
                s.world is None
                and len([o for o in s.objects if o.type == "LIGHT"]) == 1
            )
        s.cycles.samples = 2
        s.cycles.use_adaptive_sampling = False
        s.cycles.device = "CPU"
        r.image_settings.file_format = "PNG"
        r.filepath = str(Path.cwd() / f"{name}.png")
        file = str(Path.cwd() / f"{name}.blend")
        bpy.ops.wm.save_as_mainfile(filepath=file)
        bpy.ops.wm.open_mainfile(filepath=file, load_ui=False, use_scripts=False)
        s = bpy.context.scene
        bpy.context.view_layer.update()
        x, y, z = world_to_camera_view(s, s.camera, Vector(subject))
        assert z > 0 and abs(x - uv[0]) < 1e-5 and abs(1 - y - uv[1]) < 1e-5
        assert s.view_settings.view_transform == "AgX"
        bpy.ops.render.render(write_still=True)
        picture = bpy.data.images.load(s.render.filepath)
        pixels = list(picture.pixels)[1::4]
        assert tuple(picture.size) == dimensions
        assert max(pixels) - min(pixels) > 0.02
        print("Checked", name)


if __name__ == "__main__":
    if sys.argv[-1] == "calibration":
        calibration()
    else:
        unittest.main()
