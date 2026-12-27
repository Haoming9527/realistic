"""Small Cycles bakes exercising light transport, state restoration and EXR export."""

import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

if __package__:
    from .three_runtime import requires_three
else:
    from three_runtime import requires_three

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/realistic"
BLENDER = os.getenv("BLENDER_BIN") or shutil.which("blender")
THREE = os.getenv("THREE_DIR")
SCENE = """
import bpy, math, sys
from pathlib import Path
sys.path.insert(0, str(scripts))
from bake_indirect import bake
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.world = bpy.data.worlds.new("Uniform")
scene.world.color = (1, 1, 1)
bpy.ops.mesh.primitive_plane_add(size=4)
floor = bpy.context.object
floor.name = "Floor"
mat = bpy.data.materials.new("Floor")
floor.data.materials.append(mat)
mat.use_nodes = True
nodes = mat.node_tree.nodes
nodes.active = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
floor.data.uv_layers.new(name="Lightmap")
bpy.ops.mesh.primitive_plane_add(size=5, location=(0, 0, 1))
panel = bpy.context.object
paint = bpy.data.materials.new("Red")
paint.diffuse_color = (.8, .02, .01, 1)
panel.data.materials.append(paint)

def state():
    return (scene.render.engine, scene.cycles.samples, scene.cycles.max_bounces,
            scene.cycles.diffuse_bounces, scene.cycles.use_denoising,
            scene.cycles.use_adaptive_sampling, len(bpy.data.images),
            bpy.context.object, list(bpy.context.selected_objects),
            len(nodes), nodes.active, floor.data.uv_layers.active_index)

def sample(label, bounces=3):
    original = state()
    path = folder / (label + ".exr")
    out = bake(floor.name, path, resolution=16, samples=64, bounces=bounces, margin=0)
    assert out['channel'] == 1 and out['lightMapIntensity'] == math.pi
    assert state() == original, (state(), original)
    image = bpy.data.images.load(str(path))
    data = image.pixels[:]
    bpy.data.images.remove(image)
    return tuple(sum(data[j::4])/256 for j in range(3))

def wall():
    panel.location = (0, 1.9, 1.5)
    panel.rotation_euler.x = math.pi / 2
    paint.diffuse_color = (.01, .02, .8, 1)
"""


@unittest.skipUnless(BLENDER, "Requires Blender with Cycles")
class CyclesBake(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)

    def run_blender(self, body):
        expr = f"from pathlib import Path\nscripts=Path({str(SKILL / 'scripts')!r})\n"
        expr += f"folder=Path({str(self.path)!r})\n"
        result = subprocess.run(
            [BLENDER, "-b", "--factory-startup", "--disable-autoexec", "-t", "1",
             "--python-exit-code", "1", "--python-expr", expr + SCENE + body],
            capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_room_wall_and_open_air(self):
        self.run_blender("""
one = sample('single', 1)
three = sample('triple')
assert three[0] > one[0] + .04 and three[0] > 8 * three[2], (one, three)
wall()
blue = sample('blue')
assert blue[2] > .04 and blue[2] > 8 * blue[0], blue
panel.hide_render = True
assert max(sample('open')) < .001
""")

    def test_rejects_invalid_settings_without_modifying_scene(self):
        self.run_blender("""
p = folder / "input.exr"
p.write_bytes(b"keep")
original = state()
for path, kwargs in [(p, {}), (folder / 'out.exr', {'uv': 'missing'}),
                     (folder / 'out.exr', {'bounces': 0})]:
    try:
        bake(floor.name, path, **kwargs)
    except (ValueError, FileExistsError):
        pass
    else:
        raise AssertionError(kwargs)
assert p.read_bytes() == b"keep" and state() == original
""")

    @requires_three
    def test_linear_energy_matches_three(self):
        """Compare a sunlit diffuse wall and its floor in matching metre-scale sets."""
        self.run_blender("""
import json
scene.world.color = (0,0,0)
wall()
panel.location.y = 2
paint.use_nodes = True
for m, color in [(paint, (.1,.2,.5,1)), (mat, (.8,.8,.8,1))]:
    tree = m.node_tree
    node = tree.nodes.new("ShaderNodeBsdfDiffuse")
    node.inputs[0].default_value = color
    output = next(n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL')
    tree.links.new(node.outputs[0], output.inputs[0])
bpy.ops.object.light_add(type='SUN', location=(0, -1, 1))
sun = bpy.context.object
sun.rotation_euler.x = math.pi / 4
sun.data.energy = 1
sun.data.angle = 0
(folder / 'mean.json').write_text(json.dumps(sample('indirect', 2)))
""")
        cycles = json.loads((self.path / "mean.json").read_text())
        js = """
import * as T from 'three';
import {bakeHybrid} from './skills/realistic/scripts/three/hybrid.mjs';
const sun = new T.DirectionalLight(0xffffff, 1);
sun.position.set(0, 1, 1);
const make = (size, color) => new T.Mesh(new T.PlaneGeometry(size, size),
  new T.MeshStandardMaterial({color}));
const floor = make(4, new T.Color(.8,.8,.8));
floor.rotation.x = -Math.PI / 2;
const wall = make(5, new T.Color(.1,.2,.5));
wall.position.set(0, 1.5, -2);
const bake = bakeHybrid(T, {sun, surfaces:[{mesh:floor,size:16},{mesh:wall}],
  bounces:2, samples:256, includeDirectEmission:false});
const data = bake.maps.get(floor).image.data;
const rgb = [0, 0, 0];
for (let i=0; i<data.length; i+=4)
  for (let k=0; k<3; k++) rgb[k] += T.DataUtils.fromHalfFloat(data[i+k]) / (256 * Math.PI);
console.log(JSON.stringify(rgb));
"""
        result = subprocess.run(
            ["node", "--input-type=module", "-e", js],
            cwd=ROOT, check=True, capture_output=True, text=True, timeout=20,
        )
        three = json.loads(result.stdout)
        self.assertGreater(cycles[2], 0.01)
        for observed, expected in zip(three, cycles):
            self.assertAlmostEqual(observed, expected, delta=expected * .1)

    @unittest.skipUnless(THREE and shutil.which("node"), "Set THREE_DIR for GLB/EXR integration")
    def test_three_receiver(self):
        self.run_blender("""
wall()
sample('blue')
bpy.ops.export_scene.gltf(filepath=str(folder / "floor.glb"), export_texcoords=True)
""")
        guide = (SKILL / 'references/blender/bake-indirect.md').read_text()
        binding = guide[guide.index("function bindIndirect"):guide.index("const map = await")]
        js = """
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const base = process.argv[1];
const T = await import(base + '/build/three.module.js');
const {GLTFLoader} = await import(base + '/examples/jsm/loaders/GLTFLoader.js');
const {EXRLoader} = await import(base + '/examples/jsm/loaders/EXRLoader.js');
const file = path => Uint8Array.from(readFileSync(path)).buffer;
const {scene} = await new GLTFLoader().parseAsync(file('floor.glb'), '');
const floor = scene.getObjectByName('Floor');
const exr = new EXRLoader().setDataType(T.FloatType).parse(file('blue.exr'));
const texture = new T.DataTexture(exr.data, exr.width, exr.height, T.RGBAFormat, T.FloatType);
bindIndirect(floor, texture);
assert.equal(floor.material.lightMap.channel, 1);
assert.equal(floor.material.lightMapIntensity, Math.PI);
texture.updateMatrix();
const a = floor.geometry.attributes;
for(let i = 0; i < a.position.count; i++) {
  const uv = new T.Vector2().fromBufferAttribute(a.uv1, i).applyMatrix3(texture.matrix);
  // The blue panel at Blender +Y corresponds to glTF -Z.
  assert.equal(uv.y, a.position.getZ(i) < 0 ? 1 : 0);
}
const blue = row => exr.data[4*(16*row+8)+2];
assert(blue(12) > blue(2), 'expected a stronger blue bounce near panel');
"""
        subprocess.run(
            ["node", "--input-type=module", "-e", binding + js, Path(THREE).resolve().as_uri()],
            cwd=self.path, check=True, timeout=20,
        )
