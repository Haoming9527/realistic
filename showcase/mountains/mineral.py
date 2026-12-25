"""Iron-rich rock, eroded scree and atmospheric scattering."""

import bpy

import stone
import surfaces

# Linear reflectances. Let the western light supply most of the orange.
SKYLIGHT = (0.069, 0.115, 0.196, 1)
DUST = (1.74, 0.688, 0.173, 1)


def rock(connect, op, depth, maps):
    """Build the ridge material. Depth is the distance to the crest in metres."""
    mat = bpy.data.materials.new(f"Sandstone and scree · {depth:g} m")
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
            tree,
            "TexNoise",
            Vector=coord,
            Scale=1 / wavelength,
            Detail=detail,
            Roughness=roughness,
        ).outputs["Fac"]

    geo = connect(tree, "NewGeometry").outputs
    pos = geo["Position"]
    z = connect(tree, "SeparateXYZ", Vector=pos).outputs["Z"]
    normal = connect(tree, "SeparateXYZ", Vector=geo["Normal"]).outputs
    spur = connect(tree, "Attribute")
    spur.attribute_name = "Exposed rock"
    weathering = spur.outputs["Fac"]

    # Eroded rock carries the close-scale contrast of an actual exposed
    # rock wall. Use a second, independently sampled survey for fallen stone.
    block = stone.geology(tree, connect, maps[0], pos, 710, (-0.13, 0.32, 0.05))
    facets = stone.geology(tree, connect, maps[0], pos, 204.8, (0.18, -0.13, 0.37))
    debris = stone.geology(tree, connect, maps[1], pos, 369, (-0.32, -0.54, 0.03))
    deposit = connect(tree, "Attribute")
    deposit.attribute_name = "Scree"
    flat = remap(normal["Z"], 0.70, 0.96)
    sediment = mul(deposit.outputs["Fac"], flat)
    fractured = remap(noise(pos, 126, 3), 0.27, 0.73, 0.29, 0.89)
    bed = add(mul(op(tree, "SUBTRACT", 1, fractured), block), mul(fractured, facets))
    if depth >= 5300:
        bed = add(mul(0.56, bed), 0.22)
    field = add(bed, mul(sediment, op(tree, "SUBTRACT", debris, bed)))
    # Dolomite breaks along bedding. Oxidation varies between beds. Fine
    # material settles on the low-angle upper surfaces of projecting slabs.
    tilt = {1830: 0.61, 3120: -0.23, 3750: -0.37, 4260: 0.31, 4400: 0.48, 5300: -0.28}
    dip = tilt.get(depth, -0.17)
    axis = connect(tree, "Mapping", Vector=pos, Rotation=(0.17, dip, -0.14))
    layer = connect(tree, "Mapping", Vector=axis.outputs[0], Scale=(0.63, 0.81, 2.9))
    tone = noise(layer.outputs[0], 36, 5.5, 0.63)
    dark = (0.015, 0.013, 0.014, 1)
    pale = (0.346, 0.212, 0.137, 1)
    if depth < 4500:
        dark = (0.009, 0.007, 0.006, 1)
        pale = (0.115, 0.098, 0.088, 1)
    value = add(mul(0.65, field), mul(0.35, tone))
    joints = connect(tree, "Attribute")
    joints.attribute_name = "Bed joints"
    value = add(mul(0.84, value), mul(0.16, remap(joints.outputs["Fac"], 0.04, 0.96)))
    # Coherent warm iron-rich beds alternate with cooler limestone,
    # with stronger fine chips in the two nearest outcrops.
    if depth >= 5300:
        beds = noise(layer.outputs[0], 590, 4.9, 0.62)
        value = add(mul(0.72, value), mul(0.28, remap(beds, 0.23, 0.74)))
    weather = op(tree, "POWER", remap(value, 0.24, 0.76), 1.7)
    base = mix(dark, pale, weather)
    sand = mix((0.056, 0.044, 0.039, 1), (0.31, 0.261, 0.22, 1), debris)
    if depth < 4500:
        # Cements darken on exposed steep faces. Crushed, dry
        # limestone brightens sheltered, nearly level ledges.
        dry = remap(normal["Z"], 0.1, 0.82, 0.42, 1)
        base = mix(dark, base, dry)
        sediment = mul(deposit.outputs["Fac"], remap(normal["Z"], 0.66, 0.9))
    albedo = mix(base, sand, mul(0.34 if depth < 4500 else 0.80, sediment))
    # Discontinuous mineral seams follow the dip of this outcrop.
    if depth <= 5300:
        vein = noise(layer.outputs[0], 16, 5, 0.64)
        rock = remap(add(vein, mul(0.31, facets)), 0.565, 0.747)
        bright = mix((0.09, 0.067, 0.052, 1), (0.52, 0.431, 0.347, 1), facets)
        albedo = mix(albedo, bright, mul(0.06 if depth < 4500 else 0.18, rock))
    if depth in (1830, 3120):
        fresh = connect(tree, "Attribute")
        fresh.attribute_name = "Fracture"
        broken = mix((0.029, 0.023, 0.018, 1), (0.25, 0.20, 0.15, 1), facets)
        albedo = mix(albedo, broken, fresh.outputs["Fac"])
    if depth == 5300:
        # Pale, freshly exposed stone accumulates in the low-angle
        # stream beds below the shadowed wall. Accentuate the contrast
        # between these ledges and steeper, oxidized limestone.
        fresh = remap(mul(sediment, facets), 0.32, 0.72)
        albedo = mix(albedo, (0.55, 0.51, 0.48, 1), mul(0.8, fresh))
        open_face = remap(normal["X"], -0.58, 0.47, 1, 0.5)
        exposed = mix((0.49, 0.156, 0.055, 1), (0.989, 0.435, 0.170, 1), block)
        glint = mul(open_face, remap(weathering, 0.09, 0.73))
        shelter = remap(noise(layer.outputs[0], 41, 3), 0.30, 0.53, 0.11, 1)
        albedo = mix(albedo, exposed, mul(glint, shelter))
    # Thin water films persist in shaded cracks. Dry broken rock
    # returns a broader sky reflection with fewer grazing highlights.
    damp = mul(remap(tone, 0.37, 0.67), remap(normal["Z"], 0.92, 0.05))
    moisture = mul(damp, remap(z, 150, -147, 0.13, 1))
    rough = add(remap(block, 0.13, 0.93, 0.89, 0.60), mul(-0.29, moisture))
    # The last pockets of wind-packed frost persist on protected,
    # upward-facing shelves, leaving the exposed skyline bare.
    snow = connect(tree, "Attribute")
    snow.attribute_name = "Shelf"
    pocket = mul(snow.outputs["Fac"], remap(normal["Z"], -0.12, 0.62))
    frost = remap(add(pocket, mul(0.16, facets)), 0.46, 0.78)
    # Weathered deposits carry windblown silt near the edge.
    silt = mix((0.087, 0.076, 0.068, 1), (0.146, 0.133, 0.112, 1), facets)
    albedo = mix(albedo, silt, frost)
    powder = connect(tree, "Attribute")
    powder.attribute_name = "Fresh snow"
    rim = mul(powder.outputs["Fac"], remap(normal["Z"], -0.26, 0.47, 0.13, 1))
    fresh = remap(add(rim, mul(facets, 0.22)), 0.34, 0.79)
    crust = mix((0.44, 0.47, 0.50, 1), (0.79, 0.82, 0.85, 1), block)
    retention = 0.28 if depth > 5300 else (0.15 if depth == 5300 else 0.0)
    if depth > 5300:
        # Abraded spines split the higher snowfields into strips.
        run = connect(
            tree,
            "Mapping",
            Vector=pos,
            Rotation=(0.16, -0.25, 0.24),
            Scale=(2.3, 0.87, 0.46),
        )
        pack = remap(noise(run.outputs[0], 74, 4), 0.33, 0.55, 0.05, 1.0)
        fresh = mul(fresh, pack)
    albedo = mix(albedo, crust, mul(fresh, retention))
    if depth == 5300:
        # Powdered calcite on the sunward limestone scatters the
        # bright sky over a broad solid angle.
        rough = remap(block, 0.07, 0.93, 0.98, 0.84)
    if depth < 4500:
        # Pointiness follows the surrounding mesh, so a tilted triangle
        # on a flat bank catches less grazing light than a convex lip.
        ledge = remap(geo["Pointiness"], 0.505, 0.564)
        facing = connect(
            tree, "VectorMath", **{"0": geo["Normal"], "1": geo["Incoming"]}
        )
        facing.operation = "DOT_PRODUCT"
        grazing = remap(facing.outputs["Value"], 0.21, 0.025)
        dusted = mul(grazing, remap(ledge, 0, 1, 0.68, 0.04))
        if depth == 4400:
            dusted = add(0.59, mul(0.41, dusted))
        stone_face = connect(
            tree,
            "BsdfPrincipled",
            **{
                "Base Color": albedo,
                "Roughness": remap(block, 0.1, 0.9, 0.84, 0.68),
                "Specular IOR Level": 0.24,
                "IOR": 1.48,
            },
        )
        # A chalk film scatters the glint while retaining the rock's
        # diffuse colour. Leave front-facing facets and ledges intact.
        chalk = connect(tree, "BsdfDiffuse", Color=albedo, Roughness=0.43)
        surface = connect(
            tree,
            "MixShader",
            **{
                "0": dusted,
                "1": stone_face.outputs[0],
                "2": chalk.outputs[0],
            },
        )
    else:
        surface = connect(
            tree,
            "BsdfPrincipled",
            **{
                "Base Color": albedo,
                "Roughness": rough,
                "IOR": 1.49,
                "Specular IOR Level": 0.08,
            },
        )
        surfaces.relief(mat, surface, field, depth=0.049, strength=0.13)
    # Incoming points back to the lens. Compare it to the reversed solar
    # direction to get the chord length, including directly over the disk.
    angle = connect(
        tree,
        "VectorMath",
        **{
            "0": geo["Incoming"],
            "1": (-0.00872, -0.99854, -0.05334),
        },
    )
    angle.operation = "DISTANCE"
    chord = angle.outputs["Value"]
    chord2 = mul(chord, chord)

    # Peak-normalized Henyey-Greenstein lobes for dust and finer aerosol.
    def lobe(g):
        return op(tree, "POWER", add(1, mul(chord2, g / (1 - g) ** 2)), -1.5)

    halo = add(mul(1.04, lobe(0.983)), mul(0.52, lobe(0.928)))
    view = connect(tree, "CameraData").outputs["View Distance"]
    # The haze grows denser into the basin, then thickens again beyond
    # the pass. Integrate each linear density ramp along the ray. Sample
    # its vertical exponential at the ramp's density-weighted midpoint.
    path = mul(view, 1 / 5300)
    far = op(tree, "MAXIMUM", add(path, -0.90), 0)
    height = op(tree, "EXPONENT", mul(z, -2 / (3 * 540)), 0)
    dust = add(mul(0.219, mul(path, path)), mul(1.21, mul(far, far)))
    # Fine suspended droplets above the inversion catch the warm sky
    # across the basin. Integrate the layer only out to the rock.
    inversion = mul(remap(view, 3870, 4760), remap(z, 191, -85))
    dust = add(dust, mul(0.086, inversion))
    tau = add(mul(0.007, path), mul(height, dust))
    weight = op(tree, "SUBTRACT", 1, op(tree, "EXPONENT", mul(-1, tau), 0))
    # Atmospheric scattering is integrated to the surface independently
    # of the illumination of the last few metres inside individual cracks.
    color = mix(SKYLIGHT, DUST, mul(halo, remap(view, 2400, 6900, 0.24, 1.0)))
    color = mix(color, (0.61, 0.251, 0.108, 1), mul(0.168, inversion))
    air = connect(tree, "Emission", Color=color)
    camera = connect(tree, "LightPath").outputs["Is Camera Ray"]
    veil = mul(camera, weight)
    final = connect(
        tree, "MixShader", **{"0": veil, "1": surface.outputs[0], "2": air.outputs[0]}
    )
    connect(tree, "OutputMaterial", Surface=final.outputs[0])

    # Leave the saved material legible in Blender's shader editor.
    columns = {}
    rows = {}

    def column(node):
        if node not in columns:
            sources = (
                column(link.from_node)
                for socket in node.inputs
                for link in socket.links
            )
            columns[node] = 1 + max(sources, default=-1)
        return columns[node]

    for node in tree.nodes:
        col = column(node)
        node.location = ((col - 9) * 225, rows.get(col, 0))
        rows[col] = node.location.y - (
            520 if node.type in {"MAPPING", "TEX_NOISE"} else 370
        )
    return mat


def cloud(scene, connect, op):
    """A single valley inversion. All scattering and occlusion run in Cycles."""
    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 3560, 140))
    bank = bpy.context.object
    bank.name = "Valley cloud"
    bank.scale = (1860, 2310, 980)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bank.display_type = "WIRE"
    mat = bpy.data.materials.new("Inversion · water droplets")
    bank.data.materials.append(mat)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()

    def add(a, b):
        return op(tree, "ADD", a, b)

    def mul(a, b):
        return op(tree, "MULTIPLY", a, b)

    def ramp(a, lo, hi):
        node = connect(tree, "MapRange", Value=a, **{"From Min": lo, "From Max": hi})
        node.interpolation_type = "SMOOTHSTEP"
        return node.outputs[0]

    pos = connect(tree, "NewGeometry").outputs["Position"]
    x, y, z = connect(tree, "SeparateXYZ", Vector=pos).outputs
    coord = connect(
        tree,
        "Mapping",
        Vector=pos,
        Rotation=(0.03, -0.12, 0.36),
        Scale=(0.82, 0.89, 1.51),
    ).outputs[0]

    def plume(size, octaves):
        n = connect(
            tree,
            "TexNoise",
            Vector=coord,
            Scale=1 / size,
            Detail=octaves,
            Roughness=0.62,
        )
        return add(n.outputs["Fac"], -0.5)

    # Rising banks in the lee of the cliffs. The drier air on the near
    # side of the pass clears below the elbows of the foreground rock.
    shear = add(mul(plume(272, 3), 174), mul(plume(110, 4), 117))
    drift = mul(plume(37, 5), 41)
    height = add(-253, mul(112, ramp(y, 3280, 4560)))
    height = add(height, mul(-49, ramp(x, -324, -23)))
    height = add(height, mul(55, ramp(x, 18, 180)))
    height = add(height, mul(-83, ramp(x, 192, 377)))
    height = add(height, mul(49, ramp(x, -210, -404)))
    height = add(height, mul(65, ramp(y, 4500, 4870)))
    bank_top = add(add(height, shear), drift)
    above = op(tree, "SUBTRACT", bank_top, z)
    # Thinning air at the edge of the basin leaves the projecting
    # buttresses dry. An eddy carries one tongue over the western spur.
    front = add(3450, mul(159, ramp(x, -201, 12)))
    front = add(front, mul(604, ramp(x, 80, 288)))
    front = add(front, mul(410, plume(470, 5)))
    mass = mul(ramp(above, 2, 21), ramp(op(tree, "SUBTRACT", y, front), -127, 96))
    # Thermals draw scraps of thinner cloud upward from the left.
    # A nearby layer trails the updraft through the western gap.
    lower = add(add(-201, mul(108, ramp(x, -216, -353))), mul(103, plume(147, 6)))
    wisp = ramp(op(tree, "SUBTRACT", lower, z), 0, 28)
    wisp = mul(wisp, mul(ramp(y, 3200, 3410), ramp(y, 3870, 3650)))
    wisp = mul(wisp, ramp(x, -70, -208))
    mass = add(mul(mass, ramp(plume(224, 4), -0.25, -0.021)), mul(0.41, wisp))
    moisture = ramp(add(shear, drift), -73, 106)
    density = mul(mass, add(0.002, mul(0.065, moisture)))
    # Low, dry air descends from the near saddle. A thinner layer
    # in the middle leaves space between the cloud fronts.
    lapse = ramp(add(mul(plume(383, 4), 2.73), mul(plume(96, 4), 0.84)), -0.36, 0.35)
    density = mul(density, add(0.26, mul(1.33, lapse)))
    # Only the lower basin can sustain condensed water.
    ceiling = add(25, mul(8, ramp(x, -227, -421)))
    density = mul(density, ramp(op(tree, "SUBTRACT", ceiling, z), 0, 54))
    droplets = connect(
        tree,
        "VolumeScatter",
        Density=density,
        Color=(0.956, 0.984, 0.998, 1),
        Anisotropy=0.21,
    )
    connect(tree, "OutputMaterial", Volume=droplets.outputs[0])
    scene.cycles.volume_bounces = 3
    scene.cycles.volume_max_steps = 380
    scene.cycles.volume_step_rate = 2.45
