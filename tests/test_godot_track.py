"""Compare an actual headless Camera3D against projection.py without drawing."""

import json
import math
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from .test_godot import GODOT, KIT
else:
    from test_godot import GODOT, KIT

sys.path.insert(0, str(KIT.parent))
import projection

sys.path.pop(0)

SCRIPT = """extends SceneTree
const Kit = preload("res://kit.gd")

func _initialize() -> void:
    _run.call_deferred()

func _run() -> void:
    var track = JSON.parse_string(FileAccess.get_file_as_string("res://track.json"))
    var viewport := SubViewport.new()
    viewport.size = Vector2i(track.size[0] / 2, track.size[1] / 2)
    root.add_child(viewport)
    var world := Node3D.new()
    viewport.add_child(world)
    world.position = Vector3(1, 2, 3)
"""


@unittest.skipUnless(GODOT, "Point GODOT at a Godot 4.5 executable")
class GodotTrack(unittest.TestCase):
    def setUp(self):
        self.track = dict(
            size=[1920, 1080],
            sensor_width_mm=32,
            anchors={"rim": [0.3, 0.1, 1.2]},
            frames=[
                dict(frame=0, eye=[2, -6, 3], target=[0, 0, 1], lens_mm=48),
                dict(frame=7, eye=[0.1, 0, 6], target=[0, 0, 1], lens_mm=25, up=[0, 0, 1]),
            ],
        )

    def run_track(self, body):
        with TemporaryDirectory() as folder:
            project = Path(folder)
            shutil.copy(KIT / "kit.gd", project)
            (project / "project.godot").write_text("config_version=5\n")
            (project / "track.json").write_text(json.dumps(self.track))
            (project / "check.gd").write_text(SCRIPT + body + "    quit()\n")
            result = subprocess.run(
                [GODOT, "--headless", "--path", folder, "--quit-after", "2",
                 "--script", "res://check.gd"],
                capture_output=True, text=True, timeout=20, env=dict(os.environ, HOME=folder),
            )
        out = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, out)
        self.assertNotIn("SCRIPT ERROR", out)
        return out

    def test_projection(self):
        for size in ([1920, 1080], [720, 1280]):
            self.track["size"] = size
            _, expected = projection.validate(self.track)
            out = self.run_track("""
    for frame in [0, track.frames[1].frame]:
        var view := Kit.camera_from_track(world, track, frame)
        assert(view != null and viewport.get_camera_3d() == view)
        var eye = track.frames[0 if frame == 0 else 1].eye
        assert(view.global_position.is_equal_approx(Vector3(eye[0], eye[2], -eye[1])))
        var pixel := view.unproject_position(Vector3(0.3, 1.2, -0.1)) * 2
        print("CHECK=", JSON.stringify([pixel.x, pixel.y]))
""")
            self.assertNotIn("ERROR:", out)
            rows = [json.loads(line[6:]) for line in out.splitlines() if line.startswith("CHECK=")]
            self.assertEqual(len(rows), 2, out)
            for frame, point in zip((0, 7), rows):
                reference = expected[frame]["points"]["rim"]["xy_px"]
                self.assertLess(math.dist(point, reference), 0.001, (size, frame, point, reference))

    def test_invalid_inputs_leave_camera_alone(self):
        out = self.run_track("""
    var initial := Kit.camera(world, Vector3(0, 6, 0), Vector3.ZERO)
    assert(Kit.camera_from_track(world, null, 7) == null)
    for frame in [1, 7.5, true]:
        assert(Kit.camera_from_track(world, track, frame) == null)
    for patch in [{"up": [1, 0, 0]}, {"frame": 0}, {"eye": [0, 0, 1]},
                  {"eye": [0, 0, 2]}, {"eye": [1, NAN, 3]}, {"lens_mm": 0},
                  {"lens_mm": 5000}, {"target": [0, 1]}]:
        var invalid = track.duplicate(true)
        invalid.frames[1].merge(patch, true)
        assert(Kit.camera_from_track(world, invalid, 7) == null)
    for patch in [{"size": [1, 1]}, {"size": [1.5, 2]}, {"sensor_width_mm": false}]:
        assert(Kit.camera_from_track(world, track.merged(patch, true), 7) == null)
    assert(world.get_child_count() == 1 and viewport.get_camera_3d() == initial)
    print("CHECK=unchanged")
""")
        self.assertIn("CHECK=unchanged", out)
        self.assertIn("without roll", out)
        self.assertIn("aspect ratio", out)
