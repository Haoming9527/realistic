"""Build the opening landscape with Blender 4 and NumPy.
uv run --with pillow --with numpy python showcase/mountains/terrain.py /tmp/range
blender -b --factory-startup --python-exit-code 1 -P showcase/mountains/range.py -- /tmp/range [--cuda]
"""

import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/realistic/scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import alpine
import daylight
import luminaires
import mineral
import sky

out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.render.resolution_x, scene.render.resolution_y = 1920, 1460
scene.render.resolution_percentage = 100
scene.cycles.seed = 142
scene.cycles.use_light_tree = False
scene.cycles.samples = 96
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 3
scene.cycles.diffuse_bounces = 2
scene.cycles.sample_clamp_indirect = 0.45
scene.cycles.sample_clamp_direct = 3.65
scene.cycles.adaptive_threshold = 0.014
scene.cycles.adaptive_min_samples = 42
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
if "--cuda" in sys.argv:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.refresh_devices()
    for device in prefs.devices:
        device.use = device.type == "CUDA"
    scene.cycles.device = "GPU"

# The camera is level with the horizon at row 956 of the full overscan frame.
# At 134.2 mm a half-degree sun subtends 66 px. Keep the arch's original
# registration so the scroll can reveal the surroundings without swapping peaks.
scene.view_settings.view_transform = "Standard"
focal = 7160
horizon = 956
daylight.camera(
    scene,
    eye=(0, 0, 0),
    subject=(0, 5300, 0),
    lens_mm=36 * focal / 1920,
    uv=(0.5, horizon / 1460),
    level=True,
    clip=(1, 24000),
)
sun_vec = (62.5 / focal, 1, 382.5 / focal)
sun, world = daylight.sky(
    scene,
    toward_sun=sun_vec,
    sun_strength=17.0,
    diameter_deg=0.533,
    sky_strength=0.085,
    sun_rgb=(1, 0.51, 0.19),
    sky_rgb=(0.243, 0.31, 0.498),
    halo_rgb=(10.9, 4.2, 0.95),
    halo_deg=64,
)

# The sky opposite the warm horizon lights the shelf tops in deep shade.
luminaires.sun(
    scene,
    "Cool sky fill",
    (-0.42, -0.17, 0.88),
    (0, 0, 0),
    strength=1.25,
    diameter_deg=41,
    rgb=(0.62, 0.73, 1),
)


def connect(tree, kind, **values):
    n = tree.nodes.new("ShaderNode" + kind)
    for key, value in values.items():
        socket = n.inputs[int(key) if key.isdigit() else key]
        if isinstance(value, bpy.types.NodeSocket):
            tree.links.new(value, socket)
        else:
            socket.default_value = value
    return n


def op(tree, operation, a, b):
    n = connect(tree, "Math", **{"0": a, "1": b})
    n.operation = operation
    return n.outputs[0]


# The disk follows the same ray as the daylight source. Optical depth and
# a warm forward lobe represent dust along the line of sight.
tree = world.node_tree
output = next(n for n in tree.nodes if n.type == "OUTPUT_WORLD")
env = output.inputs[0].links[0].from_socket
ray = connect(tree, "NewGeometry").outputs["Position"]
unit = np.array(sun_vec) / np.linalg.norm(sun_vec)
angle = connect(tree, "VectorMath", **{"0": ray, "1": tuple(unit)})
angle.operation = "DISTANCE"
radius = angle.outputs["Value"]
bg = connect(tree, "Background", Color=sky.build(tree, ray, radius, connect, op))
vis = connect(tree, "LightPath").outputs["Is Camera Ray"]
world_mix = connect(tree, "MixShader", **{"0": vis, "1": env, "2": bg.outputs[0]})
tree.links.new(world_mix.outputs[0], output.inputs[0])


def mesh(name, x, y, z, material, exposure, cover, grain):
    x, y, z = np.broadcast_arrays(x, y, z)
    _, mx = x.shape
    data = bpy.data.meshes.new(name)
    data.vertices.add(x.size)
    coords = np.stack((x, y, z), axis=-1).astype(np.float32)
    data.vertices.foreach_set("co", coords.ravel())
    start = np.arange(x.size, dtype=np.int32).reshape(x.shape)[:-1, :-1].ravel()
    data.loops.add(start.size * 4)
    data.polygons.add(start.size)
    data.loops.foreach_set(
        "vertex_index", np.stack((start, start + 1, start + mx + 1, start + mx), axis=-1).ravel()
    )
    data.polygons.foreach_set("loop_start", np.arange(start.size, dtype=np.int32) * 4)
    data.polygons.foreach_set("use_smooth", np.ones(start.size, dtype=bool))
    data.update()
    if exposure is not None:
        beds = data.attributes.new("Exposed rock", "FLOAT", "POINT")
        beds.data.foreach_set("value", exposure.astype(np.float32).ravel())
    for label, attr in [("Glacial ice", cover), ("Bed joints", grain)]:
        field = data.attributes.new(label, "FLOAT", "POINT")
        field.data.foreach_set("value", attr.astype(np.float32).ravel())
    data.materials.append(material)
    scene.collection.objects.link(bpy.data.objects.new(name, data))


def noise(x, y, seed):
    values = np.random.default_rng(seed).uniform(-1, 1, (256, 256))
    i, j = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
    u, v = x - i, y - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    a = values[i % 256, j % 256] * (1 - u) + values[(i + 1) % 256, j % 256] * u
    b = values[i % 256, (j + 1) % 256] * (1 - u) + values[(i + 1) % 256, (j + 1) % 256] * u
    return a * (1 - v) + b * v


# Surveyed crest samples from docs/media/arch.png in its own coordinates.
PROFILE = [
    817,
    815,
    812,
    808,
    806,
    804,
    802,
    798,
    795,
    790,
    787,
    784,
    782,
    783,
    783,
    782,
    780,
    779,
    779,
    777,
    777,
    776,
    774,
    771,
    766,
    762,
    758,
    752,
    747,
    745,
    743,
    740,
    739,
    738,
    736,
    733,
    729,
    726,
    723,
    721,
    723,
    726,
    727,
    728,
    729,
    734,
    738,
    740,
    743,
    748,
    751,
    754,
    758,
]

alpine.build(
    mesh, lambda d: mineral.rock(connect, op, d), noise, focal, horizon, PROFILE, out / "terrain.npy"
)


# A small optical halo, evaluated in linear light.
scene.use_nodes = True
ct = scene.node_tree
glare = ct.nodes.new("CompositorNodeGlare")
glare.glare_type = "FOG_GLOW"
glare.threshold = 1.14
glare.quality = "HIGH"
glare.mix = -0.38
glare.size = 9
ct.links.new(ct.nodes.get("Render Layers").outputs[0], glare.inputs[0])
# One subtle monochrome grain layer at output resolution.
rng = np.random.default_rng(432)
grain = bpy.data.images.new("Fine grain", 1920, 1460, float_buffer=True)
pixels = np.ones((1460, 1920, 4), dtype=np.float32)
pixels[:, :, :3] = rng.normal(1, 0.0135, (1460, 1920, 1))
grain.pixels.foreach_set(pixels.ravel())
grain.pack()
noise_image = ct.nodes.new("CompositorNodeImage")
noise_image.image = grain
add = ct.nodes.new("CompositorNodeMixRGB")
add.blend_type = "MULTIPLY"
# Modest optical spread at 134 mm, before the sensor grain.
optics = ct.nodes.new("CompositorNodeBlur")
optics.filter_type = "GAUSS"
optics.size_x = optics.size_y = 1
ct.links.new(glare.outputs[0], optics.inputs[0])
ct.links.new(optics.outputs[0], add.inputs[1])
ct.links.new(noise_image.outputs[0], add.inputs[2])
ct.links.new(add.outputs[0], ct.nodes.get("Composite").inputs[0])
scene.render.filepath = str(out / "mountains.png")
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(out / "mountains.blend"), compress=True)
bpy.ops.render.render(write_still=True)
