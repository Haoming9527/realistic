"""Matched Cycles fixtures. Run in Blender with --python study.py -- SUBJECT MODE OUT [--cuda]."""

import argparse
import sys
from math import cos, pi, radians, sin, tau
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "skills/realistic/scripts"))
import blender_kit as kit
import parts

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("subject", choices=["telescope", "cloister"])
parser.add_argument("mode", choices=["before", "after"])
parser.add_argument("out", type=Path)
parser.add_argument("--cuda", action="store_true")
parser.add_argument("--samples", type=int, default=128)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
enhanced = args.mode == "after"

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100
scene.cycles.samples = args.samples
scene.cycles.seed = 321
scene.cycles.max_bounces = 5
scene.cycles.diffuse_bounces = 3
scene.cycles.use_denoising = False
scene.cycles.sample_clamp_indirect = 8
scene.view_settings.view_transform = "AgX"
scene.world = None
if args.cuda:
    devices = bpy.context.preferences.addons["cycles"].preferences
    devices.compute_device_type = "CUDA"
    devices.refresh_devices()
    for dev in devices.devices:
        dev.use = dev.type == "CUDA"
    scene.cycles.device = "GPU"


def aim(ob, target):
    ob.rotation_euler = (
        (Vector(target) - ob.location).to_track_quat("-Z", "Y").to_euler()
    )


def world(rgb):
    scene.world = bpy.data.worlds.new("Ambient")
    scene.world.color = rgb


def light(source, origin, target, size, power, color):
    lamp = bpy.data.lights.new("Key", source)
    lamp.energy = power
    lamp.color = color
    if source == "AREA":
        lamp.shape = "RECTANGLE"
        lamp.size, lamp.size_y = size
    else:
        lamp.angle = radians(size)
    obj = parts.link("Light", lamp)
    obj.location = origin
    aim(obj, target)
    return obj


def material(name, kind, rgb, rough, **kwargs):
    if enhanced:
        return kit.surface(name, kind, rgb, **kwargs)
    metal = 1 if kind in {"steel", "brass"} else 0
    return parts.mat(
        name,
        rgb,
        rough,
        metal,
        grain=0.22,
        scale=24 if args.subject == "telescope" else 3,
    )


def telescope():
    world((0.13, 0.16, 0.21))
    target = (0, 0, 0.2)
    light("AREA", (-0.42, 0.2, 0.68), target, (0.65, 0.48), 14, (1, 0.85, 0.68))
    light("AREA", (0.65, -0.35, 0.53), target, (0.4, 0.52), 7, (0.8, 0.91, 1))
    light("AREA", (-0.42, -0.5, 0.45), target, (0.12, 0.51), 2.4, (1, 0.9, 0.81))
    brass = material("Brass", "brass", (0.66, 0.354, 0.109), 0.27)
    patina = material("Lacquer", "paint", (0.012, 0.047, 0.05), 0.36)
    wood = material("Walnut", "wood", (0.128, 0.049, 0.019), 0.44)
    black = parts.mat("Bakelite", (0.015, 0.012, 0.011), 0.29)
    etched = parts.mat("Mark", (0.043, 0.02, 0.006), 0.49, 0.45)
    steel = material("Fasteners", "steel", (0.38, 0.37, 0.32), 0.27)
    for i in range(-6, 8):
        parts.box("Bench", (0, i * 0.134, -0.032), (4, 0.1335, 0.064), wood, 0.0008)
    parts.box("Backdrop", (0, 0.9, 0.52), (5, 0.04, 1.8), patina)
    for i in range(10):
        parts.box(
            "Shelf", ((i - 5) * 0.16, 0.86, 0.52), (0.028, 0.04, 1.8), wood, 0.0015
        )
    for i in range(3):
        parts.box(
            "Book",
            (-0.31, 0.35, 0.018 + i * 0.036),
            (0.27, 0.22, 0.036),
            wood if i else patina,
            0.003,
            rot=(0, 0, 0.16 - i * 0.12),
        )
        parts.box(
            "Leaves",
            (-0.31, 0.35, 0.018 + i * 0.036),
            (0.268, 0.221, 0.029),
            parts.mat("Vellum", (0.42, 0.32, 0.21)),
            0.001,
            rot=(0, 0, 0.16 - i * 0.12),
        )
    parts.box("Case", (-1.18, 0.4, 0.28), (0.15, 2.1, 0.56), wood, 0.01)

    def seat(lo, hi, r, m):
        parts.cyl("Pedestal", (0, 0, lo), (0, 0, hi), r, m, 80, 0.00065)

    for j, (a, b, r) in enumerate(
        (
            (0, 0.014, 0.104),
            (0.014, 0.028, 0.098),
            (0.028, 0.031, 0.093),
            (0.03, 0.043, 0.061),
            (0.04, 0.057, 0.045),
            (0.057, 0.18, 0.022),
            (0.06, 0.065, 0.027),
            (0.165, 0.205, 0.028),
            (0.178, 0.182, 0.03),
        )
    ):
        seat(a, b, r, wood if j == 1 else patina if j == 5 else brass)
    for j in range(6):
        x = 0.079 * cos(j * tau / 6)
        y = 0.079 * sin(j * tau / 6)
        parts.cyl("Screw", (x, y, 0.03), (x, y, 0.032), 0.003, steel, 24, 0.0003)
    center = Vector((0, 0, 0.242))
    axis = Vector((cos(0.21), 0, sin(0.21)))
    for sign in (-1, 1):
        parts.bar(
            "Fork", (0, 0, 0.18), (0, 0.048 * sign, 0.192), 0.013, 0.026, brass, 0.002
        )
        parts.bar(
            "Fork",
            (0, 0.048 * sign, 0.192),
            (0, 0.048 * sign, 0.242),
            0.026,
            0.013,
            brass,
            0.002,
        )
    for a, b, r, m in (
        (-0.065, 0.065, 0.012, brass),
        (-0.069, -0.055, 0.024, brass),
        (-0.070, -0.069, 0.021, patina),
        (-0.071, -0.070, 0.017, brass),
        (-0.073, -0.071, 0.006, steel),
    ):
        parts.cyl("Pivot", (0, a, 0.242), (0, b, 0.242), r, m, 64, 0.00045)
    parts.box(
        "Slot", (0, -0.073, 0.242), (0.009, 0.00008, 0.0011), etched, rot=(0, 0.63, 0)
    )
    for j in range(48):
        a = j * tau / 48
        s = sin(a) * 0.024
        z = 0.242 + cos(a) * 0.024
        parts.cyl("Knurl", (s, -0.068, z), (s, -0.056, z), 0.00065, brass, 8)

    def tube(a, b, r, m):
        parts.cyl("Barrel", center + axis * a, center + axis * b, r, m, 112, 0.00045)

    for a, b, r, m in (
        (-0.255, 0.193, 0.028, brass),
        (-0.302, -0.215, 0.018, black),
        (-0.306, -0.295, 0.023, brass),
        (-0.211, 0.197, 0.034, brass),
        (-0.176, -0.04, 0.035, patina),
        (-0.022, 0.021, 0.039, brass),
        (0.165, 0.237, 0.045, patina),
        (0.226, 0.243, 0.046, brass),
    ):
        tube(a, b, r, m)
    for x in (-0.209, -0.198, -0.178, -0.044, -0.027, 0.022, 0.154, 0.163, 0.214):
        tube(x, x + 0.004, 0.046 if x > 0.16 else 0.036, brass)
        tube(x + 0.004, x + 0.005, 0.0455 if x > 0.16 else 0.0355, etched)
    glass = parts.mat("Optical glass", (0.006, 0.036, 0.048), 0.057, 0.69)
    tube(0.243, 0.244, 0.042, black)
    tube(0.244, 0.245, 0.039, glass)
    lens = parts.sphere(
        "Convex lens", center + axis * 0.244, (0.038, 0.038, 0.004), glass, 80, 32
    )
    lens.rotation_euler = axis.to_track_quat("Z", "Y").to_euler()
    parts.text(
        "Serial",
        "Nº  1837",
        (0.091, -0.0342, 0.261),
        0.0065,
        etched,
        extrude=0.00005,
        rot=(pi / 2, -0.21, 0),
    )
    return [
        ((0.67, -1, 0.56), (0, 0, 0.169), 54, 10),
        ((-0.04, -0.66, 0.293), (-0.127, 0, 0.213), 56, 12),
    ]


def render(poses):
    for view, (eye, target, lens, fstop) in zip(("start", "detail"), poses):
        camera = parts.link("Camera", bpy.data.cameras.new("Camera"))
        camera.location = eye
        camera.data.clip_start = 0.01
        camera.data.lens = lens
        camera.data.dof.use_dof = True
        camera.data.dof.aperture_fstop = fstop
        camera.data.dof.focus_distance = (Vector(eye) - Vector(target)).length
        aim(camera, target)
        scene.camera = camera
        scene.render.filepath = str(
            args.out.resolve() / args.subject / args.mode / (view + ".png")
        )
        bpy.ops.render.render(write_still=True)


def cloister():
    # A covered, naturally lit walk. The physical direction of the key is locked.
    sun = (-1, 0.65, 0.43)
    if enhanced:
        kit.light(scene, "morning", toward_sun=sun)
    else:
        world((0.31, 0.36, 0.45))
        light("SUN", sun, (0, 0, 0), 0.6, 5.1, (1, 0.78, 0.51))
    ivory = material("Limestone", "stone", (0.52, 0.414, 0.293), 0.63)
    ochre = material("Ochre", "plaster", (0.53, 0.269, 0.112), 0.72)
    grey = material(
        "Basalt",
        "stone",
        (0.159, 0.152, 0.141),
        0.22,
        wet=0.72,
        wet_edge=("X", -0.9, 2.2),
    )
    sand = material("Cut limestone", "stone", (0.32, 0.275, 0.19), 0.58)
    teak = material("Oak", "wood", (0.156, 0.049, 0.021), 0.41, axis="Y")
    iron = material("Iron", "steel", (0.062, 0.06, 0.054), 0.52)
    # Paving geometry is shared across both conditions.
    kit.paving(
        "Court",
        center=(-4, 9, 0),
        size=(12, 27.8),
        tile=(0.6, 0.4),
        material=grey,
        gap=0.008,
    )
    span = 3.2
    width = span / 2
    spring = 2.4

    def column(x, y):
        parts.cyl("Shaft", (x, y, 0.32), (x, y, 2.29), 0.175, ivory, 48, 0.006)
        for z, height, radius in (
            (0.236, 0.06, 0.247),
            (0.297, 0.082, 0.22),
            (0.357, 0.04, 0.209),
            (2.15, 0.043, 0.205),
            (2.229, 0.11, 0.226),
        ):
            parts.cyl(
                "Moulding",
                (x, y, z - height * 0.5),
                (x, y, z + height * 0.5),
                radius,
                sand,
                48,
                0.009,
            )
        for z, h, w in (
            (0.1, 0.2, 0.51),
            (0.205, 0.028, 0.49),
            (2.288, 0.052, 0.507),
            (2.355, 0.089, 0.57),
        ):
            parts.box("Capital", (x, y, z), (w, w, h), ivory, 0.007)

    def arch(x, y, yaw, fill):
        def wedge(a, b, inside, outside, depth, mat):
            def vertex(t, r, z):
                return (
                    (r * cos(t), z, spring + r * sin(t))
                    if r
                    else (1.60 * cos(t), z, 4.34)
                )

            verts = [
                vertex(t, r, z)
                for z in (-depth / 2, depth / 2)
                for t, r in ((a, inside), (a, outside), (b, outside), (b, inside))
            ]
            faces = [
                (0, 1, 2, 3),
                (7, 6, 5, 4),
                (0, 4, 5, 1),
                (1, 5, 6, 2),
                (2, 6, 7, 3),
                (3, 7, 4, 0),
            ]
            ob = parts.mesh(
                "Voussoir", verts, faces, mat, bevel=0.003 if outside else 0
            )
            ob.location = (x, y, 0)
            ob.rotation_euler.z = yaw

        for index in range(19):
            a = index * pi / 19
            b = (index + 1) * pi / 19
            wedge(
                a + 0.001,
                b - 0.001,
                1.361,
                1.60,
                0.43 if index != 9 else 0.49,
                sand if index % 3 == 1 else ivory,
            )
            if fill:
                wedge(a, b, 1.60, 0, 0.35, ochre)

    for n in range(-1, 8):
        y = n * span
        for side in (-width, width):
            column(side, y)
        arch(0, y, 0, False)
        for side in (-width, width):
            arch(side, y + width, pi / 2, True)
    # A groin vault is the upper envelope of two crossing barrel vaults.
    # Each of its four sectors runs from a diagonal seam to an open arch.
    for bay in range(-1, 7):
        for side in range(4):
            verts, faces = [], []
            for i in range(49):
                t = 1.6 * sin((i / 48 - 0.5) * pi)
                height = spring + (1.6**2 - t * t) ** 0.5
                verts.extend([(t, abs(t), height), (t, width, height)])
                if i:
                    k = i * 2
                    faces.append((k - 2, k - 1, k + 1, k))
            ob = parts.mesh("Groin vault", verts, faces, ivory, smooth=True)
            ob.location.y = bay * span + width
            ob.rotation_euler.z = side * pi / 2
    parts.box("Outer wall", (1.96, 10, 2.25), (0.34, 29, 4.5), ochre)
    parts.box("Dado", (1.755, 10, 0.36), (0.086, 29, 0.72), sand, 0.004)
    parts.box("Moulding", (1.727, 10, 0.74), (0.126, 29, 0.054), ivory, 0.008)
    parts.box("Courtyard wall", (-9, 12, 0.49), (0.24, 34, 0.98), ochre)
    parts.box("Coping", (-9, 12, 1.02), (0.32, 34, 0.085), ivory, 0.008)
    parts.box("End wall", (0, 22.85, 2.8), (20, 0.4, 5.6), ochre)
    parts.box("Door", (0, 22.59, 1.42), (1.85, 0.15, 2.84), teak, 0.012)
    # Repeated joinery includes individual slats, iron stretcher bars and feet.
    for y in (1.62, 8.02, 14.42, 20.82):
        for i in range(4):
            parts.box(
                "Seat", (1.171 + 0.127 * i, y, 0.46), (0.115, 1.78, 0.05), teak, 0.007
            )
            parts.box(
                "Back",
                (1.59 + 0.022 * i, y, 0.57 + 0.11 * i),
                (0.054, 1.78, 0.096),
                teak,
                0.007,
                rot=(0, 0.15, 0),
            )
        for dy in (-0.68, 0.68):
            for leg in (1.19, 1.53):
                parts.box(
                    "Foot", (leg, y + dy, 0.035), (0.093, 0.09, 0.07), iron, 0.006
                )
                parts.cyl(
                    "Leg",
                    (leg, y + dy, 0.056),
                    (leg, y + dy, 0.42),
                    0.028,
                    iron,
                    24,
                    0.003,
                )
            parts.box("Rail", (1.384, y + dy, 0.407), (0.532, 0.054, 0.06), iron, 0.004)
            parts.bar(
                "Back stay",
                (1.593, y + dy, 0.423),
                (1.683, y + dy, 0.92),
                0.042,
                0.033,
                iron,
                0.004,
            )
        parts.box("Stretcher", (1.205, y, 0.26), (0.031, 1.36, 0.036), iron, 0.004)
    return [
        ((0.32, -2.84, 1.37), (-0.24, 5.31, 1.91), 25, 8),
        ((-0.75, -1.94, 0.95), (0.74, 1.91, 0.96), 43, 7),
    ]


render({"telescope": telescope, "cloister": cloister}[args.subject]())
