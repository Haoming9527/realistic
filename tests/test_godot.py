"""Run with GODOT=/path/to/godot python3 -m unittest discover -s tests -p test_godot.py."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


GODOT = os.environ.get("GODOT") or shutil.which("godot4") or shutil.which("godot")
KIT = Path(__file__).resolve().parents[1] / "skills/realistic/scripts/godot"
BODY = """extends Node3D
const Kit = preload("res://kit.gd")

func geometry(mesh: Mesh, point: Vector3, finish: Material) -> void:
    var item := MeshInstance3D.new()
    item.mesh = mesh
    item.material_override = finish
    item.position = point
    add_child(item)

func _ready() -> void:
"""
SETTINGS = {
    "terrace": """
    var plane := PlaneMesh.new()
    plane.size = Vector2(8, 8)
    geometry(plane, Vector3.ZERO, Kit.surface(Color("b6aba2"), 0.8))
    geometry(BoxMesh.new(), Vector3(0, 0.5, 0), Kit.surface(Color("c14f30"), 0.48))
    Kit.daylight(self, Vector3(-1, 1, 0))
    Kit.camera(self, Vector3(0, 6, 0), Vector3.ZERO, 24)
""",
    "gallery": """
    var base := BoxMesh.new()
    base.size = Vector3(1.5, 0.45, 1.5)
    geometry(base, Vector3(0, 0.225, 0), Kit.surface(Color("80543a"), 0.7))
    geometry(SphereMesh.new(), Vector3(0, 0.95, 0), Kit.surface(Color("258288"), 0.2))
    Kit.spot(self, Vector3(0, 3, 0), Vector3.ZERO, Color("ffd6b2"), 8, 5)
    Kit.camera(self, Vector3(0, 2.5, 3), Vector3(0, 0.8, 0), 37)
""",
    "empty": """
    Kit.camera(self, Vector3(0, 0, 3), Vector3.ZERO)
""",
}


SETTINGS["brushed"] = SETTINGS["gallery"].replace(
    'geometry(base, Vector3(0, 0.225, 0), Kit.surface(Color("80543a"), 0.7))',
    """
    var form := Kit.rounded_box(base.size, 0.065)
    assert(form.get_aabb().size.is_equal_approx(base.size))
    var arrays := form.surface_get_arrays(0)
    var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
    var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
    var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
    for i in range(0, indices.size(), 3):
        var a := points[indices[i]]
        var b := points[indices[i+1]]
        var c := points[indices[i+2]]
        assert((c-a).cross(b-a).dot(normals[indices[i]]) > 0.0)
    var metal := Kit.finish(Color("c58954"), 0.34, 0.65, Vector3(1.4, 0.08, 0.3))
    assert(metal.normal_texture.get_image().has_mipmaps())
    assert(metal.roughness_texture.get_image().get_pixel(8, 2) != metal.roughness_texture.get_image().get_pixel(49, 77))
    geometry(form, Vector3(0, 0.225, 0), metal)
    var ends := PackedVector3Array([Vector3.UP, Vector3.ZERO, Vector3.LEFT, Vector3(0.2, 1.3, -0.2)])
    var rails := Kit.members(self, ends, 0.015, metal)
    for i in 2:
        var pose := rails.multimesh.get_instance_transform(i)
        assert((pose * (Vector3.DOWN * 0.5)).is_equal_approx(ends[2 * i]))
        assert((pose * (Vector3.UP * 0.5)).is_equal_approx(ends[2 * i + 1]))
    Kit.room_probe(self, Vector3(0,1,0), Vector3(6,4,6))
    """
)
SETTINGS["stone"] = SETTINGS["terrace"].replace(
    'Kit.surface(Color("b6aba2"), 0.8)',
    'Kit.finish(Color("b6aba2"), 0.8, 0.0, Vector3.ONE * 1.35, 0.14, 2.0)'
)

SETTINGS["reverse"] = SETTINGS["terrace"].replace("Vector3(-1, 1, 0)", "Vector3(1, 1, 0)")


@unittest.skipUnless(GODOT, "Point GODOT at a Godot 4.5 executable")
class GodotFrames(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.project = Path(work.name)
        for entry in KIT.glob("*.gd"):
            shutil.copy(entry, self.project)
        (self.project / "project.godot").write_text(
            'config_version=5\n[display]\nwindow/size/viewport_width=320\n'
            'window/size/viewport_height=180\n'
        )
        for name, ready in SETTINGS.items():
            (self.project / f"{name}.gd").write_text(BODY + ready)
            (self.project / f"{name}.tscn").write_text(
                '[gd_scene load_steps=2 format=3]\n'
                f'[ext_resource type="Script" path="res://{name}.gd" id="1"]\n'
                '[node name="World" type="Node3D"]\nscript = ExtResource("1")\n'
            )

    def run_engine(self, args, expected=0):
        result = subprocess.run(
            [GODOT, "--path", str(self.project), *args],
            capture_output=True, text=True, timeout=40,
            env=dict(os.environ, HOME=str(self.project)),
        )
        out = result.stdout + result.stderr
        self.assertEqual(result.returncode, expected, out)
        self.assertNotIn("SCRIPT ERROR", out)
        return out

    def test_parse(self):
        for file in ("kit", "capture", "check_renderer"):
            self.run_engine(["--headless", "--script", f"res://{file}.gd", "--check-only"])

    @unittest.skipUnless(
        sys.platform in ("darwin", "win32") or os.getenv("DISPLAY") or os.getenv("WAYLAND_DISPLAY"),
        "Use a graphical session or virtual display for viewport checks",
    )
    def test_compatibility_render(self):
        def shoot(name, output, expected=0):
            return self.run_engine([
                "--rendering-method", "gl_compatibility", "--audio-driver", "Dummy",
                "--fixed-fps", "60", "--script", "res://capture.gd", "--",
                f"res://{name}.tscn", str(self.project / output), "6", "12"
            ], expected)
        digests = []
        for name, output in [("terrace", "a.png"), ("gallery", "b.png"), ("terrace", "c.png")]:
            shoot(name, output)
            info = json.loads((self.project / (output + ".json")).read_text())
            self.assertEqual((info["width"], info["height"]), (320, 180))
            self.assertEqual((info["frames"], info["seed"]), (6, 12))
            self.assertEqual(info["renderer"], "gl_compatibility")
            low, high = info["sampled_luma"]
            self.assertGreater(high - low, 0.15)
            digest = hashlib.sha256((self.project / output).read_bytes()).hexdigest()
            self.assertEqual(info["sha256"], digest)
            digests.append(digest)
        self.assertEqual(digests[0], digests[2])
        self.assertNotEqual(digests[0], digests[1])
        for scene, original in [("stone", 0), ("brushed", 1)]:
            self.assertNotIn("ERROR:", shoot(scene, scene + ".png"))
            self.assertNotEqual(hashlib.sha256((self.project / (scene + ".png")).read_bytes()).hexdigest(), digests[original])
        self.assertIn("unused output", shoot("gallery", "a.png", 2))
        self.assertIn("blank", shoot("empty", "empty.png", 2))
        self.assertFalse((self.project / "empty.png").exists())

        if shutil.which("ffmpeg"):
            # At this focal length and height, 1 metre is about 36 pixels.
            # Reversing the sun must reverse the shadow on either side of the cube.
            shoot("reverse", "reverse.png")

            def shadow_delta(name):
                pixels = subprocess.check_output([
                    "ffmpeg", "-v", "error", "-i", str(self.project / name),
                    "-f", "rawvideo", "-pix_fmt", "gray", "-"
                ])

                def patch(cx):
                    return sum(pixels[y * 320 + x] for y in range(86, 95)
                               for x in range(cx - 4, cx + 5)) / 81

                return patch(124) - patch(196)

            self.assertGreater(shadow_delta("a.png"), 20)
            self.assertLess(shadow_delta("reverse.png"), -20)
