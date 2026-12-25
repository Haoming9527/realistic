"""Read factory settings without rendering or loading optional packages."""

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "skills/realistic/scripts/preflight.py"
sys.path.insert(0, str(SCRIPT.parent))
import preflight


class Preflight(unittest.TestCase):
    def setUp(self):
        self.scene = SimpleNamespace(
            render=SimpleNamespace(engine="CYCLES"),
            view_settings=SimpleNamespace(view_transform="Standard"),
        )
        self.bpy = SimpleNamespace(
            app=SimpleNamespace(version_string="test"),
            context=SimpleNamespace(scene=self.scene),
            data=SimpleNamespace(filepath="shot.blend", materials=[]),
        )

    def test_help_without_blender(self):
        result = subprocess.run(
            [sys.executable, "-IS", SCRIPT, "--help"],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertIn("--sockets", result.stdout)

    def test_supported_but_disabled_and_version_specific_inputs(self):
        self.scene.cycles = SimpleNamespace(use_denoising=False)
        module = SimpleNamespace(with_openimagedenoise=True)
        tint = SimpleNamespace(name="Specular Tint", type="VALUE")
        shader = SimpleNamespace(type="BSDF_PRINCIPLED", inputs=[tint])
        self.bpy.data.materials = [
            SimpleNamespace(node_tree=SimpleNamespace(nodes=[shader]))
        ]
        with patch.dict(sys.modules, {"_cycles": module}):
            report = preflight.inspect(self.bpy, sockets=True)
        self.assertEqual(report["principled_inputs"], {"Specular Tint": "VALUE"})
        self.assertIs(report["cycles"]["denoising_enabled"], False)
        self.assertIs(report["cycles"]["openimagedenoise_built"], True)

    def test_unknown_is_distinct_from_unsupported(self):
        with (
            patch.dict(sys.modules, {"_cycles": None}),
            patch.object(preflight, "find_spec", side_effect=ValueError),
        ):
            report = preflight.inspect(self.bpy, sockets=True)
        self.assertIsNone(report["cycles"]["denoising_enabled"])
        self.assertIsNone(report["cycles"]["openimagedenoise_built"])
        self.assertIsNone(report["modules_found"]["numpy"])
        self.assertIsNone(report["principled_inputs"])
        self.assertIn("factory startup", report["next_steps"][0])

    def test_saved_look_and_device_are_settings_only(self):
        class Settings:
            use_denoising = True
            device = "GPU"

            @property
            def denoiser(self):
                raise AssertionError("Dynamic enum may enumerate devices")

        self.scene.cycles = Settings()
        module = SimpleNamespace(with_openimagedenoise=False)
        with (
            patch.dict(sys.modules, {"_cycles": module}),
            patch.object(preflight, "find_spec", return_value=None),
        ):
            saved = preflight.inspect(self.bpy)
            self.bpy.data.filepath = ""
            new = preflight.inspect(self.bpy)
        self.assertNotIn("principled_inputs", saved)
        self.assertEqual(saved["cycles"]["device_setting"], "GPU")
        self.assertFalse(saved["cycles"]["device_tested"])
        self.assertTrue(saved["cycles"]["denoising_enabled"])
        self.assertIs(saved["cycles"]["openimagedenoise_built"], False)
        self.assertIn("mathutils", str(saved["next_steps"]))
        self.assertNotIn("use_denoising = False", str(saved["next_steps"]))
        self.assertIn("use_denoising = False", str(new["next_steps"]))
        self.assertTrue(self.scene.cycles.use_denoising)
        self.assertEqual(self.scene.view_settings.view_transform, "Standard")

    @unittest.skipUnless(shutil.which("blender"), "Blender unavailable")
    def test_factory_startup(self):
        guard = """
import bpy, os
def reject(*args):
    os._exit(1)
bpy.app.handlers.render_init.append(reject)
bpy.app.handlers.save_pre.append(reject)
"""
        result = subprocess.run(
            [
                "blender",
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "-t",
                "1",
                "--python-exit-code",
                "2",
                "--python-expr",
                guard,
                "-P",
                SCRIPT,
                "--",
                "--sockets",
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=60,
        )
        report, _ = json.JSONDecoder().raw_decode(
            result.stdout[result.stdout.index("{") :]
        )
        self.assertTrue(report["engine"])
        self.assertTrue(report["view_transform"])
        self.assertFalse(report["cycles"]["device_tested"])
        sockets = report["principled_inputs"]
        if sockets is not None:
            self.assertEqual(sockets["Base Color"], "RGBA")
            self.assertEqual(sockets["Normal"], "VECTOR")
            self.assertEqual(sockets["Roughness"], "VALUE")


if __name__ == "__main__":
    unittest.main()
