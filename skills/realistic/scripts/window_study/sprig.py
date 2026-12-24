"""A cut olive shoot for still life. Call plant(collection, rim_center, seed)."""

from math import cos, exp, pi, radians, sin, sqrt
from random import Random

import bpy
from mathutils import Vector


def _material(name, roughness, scale, bump, leaf=False):
    """Use vertex pigments for growth patterns and local noise for fine texture."""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()

    def node(kind, x, y):
        n = nodes.new("ShaderNode" + kind)
        n.location = (x, y)
        return n

    pigment = node("VertexColor", -800, 360)
    pigment.layer_name = "Pigment"
    noise = node("TexNoise", -800, 90)
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 3.5
    links.new(node("TexCoord", -1030, 90).outputs["Object"], noise.inputs["Vector"])
    dye = node("MixRGB", -540, 360)
    dye.blend_type = "MULTIPLY"
    dye.inputs[0].default_value = 0.38
    links.new(pigment.outputs[0], dye.inputs[1])
    links.new(noise.outputs["Fac"], dye.inputs[2])
    grain = node("Bump", -540, 20)
    grain.inputs["Distance"].default_value = bump
    grain.inputs["Strength"].default_value = 0.32
    links.new(noise.outputs["Fac"], grain.inputs["Height"])
    surface = node("BsdfPrincipled", -300, 360)
    surface.inputs["Roughness"].default_value = roughness
    links.new(dye.outputs[0], surface.inputs["Base Color"])
    links.new(grain.outputs[0], surface.inputs["Normal"])
    if leaf:
        light = node("BsdfTranslucent", -300, 610)
        light.inputs["Color"].default_value = (0.34, 0.43, 0.11, 1)
        scatter = node("MixShader", 30, 440)
        scatter.inputs[0].default_value = 0.24
        links.new(surface.outputs[0], scatter.inputs[1])
        links.new(light.outputs[0], scatter.inputs[2])
        # Let transmitted light leave the thin, closed blade without a second scatter.
        surface = node("MixShader", 320, 440)
        links.new(node("NewGeometry", 30, 220).outputs["Backfacing"], surface.inputs[0])
        links.new(scatter.outputs[0], surface.inputs[1])
        links.new(node("BsdfTransparent", 30, 680).outputs[0], surface.inputs[2])
    links.new(surface.outputs[0], node("OutputMaterial", 590, 380).inputs["Surface"])
    return material


def _frame(direction):
    side = Vector((0, 0, 1)).cross(direction)
    if side.length < 1e-5:
        side = Vector((1, 0, 0))
    return side.normalized(), direction.cross(side).normalized()


def _stem(knots, forks=(), parent=None):
    """Sweep the shoot through its nodes. Lateral shoots grow out of a branch collar."""
    path = [Vector(p) for p in knots]
    path = [2 * path[0] - path[1], *path, 2 * path[-1] - path[-2]]
    if parent is not None:
        # Bury the cut end in the parent and curve gradually away from its tangent.
        out = path[2].xyz - path[1].xyz
        path[1].xyz -= 2.1 * path[1].w * parent
        path[0].xyz = path[2].xyz - 1.18 * out.length * parent - 0.54 * out
    woody = bool(forks) or parent is not None
    steps, sides = (18, 20) if woody else (8, 14)
    for i in range(1, len(path) - 2):
        a, b, c, d = path[i - 1 : i + 3]
        f, g, h = c - a, 2 * a - 5 * b + 4 * c - d, 3 * (b - c) + d - a
        for k in range(steps + (i == len(path) - 3)):
            t = k / steps
            p = b + 0.5 * t * (f + t * (g + t * h))
            axis = (f + 2 * t * g + 3 * t * t * h).xyz.normalized()
            # A fixed transverse reference prevents spinning around upright segments.
            u = Vector((0, 1, 0)).cross(axis).normalized()
            v = axis.cross(u)
            s = i - 1 + t
            collar = sum(exp(-27 * (s - node) ** 2) for node in forks)
            if parent is not None:
                collar += 1.45 * exp(-32 * (s - 0.19) ** 2)
            bud = cos(pi * t) ** 12 if woody and p.z > 6 else 0
            r = p.w * (1 + 0.115 * bud + 0.265 * collar)
            color = Vector((0.118, 0.098, 0.082)).lerp(
                (0.137, 0.166, 0.079), max(0, 1 - 0.7 * r)
            ) * (1 - 0.18 * collar)
            ring = []
            for j in range(sides):
                q = 2 * pi * j / sides
                ridge = sin(5 * q + 0.65 * s) + 0.61 * cos(3 * q + s)
                mottling = sin(7 * s + 2 * cos(3 * q)) + 0.5 * cos(8 * q - 2 * s)
                radius = r * (1 + 0.045 * ridge + 0.02 * mottling)
                pos = p.xyz + radius * (cos(q) * u + sin(q) * v)
                ring.append((pos, color * (1 + 0.13 * ridge + 0.14 * mottling)))
            yield ring


def _blade(base, end, bank, rng):
    delta = end - base
    length = delta.length
    axis = delta.normalized()
    across, up = _frame(axis)
    rise = length * rng.uniform(0.105, 0.245)
    lean = length * rng.uniform(-0.023, 0.023)
    width = length * rng.uniform(0.083, 0.117)
    roll, twist = radians(bank) + rng.uniform(-0.21, 0.21), rng.uniform(-0.43, 0.43)
    twist += 0.16 if twist > 0 else -0.16
    cup, age = rng.uniform(0.11, 0.22), rng.uniform(0.78, 1.23)
    lateral = cos(roll) * across + sin(roll) * up
    normal = cos(roll) * up - sin(roll) * across
    arch = rise * up.lerp(normal, 0.64)
    drift = lean * lateral
    sweep = length * (0.016 if twist > 0 else -0.016) * normal
    top = age * Vector((0.096, 0.158, 0.056))
    bottom = age * Vector((0.278, 0.335, 0.185))
    rib = Vector((0.316, 0.358, 0.117))
    half = [0.032, 0.074, 0.14, 0.23, 0.33, 0.43, 0.53, 0.63, 0.73, 0.83, 0.92, 0.98, 1]
    upper = half[::-1] + [0] + [-s for s in half]
    profile = [(s, 1) for s in upper] + [(s, -1) for s in upper[-2:0:-1]]
    yield [(base, rib)]
    for i in range(1, 87):
        t = i / 87
        # The shallow S bend along the midrib keeps both margins curved.
        taper = sin(pi * t) ** (0.85 + 0.24 * t)
        center = base + t * delta + t * (1 - t) * (0.75 + 0.65 * t) * arch
        center += sin(pi * t) * drift + sin(2 * pi * t) * sweep
        tangent = delta + (0.75 - 0.2 * t - 1.95 * t * t) * arch
        tangent += pi * cos(pi * t) * drift + 2 * pi * cos(2 * pi * t) * sweep
        tangent.normalize()
        angle = roll + (t * t * (3 - 2 * t) - 0.5) * twist
        u = cos(angle) * across + sin(angle) * up
        n = tangent.cross(u).normalized()
        u = n.cross(tangent)
        ring = []
        for s, side in profile:
            q = abs(s)
            spine = max(0, 1 - q * 14) ** 1.4
            w = width * taper * (1.065 - 0.13 * t) * (1 + 0.042 * s * sin(6 * t + roll))
            # Roll the margin down to expose a sliver of the silver underside.
            curl = 0.109 + 0.034 * s * sin(9 * t + roll)
            fold = w * (s * s * (cup + 0.023 * s * sin(8 * t)) - curl * q**10)
            thickness = taper * (0.088 * sqrt(1 - s * s) + 0.115 * spine * (1 - t))
            point = (
                center + s * w * (1 - 0.052 * q**11) * u + (fold + side * thickness) * n
            )
            # Staggered secondary veins sweep forward and fade into the margin.
            phase = 7.4 * (t - 0.167 * q * taper + 0.013 * s)
            vein = max(0, 1 - 6 * abs((phase + 0.5) % 1 - 0.5)) ** 2 * (1 - q)
            color = top if side > 0 else bottom
            color = color.lerp(rib, 0.75 * spine * (1 - 0.65 * t) + 0.26 * vein)
            ring.append((point, color.lerp(bottom, max(0, q - 0.92) * 11)))
        yield ring
    yield [(end, top)]


def _olive(start, end, radius, color, shoulder):
    """Shape the shoulder around a recessed stem socket and an uneven calyx."""
    axis = (end - start).normalized()
    u, v = _frame(axis)
    yield [(start + 1.35 * axis, Vector((0.072, 0.061, 0.023)))]
    for i in range(1, 36):
        angle = pi * i / 36
        t = 0.5 * (1 - cos(angle))
        r = radius * sin(angle) * (1 + shoulder * (0.5 - t))
        inset = 1.35 * exp(-((r / 1.55) ** 2)) if t < 0.5 else 0
        center = (
            start.lerp(end, t)
            + inset * axis
            + (0.65 - 2.4 * shoulder) * sin(angle) ** 2 * u
        )
        ring = []
        for j in range(32):
            a = 2 * pi * j / 32
            fullness = 1 + 0.042 * cos(2 * a + shoulder) + 0.016 * sin(3 * a + 4 * t)
            pos = center + r * fullness * (cos(a) * u + sin(a) * v)
            tint = Vector(color) * (1.11 - 0.32 * t + 0.065 * sin(3 * a + 2 * t))
            if i <= 3:
                lobe = 0.5 + 0.5 * cos(4 * a)
                pos += (pos - center) * (0.16 * lobe) - axis * (0.09 + 0.13 * lobe)
                tint = Vector((0.09, 0.101, 0.031)) * (1 + 0.25 * lobe)
            ring.append((pos, tint))
        yield ring
    yield [(end, Vector((0.048, 0.029, 0.018)))]


def plant(collection, origin, seed=17):
    """Add one cutting, returning every new object. Design coordinates below are mm."""
    rng = Random(seed)
    wood = _material("Olive | bark", 0.76, 820, 0.00021)
    blade = _material("Olive | cuticle", 0.43, 740, 0.000024, leaf=True)
    bloom = _material("Olive | bloom", 0.43, 1120, 0.000043)
    skin = _material("Olive | skin", 0.32, 940, 0.000029)
    objects = []

    def sweep(name, sections, material):
        points, pigments, faces, prev = [], [], [], []
        for row in sections:
            curr = list(range(len(points), len(points) + len(row)))
            for pos, tint in row:
                points.append(pos * 0.001)
                pigments.extend((*tint, 1.0))
            if prev:
                for i in range(max(len(prev), len(curr))):
                    # A single vertex in an end section closes the tip as a fan.
                    quad = (
                        prev[i % len(prev)],
                        prev[(i + 1) % len(prev)],
                        curr[(i + 1) % len(curr)],
                        curr[i % len(curr)],
                    )
                    faces.append(tuple(dict.fromkeys(quad)))
            elif len(curr) > 1:
                faces.append(tuple(reversed(curr)))
            prev = curr
        if len(prev) > 1:
            faces.append(tuple(prev))
        mesh = bpy.data.meshes.new("Olive | " + name)
        mesh.from_pydata(points, [], faces)
        attr = mesh.color_attributes.new(
            name="Pigment", type="FLOAT_COLOR", domain="POINT"
        )
        attr.data.foreach_set("color", pigments)
        mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
        mesh.materials.append(material)
        mesh.update()
        obj = bpy.data.objects.new(mesh.name, mesh)
        obj.location = origin
        collection.objects.link(obj)
        objects.append(obj)

    # Each knot stores x, y, z and radius. Forks share a knot with the parent shoot.
    lead = [
        (5, 1, -105, 2.18),
        (5, 1, -58, 2.04),
        (3, 0, -22, 1.91),
        (0, 0, 0, 1.73),
        (-6, 0, 22, 1.61),
        (-13, 1, 42, 1.38),
        (-21, 5, 65, 1.12),
        (-32, 11, 84, 1.0),
        (-39, 13, 106, 0.83),
        (-54, 17, 128, 0.70),
        (-55, 19, 146, 0.53),
        (-64, 17, 165, 0.38),
    ]
    left = [
        (*lead[5][:3], 1.11),
        (-29, -8, 47, 1.03),
        (-48, -14, 56, 0.94),
        (-70, -18, 61, 0.84),
        (-92, -20, 72, 0.68),
        (-118, -24, 80, 0.56),
        (-141, -18, 91, 0.36),
    ]
    fork = [
        (*left[3][:3], 0.64),
        (-84, -16, 83, 0.58),
        (-98, -5, 101, 0.48),
        (-109, -8, 123, 0.33),
    ]
    right = [
        (*lead[4][:3], 1.02),
        (11, -4, 33, 0.93),
        (26, -3, 47, 0.81),
        (43, 4, 62, 0.71),
        (52, 10, 81, 0.59),
        (63, 17, 96, 0.49),
        (64, 20, 115, 0.34),
    ]
    sweep("shoot", _stem(lead, (4, 5)), wood)
    for parent, node, branch, forks in [
        (lead, 5, left, (3,)),
        (left, 3, fork, ()),
        (lead, 4, right, ()),
    ]:
        tangent = Vector(parent[node + 1][:3]) - Vector(parent[node - 1][:3])
        sweep("shoot", _stem(branch, forks, tangent.normalized()), wood)

    # Each opposing pair gives the tip positions in mm and the leaf rolls in degrees.
    # Opening the fans in depth leaves space for fruit and lets light through.
    pairs = [
        (lead[6], (-62, 30, 65, -32), (13, -21, 80, -29)),
        (lead[7], (-74, 9, 106, -18), (6, 22, 116, -23)),
        (lead[8], (-54, -31, 124, 4), (-33, 55, 137, 6)),
        (lead[9], (-90, 33, 146, -12), (-18, 7, 146, -24)),
        (lead[10], (-88, 42, 164, -29), (-19, -8, 173, -14)),
        (lead[11], (-96, 9, 189, 42), (-48, 24, 193, 11)),
        (left[2], (-75, -51, 45, -21), (-57, 28, 80, -18)),
        (left[4], (-124, -38, 43, 32), (-121, 18, 99, 10)),
        (left[5], (-157, 5, 56, 19), (-139, -57, 107, -50)),
        (left[6], (-180, -30, 82, -25), (-165, -1, 124, -18)),
        (fork[1], (-119, -38, 98, 21), (-64, -3, 117, 29)),
        (fork[3], (-146, -17, 134, -29), (-116, 4, 158, 20)),
        (right[1], (47, -19, 19, 16), (12, 16, 68, 18)),
        (right[3], (88, 18, 55, 23), (13, -10, 94, -28)),
        (right[4], (97, -14, 89, 29), (27, 34, 107, -17)),
        (right[6], (102, 8, 132, -49), (45, 37, 149, -11)),
    ]
    for knot, one, two in pairs:
        start = Vector(knot[:3])
        for target in (one, two):
            tip = Vector(target[:3]) + Vector(
                [rng.uniform(-1.5, 1.5) for _ in range(3)]
            )
            base = start + (tip - start).normalized() * rng.uniform(2.8, 4.0)
            sweep("petiole", _stem([(*start, 0.34), (*base, 0.22)]), wood)
            sweep("leaf", _blade(start.lerp(base, 0.90), tip, target[3], rng), blade)

    for knot, end, tilt, shoulder, tint, finish in [
        (
            left[4],
            (-90, -36, 51),
            (-4.4, 2.2, 15.5),
            0.48,
            (0.157, 0.179, 0.044),
            bloom,
        ),
        (right[3], (54, -13, 38), (3.3, 4.1, 17.4), 0.06, (0.255, 0.279, 0.064), skin),
    ]:
        start, tip = Vector(knot[:3]), Vector(end)
        neck = tip + Vector(tilt)
        axis = (tip - neck).normalized()
        bend = start.lerp(neck, 0.56) + Vector((0, -0.8, 2.8))
        stalk = [
            (*start, 0.46),
            (*bend, 0.34),
            (*(neck - axis * 3.2), 0.41),
            (*(neck + axis * 1.85), 0.7),
        ]
        sweep("fruit stalk", _stem(stalk), wood)
        sweep("drupe", _olive(neck, tip, rng.uniform(5.2, 5.9), tint, shoulder), finish)
    return objects
