"""Drop-in Cycles starters. Import with the Realistic scripts folder on sys.path.

Use metre-scale geometry with applied scale. Keep existing lighting and cameras
in locked scenes. All materials are editable and use local object coordinates.
"""

from math import ceil

import daylight
import parts
import surfaces

# Direction toward source, Sun energy, sky strength, linear Sun and sky colors,
# apparent source angle. Values are art direction for a new shot, not a light meter.
SKIES = {
    "morning": ((-1, 0.55, 0.4), 5.1, 0.45, (1, 0.76, 0.48), (0.59, 0.77, 1), 0.56),
    "overcast": ((-0.5, -0.5, 1), 1.3, 0.82, (1, 0.97, 0.93), (0.82, 0.91, 1), 42),
    "late": ((1, 0.7, 0.24), 4.4, 0.32, (1, 0.53, 0.23), (0.52, 0.68, 1), 0.62),
}


def light(scene, preset="morning", *, toward_sun=None):
    """Create a Sun and sky for an unlit scene without changing camera or exposure."""
    if preset not in SKIES:
        raise ValueError(f"Choose one of {list(SKIES)}")
    direction, strength, sky, key_rgb, sky_rgb, angle = SKIES[preset]
    return daylight.sky(
        scene,
        toward_sun=direction if toward_sun is None else toward_sun,
        sun_strength=strength,
        sky_strength=sky,
        sun_rgb=key_rgb,
        sky_rgb=sky_rgb,
        halo_rgb=tuple(2.5 * c for c in key_rgb),
        diameter_deg=angle,
        halo_deg=62 if preset == "overcast" else 36,
    )


def area(scene, name, origin, target, size=(2, 3), watts=300, kelvin=4500):
    """Aim a rectangular emitter from a window, practical or bounce card."""
    import bpy
    from mathutils import Vector

    origin = Vector(daylight._coords(origin, "area position"))
    direction = Vector(daylight._coords(target, "area target")) - origin
    if direction.length < 1e-6:
        raise ValueError("Aim the emitter at a separate point")
    w, h = (surfaces.positive(s, "Emitter side") for s in size)
    watts = surfaces.positive(watts, "Light power")
    kelvin = daylight._number(kelvin, "Temperature", 1000, 12000)
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE"
    data.size, data.size_y = w, h
    data.energy = watts
    data.use_nodes = True
    tree = data.node_tree
    bb = tree.nodes.new("ShaderNodeBlackbody")
    emit = next(n for n in tree.nodes if n.type == "EMISSION")
    bb.location = (emit.location.x - 240, emit.location.y)
    bb.inputs["Temperature"].default_value = kelvin
    tree.links.new(bb.outputs[0], emit.inputs["Color"])
    obj = bpy.data.objects.new(name, data)
    obj.location = origin
    obj.rotation_euler = daylight._aim(direction)
    scene.collection.objects.link(obj)
    return obj


# Linear RGB, roughness, metallic, broad and fine frequencies per metre,
# peak-to-valley relief in metres, approximate color variation about midpoint.
FINISHES = {
    "stone": ((0.28, 0.255, 0.225), 0.58, 0, 2.1, 82, 0.0024, 0.24),
    "plaster": ((0.65, 0.59, 0.49), 0.79, 0, 1.35, 190, 0.0015, 0.105),
    "wood": ((0.27, 0.099, 0.034), 0.43, 0, 19, 174, 0.00095, 0.52),
    "paint": ((0.08, 0.18, 0.22), 0.32, 0, 3.8, 230, 0.00021, 0.12),
    "steel": ((0.50, 0.53, 0.56), 0.33, 1, 12, 630, 0.000085, 0.16),
    "brass": ((0.79, 0.46, 0.17), 0.29, 1, 13, 520, 0.000085, 0.22),
}


def surface(
    name,
    kind,
    color=None,
    *,
    wet=0,
    dust=0,
    axis=None,
    wet_edge=None,
    brush=None,
    roughness=None,
    grain_mm=None,
    relief_mm=None,
    variation=None,
):
    """Return editable Principled material. wet_edge=(local axis, exposed m, dry m).

    For metal, axis is the spindle axis unless brush="linear" selects the grain axis.
    Override the dry roughness and fractional color variation independently (0–1).
    Grain sets the fine noise length in mm. Relief sets the bump span in mm, or
    zero to omit the bump. The broad pattern and wet film keep their own scales.
    """
    if kind not in FINISHES:
        raise ValueError(f"Choose one of {list(FINISHES)}")
    base, rough, metal, freq, fine, depth, contrast = FINISHES[kind]
    if color is not None:
        base = daylight._coords(color, "Linear RGB", low=0, high=1)
    if roughness is not None:
        rough = surfaces.unit(roughness, "Dry roughness")
    if variation is not None:
        contrast = surfaces.unit(variation, "Color variation")
    if grain_mm is not None:
        fine = daylight._number(
            1000 / surfaces.positive(grain_mm, "Grain in mm"), "Grain frequency"
        )
    if relief_mm is not None:
        depth = daylight._number(relief_mm, "Relief in mm", low=0) / 1000
    wet = surfaces.unit(wet, "Wet coverage")
    dust = surfaces.unit(dust, "Dust")
    if wet and dust:
        raise ValueError("Choose wet patches or settled dust on this surface")
    if wet_edge is not None:
        if not wet or not isinstance(wet_edge, (tuple, list)) or len(wet_edge) != 3:
            raise ValueError("Supply wet and a rain edge (axis, exposed m, dry m)")
        rain_axis, *limits = wet_edge
        exposed, dry = daylight._coords(limits, "Rain edge", n=2)
        if rain_axis not in ("X", "Y", "Z") or exposed == dry:
            raise ValueError("Choose a local axis X, Y or Z and distinct rain limits")
    if brush is not None and (not metal or brush not in ("turned", "linear")):
        raise ValueError("Choose turned or linear brushing on steel or brass")
    if axis is None:
        axis = "Z" if metal and brush != "linear" else "X"
    if axis not in ("X", "Y", "Z"):
        raise ValueError("Grain or machining axis must be X, Y or Z")
    mat, shader = surfaces._principled(name)
    tree = mat.node_tree

    def node(kind, label, x, y):
        n = tree.nodes.new("ShaderNode" + kind)
        n.label = label
        n.location = x, y
        return n

    def link(output, n, key):
        tree.links.new(output, n.inputs[key])

    def remap(fac, low, high, label, x, y, span=(0.29, 0.71)):
        n = node("MapRange", label, x, y)
        n.clamp = True
        link(fac, n, "Value")
        for port, value in zip(
            ("From Min", "From Max", "To Min", "To Max"), (*span, low, high)
        ):
            n.inputs[port].default_value = value
        return n.outputs[0]

    def noise(vector, scale, label, x, y):
        n = node("TexNoise", label, x, y)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = 4
        n.inputs["Roughness"].default_value = 0.63
        link(vector, n, "Vector")
        return n.outputs["Fac"]

    # Stable offsets for shared materials on both separate objects and the
    # disconnected pieces of a batch. Keep broad rain patches continuous.
    xyz = node("TexCoord", "Object metres", -2790, -350).outputs["Object"]
    island = node("NewGeometry", "Mesh island", -2790, 200)
    obj = node("ObjectInfo", "Object variation", -2790, 550)
    seed = node("Math", "Piece variation", -2480, 340)
    seed.operation = "ADD"
    link(island.outputs["Random Per Island"], seed, 0)
    link(obj.outputs["Random"], seed, 1)
    offset = node("VectorMath", "Grain origin", -2130, 160)
    offset.operation = "ADD"
    link(xyz, offset, 0)
    link(seed.outputs[0], offset, 1)
    grain = offset.outputs[0]
    if kind == "wood":
        # Slow bends in the fibres affect the finish and relief together.
        warp = node("TexNoise", "Growth direction", -2140, -230)
        link(grain, warp, "Vector")
        warp.inputs["Scale"].default_value = 2.45
        warp.inputs["Detail"].default_value = 2
        warp.inputs["Roughness"].default_value = 0.38
        bend = node("VectorMath", "Grain deflection", -1900, -210)
        bend.operation = "MULTIPLY_ADD"
        link(warp.outputs["Color"], bend, 0)
        bend.inputs[1].default_value = (0.078,) * 3
        link(grain, bend, 2)
        stretch = node("VectorMath", "Cut along " + axis, -1660, 100)
        stretch.operation = "MULTIPLY"
        link(bend.outputs[0], stretch, 0)
        stretch.inputs[1].default_value = tuple(
            0.043 if a == axis else 1 for a in "XYZ"
        )
        grain = stretch.outputs[0]
    broad = noise(grain, freq, "Broad variation", -1400, 325)
    if metal:
        tool = node("VectorMath", "Tool travel along " + axis, -1670, -130)
        tool.operation = "MULTIPLY"
        link(grain, tool, 0)
        if brush == "linear":
            # Strokes follow the object. Highlights spread across their ridges.
            tool.inputs[1].default_value = tuple(
                0.058 if a == axis else 1 for a in "XYZ"
            )
            tangent = node("VectorTransform", "Linear brush tangent", -430, -710)
            tangent.vector_type = "VECTOR"
            tangent.convert_from = "OBJECT"
            tangent.convert_to = "WORLD"
            tangent.inputs[0].default_value = tuple(int(a == axis) for a in "XYZ")
            shader.inputs["Anisotropic Rotation"].default_value = 0.25
        else:
            # On a turned part, tool marks travel around the spindle.
            tool.inputs[1].default_value = tuple(
                1 if a == axis else 0.058 for a in "XYZ"
            )
            tangent = node("Tangent", "Machining tangent", -430, -710)
            tangent.direction_type = "RADIAL"
            tangent.axis = axis
        grain = tool.outputs[0]
        link(tangent.outputs[0], shader, "Tangent")
        shader.inputs["Anisotropic"].default_value = 0.32
    micro = noise(grain, fine, "Grain and pores", -1400, -150)
    if metal or kind == "wood":
        finish = node("MixRGB", "Fine variation", -1170, -35)
        finish.inputs[0].default_value = 0.58 if metal else 0.40
        link(broad, finish, 1)
        link(micro, finish, 2)
        broad = finish.outputs[0]
    value = remap(broad, 1 - contrast, 1 + contrast, "Reflectance range", -1090, 360)
    tint = node("MixRGB", "Material tint", -400, 340)
    tint.blend_type = "MULTIPLY"
    tint.inputs[0].default_value = 1
    tint.inputs[1].default_value = (*base, 1)
    link(value, tint, 2)
    link(tint.outputs[0], shader, "Base Color")
    shader.inputs["Metallic"].default_value = metal
    link(
        remap(broad, min(1, rough + 0.15), max(0, rough - 0.10), "Polish", -730, 180),
        shader,
        "Roughness",
    )
    if depth:
        bump = surfaces.relief(mat, shader, micro, depth=depth, strength=0.46)
        bump.location = (-100, -320)
    if wet or dust:
        # Gravity selects upward-facing ledges, independent of the detail normal.
        world = node("NewGeometry", "Unperturbed slope", -1460, 1290)
        z = node("SeparateXYZ", "World up", -1230, 1240)
        link(world.outputs["Normal"], z, 0)
        slope = remap(
            z.outputs["Z"],
            0,
            1,
            "Exposed tops",
            -950,
            1260,
            (0.82, 0.99) if wet else (0.15, 0.88),
        )
        patch = noise(xyz, 0.95 if wet else 4.6, "Patch extent", -1460, 855)
        if wet:
            # Lower noise = lower stone. Raising the waterline floods more area.
            cutoff = 0.26 + 0.46 * wet
            if wet_edge is not None:
                pos = node("SeparateXYZ", "Local rain axis", -2510, 1220)
                link(xyz, pos, 0)
                shade = remap(
                    pos.outputs[rain_axis],
                    0,
                    1,
                    "Under cover",
                    -2290,
                    1200,
                    (exposed, dry),
                )
                falloff = node("Math", "Drying front", -2060, 1190)
                falloff.operation = "POWER"
                link(shade, falloff, 0)
                falloff.inputs[1].default_value = 6
                shelter = node("Math", "Sheltered hollows", -1420, 1640)
                shelter.operation = "MULTIPLY_ADD"
                link(falloff.outputs[0], shelter, 0)
                shelter.inputs[1].default_value = cutoff
                link(patch, shelter, 2)
                patch = shelter.outputs[0]
            weight = remap(
                patch, 1, 0, "Damp hollows", -1160, 820, (cutoff - 0.04, cutoff + 0.04)
            )
        else:
            weight = remap(
                patch, 0.12 * dust, 0.74 * dust, "Settled deposit", -1160, 820
            )
        amount = node("Math", "Slope × patches", -735, 1040)
        amount.operation = "MULTIPLY"
        link(weight, amount, 0)
        link(slope, amount, 1)
        if wet:
            mask = surfaces.wet_coat(
                mat,
                shader,
                amount.outputs[0],
                roughness=0.08,
                darkening=0 if metal else 0.37,
            )
            # Thin films still follow the substrate. Pools bridge its pores.
            link(
                remap(mask, 0.24, 0.08, "Film roughness", -325, 1050, (0, 1)),
                shader,
                "Coat Roughness",
            )
            if kind == "stone":
                damp = node("MixRGB", "Saturated pores", -100, 1030)
                link(mask, damp, 0)
                link(shader.inputs["Roughness"].links[0].from_socket, damp, 1)
                damp.inputs[2].default_value = (0.21, 0.21, 0.21, 1)
                link(damp.outputs[0], shader, "Roughness")
                if depth:
                    link(
                        remap(mask, 0.46, 0.055, "Flooded relief", -705, -450, (0, 1)),
                        bump,
                        "Strength",
                    )
        else:
            surfaces.dry_layer(
                mat, amount.outputs[0], color=(0.36, 0.31, 0.24), roughness=0.87
            )
    return mat


def paving(
    name,
    center=(0, 0, 0),
    size=(6, 6),
    tile=(0.6, 0.4),
    material=None,
    gap=0.005,
    *,
    stagger=0.5,
):
    """Batch a stone floor at top-centre XYZ, with recessed mortar and clipped edges."""
    x, y, z = daylight._coords(center, "Paving center")
    width, length = (surfaces.positive(v, "Floor dimension") for v in size)
    sx, sy = (surfaces.positive(v, "Tile dimension") for v in tile)
    gap = surfaces.positive(gap, "Joint width")
    stagger = surfaces.unit(stagger, "Stagger")
    if gap >= min(width, length, sx, sy) / 3:
        raise ValueError("Choose joints narrower than a third of each dimension")
    if max(width / sx, length / sy) > 40000 or (
        ceil(width / sx + 1) * ceil(length / sy) > 40000
    ):
        raise ValueError("Split paving into smaller sections or increase tile size")
    tiles = []
    for j in range(ceil(length / sy)):
        lo_y = j * sy
        hi_y = min(length, lo_y + sy)
        shift = stagger * sx if j % 2 else 0
        for i in range(ceil((width + shift) / sx)):
            lo_x = max(0, i * sx - shift)
            hi_x = min(width, (i + 1) * sx - shift)
            if min(hi_x - lo_x, hi_y - lo_y) <= gap:
                continue
            tiles.append(
                (
                    (
                        x + (lo_x + hi_x - width) / 2,
                        y + (lo_y + hi_y - length) / 2,
                        z - 0.02,
                    ),
                    (hi_x - lo_x - gap, hi_y - lo_y - gap, 0.04),
                )
            )
    if material is None:
        material = surface(name + " stone", "stone")
    top = parts.boxes(name, tiles, material, bevel=min(0.003, gap * 0.4))
    grout = parts.mat(name + " joints", (0.09, 0.08, 0.07), rough=0.85)
    base = parts.box(name + " bed", (x, y, z - 0.024), (width, length, 0.04), grout)
    return top, base
