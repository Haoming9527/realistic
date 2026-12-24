"""Object-space mineral finishes and a hand-thrown vessel. No texture files."""

from math import cos, sin, tanh, tau

import bpy
from mathutils import Vector
from mathutils.noise import noise


class Finish:
    """Keep the graph editable, with the sources on the left and shader at right."""

    def __init__(self, name):
        self.material = bpy.data.materials.new(name)
        self.material.use_nodes = True
        self.tree = self.material.node_tree
        self.tree.nodes.clear()
        self.surface = self.node("BsdfPrincipled", name, 700, 400)
        out = self.node("OutputMaterial", "Surface", 1020, 400)
        self.wire(self.surface.outputs[0], out.inputs["Surface"])
        self.pos = self.node("TexCoord", "Metres", -1600, 140).outputs["Object"]

    def node(self, kind, label, x, y):
        node = self.tree.nodes.new("ShaderNode" + kind)
        node.label, node.location = label, (x, y)
        return node

    def wire(self, value, socket):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        else:
            socket.default_value = value

    def mix(self, label, x, y, a, b, f, mode="MIX"):
        node = self.node("MixRGB", label, x, y)
        node.blend_type = mode
        for i, value in enumerate((f, a, b)):
            self.wire(value, node.inputs[i])
        return node.outputs[0]

    def noise(self, label, x, y, scale, detail=3.0):
        node = self.node("TexNoise", label, x, y)
        for key, val in (
            ("Vector", self.pos),
            ("Scale", scale),
            ("Detail", detail),
            ("Roughness", 0.62),
        ):
            self.wire(val, node.inputs[key])
        return node.outputs["Fac"]

    def ramp(self, label, x, y, source, left, right):
        node = self.node("ValToRGB", label, x, y)
        for stop, (pos, shade) in zip(node.color_ramp.elements, (left, right)):
            stop.position = pos
            stop.color = shade
        self.wire(source, node.inputs[0])
        return node.outputs[0]

    def apply(self, pigment, relief, distance, rough, *, coat_roughness=None):
        bump = self.node("Bump", "Surface relief", 420, -160)
        self.wire(relief, bump.inputs["Height"])
        bump.inputs["Distance"].default_value = distance
        bump.inputs["Strength"].default_value = 0.57
        for name, value in (
            ("Base Color", pigment),
            ("Normal", bump.outputs[0]),
            ("Roughness", rough),
        ):
            self.wire(value, self.surface.inputs[name])
        if coat_roughness is not None:
            self.wire(coat_roughness, self.surface.inputs["Coat Roughness"])
            self.wire(bump.outputs[0], self.surface.inputs["Coat Normal"])
        return self.material


def mineral(name, stone=False):
    f = Finish(name)
    if stone:
        scale = f.node("VectorMath", "Bedding", -1380, 100)
        scale.operation = "MULTIPLY"
        f.wire(f.pos, scale.inputs[0])
        scale.inputs[1].default_value = (0.57, 1.63, 2.2)
        f.pos = scale.outputs[0]
    ground = f.noise("Aggregate", -1110, 720, 12 if stone else 7, 6.8)
    grit = f.noise("Sand", -1110, 295, 295 if stone else 181, 4.5)
    pores = f.noise("Pores", -1110, -170, 89 if stone else 70, 3.7)
    low, high = (
        ((0.172, 0.111, 0.053, 1), (0.598, 0.494, 0.331, 1))
        if stone
        else ((0.424, 0.372, 0.291, 1), (0.781, 0.72, 0.567, 1))
    )
    pigment = f.ramp("Mineral", -831, 640, ground, (0.21, low), (0.76, high))
    grain = f.ramp(
        "Pinholes",
        -830,
        -90,
        pores,
        (0.294 if stone else 0.232, (0.056, 0.042, 0.025, 1)),
        (0.388 if stone else 0.317, (1, 1, 1, 1)),
    )
    dye = f.mix("Recesses", -459, 560, pigment, grain, 0.827, "MULTIPLY")
    height = f.mix("Trowel", -462, 100, ground, grit, 0.417)
    height = f.mix("Open pores", -202, 44, height, grain, 0.643, "MULTIPLY")
    f.material.diffuse_color = high
    return f.apply(
        dye, height, 0.00397 if stone else 0.00163, 0.724 if stone else 0.862
    )


def glaze():
    f = Finish("Celadon  |  iron and ash")
    oxides = f.node("VertexColor", "Glaze pooling", -975, 670)
    oxides.layer_name = "Glaze"
    cloud = f.noise("Flow", -1290, 280, 28, 5)
    bubbles = f.noise("Iron", -1290, -161, 146, 2.3)
    pores = f.noise("Pinpricks", -1290, -642, 711, 2.8)
    variation = f.ramp(
        "Celadon",
        -953,
        290,
        cloud,
        (0.211, (0.205, 0.294, 0.338, 1)),
        (0.741, (1.92, 1.58, 1.209, 1)),
    )
    specks = f.ramp(
        "Fired specks",
        -948,
        -131,
        bubbles,
        (0.198, (0.149, 0.037, 0.011, 1)),
        (0.261, (1, 1, 1, 1)),
    )
    color = f.mix(
        "Clouded ash", -492, 636, oxides.outputs[0], variation, 0.749, "MULTIPLY"
    )
    color = f.mix("Iron freckles", -166, 632, color, specks, 0.919, "MULTIPLY")
    relief = f.mix("Orange peel", -398, -138, pores, bubbles, 0.514)
    sheen = f.ramp(
        "Surface variation",
        -92,
        212,
        cloud,
        (0.18, (0.349, 0.349, 0.349, 1)),
        (0.83, (0.147, 0.147, 0.147, 1)),
    )
    # Use the unclouded glaze value so iron specks don't change the polish.
    polish = f.ramp(
        "Smoother in deep pools",
        154,
        948,
        oxides.outputs["Color"],
        (0.056, (0.124, 0.124, 0.124, 1)),
        (0.214, (0.174, 0.174, 0.174, 1)),
    )
    f.surface.inputs["IOR"].default_value = 1.512
    f.surface.inputs["Coat Weight"].default_value = 0.24
    f.material.diffuse_color = (0.063, 0.218, 0.206, 1)
    return f.apply(color, relief, 0.000085, sheen, coat_roughness=polish)


def profile():
    """Cross-section in mm, from recessed base across the rim to the inside floor."""
    points = [
        (18, 4.7),
        (39, 4.4),
        (42.5, 3.4),
        (43, 1),
        (43.6, 0.1),
        (46.6, 0.1),
        (47.4, 0.8),
        (47.8, 5.4),
        (49, 7.2),
        (53, 10.5),
        (59, 18),
        (70, 41),
        (78, 73),
        (80, 101),
        (78, 123),
        (72, 143),
        (62, 157),
        (46, 169),
        (35, 176),
        (31, 184),
        (30.7, 201),
        (31.2, 207),
        (32.8, 212),
        (32.7, 214.2),
        (30, 215.3),
        (27, 214.5),
        (26.1, 212),
        (26.2, 202),
        (26.1, 186),
        (28.7, 175),
        (35, 168),
        (49, 159),
        (61, 148),
        (69.4, 131),
        (73, 103),
        (71, 78),
        (64, 45),
        (53, 22),
        (43, 16),
        (27, 14),
        (14, 14),
    ]
    knots = [Vector(v) for v in [points[0], *points, points[-1]]]
    for i, (a, b, c, d) in enumerate(zip(knots, knots[1:], knots[2:], knots[3:])):
        # Short, even segments near the rim. Preserve the plane of the foot.
        count = max(4, int((c - b).length / 1.55))
        for j in range(count):
            t = j / count
            v = b + (0.5 * t) * (
                (c - a) + t * ((2 * a - 5 * b + 4 * c - d) + t * (3 * (b - c) + d - a))
            )
            yield i, v.x, max(0, v.y - 0.1)


def wheel_marks(a, radius, z, fluting, slot):
    """Return radial relief in mm and glaze depth, fading back to the turned ends."""
    relief = 0.145 * cos(z * 1.21 + 0.15 * sin(a)) + 0.116 * sin(
        0.487 * z + 0.33 * sin(a)
    )
    film = 0.06 * sin(z * 0.344 + a)
    if fluting:
        x, y = radius * cos(a), radius * sin(a)

        def grain(width, height, level):
            pos = (x / width, y / width, level / height)
            return noise(pos, noise_basis="PERLIN_NEW")

        # Finger passes drift up and down. Stretch them around the circumference
        # and let the carving remove part of each pass in the flute valleys.
        level = z + 5.5 * grain(25, 29, z)
        marks = 0.39 * grain(52, 6.5, level) + 0.23 * grain(34, 4.3, level)
        # A thicker run fills a little of the cut. The tint saturates smoothly.
        run = grain(13, 27, z)
        surface = marks * (1 - 0.48 * slot) + 0.18 * slot * run
        relief += fluting * (surface - relief)
        film += fluting * (0.07 * tanh((1.5 + 2.5 * slot) * run) - film)
    return relief, 0.22 + 0.71 * fluting * slot + film


def vase(group, location):
    """Throw an irregular hollow form, then cut flutes into the leather-hard clay."""
    glaze_mat = glaze()
    clay = mineral("Exposed foot", stone=True)
    segments = 416
    points, colors, faces = [], [], []
    raw_faces = 0
    for layer, (span, radius, z) in enumerate(profile()):
        outside = span < 22
        profile_size = (
            min(1.0, max(0.0, (z - 9) / 27), max(0.0, (179 - z) / 24)) if outside else 0
        )
        profile_size *= profile_size * (3.0 - 2 * profile_size)
        for j in range(segments):
            a = tau * j / segments
            # The scoop drifts toward one side of each pass. Ridge shoulders
            # are less saturated where the glaze thins over the raised edge.
            phase = (
                26 * a
                + 0.54 * sin(5 * a)
                + 0.128 * sin(11 * a + 1.0)
                + 0.0045 * z
                + 0.107 * sin(0.06 * z + 3 * a)
            )
            slot = ((1 + cos(phase)) * 0.5) ** 0.705
            cut = (
                profile_size
                * slot
                * (2.14 + 0.29 * sin(7 * a + 0.19) + 0.171 * cos(12 * a + z * 0.093))
            )
            throwing, pooled = wheel_marks(a, radius, z, profile_size, slot)
            r = (
                radius
                * (1 + 0.008 * sin(2 * a + 0.026 * z) + 0.0043 * sin(3 * a - 0.016 * z))
                + throwing
                - cut
            )
            height = z + min(1.0, z / 66) * (
                0.366 * sin(2 * a + 0.3) + 0.206 * sin(3 * a - z * 0.02)
            )
            points.append((0.001 * r * cos(a), 0.001 * r * sin(a), 0.001 * height))
            dry = Vector((0.078, 0.297, 0.274))
            deep = Vector((0.013, 0.062, 0.065))
            hue = dry.lerp(deep, pooled if outside else 0.48)
            if z > 211:
                hue = hue.lerp(
                    Vector((0.476, 0.402, 0.225)), 0.82 * ((z - 211) / 5) ** 2
                )
            colors.extend((*hue, 1.0))
            if layer:
                u, v = (
                    segments * (layer - 1) + j,
                    segments * (layer - 1) + (j + 1) % segments,
                )
                faces.append((u, v, v + segments, u + segments))
                if span < 7:
                    raw_faces += 1
    faces.extend(
        [
            tuple(reversed(range(segments))),
            tuple(range(len(points) - segments, len(points))),
        ]
    )
    shape = bpy.data.meshes.new("Thrown clay")
    shape.from_pydata(points, [], faces)
    shape.materials.append(glaze_mat)
    shape.materials.append(clay)
    for i, face in enumerate(shape.polygons):
        face.use_smooth = True
        if i < raw_faces or i == len(faces) - 2:
            face.material_index = 1
    shape.color_attributes.new(
        name="Glaze", type="FLOAT_COLOR", domain="POINT"
    ).data.foreach_set("color", colors)
    shape.update()
    ob = bpy.data.objects.new("Vase  |  twenty-six flutes", shape)
    ob.location = location
    group.objects.link(ob)
    return Vector(location) + Vector((0, 0, 0.215))
