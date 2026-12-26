"""Build the opening landscape with Blender 4 and NumPy.
uv run --with pillow --with numpy python showcase/mountains/terrain.py ./out
blender -b --factory-startup --python-exit-code 1 -P showcase/mountains/range.py -- ./out [--cuda] [--snow] [--4k]
"""

import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "skills/realistic/scripts")
)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import aerial
import alpine
import bench
import chutes
import cirque
import daylight
import deposits
import escarpment
import face
import firn
import luminaires
import mineral
import moraine
import ridge
import saddle
import sky
import spurs
import stone
import talus

out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
# Terrain and camera measurements stay in the original projection. Sample
# the same view twice as finely on each axis for large and high-DPI displays.
scale = 2 if "--4k" in sys.argv else 1
width, height = 1920 * scale, 1460 * scale
scene.render.resolution_x, scene.render.resolution_y = width, height
scene.render.resolution_percentage = 100
scene.cycles.seed = 142
scene.cycles.use_light_tree = False
scene.cycles.samples = 220
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 3
scene.cycles.diffuse_bounces = 3
scene.cycles.sample_clamp_indirect = 1.2
scene.cycles.sample_clamp_direct = 3.36
scene.cycles.adaptive_threshold = 0.009
scene.cycles.adaptive_min_samples = 72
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
    sun_strength=19.0,
    diameter_deg=0.533,
    sky_strength=0.267,
    sun_rgb=(1, 0.56, 0.255),
    sky_rgb=(0.335, 0.431, 0.615),
    halo_rgb=(1.61, 1.11, 0.738),
    halo_deg=41,
)

# The blue vault lights exposed rock shelves, grazing the steeper rock.
luminaires.sun(
    scene,
    "Cool sky fill",
    (0.64, -0.20, 1.15),
    (0, 0, 0),
    strength=1.35,
    diameter_deg=34,
    rgb=(0.42, 0.634, 1),
)

# The near side of the pass is open to sky. Its broad, low-angle light
# reaches steep walls that face away from the brighter zenith.
luminaires.sun(
    scene,
    "Open sky over the near pass",
    (-0.53, -0.8, 0.3),
    (0, 0, 0),
    strength=0.535,
    diameter_deg=39,
    rgb=(0.51, 0.66, 0.94),
)


# Treat reflected light from the western cloud bank as a broad source.
# Its lower edge grazes the horizon and the ridge blocks it in gullies.
luminaires.sun(
    scene,
    "Western sky bounce",
    (-0.64, 0.845, 0.24),
    (0, 0, 0),
    strength=1.61,
    diameter_deg=21,
    rgb=(1, 0.648, 0.435),
)

# A narrow opening above the western rim lights the high, west-facing
# shelves. The off-camera rock below it still blocks the lower valley.
pass_direction = (-0.992404, -0.086824, 0.087156)
luminaires.sun(
    scene,
    "Light through the western col",
    pass_direction,
    (0, 0, 0),
    strength=1.10,
    diameter_deg=6.9,
    rgb=(1.0, 0.666, 0.419),
)

# The illuminated eastern horizon reaches the inward faces of the pass.
luminaires.sun(
    scene,
    "East horizon",
    (0.53, 0.91, 0.14),
    (0, 0, 0),
    strength=1.19,
    diameter_deg=16,
    rgb=(1, 0.58, 0.34),
)

# A bright cloud bank above the far col reflects low sunlight back
# across the eastern bowl. Unlike direct sun, this finite source is
# screened by ribs on the far peak and falls off before the near pass.
luminaires.area(
    scene,
    "Sunlit cloud over the far col",
    (0, 7345, 466),
    (820, 7350, 190),
    watts=2570000,
    shape="ELLIPSE",
    size=(102, 52),
    spread_deg=138,
    rgb=(1, 0.79, 0.615),
)


# Two sunlit sections of high broken cloud flank the pass. The sky
# arrives at a grazing angle across the troughs. A finite patch of
# sky lets projecting lips shade the scree immediately below them.
for label, origin, target, watts, size in (
    ("East cloud break", (411, 2930, 310), (-335, 3070, -148), 900000, (171, 68)),
    ("West cloud break", (-610, 3520, 250), (334, 3683, -82), 980000, (149, 87)),
):
    luminaires.area(
        scene,
        label,
        origin,
        target,
        watts=watts,
        shape="ELLIPSE",
        size=size,
        spread_deg=144,
        rgb=(1.0, 0.751, 0.573),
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
# Keep the upper sky's illumination off the lower, mountain-blocked hemisphere.
elevation = connect(tree, "SeparateXYZ", Vector=ray).outputs["Z"]
vault = connect(
    tree,
    "MapRange",
    Value=elevation,
    **{"From Min": -0.09, "From Max": 0.08, "To Min": 0.30, "To Max": 1.0},
)
vault.interpolation_type = "SMOOTHSTEP"
strength = env.node.inputs["Strength"]
tree.links.new(op(tree, "MULTIPLY", strength.default_value, vault.outputs[0]), strength)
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
    # Let old snow rest on the local bench as a whole. A single
    # upward-pointing triangle in an otherwise vertical wall stays bare.
    pocket = None
    if cover is not None:
        across = np.roll(coords, -4, axis=1) - np.roll(coords, 4, axis=1)
        up = np.roll(coords, -4, axis=0) - np.roll(coords, 4, axis=0)
        n = np.cross(across, up)
        slope = n[:, :, 2] / np.maximum(0.01, np.linalg.norm(n, axis=2))
        pocket = np.clip((slope - 0.67) * 5.6, 0, 1) * np.clip(
            (cover - 0.43) * 3.9, 0, 1
        )
        pocket[:4] = pocket[-4:] = 0
        pocket[:, :4] = pocket[:, -4:] = 0
        pocket *= np.clip((41 - z) / 76, 0, 1)
        top = horizon - focal * z / y
        pocket *= np.clip((top - top.min(axis=0) - 16) / 29, 0, 1)
        coords[:, :, 2] += pocket * np.minimum(y / focal, 0.46)
        # Match the precision of the editable mesh attributes on reload.
        cover = np.asarray(cover, dtype=np.float32)
        grain = np.asarray(grain, dtype=np.float32)
    talus.split_face(name, coords, focal, horizon)
    survey = (
        np.load(out / "terrain.npy", mmap_mode="r") if name == "Ochre ridge" else None
    )
    chutes.escarpment(name, coords, focal, horizon, survey)
    chutes.carve(name, coords, cover, grain, focal, horizon)
    chutes.resample(name, coords, cover, grain, focal, horizon, exposure=exposure)
    bench.adjust(name, coords, focal, horizon)
    if name not in ("East arete", "Far divide"):
        pocket = deposits.drifts(name, coords, cover, grain, focal, horizon)
    chutes.valley(name, coords, focal, horizon)
    snow = (
        deposits.frost_line(name, coords, cover, focal, horizon)
        if cover is not None
        else None
    )
    bench.ledges(name, coords, focal, horizon)
    chutes.headwall(name, coords, focal, horizon, survey)
    chutes.break_blocks(name, coords, focal, horizon)
    data.vertices.foreach_set("co", coords.ravel())
    start = np.arange(x.size, dtype=np.int32).reshape(x.shape)[:-1, :-1].ravel()
    data.loops.add(start.size * 4)
    data.polygons.add(start.size)
    data.loops.foreach_set(
        "vertex_index",
        np.stack((start, start + 1, start + mx + 1, start + mx), axis=-1).ravel(),
    )
    data.polygons.foreach_set("loop_start", np.arange(start.size, dtype=np.int32) * 4)
    data.polygons.foreach_set("use_smooth", np.zeros(start.size, dtype=bool))
    data.update()
    if exposure is not None:
        beds = data.attributes.new("Exposed rock", "FLOAT", "POINT")
        beds.data.foreach_set("value", exposure.astype(np.float32).ravel())
    for label, attr in [
        ("Fresh snow", snow),
        ("Scree", cover),
        ("Bed joints", grain),
        ("Shelf", pocket),
    ]:
        if attr is None:
            continue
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
    b = (
        values[i % 256, (j + 1) % 256] * (1 - u)
        + values[(i + 1) % 256, (j + 1) % 256] * u
    )
    return a * (1 - v) + b * v


maps = (
    stone.pack_sample(out / "detail/rock.npy", "North wall · fractured limestone"),
    stone.pack_sample(out / "detail/talus.npy", "Talus · loose scree"),
    stone.pack_cliff(out / "detail"),
)


def material(depth):
    return mineral.rock(connect, op, depth, maps)


ridge.build(mesh, material, noise, focal, horizon, out / "terrain.npy")
alpine.build(mesh, material, noise, focal, horizon, out / "terrain.npy")

# Preserve the arch registration, then replace the close rock surfaces
# with detail from the half-metre window. Place debris on the final mesh.
survey = np.load(out / "massif.npy", mmap_mode="r")
section = escarpment.transects(survey)
saddle.apply(scene, survey, section, focal, horizon)
face.apply(scene, survey, section)
# By late summer the lower ridge is bare. Higher peaks still have snow.
if "--snow" in sys.argv:
    firn.apply(scene)
spurs.apply(scene, survey, section, focal, horizon)
if "--snow" in sys.argv:
    cirque.apply(scene, survey, section, focal, horizon)
    moraine.apply(scene, focal, horizon)
del section


mineral.cloud(scene, connect, op)

# The unseen western rim screens the lowest part of the amber sky.
# Outside the camera frustum it still casts shadows into the pass.
west = bpy.data.meshes.new("Western rim")
section = [
    (1220, 28),
    (1800, 47),
    (2480, 61),
    (3040, 23),
    (3550, 101),
    (4030, 168),
    (4610, 281),
    (4930, 274),
    (5270, 114),
    (5610, 93),
    (6210, 501),
    (6620, 668),
    (7330, 582),
    (7680, 276),
]
vertices = [(-0.149 * y, y, level) for y, h in section for level in (-640, h)]
west.from_pydata(
    vertices, [], [(i, i + 2, i + 3, i + 1) for i in range(0, len(vertices) - 2, 2)]
)
west.materials.append(scene.objects["Western spur"].data.materials[0])
scene.collection.objects.link(bpy.data.objects.new(west.name, west))
# The hidden rim participates in the same light path as the visible peaks.
aerial.bake(scene, sun_vec, pass_direction)

# A small optical halo, evaluated in linear light.
scene.view_layers[0].cycles.use_pass_volume_direct = True
scene.view_layers[0].cycles.use_pass_volume_indirect = True
scene.use_nodes = True
ct = scene.node_tree
glare = ct.nodes.new("CompositorNodeGlare")
glare.glare_type = "FOG_GLOW"
glare.threshold = 0.92
# Keep the angular spread of the halo the same at both resolutions.
glare.quality = "MEDIUM" if scale == 2 else "HIGH"
glare.mix = -0.11
glare.size = 9
# Keep the unfiltered surface sample. Filter scattering separately so
# the Monte Carlo noise does not get transferred to fine, dark rocks.
layers = ct.nodes.get("Render Layers").outputs


def combine(mode, a, b):
    node = ct.nodes.new("CompositorNodeMixRGB")
    node.blend_type = mode
    node.inputs[0].default_value = 1
    ct.links.new(a, node.inputs[1])
    ct.links.new(b, node.inputs[2])
    return node.outputs[0]


scene.view_layers[0].use_pass_z = True
scatter = combine("ADD", layers["VolumeDir"], layers["VolumeInd"])
surface = combine("SUBTRACT", layers["Image"], scatter)
# Reject rare bright samples before integrating the slowly changing
# scattered radiance. Keep high frequency shading on the rock itself.
average = ct.nodes.new("CompositorNodeBlur")
average.filter_type = "GAUSS"
average.size_x = average.size_y = 5 * scale
ct.links.new(scatter, average.inputs[0])
smooth = ct.nodes.new("CompositorNodeBilateralblur")
smooth.sigma_color = 0.139
smooth.sigma_space = 2.05 * scale
smooth.iterations = 2
ct.links.new(average.outputs[0], smooth.inputs[0])
ct.links.new(average.outputs[0], smooth.inputs[1])
# Retain hard silhouettes against cloud. Filter a layer of air only
# where the camera path reaches the near edge of the inversion.
inside = ct.nodes.new("CompositorNodeMath")
inside.operation = "GREATER_THAN"
inside.inputs[1].default_value = 3180
ct.links.new(layers["Depth"], inside.inputs[0])
visible = ct.nodes.new("CompositorNodeMixRGB")
ct.links.new(inside.outputs[0], visible.inputs[0])
ct.links.new(scatter, visible.inputs[1])
ct.links.new(smooth.outputs[0], visible.inputs[2])
reconstructed = combine("ADD", surface, visible.outputs[0])


def colour_sample(ct, source, scale):
    """Integrate chroma over neighbouring photosites while preserving luminance."""
    # The warm penumbra is sampled by fewer rays than the shaded skylight.
    # Average the linear colour first, then restore each pixel's own light
    # level so that crevices and small angular facets stay sharp.
    local = ct.nodes.new("CompositorNodeBlur")
    local.filter_type = "GAUSS"
    local.size_x = local.size_y = 2 if scale == 1 else 3
    ct.links.new(source, local.inputs[0])

    def luminance(image):
        node = ct.nodes.new("CompositorNodeRGBToBW")
        ct.links.new(image, node.inputs[0])
        return node.outputs[0]

    floor = ct.nodes.new("CompositorNodeMath")
    floor.operation = "MAXIMUM"
    ct.links.new(luminance(local.outputs[0]), floor.inputs[0])
    floor.inputs[1].default_value = 1e-6
    ratio = ct.nodes.new("CompositorNodeMath")
    ratio.operation = "DIVIDE"
    ct.links.new(luminance(source), ratio.inputs[0])
    ct.links.new(floor.outputs[0], ratio.inputs[1])
    chroma = ct.nodes.new("CompositorNodeMixRGB")
    chroma.blend_type = "MULTIPLY"
    chroma.inputs[0].default_value = 1
    ct.links.new(local.outputs[0], chroma.inputs[1])
    ct.links.new(ratio.outputs[0], chroma.inputs[2])
    mix = ct.nodes.new("CompositorNodeMixRGB")
    # Let brighter contours keep their full colour resolution.
    shade = ct.nodes.new("CompositorNodeMapRange")
    ct.links.new(floor.outputs[0], shade.inputs[0])
    shade.inputs[1].default_value = 0.06
    shade.inputs[2].default_value = 0.10
    shade.inputs[3].default_value = 0.85
    shade.inputs[4].default_value = 0.0
    shade.use_clamp = True
    ct.links.new(shade.outputs[0], mix.inputs[0])
    ct.links.new(source, mix.inputs[1])
    ct.links.new(chroma.outputs[0], mix.inputs[2])
    return mix.outputs[0]


def lens_response(source):
    """Redistribute a small fraction of the entire frame through the lens."""
    # Very bright rays pass through the same optics as the terrain. A broad
    # skirt in the point spread function veils the first crags below the
    # sun. Blur the actual radiance so clouds in front of it matter here too.
    broad = ct.nodes.new("CompositorNodeBlur")
    broad.filter_type = "FAST_GAUSS"
    broad.size_x = broad.size_y = 119 * scale
    ct.links.new(source, broad.inputs[0])
    veil = ct.nodes.new("CompositorNodeMixRGB")
    veil.inputs[0].default_value = 0.017
    ct.links.new(source, veil.inputs[1])
    ct.links.new(broad.outputs[0], veil.inputs[2])
    ct.links.new(veil.outputs[0], glare.inputs[0])
    return glare.outputs[0]


exposure = lens_response(colour_sample(ct, reconstructed, scale))
# One subtle monochrome grain layer at output resolution.
rng = np.random.default_rng(432)
grain = bpy.data.images.new("Fine grain", width, height, float_buffer=True)
pixels = np.ones((height, width, 4), dtype=np.float32)
pixels[:, :, :3] = rng.normal(1, 0.0115, (height, width, 1))
grain.pixels.foreach_set(pixels.ravel())
grain.pack()
noise_image = ct.nodes.new("CompositorNodeImage")
noise_image.image = grain
add = ct.nodes.new("CompositorNodeMixRGB")
add.blend_type = "MULTIPLY"
# Cycles filters subpixel detail before applying the sensor grain.
scene.cycles.filter_width = 1.45
ct.links.new(exposure, add.inputs[1])
ct.links.new(noise_image.outputs[0], add.inputs[2])
ct.links.new(add.outputs[0], ct.nodes.get("Composite").inputs[0])
scene.render.filepath = str(out / "mountains.png")
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(out / "mountains.blend"), compress=True)
bpy.ops.render.render(write_still=True)
