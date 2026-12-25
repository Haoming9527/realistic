"""Build editable parts in Blender 4.0+ with lengths in metres and angles in radians.

Assign TARGET to a linked collection, or leave it as None for the scene root.
Meshes use local dimensions at unit scale. No active object or selection needed.
"""

from math import cos, isfinite, pi, radians, sin, tau
from numbers import Real

TARGET = None


def _positive(value, label):
    if (
        isinstance(value, bool)
        or not isinstance(value, Real)
        or not isfinite(value)
        or value <= 0
    ):
        raise ValueError(f"{label} must be positive and finite")
    return float(value)


def _point(xyz):
    from mathutils import Vector

    point = Vector(xyz)
    if len(point) != 3 or not all(map(isfinite, point)):
        raise ValueError("Expected three finite coordinates")
    return point


def _segment(a, b):
    a, b = _point(a), _point(b)
    delta = b - a
    length = _positive(delta.length, "Endpoint distance")
    return length, a + delta * 0.5, delta.to_track_quat("Z", "Y").to_euler()


def _count(n, minimum):
    if not isinstance(n, int) or n < minimum:
        raise ValueError(f"Expected an integer of at least {minimum}")


def link(name, data):
    """Create an object without changing the selection or active object."""
    import bpy

    global TARGET
    try:
        objects = (
            TARGET if TARGET is not None else bpy.context.scene.collection
        ).objects
    except ReferenceError:
        # A collection from a closed file or a deleted collection.
        TARGET = None
        objects = bpy.context.scene.collection.objects
    o = bpy.data.objects.new(name, data)
    objects.link(o)
    return o


def finish(o, material, bevel):
    if material is not None:
        o.data.materials.append(material)
    if bevel:
        b = o.modifiers.new("Eased edges", "BEVEL")
        b.width = bevel
        b.segments = 3 if bevel > 0.009 else 2
        b.harden_normals = True
        b.limit_method = "ANGLE"
        b.angle_limit = 0.48
        if hasattr(o.data, "use_auto_smooth"):
            o.data.use_auto_smooth = True
            o.data.auto_smooth_angle = radians(56)
        n = o.modifiers.new("Face normals", "WEIGHTED_NORMAL")
        n.keep_sharp = True
    return o


def mesh(name, verts, faces, material, smooth=False, bevel=0.0):
    """Build a mesh from local vertices and outward-wound faces."""
    import bpy

    if bevel != 0:
        _positive(bevel, "Bevel width")
    m = bpy.data.meshes.new(name)
    m.from_pydata(list(verts), [], list(faces))
    m.update()
    if smooth:
        m.polygons.foreach_set("use_smooth", [True] * len(m.polygons))
    return finish(link(name, m), material, bevel)


_FACES = [
    (3, 2, 1, 0),
    (4, 5, 6, 7),
    (0, 1, 5, 4),
    (1, 2, 6, 5),
    (2, 3, 7, 6),
    (3, 0, 4, 7),
]


def _corners(size):
    x, y, z = (_positive(m, "Box dimension") * 0.5 for m in size)
    return [
        (u * x, w * y, s * z)
        for s in (-1, 1)
        for u, w in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]


def boxes(name, items, material, bevel=0.0):
    """Batch axis-aligned (center, size) pairs into one mesh at the origin."""
    verts, faces = [], []
    for center, size in items:
        x, y, z = _point(center)
        offset = len(verts)
        verts.extend((x + u, y + v, z + w) for u, v, w in _corners(size))
        faces.extend(tuple(offset + i for i in face) for face in _FACES)
    if not verts:
        raise ValueError("Expected at least one box")
    return mesh(name, verts, faces, material, bevel=bevel)


def box(name, center, size, material, bevel=0.0, rot=None):
    center = _point(center)
    if rot is not None:
        rot = _point(rot)
    o = mesh(name, _corners(size), _FACES, material, bevel=bevel)
    o.location = center
    if rot is not None:
        o.rotation_euler = rot
    return o


def orient(o, a, b):
    """Place the local origin halfway between a and b and aim local +Z at b."""
    _, o.location, o.rotation_euler = _segment(a, b)
    return o


def cyl(name, a, b, radius, material, sides=16, bevel=0.0):
    radius = _positive(radius, "Radius")
    _count(sides, 3)
    length, center, rot = _segment(a, b)
    h = length * 0.5
    v = [
        (radius * cos(i * tau / sides), radius * sin(i * tau / sides), z)
        for z in (-h, h)
        for i in range(sides)
    ]
    f = [(i, (i + 1) % sides, (i + 1) % sides + sides, i + sides) for i in range(sides)]
    f += [tuple(reversed(range(sides))), tuple(range(sides, 2 * sides))]
    o = mesh(name, v, f, material, False, bevel)
    for p in o.data.polygons[:-2]:
        p.use_smooth = True
    o.location = center
    o.rotation_euler = rot
    return o


def lathe(
    name,
    origin,
    profile,
    material,
    sides=48,
    bevel=0.0,
    *,
    axis=(0, 0, 1),
    sharp_angle=pi / 4,
):
    """Turn (height, radius) pairs in metres about local +Z, aimed along axis.

    Trace up the outside and down any inner wall. A zero-radius end closes
    at one pole. Repeat the first positive-radius pair to close a hollow
    sleeve. Other endpoints stay open. sharp_angle is in radians.
    """
    from mathutils import Vector

    _count(sides, 3)
    origin, direction = _point(origin), _point(axis)
    _positive(direction.length, "Axis length")
    if _positive(sharp_angle, "Shoulder angle") > pi:
        raise ValueError("Shoulder angle must be at most pi")
    section = []
    for height, radius in profile:
        if any(
            isinstance(n, bool) or not isinstance(n, Real) for n in (height, radius)
        ):
            raise ValueError("Expected numeric height and radius")
        p = Vector((height, radius))
        if not all(map(isfinite, p)) or radius < 0:
            raise ValueError("Expected finite height and nonnegative radius")
        section.append(p)
    if len(section) < 2 or not any(p.y for p in section):
        raise ValueError("Supply at least two points and one positive radius")
    if any(p.y == 0 for p in section[1:-1]):
        raise ValueError("Only the endpoints may be poles")
    closed = tuple(section[0]) == tuple(section[-1])
    if closed:
        section.pop()
        if len(section) < 3 or not section[0].y:
            raise ValueError("Close a sleeve with three or more distinct rings")
    if len(set(map(tuple, section))) != len(section):
        raise ValueError("Avoid repeated profile points")

    def spans(points):
        for i in range(len(points) if closed else len(points) - 1):
            yield points[i], points[(i + 1) % len(points)]

    # The signed area of the section determines outward winding for solids.
    if closed or section[0].y == section[-1].y == 0:
        area = sum((b.x - a.x) * (a.y + b.y) for a, b in spans(section))
        if not area:
            raise ValueError("A solid needs a profile with area")
        if area < 0:
            section.reverse()

    circle = [(cos(i * tau / sides), sin(i * tau / sides)) for i in range(sides)]
    verts, faces, rings, sharp = [], [], [], set()
    for j, (z, r) in enumerate(section):
        start = len(verts)
        if r == 0:
            rings.append([start] * sides)
            verts.append((0, 0, z))
            continue
        ring = range(start, start + sides)
        rings.append(ring)
        verts.extend((r * x, r * y, z) for x, y in circle)
        if closed or 0 < j < len(section) - 1:
            incoming = section[j] - section[j - 1]
            outgoing = section[(j + 1) % len(section)] - section[j]
            if incoming.angle(outgoing) >= sharp_angle:
                sharp.update(frozenset((ring[i - 1], ring[i])) for i in range(sides))
    for lower, upper in spans(rings):
        for i in range(sides):
            # At a pole the two corners on one side are the same vertex.
            quad = (lower[i - 1], lower[i], upper[i], upper[i - 1])
            faces.append(tuple(dict.fromkeys(quad)))
    obj = mesh(name, verts, faces, material, smooth=True, bevel=bevel)
    obj.location = origin
    obj.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    if hasattr(obj.data, "use_auto_smooth"):  # Blender 4.0
        obj.data.use_auto_smooth = True
        obj.data.auto_smooth_angle = pi
    for edge in obj.data.edges:
        if frozenset(edge.vertices) in sharp:
            edge.use_edge_sharp = True
    obj.data.update()
    return obj


def bar(name, a, b, width, depth, material, bevel=0.0):
    length, center, rot = _segment(a, b)
    return box(name, center, (width, depth, length), material, bevel, rot)


def sphere(name, center, radii, material, seg=24, rings=12):
    if isinstance(radii, (int, float)):
        radii = (radii,) * 3
    _count(seg, 3)
    _count(rings, 2)
    center = _point(center)
    x, y, z = (_positive(r, "Radius") for r in radii)
    verts = [
        (
            x * cos(i * tau / seg) * sin(j * pi / rings),
            y * sin(i * tau / seg) * sin(j * pi / rings),
            z * cos(j * pi / rings),
        )
        for j in range(1, rings)
        for i in range(seg)
    ]
    a = len(verts)
    verts.extend([(0, 0, z), (0, 0, -z)])
    faces = [(a, i, (i + 1) % seg) for i in range(seg)]
    for j in range(rings - 2):
        for i in range(seg):
            u = j * seg + i
            v = j * seg + (i + 1) % seg
            faces.append((u, u + seg, v + seg, v))
    faces.extend([(a + 1, a - seg + (i + 1) % seg, a - seg + i) for i in range(seg)])
    o = mesh(name, verts, faces, material, True)
    o.location = center
    return o


def _glyph_height(obj):
    import bpy

    tmp = bpy.data.meshes.new_from_object(obj)
    try:
        ys = [v.co.y for v in tmp.vertices]
        if not ys or max(ys) <= min(ys):
            raise ValueError("Text must contain visible glyphs")
        return max(ys) - min(ys)
    finally:
        bpy.data.meshes.remove(tmp)


def text(name, body, center, height, material, font=None, extrude=0.004, rot=None):
    """Size editable text by visible local glyph height. The default faces -Y."""
    import bpy

    center = _point(center)
    height = _positive(height, "Text height")
    if font:
        font = bpy.data.fonts.load(str(font), check_existing=True)
    data = bpy.data.curves.new(name, "FONT")
    try:
        data.body = body
        data.align_x = "CENTER"
        data.align_y = "CENTER"
        data.extrude = extrude
        data.resolution_u = 8
        if font:
            data.font = font
        o = link(name, data)
        if material is not None:
            data.materials.append(material)
        data.size = height / _glyph_height(o)
        if abs(_glyph_height(o) - height) > height * 1e-4:
            raise ValueError("Requested height outside the supported font size range")
        o.rotation_euler = rot if rot is not None else (pi / 2, 0, 0)
        o.location = center
        return o
    except Exception:
        bpy.data.curves.remove(data, do_unlink=True)
        raise


def mat(name, color, rough=0.45, metal=0.0, glow=0.0, grain=0.0, scale=3.0):
    """Reuse a Principled material for the same name and linear RGB recipe."""
    import bpy

    rgba = (*color[:3], 1)
    # Keep recipes with the datablocks so resets and deletion need no handlers.
    key = repr((name, *map(float, (*rgba, rough, metal, glow, grain, scale))))
    for existing in bpy.data.materials:
        if existing.get("_parts_recipe") == key:
            return existing
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = rgba
    nt = m.node_tree
    p = next(node for node in nt.nodes if node.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = rgba
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    if glow:
        p.inputs["Emission Color"].default_value = rgba
        p.inputs["Emission Strength"].default_value = glow
    if grain:

        def new(k, x, y):
            n = nt.nodes.new("ShaderNode" + k)
            n.location = (x, y)
            return n

        wire = nt.links.new
        geo = new("NewGeometry", -1100, 130)

        def noise(scale, y, detail):
            n = new("TexNoise", -835, y)
            wire(geo.outputs["Position"], n.inputs[0])
            n.inputs["Scale"].default_value = scale
            n.inputs["Detail"].default_value = detail
            n.inputs["Roughness"].default_value = 0.67
            return n.outputs["Fac"]

        fac = noise(scale, 300, 5)
        tint = new("ValToRGB", -555, 340)
        wire(fac, tint.inputs[0])
        for a, fac0, loc in zip(
            tint.color_ramp.elements, (1 - 0.78 * grain, 1 + 0.60 * grain), (0.21, 0.78)
        ):
            a.position = loc
            a.color = (*(min(1, max(0, c * fac0)) for c in color[:3]), 1)
        wire(tint.outputs[0], p.inputs["Base Color"])
        r = new("MapRange", -450, 0)
        r.inputs["From Min"].default_value = 0.15
        r.inputs["From Max"].default_value = 0.85
        r.inputs["To Min"].default_value = max(0.035, rough - 0.22 * grain)
        r.inputs["To Max"].default_value = min(0.99, rough + 0.27 * grain)
        wire(fac, r.inputs["Value"])
        wire(r.outputs[0], p.inputs["Roughness"])
        fine = noise(max(80, min(860, scale * 28)), -225, 3)
        b = new("Bump", -286, -285)
        b.inputs["Strength"].default_value = min(0.6, 0.32 * grain)
        b.inputs["Distance"].default_value = 0.00045
        wire(fine, b.inputs["Height"])
        wire(b.outputs["Normal"], p.inputs["Normal"])
    m["_parts_recipe"] = key
    return m
