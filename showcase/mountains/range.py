"""Build the opening landscape. From a repo checkout, use Blender 4 with NumPy.
blender -b --factory-startup --python-exit-code 1 -P showcase/mountains/range.py -- /tmp/range [--cuda]
"""

import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/realistic/scripts"))
import daylight
import luminaires

out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.render.resolution_x, scene.render.resolution_y = 1920, 1460
scene.render.resolution_percentage = 100
scene.cycles.seed = 142
scene.cycles.samples = 128
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 3
scene.cycles.diffuse_bounces = 2
scene.cycles.sample_clamp_indirect = 1.4
scene.cycles.adaptive_threshold = 0.014
scene.cycles.adaptive_min_samples = 24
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
sun_vec = (62.5 / focal, 1, 382 / focal)
sun, world = daylight.sky(
    scene,
    toward_sun=sun_vec,
    sun_strength=11.5,
    diameter_deg=0.533,
    sky_strength=0.46,
    sun_rgb=(1, 0.51, 0.19),
    sky_rgb=(0.41, 0.42, 0.61),
    halo_rgb=(7.9, 3.8, 1.9),
    halo_deg=28,
)

# A warm area of sky lights the exposed shoulders. Keep this very broad
# compared to the solar disk so it does not cast a second hard shadow.
luminaires.sun(
    scene, "Sky bounce", (-7, 3.45, 1.1), (0, 0, 0), strength=2.15, diameter_deg=23, rgb=(1, 0.5, 0.26)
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
xyz = connect(tree, "SeparateXYZ", Vector=ray).outputs
unit = np.array(sun_vec) / np.linalg.norm(sun_vec)
angle = connect(tree, "VectorMath", **{"0": ray, "1": tuple(unit)})
angle.operation = "DISTANCE"
radius = angle.outputs["Value"]
halo = op(tree, "POWER", 2.71828, op(tree, "MULTIPLY", radius, -37))
gradient = connect(tree, "MapRange", Value=xyz[2], **{"From Min": 0.012, "From Max": 0.14})
base = connect(
    tree, "MixRGB", Fac=gradient.outputs[0], **{"1": (0.97, 0.433, 0.125, 1), "2": (0.73, 0.342, 0.171, 1)}
)
tinted = connect(tree, "MixRGB", Fac=halo, **{"1": base.outputs[0], "2": (0.54, 0.264, 0.094, 1)})
tinted.blend_type = "ADD"
disc = connect(
    tree, "MapRange", Value=radius, **{"From Min": 0.00421, "From Max": 0.00503, "To Min": 1, "To Max": 0}
).outputs[0]
glow = op(tree, "POWER", 2.71828, op(tree, "MULTIPLY", radius, -162))
aerosol = connect(tree, "TexNoise", Vector=ray, Scale=55, Detail=6, Distortion=0.36)
wisps = connect(tree, "VectorMath", **{"0": ray, "1": (1, 1, 3.7)})
wisps.operation = "MULTIPLY"
density = connect(
    tree, "TexNoise", Vector=wisps.outputs[0], Scale=76, Detail=5, Roughness=0.62, Distortion=0.27
)
haze = op(tree, "ADD", op(tree, "MULTIPLY", density.outputs[0], 1.86), 0.18)
roll = op(tree, "MULTIPLY", glow, haze)
light = connect(tree, "MixRGB", Fac=roll, **{"1": tinted.outputs[0], "2": (0.79, 0.49, 0.24, 1)})
light.blend_type = "ADD"
sky = connect(tree, "MixRGB", Fac=disc, **{"1": light.outputs[0], "2": (2.8, 1.07, 0.68, 1)})
# Wind-sheared thin cloud. Keep the sun visible through the veil.
bank = connect(tree, "TexNoise", Vector=ray, Scale=16, Detail=4, Distortion=0.33)
cloud_mask = connect(tree, "MapRange", Value=bank.outputs[0], **{"From Min": 0.495, "From Max": 0.59})
shear = connect(tree, "VectorMath", **{"0": ray, "1": (1.0, 1.0, 4.0)})
shear.operation = "MULTIPLY"
cirrus = connect(
    tree, "TexNoise", Vector=shear.outputs["Vector"], Scale=40, Detail=7, Roughness=0.67, Distortion=0.26
)
cloud = op(tree, "SUBTRACT", cirrus.outputs["Fac"], 0.41)
cloud = op(tree, "MULTIPLY", op(tree, "MAXIMUM", cloud, 0), op(tree, "SUBTRACT", 1, halo))
cloud = op(tree, "MULTIPLY", cloud, cloud_mask.outputs[0])
veil = connect(tree, "MixRGB", Fac=cloud, **{"1": sky.outputs[0], "2": (0.62, 0.48, 0.36, 1)})
veil.blend_type = "ADD"
haze_mask = connect(tree, "MapRange", Value=density.outputs[0], **{"From Min": 0.47, "From Max": 0.71})
wispy = connect(
    tree,
    "MixRGB",
    Fac=op(tree, "MULTIPLY", haze_mask.outputs[0], 0.12),
    **{"1": veil.outputs[0], "2": (0.97, 0.505, 0.226, 1)},
)
bg = connect(tree, "Background", Color=wispy.outputs[0])
vis = connect(tree, "LightPath").outputs["Is Camera Ray"]
world_mix = connect(tree, "MixShader", **{"0": vis, "1": env, "2": bg.outputs[0]})
tree.links.new(world_mix.outputs[0], output.inputs[0])


def rock():
    mat = bpy.data.materials.new("Ferric sandstone • sunset scattering")
    mat.use_nodes = True
    t = mat.node_tree
    t.nodes.clear()
    geom = connect(t, "NewGeometry")
    pos = geom.outputs["Position"]
    strata = connect(t, "VectorMath", **{"0": pos, "1": (0.33, 0.47, 1.3)})
    strata.operation = "MULTIPLY"
    layer = connect(t, "TexNoise", Vector=strata.outputs[0], Scale=0.32, Detail=5, Distortion=0.43)
    color = connect(
        t, "MixRGB", Fac=layer.outputs[0], **{"1": (0.044, 0.022, 0.011, 1), "2": (0.49, 0.225, 0.112, 1)}
    )
    grain = connect(t, "TexNoise", Vector=pos, Scale=1.2, Detail=4)
    rock = connect(t, "TexVoronoi", Vector=pos, Scale=0.48, Randomness=0.92)
    rock.feature = "DISTANCE_TO_EDGE"
    fault = connect(t, "MapRange", Value=rock.outputs["Distance"], **{"From Min": 0.0, "From Max": 0.065})
    slab = op(t, "ADD", op(t, "MULTIPLY", fault.outputs[0], 0.27), layer.outputs[0])
    broken = connect(t, "Bump", Strength=0.51, Distance=1.7, Height=slab)
    bump = connect(
        t, "Bump", Strength=0.68, Distance=0.62, Height=grain.outputs[0], Normal=broken.outputs[0]
    )
    bsdf = connect(t, "BsdfDiffuse", Color=color.outputs[0], Roughness=0.42, Normal=bump.outputs[0])
    camera = connect(t, "CameraData")
    distance = camera.outputs["View Distance"]
    transmission = op(t, "POWER", 0.99992, distance)
    scatter = op(t, "SUBTRACT", 1, transmission)
    air = op(t, "MULTIPLY", scatter, connect(t, "LightPath").outputs["Is Camera Ray"])
    altitude = connect(t, "SeparateXYZ", Vector=pos).outputs["Z"]
    fog = connect(
        t, "MapRange", Value=altitude, **{"From Min": -150, "From Max": 240, "To Min": 1.11, "To Max": 0.86}
    )
    sky_mask = connect(
        t, "MapRange", Value=distance, **{"From Min": 800, "From Max": 4500, "To Min": 0.16, "To Max": 1}
    )
    dust = connect(t, "TexNoise", Vector=pos, Scale=0.003, Detail=3)
    mottle = op(t, "ADD", op(t, "MULTIPLY", dust.outputs[0], 0.26), 0.87)
    glow = op(t, "MULTIPLY", op(t, "MULTIPLY", sky_mask.outputs[0], mottle), fog.outputs[0])
    # Denser suspended dust in the valley than on the exposed faces.
    basin = connect(
        t, "MapRange", Value=altitude, **{"From Min": -130, "From Max": 75, "To Min": 0.27, "To Max": 0.0}
    )
    glow = op(t, "ADD", glow, basin.outputs[0])
    valley = connect(t, "TexNoise", Vector=pos, Scale=0.0034, Detail=2)
    glow = op(t, "ADD", glow, op(t, "MULTIPLY", 0.26, op(t, "SUBTRACT", valley.outputs[0], 0.5)))
    dust_bank = connect(t, "TexNoise", Vector=pos, Scale=0.0013, Detail=5, Distortion=0.46)
    bank = op(t, "MAXIMUM", 0, op(t, "SUBTRACT", dust_bank.outputs[0], 0.43))
    thickness = op(t, "ADD", glow, op(t, "MULTIPLY", bank, 0.53))
    light = connect(t, "Emission", Color=(0.982, 0.32, 0.16, 1), Strength=thickness)
    result = connect(t, "MixShader", **{"0": air, "1": bsdf.outputs[0], "2": light.outputs[0]})
    connect(t, "OutputMaterial", Surface=result.outputs[0])
    return mat


def mesh(name, x, y, z, material):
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
material = rock()


def erode(z, meters, hardness, seed):
    # Route run-off from crest to valley. At each elevation split the local
    # catchment between neighboring cells downhill. Abrasion scales with flow.
    rng = np.random.default_rng(seed)
    h = z / meters
    for _ in range(4):
        load = np.ones_like(h)
        for j in range(1, len(h)):
            upstream = load[j - 1]
            next_row = h[j]
            steepest = np.minimum.reduce([np.roll(next_row, 1), next_row, np.roll(next_row, -1)])
            weight = np.exp(np.maximum(-16.0, (steepest - next_row) * 1.24))
            weights = np.roll(weight, 1) + 1.7 * weight + np.roll(weight, -1)
            flux = upstream / np.maximum(weights, 0.0001)
            load[j] += weight * (np.roll(flux, 1) + 1.7 * flux + np.roll(flux, -1))
        gradient = np.gradient(h, axis=0)
        cut = np.log1p(load) * (0.71 - 0.42 * hardness) * np.clip(-gradient / 3, 0.08, 1.0)
        h -= cut
        # Small rockfalls soften the junction between talus and cliff.
        window = h[1:-1, 1:-1]
        loose = (h[2:, 1:-1] + h[:-2, 1:-1] + h[1:-1, 2:] + h[1:-1, :-2]) * 0.25 - window
        window += (0.69 - 0.4 * hardness[1:-1, 1:-1]) * loose
    # Deposits spread into low-gradient areas below the drainage channels.
    fans = np.zeros_like(h)
    for j in range(1, len(fans)):
        above = fans[j - 1]
        fans[j] = 0.96 * (
            0.2 * np.roll(above, 1) + 0.2 * np.roll(above, -1) + 0.6 * above
        ) + 0.27 * np.log1p(load[j])
    scatter = np.clip(1 + np.gradient(h, axis=0) * 0.4, 0, 1)
    h += (fans - fans.mean(axis=1, keepdims=True)) * scatter * 0.43
    h += rng.normal(size=h.shape) * (0.06 + 0.27 * scatter)
    return h * meters


def ridge(name, distance, crest, seed, slope, nx=1860, ny=448):
    u = np.linspace(-660, 1670, nx)[None, :]
    x = (u - 623) * distance * 1.33 / focal
    depth = np.linspace(0, 1, ny)[:, None] ** 1.1 * distance * 0.181
    y = distance - depth
    # Gullies spread laterally downhill, with smaller rock outcrops on the spurs.
    direction = {84: 2940, 38: 1820, 202: 2450, 110: -2280, 5: 1860, 13: -2050}[seed]
    q = (u - 623) + depth / distance * direction
    v = depth * 5400 / distance
    bend = noise(q / 93, v / 159, seed + 18) * 44 + noise(q / 31, v / 63, seed + 20) * 16
    bend += noise(q / 12, v / 16, seed + 34) * 3.6 + noise(q / 3, v / 7, seed + 38) * 1.6
    a = q + bend
    shape = np.zeros_like(a)
    for i, scale in enumerate([165, 93, 45, 24, 11, 5.7, 3, 1.5]):
        wash = noise(a / scale, v / (1.33 * scale), seed + i)
        shape += (0.38 - abs(wash)) * scale**0.88
    crestline = np.interp(q + 623, crest[0], crest[1])
    bias = 0.114 if name == "The pass" else 0.31
    # Groups of harder rock survive in broad bands. Loose strata weather into fans.
    joint = noise(u / 78 + v / 310, v / 159, seed + 77) * 0.5 + 0.5
    d = noise((a + 0.48 * v) / 45, v / 95, seed + 33)
    bed = np.clip(1.35 * joint + 0.73 * d, 0.08, 1)
    scree = noise((a + 0.31 * v) / 74, v / 91, seed + 79) * 35
    relief = shape * bias + (shape * (0.16 + 0.48 * bed) + scree * 0.83) * np.clip(v / 165, 0, 1) ** 0.7
    relief += 2.6 * noise(a / 6.2, v / 10, seed + 78) * np.clip(v / 44, 0, 1)
    relief += 1.24 * noise(a / 2.1, v / 2.9, seed + 82) * np.clip(v / 34, 0, 1)
    relief += (noise(a / 3.4, v / 11, seed + 135) * 1.11 + noise(a / 18, v / 33, seed + 131) * 3.4) * (
        0.67 + bed
    )
    height = (horizon - 490 - (crestline - 608) * 1.33) * distance / focal
    # Coherent drainage divides. Outlying spurs overlap the far face.
    ribs = noise((q + bend * 0.5) / 147, v / 475, seed + 44)
    relief += 56 * (0.31 - abs(ribs)) * np.clip(v / 131, 0, 1)
    z = height - slope * depth + relief * distance / 5400
    # Sloping bed planes and tributary channels interrupt the main valley walls.
    layers = (z - 0.19 * x) / distance * (331 + 241 * joint) + noise(u / 103, v / 178, seed + 111) * 2.2
    steps = np.arctan(3 * np.sin(layers * 3.9))
    debris = noise(u / 2.3, v / 3.7, seed + 24)
    z += distance / 5400 * ((0.67 * steps + debris) * bed + debris * 0.34) * np.clip(v / 70, 0, 1)
    # Catch loose scree beneath fracture planes and soften the foot of the slope.
    for _ in range(3):
        mid = z[1:-1, 1:-1]
        avg = (z[2:, 1:-1] + z[:-2, 1:-1] + z[1:-1, 2:] + z[1:-1, :-2]) * 0.25
        mid += (avg - mid) * (0.7 - 0.56 * bed[1:-1, 1:-1])
    z = erode(z, distance / 5400, bed, seed)
    # Stagger the ridge in depth as well as height.
    shoulder = noise(u / 153, v / 238, seed + 92)
    y = y + shoulder * distance * 0.021
    z += shoulder * 0.021 * height
    mesh(name, x, y[::-1], z[::-1], material)


ridge(
    "The pass",
    5300,
    (
        [-420, -140, -30, 70, 180, 280, 326]
        + list(range(360, 890, 10))
        + [960, 1020, 1090, 1190, 1250, 1310, 1380, 1490, 1670],
        [790, 760, 799, 812, 859, 842, 834] + PROFILE + [783, 820, 845, 796, 783, 812, 821, 797, 764],
    ),
    84,
    0.51,
    2320,
    582,
)
ridge(
    "Distant divide",
    8700,
    (
        [
            -420,
            -140,
            -50,
            34,
            120,
            165,
            214,
            252,
            320,
            398,
            459,
            645,
            797,
            923,
            977,
            1030,
            1130,
            1180,
            1300,
            1450,
            1670,
        ],
        [
            740,
            720,
            770,
            805,
            767,
            791,
            774,
            812,
            827,
            858,
            881,
            900,
            846,
            822,
            783,
            773,
            744,
            773,
            757,
            710,
            802,
        ],
    ),
    38,
    0.6,
)
ridge(
    "Copper spur",
    3450,
    (
        [-420, -200, -60, 47, 194, 270, 343, 440, 552, 642, 731, 804, 995, 1100, 1204, 1420, 1560, 1670],
        [890, 841, 814, 844, 885, 894, 927, 958, 933, 884, 866, 831, 862, 878, 844, 897, 841, 865],
    ),
    202,
    0.43,
)
ridge(
    "West ravine",
    2110,
    (
        [-420, -90, 64, 152, 218, 277, 373, 440, 535, 640, 790, 890, 972, 1105, 1300, 1670],
        [913, 878, 901, 891, 907, 941, 969, 981, 1035, 1069, 1136, 1124, 1180, 1167, 1191, 1247],
    ),
    110,
    0.39,
)
ridge(
    "East ravine",
    1450,
    (
        [-420, 25, 330, 486, 615, 694, 788, 860, 933, 1045, 1115, 1210, 1377, 1670],
        [1220, 1243, 1185, 1143, 1126, 1081, 1063, 1016, 980, 963, 911, 935, 967, 922],
    ),
    5,
    0.41,
)
ridge(
    "Rockfall",
    940,
    (
        [-420, -60, 40, 135, 276, 420, 590, 803, 915, 1170, 1670],
        [1160, 1040, 1090, 1113, 1143, 1172, 1201, 1250, 1261, 1205, 1141],
    ),
    13,
    0.52,
)
# A small optical halo, evaluated in linear light.
scene.use_nodes = True
ct = scene.node_tree
glare = ct.nodes.new("CompositorNodeGlare")
glare.glare_type = "FOG_GLOW"
glare.threshold = 0.99
glare.quality = "HIGH"
glare.mix = -0.70
glare.size = 8
ct.links.new(ct.nodes.get("Render Layers").outputs[0], glare.inputs[0])
# One subtle monochrome grain layer at output resolution.
rng = np.random.default_rng(432)
grain = bpy.data.images.new("Fine grain", 1920, 1460, float_buffer=True)
pixels = np.ones((1460, 1920, 4), dtype=np.float32)
pixels[:, :, :3] = rng.normal(0, 0.0018, (1460, 1920, 1))
grain.pixels.foreach_set(pixels.ravel())
grain.pack()
noise_image = ct.nodes.new("CompositorNodeImage")
noise_image.image = grain
add = ct.nodes.new("CompositorNodeMixRGB")
add.blend_type = "ADD"
ct.links.new(glare.outputs[0], add.inputs[1])
ct.links.new(noise_image.outputs[0], add.inputs[2])
ct.links.new(add.outputs[0], ct.nodes.get("Composite").inputs[0])
scene.render.filepath = str(out / "mountains.png")
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(out / "mountains.blend"), compress=True)
bpy.ops.render.render(write_still=True)
