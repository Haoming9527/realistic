"""Gneiss, late snow and aerial perspective for the mountain faces."""

import bpy

# Linear reflectances. Let the western light supply most of the orange.
BIOTITE = (0.019, 0.021, 0.024, 1)
FELDSPAR = (0.182, 0.162, 0.147, 1)
OXIDE = (0.303, 0.210, 0.133, 1)
FIRN = (0.68, 0.70, 0.745, 1)
SKYLIGHT = (0.134, 0.122, 0.146, 1)
DUST = (1.28, 0.364, 0.071, 1)


def rock(connect, op, depth=5300):
    """Build the ridge material. Depth is the distance to the crest in metres."""
    mat = bpy.data.materials.new(f"Gneiss and spring snow · {depth:g} m")
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()

    def add(a, b):
        return op(tree, "ADD", a, b)

    def mul(a, b):
        return op(tree, "MULTIPLY", a, b)

    def remap(value, lo, hi, start=0, end=1):
        node = connect(
            tree,
            "MapRange",
            Value=value,
            **{
                "From Min": lo,
                "From Max": hi,
                "To Min": start,
                "To Max": end,
            },
        )
        node.clamp = True
        return node.outputs[0]

    def mix(a, b, factor):
        return connect(tree, "MixRGB", Fac=factor, **{"1": a, "2": b}).outputs[0]

    def noise(coord, wavelength, detail, roughness=0.57):
        return connect(
            tree, "TexNoise", Vector=coord, Scale=1 / wavelength, Detail=detail, Roughness=roughness
        ).outputs["Fac"]

    geo = connect(tree, "NewGeometry").outputs
    pos = geo["Position"]
    z = connect(tree, "SeparateXYZ", Vector=pos).outputs["Z"]
    normal = connect(tree, "SeparateXYZ", Vector=geo["Normal"]).outputs
    spur = connect(tree, "Attribute")
    spur.attribute_name = "Exposed rock"
    weathering = spur.outputs["Fac"]

    # Dip the mineral bands diagonally through the wall. A broad irregular
    # warp breaks the foliation up where the rock has folded or faulted.
    fold = connect(tree, "TexNoise", Vector=pos, Scale=1 / 47, Detail=3)
    warp = connect(tree, "VectorMath", **{"0": fold.outputs["Color"], "1": (9, 6, 9)})
    warp.operation = "MULTIPLY"
    bed = connect(tree, "VectorMath", **{"0": pos, "1": warp.outputs[0]})
    bed.operation = "ADD"
    layers = connect(
        tree, "Mapping", Vector=bed.outputs[0], Rotation=(0.17, -0.36, -0.09), Scale=(1.25, 1.12, 1.55)
    )
    grain = noise(layers.outputs[0], 6.8, 3.1)
    chips = noise(pos, 4.1, 1.7, 0.62)
    joint = connect(tree, "Attribute")
    joint.attribute_name = "Bed joints"
    ice = connect(tree, "Attribute")
    ice.attribute_name = "Glacial ice"
    mineral = add(mul(0.73, joint.outputs["Fac"]), mul(0.27, grain))
    base = mix(BIOTITE, FELDSPAR, remap(mineral, 0.375, 0.64))
    rusty = mul(weathering, remap(chips, 0.29, 0.71, 0.32, 0.96))
    stone = mix(base, OXIDE, rusty)

    # Wind strips convex ribs. Snow persists in concave cuts and cold
    # east-facing chutes, thinning downslope. Use the pre-bump normals so
    # the deposit holds together across small fractures.
    channels = connect(tree, "Mapping", Vector=pos, Rotation=(0, -0.24, 0), Scale=(1, 0.4, 0.28))
    drift = noise(channels.outputs[0], 28, 4.3, 0.59)
    bank = remap(geo["Pointiness"], 0.44, 0.55, 0.105, -0.076)
    shelter = add(bank, mul(0.074, normal["X"]))
    altitude = remap(z, -35, 226, -0.08, 0.184)
    retention = add(add(shelter, altitude), mul(weathering, 0.148))
    breakup = add(remap(drift, 0.31, 0.69, -0.215, 0.215), remap(chips, 0.3, 0.7, -0.06, 0.06))
    snow = remap(add(normal["Z"], add(retention, breakup)), 0.76, 0.966)
    field = remap(add(ice.outputs["Fac"], mul(breakup, 0.095)), 0.209, 0.401)
    slope = remap(add(normal["Z"], mul(breakup, 0.46)), 0.24, 0.59, 0, 1)
    field = mul(field, remap(normal["Z"], 0.085, 0.46, 0.04, 1))
    snow = op(tree, "MAXIMUM", field, mul(snow, 0.17))
    cleavage = noise(layers.outputs[0], 19, 5.6, 0.63)
    weather = remap(add(mul(0.56, cleavage), mul(0.44, chips)), 0.31, 0.64)
    exposed = mix((0.012, 0.013, 0.016, 1), (0.25, 0.245, 0.226, 1), weather)
    # In nearly vertical areas the registered sample covers many metres.
    bedding = connect(tree, "Mapping", Vector=pos, Rotation=(0.29, 0.61, 0.12), Scale=(0.62, 1.05, 2.30))
    seam_noise = noise(bedding.outputs[0], 11, 4, 0.54)
    seams = remap(seam_noise, 0.38, 0.67)
    clean = mix(BIOTITE, exposed, add(0.23, mul(0.72, seams)))
    strata = mix(clean, stone, slope)
    albedo = mix(strata, mix((0.49, 0.55, 0.62, 1), FIRN, remap(drift, 0.03, 0.85)), snow)

    if depth <= 4400:
        # Backlighting exposes for the sky. Relatively little blue light
        # reaches into the valleys beneath the cloud ceiling.
        surface_tint = connect(tree, "MixRGB", Fac=1, **{"1": albedo, "2": (0.26, 0.32, 0.39, 1)})
        surface_tint.blend_type = "MULTIPLY"
        albedo = surface_tint.outputs[0]
    relief = add(mul(0.39, chips), add(mul(0.31, grain), mul(0.30, seams)))
    strength = remap(snow, 0, 1, 0.44, 0.028)
    rough = connect(tree, "Bump", Strength=strength, Distance=0.32, Height=relief)
    # Keep the cool shadow side in the foreground below the aerial haze.
    # Temper skylight in occluded ravines. Sample an actual local horizon
    # instead of deriving cavity darkening from the camera view.
    cavity = connect(tree, "AmbientOcclusion", Distance=39.0)
    cavity.samples = 3
    shaded = connect(tree, "MixRGB", Fac=0.91, **{"1": albedo, "2": cavity.outputs["Color"]})
    shaded.blend_type = "MULTIPLY"
    surface = connect(
        tree, "BsdfDiffuse", Color=shaded.outputs[0], Roughness=0.37, Normal=rough.outputs["Normal"]
    )

    # Sight lines close to the sun pick up forward-scattered gold. Beneath
    # the inversion the dusty path grows optically thicker. Keep the air out
    # of indirect lighting, where it would otherwise fill rock crevices.
    angle = connect(
        tree,
        "VectorMath",
        **{
            "0": geo["Incoming"],
            "1": (-0.00872, -0.99854, -0.05334),
        },
    )
    angle.operation = "DISTANCE"
    halo = op(tree, "EXPONENT", mul(angle.outputs["Value"], -31), 0)
    low = remap(z, -142, 124, 1, 0)
    # Integrate sunlight and cool air along each viewing ray. March
    # from the ridge to the lens. Each cloud bank absorbs a fraction of
    # the light from all the banks behind it and adds its own scatter.
    view = connect(tree, "CameraData").outputs["View Distance"]
    air_mass = op(tree, "POWER", mul(view, 1 / 5300), 2.43)
    sun = remap(view, 3300, 5430, 0.24, 1.2)
    tint = mix(SKYLIGHT, DUST, add(mul(sun, halo), mul(low, 0.17)))
    opacity = add(0.082, mul(halo, 0.32))
    opacity = add(opacity, mul(remap(view, 4070, 5400, 0, 1), mul(0.25, low)))
    coeff = op(tree, "EXPONENT", mul(mul(air_mass, opacity), -1), 0)
    color = tint
    weight = op(tree, "SUBTRACT", 1, coeff)
    if depth >= 3120:
        # Displaced banks follow different tributaries. Model thinner,
        # warmer edges and a heavier blue-gray core in their own shade.
        for distance, base, spread, density in [
            (4740, -64, 454, 0.7),
            (4180, -33, 387, 0.49),
            (3840, -96, 370, 0.33),
            (3480, -108, 365, 0.21),
            (3020, -185, 301, 0.09),
        ]:
            scale = connect(tree, "VectorMath", **{"0": geo["Incoming"], "1": (-distance,) * 3})
            scale.operation = "MULTIPLY"
            ray = scale.outputs[0]
            height = connect(tree, "SeparateXYZ", Vector=ray).outputs["Z"]
            space = connect(tree, "Mapping", Vector=ray, Scale=(1.14, 1, 1.27))
            cloud = noise(space.outputs[0], 273, 7, 0.66)
            curls = noise(ray, 79, 5, 0.64)
            crest = noise(ray, 842, 4, 0.58)
            delta = add(mul(add(cloud, -0.48), spread), mul(add(curls, -0.48), 92))
            top = add(delta, add(base, mul(add(crest, -0.49), 490)))
            below = op(tree, "SUBTRACT", top, height)
            margin = remap(below, -133, 107, 0, 1)
            thickness = mul(margin, remap(view, distance - 210, distance + 175, 0, density))
            alpha = mul(remap(add(curls, mul(cloud, 1.16)), 0.65, 1.49, 0.26, 1), thickness)
            edge = remap(below, -10, 168, 1, 0.22)
            hue = add(
                0.071, mul(mul(edge, remap(cloud, 0.24, 0.74, 0.26, 1)), 0.40 if distance > 3800 else 0.01)
            )
            vapor = mix((0.065, 0.077, 0.114, 1), (0.976, 0.302, 0.079, 1), hue)
            keep = op(tree, "SUBTRACT", 1, alpha)
            weight = add(alpha, mul(keep, weight))
            fraction = op(tree, "DIVIDE", alpha, op(tree, "MAXIMUM", weight, 0.0001))
            color = mix(color, vapor, fraction)
    air = connect(tree, "Emission", Color=color)
    camera = connect(tree, "LightPath").outputs["Is Camera Ray"]
    veil = mul(camera, weight)
    final = connect(tree, "MixShader", **{"0": veil, "1": surface.outputs[0], "2": air.outputs[0]})
    connect(tree, "OutputMaterial", Surface=final.outputs[0])

    # Leave the saved material legible in Blender's shader editor.
    columns = {}
    rows = {}
    for node in tree.nodes:
        col = 1 + max(
            (columns[link.from_node] for socket in node.inputs for link in socket.links), default=-1
        )
        columns[node] = col
        node.location = ((col - 9) * 225, rows.get(col, 0))
        rows[col] = node.location.y - (520 if node.type in {"MAPPING", "TEX_NOISE"} else 370)
    return mat
