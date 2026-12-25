"""Read the same asymmetric layout in native engines. No image renders."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/realistic/scripts"
GODOT = os.getenv("GODOT") or shutil.which("godot4") or shutil.which("godot")
BLENDER = os.getenv("BLENDER") or shutil.which("blender")
UE = os.getenv("REALISTIC_UE_CMD")


class Bounds(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.output = self.folder / "pair.json"

    def verify(self, command, timeout=40):
        env = dict(
            os.environ, BOUNDS_OUTPUT=str(self.output), BOUNDS_SCRIPTS=str(SCRIPTS)
        )
        if command[0] == GODOT:
            for var in ("XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME"):
                env[var] = str(self.folder / var)
        proc = subprocess.run(
            command,
            check=False,
            cwd=self.folder,
            env=env,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
        )
        self.assertEqual(proc.returncode, 0, (proc.stdout + proc.stderr)[-1800:])
        self.assertTrue(self.output.is_file(), (proc.stdout + proc.stderr)[-1800:])
        before, lifted = json.loads(self.output.read_text(encoding="utf-8"))
        load = next(o for o in before["objects"] if o["id"] == "load")
        for actual, expected in zip(load["min"] + load["max"], [1, 2, 0, 3, 5, 1]):
            self.assertAlmostEqual(actual, expected, places=5)
        plan = {
            "checks": [
                {
                    "kind": "contact",
                    "a": "load",
                    "b": "base",
                    "axis": "z",
                    "tolerance": 0.001,
                }
            ]
        }
        path = self.folder / "plan.json"
        path.write_text(json.dumps(plan), encoding="utf-8")
        # With npm development dependencies, also check the native exports
        # against the exact schemas distributed in the skill.
        if (ROOT / "node_modules/ajv").is_dir() and shutil.which("node"):
            files = []
            for index, sample in enumerate((before, lifted)):
                output = self.folder / f"bounds-{index}.json"
                output.write_text(json.dumps(sample), encoding="utf-8")
                files.append(output)
            for schema, inputs in (("geometry-checks", [path]), ("scene-bounds", files)):
                subprocess.run(
                    ["node", ROOT / "tools/validate.mjs", schema, *inputs],
                    check=True, stdout=subprocess.DEVNULL, timeout=15,
                )
        for capture, exit_code, gap in [(before, 0, 0), (lifted, 1, 0.02)]:
            check = subprocess.run(
                [sys.executable, "-B", SCRIPTS / "geometry_check.py", "-", path],
                check=False,
                input=json.dumps(capture),
                capture_output=True,
                text=True,
                timeout=10,
            )
            self.assertEqual(check.returncode, exit_code, check.stderr)
            self.assertAlmostEqual(
                json.loads(check.stdout)["results"][0]["gap_m"], gap, places=5
            )

    @unittest.skipUnless(BLENDER, "Blender needed")
    def test_blender(self):
        script = self.folder / "measure.py"
        script.write_text(
            """
import bpy, json, os, sys
from pathlib import Path
sys.path.insert(0, os.environ["BOUNDS_SCRIPTS"])
from scene_bounds import blender_bounds
units = bpy.context.scene.unit_settings
units.system, units.scale_length = "METRIC", 0.01
parts = {}
for key, z, size in [("base", -25, (600,800,50)), ("load", 50, (200,300,100))]:
    bpy.ops.mesh.primitive_cube_add(size=1, location=(200,350,z))
    parts[key] = bpy.context.object
    parts[key].scale = size
before = blender_bounds(parts)
parts["load"].location.z += 2
Path(os.environ["BOUNDS_OUTPUT"]).write_text(json.dumps([before, blender_bounds(parts)]))
""",
            encoding="utf-8",
        )
        self.verify(
            [
                BLENDER,
                "-b",
                "--factory-startup",
                "-t",
                "2",
                "--python-exit-code",
                "1",
                "--python",
                script,
            ]
        )

    @unittest.skipUnless(shutil.which("node"), "Node needed")
    def test_three(self):
        script = self.folder / "measure.mjs"
        script.write_text(
            """
import { writeFileSync } from 'node:fs';
const T = await import(process.argv[2]);
const { sceneBounds } = await import(process.argv[3]);
const parent = new T.Group();
parent.position.set(2,0,-3.5);
const load = new T.Mesh(new T.BoxGeometry(3,1,2));
load.rotation.y = Math.PI/2;
const base = new T.Mesh(new T.BoxGeometry(6,0.5,8));
parent.add(load,base);
load.position.y = 0.5;
base.position.y = -0.25;
const before = sceneBounds(T,{load,base});
load.position.y += 0.02;
writeFileSync(process.env.BOUNDS_OUTPUT,JSON.stringify([before,sceneBounds(T,{load,base})]));
""",
            encoding="utf-8",
        )
        self.verify(
            [
                "node",
                script,
                (ROOT / "tests/vendor/three/three.module.js").as_uri(),
                (SCRIPTS / "three/scene-bounds.mjs").as_uri(),
            ]
        )

    @unittest.skipUnless(GODOT, "Godot 4 needed")
    def test_godot(self):
        shutil.copy(SCRIPTS / "godot/scene_bounds.gd", self.folder)
        (self.folder / "project.godot").write_text(
            "config_version=5\n", encoding="utf-8"
        )
        (self.folder / "test.gd").write_text(
            """
extends SceneTree
const Bounds = preload("res://scene_bounds.gd")
func _initialize():
    run.call_deferred()
func run():
    var parts := {}
    for key in ["load", "base"]:
        var mesh := BoxMesh.new()
        mesh.size = Vector3(2,1,3) if key == "load" else Vector3(6,0.5,8)
        var node := MeshInstance3D.new()
        node.mesh = mesh
        root.add_child(node)
        node.position = Vector3(2, 0.5 if key == "load" else -0.25, -3.5)
        parts[key] = node
    var before := Bounds.measure(parts)
    parts.load.position.y += 0.02
    var file := FileAccess.open(OS.get_environment("BOUNDS_OUTPUT"), FileAccess.WRITE)
    file.store_string(JSON.stringify([before, Bounds.measure(parts)]))
    file.close()
    quit()
""",
            encoding="utf-8",
        )
        self.verify(
            [
                GODOT,
                "--headless",
                "--path",
                self.folder,
                "--script",
                "test.gd",
                "--quit-after",
                "5",
            ]
        )

    @unittest.skipUnless(
        UE, "Set REALISTIC_UE_CMD to UnrealEditor-Cmd for a scratch project"
    )
    def test_unreal(self):
        project = self.folder / "Measure.uproject"
        (self.folder / "Content").mkdir()
        project.write_text(
            json.dumps(
                {
                    "FileVersion": 3,
                    "Plugins": [
                        {"Name": "PythonScriptPlugin", "Enabled": True},
                        {"Name": "EditorScriptingUtilities", "Enabled": True},
                    ],
                }
            ),
            encoding="utf-8",
        )
        script = ROOT / "tests/fixtures/ue_bounds.py"
        extra = json.loads(os.getenv("REALISTIC_UE_FLAGS", "[]"))
        self.verify(
            [
                UE,
                project,
                "-nullrhi",
                "-unattended",
                "-nop4",
                "-nosound",
                "-stdout",
                "-run=pythonscript",
                f"-script={script}",
                *extra,
            ],
            timeout=180,
        )
