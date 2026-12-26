"""Iron-rich rock, eroded scree and atmospheric scattering."""

import bpy
import stone
import surfaces

# Linear reflectances. Let the western light supply most of the orange.
SKYLIGHT = (0.043, 0.086, 0.159, 1)
DUST = (1.66, 0.567, 0.14, 1)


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
        bed = add(mul(0.56, bed), 0.22) if depth > 5300 else add(mul(0.84, bed), 0.08)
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
        pale = (0.254, 0.195, 0.161, 1)
    value = add(mul(0.65, field), mul(0.35, tone))
    if depth < 4500:
        # Adjacent fractured pieces share a bed. Reserve the grain of the
        # fine aggregate for shelves where it can collect.
        strata = noise(layer.outputs[0], 144, 2.8, 0.54)
        value = add(mul(0.59, value), mul(0.41, strata))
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
        dry = remap(normal["Z"], 0.1, 0.82, 0.58, 1)
        base = mix(dark, base, dry)
        sediment = mul(deposit.outputs["Fac"], remap(normal["Z"], 0.51, 0.85))
    albedo = mix(base, sand, mul(0.28 if depth < 4500 else 0.80, sediment))
    # Discontinuous mineral seams follow the dip of this outcrop.
    if depth <= 5300 or depth == 7650:
        vein = noise(layer.outputs[0], 16, 5, 0.64)
        rock = remap(add(vein, mul(0.31, facets)), 0.565, 0.747)
        bright = mix((0.09, 0.067, 0.052, 1), (0.52, 0.431, 0.347, 1), facets)
        vein_weight = {5300: 0.18, 7650: 0.08}.get(depth, 0.048)
        albedo = mix(albedo, bright, mul(vein_weight, rock))
    if depth in (1830, 3120, 3750):
        fresh = connect(tree, "Attribute")
        fresh.attribute_name = "Fracture"
        # The parent bed crosses detached blocks in world coordinates.
        # Chips on newly split faces expose the coarser calcite fabric.
        # Narrow iron-filled joints recede into fractured limestone.
        chipped = fresh.outputs["Fac"]
        splits = stone.geology(tree, connect, maps[0], pos, 412, (0.44, dip, -0.18))
        worn = remap(add(mul(0.69, splits), mul(0.31, facets)), 0.22, 0.77)
        layer_gap = op(
            tree, "ABSOLUTE", add(noise(layer.outputs[0], 10.3, 2.6, 0.51), -0.485), 0.0
        )
        fissure = mul(
            remap(layer_gap, 0.042, 0.004), remap(splits, 0.65, 0.24, 0.16, 0.98)
        )
        mineral = remap(add(mul(0.67, worn), mul(0.33, tone)), 0.24, 0.74)
        raw = mix((0.011, 0.010, 0.01, 1), (0.162, 0.132, 0.111, 1), mineral)
        broken = mix(raw, (0.008, 0.006, 0.007, 1), mul(0.82, fissure))
        albedo = mix(albedo, broken, add(0.13, mul(0.55, chipped)))
        # Keep the old bed's finer relief in the background and allow
        # centimetre-scale shelling on the newly exposed faces.
        pits = add(mul(0.79, worn), mul(-0.58, fissure))
        field = add(mul(0.21, field), mul(add(0.18, mul(0.82, chipped)), pits))
    if depth == 5300:
        # Pale, freshly exposed stone accumulates in the low-angle
        # stream beds below the shadowed wall. Accentuate the contrast
        # between these ledges and steeper, oxidized limestone.
        # Only open terraces dry quickly. Stone dust in a sheltered
        # recess stays wet and does not form a bright rim on every ledge.
        shelter = connect(tree, "Attribute")
        shelter.attribute_name = "Sky exposure"
        dries = remap(shelter.outputs["Fac"], 0.57, 0.86, 0.12, 1.0)
        fresh = remap(mul(sediment, facets), 0.32, 0.72)
        fresh = mul(fresh, dries)
        albedo = mix(albedo, (0.55, 0.51, 0.48, 1), mul(0.56, fresh))
        open_face = remap(normal["X"], -0.58, 0.47, 1, 0.29)
        # The pale calcite is exposed where dry wind reaches the wall.
        # Sheltered slots keep their darker rind. Cycles traces the
        # actual warm light through the western col independently.
        exposed = mix((0.271, 0.220, 0.172, 1), (0.592, 0.496, 0.408, 1), block)
        glint = mul(open_face, remap(weathering, 0.063, 0.651))
        shelter = remap(noise(layer.outputs[0], 41, 3), 0.33, 0.51, 0.15, 1)
        wind = connect(tree, "Attribute")
        wind.attribute_name = "Wind scour"
        abrasion = remap(wind.outputs["Fac"], 0.018, 0.36, 0.195, 1.0)
        face = mul(remap(glint, 0.0, 0.649), shelter)
        # Smooth vertex normals can turn the pale windward material
        # around the edge of a sharp rib. Check the underlying facet too.
        bearing = connect(
            tree,
            "VectorMath",
            **{"0": geo["True Normal"], "1": (-0.992404, -0.086824, 0.087156)},
        )
        bearing.operation = "DOT_PRODUCT"
        # Abrasion persists after the wind shifts. Only the exposed
        # part of the calcite follows today's prevailing wind.
        strike = remap(bearing.outputs["Value"], -0.07, 0.26, 0.68, 1.0)
        dry_lip = mul(mul(face, abrasion), strike)
        albedo = mix(albedo, exposed, dry_lip)
    if depth in (1830, 3120, 3750, 4260, 4400):
        # The loose, crushed face of fresh rock is paler than its
        # iron-stained skin. A protected talus fan weathers more slowly.
        powder = mix((0.088, 0.070, 0.061, 1), (0.35, 0.31, 0.27, 1), debris)
        meal = mul(
            remap(deposit.outputs["Fac"], 0.32, 0.78), remap(normal["Z"], 0.15, 0.71)
        )
        albedo = mix(albedo, powder, mul(0.64, meal))
    if depth in (1830, 3120, 3750):
        # Vary the spacing of the beds with the parent formation. The
        # same cracks control recess, mineral stain and small-scale relief.
        # A finer set of joints crosses these seams at a different dip.
        primary = stone.cleavage(tree, connect, maps[2], pos, 46.1, (0.11, dip, -0.29))
        secondary = stone.cleavage(
            tree, connect, maps[2], pos, 20.0, (-0.21, dip + 0.28, 0.19)
        )
        split = remap(tone, 0.38, 0.62, 0.16, 0.76)

        def combine(a, b):
            return add(a, mul(split, op(tree, "SUBTRACT", b, a)))

        cavity, shell, chalk = (combine(a, b) for a, b in zip(primary, secondary))
        # Fine deposits fill the deepest cracks first. Exposed recesses
        # retain water, while fractured calcite weathers to a pale gray.
        clean = remap(sediment, 0.1, 0.8, 1.0, 0.22)
        pocket = remap(cavity, 0.77, 0.989, 1.0, 0.0)
        pigment = add(remap(chalk, 0.33, 0.65, 0.34, 1.33), mul(-0.49, pocket))
        mottled = connect(
            tree,
            "MixRGB",
            Fac=clean,
            **{"1": albedo, "2": remap(pigment, 0.10, 1.34, 0.20, 1.34)},
        )
        mottled.blend_type = "MULTIPLY"
        albedo = mottled.outputs[0]
        relief = add(mul(0.95, shell), mul(-0.36, pocket))
        field = add(mul(0.58, field), mul(clean, relief))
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
    retention = 0.70 if depth > 5300 else 0.0
    if depth == 7650:
        # Melt seeping out of the uphill snow darkens the stone directly
        # beneath the bank. The shape and thickness come from the mesh.
        seep = connect(tree, "Attribute")
        seep.attribute_name = "contact"
        # Melt travels in connected fissures. The open lip dries
        # unevenly and the sheltered side remains darker.
        wet_edge = mul(
            seep.outputs["Fac"],
            remap(add(mul(0.62, facets), mul(0.38, tone)), 0.34, 0.59, 0.84, 0.04),
        )
        soaked = mix((0.017, 0.014, 0.013, 1), (0.071, 0.059, 0.052, 1), facets)
        albedo = mix(albedo, soaked, mul(0.46, wet_edge))
        rough = add(rough, mul(-0.28, wet_edge))
        # Cirque deposits are measured above the rock. The surface has
        # its own wind crust, so neither the rock's bump map nor its
        # bedding continues across a snow-filled gully.
        run = connect(
            tree,
            "Mapping",
            Vector=pos,
            Rotation=(0.34, -0.45, -0.20),
            Scale=(0.73, 0.87, 2.7),
        )
        drift = noise(run.outputs[0], 43, 4.5)
        grain = noise(pos, 6.7, 2.6)
        chips = add(mul(0.66, drift), mul(0.34, grain))
        fresh = remap(powder.outputs["Fac"], 0.25, 0.66)
        sky = connect(tree, "Attribute")
        sky.attribute_name = "Sky exposure"
        clean = remap(sky.outputs["Fac"], 0.62, 0.93, 0.28, 1.0)
        lip = remap(powder.outputs["Fac"], 0.24, 0.85, 0.56, 1.0)
        ice = mix((0.132, 0.155, 0.188, 1), (0.343, 0.386, 0.427, 1), drift)
        blown = mix(
            (0.43, 0.46, 0.48, 1), (0.80, 0.83, 0.86, 1), remap(chips, 0.28, 0.71)
        )
        crust = mix(ice, blown, mul(clean, lip))
        # Snow surviving in a recess compacts into older, bluer ice. The
        # aperture is measured above the new snow surface, so this follows
        # melt channels and wind lips as well as the edge of an outcrop.
        shelter = connect(tree, "Attribute")
        shelter.attribute_name = "Snow shelter"
        # Only the coldest hollows retain old ice. A narrow cast shadow
        # follows the sunward side of the rock independently of this mask.
        pocket_ice = mul(
            remap(shelter.outputs["Fac"], 0.066, 0.41, 0.0, 0.65),
            remap(chips, 0.33, 0.61, 0.98, 0.33),
        )
        # Flow cuts through the high-albedo snowpack. Where it has
        # uncovered hard old ice the surface darkens and smooths. Keep
        # this independent of rock shadows that move with the key light.
        channel = connect(tree, "Attribute")
        channel.attribute_name = "Scoured ice"
        exposed = mul(channel.outputs["Fac"], remap(grain, 0.26, 0.68, 0.95, 0.68))
        pocket_ice = op(tree, "MAXIMUM", pocket_ice, exposed)
        blue_ice = mix((0.060, 0.097, 0.177, 1), (0.195, 0.254, 0.345, 1), drift)
        crust = mix(crust, blue_ice, pocket_ice)
        retention = 1.0
        # Ridges between melt channels have coarser wind crust. In
        # exposed ice the microrelief gives way to the cut in the mesh.
        crust_relief = mul(add(0.65, mul(-0.51, exposed)), add(chips, -0.50))
        field = add(
            field, mul(fresh, op(tree, "SUBTRACT", add(0.5, crust_relief), field))
        )
        frost_roughness = remap(chips, 0.24, 0.82, 0.48, 0.86)
        frost_roughness = add(frost_roughness, mul(-0.32, pocket_ice))
        rough = add(rough, mul(fresh, op(tree, "SUBTRACT", frost_roughness, rough)))
    elif depth > 5300:
        # Abraded spines split the higher snowfields into strips.
        run = connect(
            tree,
            "Mapping",
            Vector=pos,
            Rotation=(0.16, -0.25, 0.24),
            Scale=(2.3, 0.87, 0.46),
        )
        # Wind scours exposed packs. Old, sheltered ice is denser than
        # the fresh cap and incorporates dust that falls from the ribs.
        pack = remap(noise(run.outputs[0], 74, 4), 0.28, 0.51, 0.45, 1.0)
        fresh = mul(fresh, pack)
        sky = connect(tree, "Attribute")
        sky.attribute_name = "Sky exposure"
        clean = remap(sky.outputs["Fac"], 0.55, 0.935, 0.09, 1.0)
        lip = remap(powder.outputs["Fac"], 0.43, 0.92, 0.26, 1.0)
        # Beds of clean frost grade into darker weathered firn below
        # a drop. Retain some exposed rock where the cover runs thin.
        ice = mix((0.158, 0.18, 0.194, 1), (0.387, 0.433, 0.472, 1), debris)
        crust = mix(ice, crust, mul(clean, lip))
        retention = 0.84
        rough = add(rough, mul(-0.21, mul(fresh, remap(clean, 0.17, 0.76, 1.0, 0.0))))
    albedo = mix(albedo, crust, mul(fresh, retention))
    if depth == 5300:
        # Scoured channels expose fresh, damp stone. Discontinuous
        # deposits collect below, on the shelves that catch the debris.
        outcrop = connect(tree, "Attribute")
        outcrop.attribute_name = "Limestone bed"
        terrace = mul(outcrop.outputs["Fac"], dries)
        terrace = mul(terrace, remap(normal["Z"], -0.1, 0.55, 0.35, 1.0))
        terrace = mul(terrace, remap(field, 0.32, 0.59, 0.18, 1.0))
        carbonate = mix((0.14, 0.114, 0.099, 1), (0.51, 0.448, 0.408, 1), block)
        albedo = mix(albedo, carbonate, remap(terrace, 0.054, 0.45, 0.0, 0.56))
        river = connect(tree, "Attribute")
        river.attribute_name = "Runoff"
        wash = mul(river.outputs["Fac"], remap(field, 0.19, 0.83, 1.0, 0.63))
        dampbed = mix((0.029, 0.028, 0.027, 1), (0.116, 0.103, 0.084, 1), facets)
        fan = connect(tree, "Attribute")
        fan.attribute_name = "Deposited stone"
        mantle = mul(fan.outputs["Fac"], remap(normal["Z"], 0.28, 0.82))
        # At five kilometres a single pixel spans many loose grains.
        # Sheltered aprons show the broader bands of the source bed,
        # while the cracks in the exposed rock retain their contrast.
        fines = op(tree, "MAXIMUM", mantle, sediment)
        fines = mul(remap(fines, 0.08, 0.59), op(tree, "SUBTRACT", 1.0, dry_lip))
        bedding = noise(layer.outputs[0], 180, 2.3, 0.45)
        aggregate = mix((0.055, 0.043, 0.036, 1), (0.224, 0.175, 0.137, 1), bedding)
        albedo = mix(albedo, aggregate, mul(0.52, fines))
        field = add(field, mul(mul(0.56, fines), op(tree, "SUBTRACT", bedding, field)))
        debris = add(
            debris, mul(mul(0.70, fines), op(tree, "SUBTRACT", bedding, debris))
        )
        limestone = mix((0.098, 0.083, 0.071, 1), (0.49, 0.443, 0.408, 1), debris)
        albedo = mix(albedo, limestone, mul(0.84, mul(mantle, dries)))
        albedo = mix(albedo, dampbed, mul(0.69, wash))
        # Moisture persists in the sheltered end of a cleft. The damp
        # calcite shows more contrast in the broken grains of the wall.
        trapped = mul(op(tree, "SUBTRACT", 1.0, dries), remap(z, 112.0, 48.0))
        sheltered = mix((0.032, 0.025, 0.022, 1), (0.168, 0.143, 0.125, 1), facets)
        albedo = mix(albedo, sheltered, mul(0.53, trapped))
        # Powdered calcite on the sunward limestone scatters the
        # bright sky over a broad solid angle.
        rough = add(remap(block, 0.07, 0.93, 0.98, 0.84), mul(-0.39, wash))
        rough = add(
            rough,
            mul(
                dry_lip,
                op(tree, "SUBTRACT", remap(facets, 0.19, 0.85, 0.68, 0.84), rough),
            ),
        )
        # A narrow wet contact stays visible at the downslope edge of
        # thawing snow, including the exposed ends of nearby rubble.
        seep = connect(tree, "Attribute")
        seep.attribute_name = "contact"
        # Melt travels in connected fissures. The open lip dries
        # unevenly and the sheltered side remains darker.
        wet_edge = mul(
            seep.outputs["Fac"],
            remap(add(mul(0.62, facets), mul(0.38, tone)), 0.34, 0.59, 0.84, 0.04),
        )
        soaked = mix((0.012, 0.010, 0.009, 1), (0.049, 0.041, 0.035, 1), facets)
        albedo = mix(albedo, soaked, mul(0.52, wet_edge))
        rough = add(rough, mul(-0.22, wet_edge))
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
        surface_roughness = remap(block, 0.1, 0.9, 0.89, 0.76)
        if depth == 3750:
            # Water follows the underside of a projecting bed before
            # dripping from its lip. The long faces above dry first.
            underside = remap(normal["Z"], -0.02, -0.46)
            retained = mul(underside, remap(damp, 0.12, 0.78, 0.26, 1.0))
            wet = connect(
                tree,
                "MixRGB",
                Fac=retained,
                **{"1": albedo, "2": (0.58, 0.59, 0.63, 1)},
            )
            wet.blend_type = "MULTIPLY"
            albedo = wet.outputs[0]
            surface_roughness = add(surface_roughness, mul(-0.30, retained))
        stone_face = connect(
            tree,
            "BsdfPrincipled",
            **{
                "Base Color": albedo,
                "Roughness": surface_roughness,
                "Specular IOR Level": 0.14,
                "IOR": 1.46,
            },
        )
        if depth == 3750:
            # At this distance the fractures set the shape. Only the
            # larger shell fractures can still turn the reflected sky.
            surfaces.relief(mat, stone_face, field, depth=0.23, strength=0.54)
        elif depth in (1830, 3120):
            surfaces.relief(mat, stone_face, field, depth=0.31, strength=0.62)
        else:
            surfaces.relief(mat, stone_face, field, depth=0.051, strength=0.118)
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

    # Aerosol in the mountain shadow scatters diffuse skylight. Only
    # the directly sunlit fraction of the column sees the solar disc.
    fraction = connect(tree, "Attribute")
    fraction.attribute_name = "Sunlit path"
    lit = fraction.outputs["Fac"]
    halo = add(
        mul(mul(1.23, lit), lobe(0.98)), mul(add(0.22, mul(0.41, lit)), lobe(0.949))
    )
    view = connect(tree, "CameraData").outputs["View Distance"]
    # The haze grows denser into the basin, then thickens again beyond
    # the pass. Integrate each linear density ramp along the ray. Sample
    # its vertical exponential at the ramp's density-weighted midpoint.
    path = mul(view, 1 / 5300)
    far = op(tree, "MAXIMUM", add(path, -0.90), 0)
    height = op(tree, "EXPONENT", mul(z, -2 / (3 * 540)), 0)
    # The distant peaks rise above the inversion. The air becomes
    # clearer at the head of the cirques than at the foot of the walls.
    # A higher suspended layer hangs over the eastern cirque. Limit
    # it to the air beyond the main pass to keep the nearer face clear.
    layer = remap(z, 50, 355, 1.0, 0.68 if depth == 7650 else 0.43)
    density = 1.70 if depth == 7650 else 1.21
    dust = add(mul(0.145, mul(path, path)), mul(mul(density, layer), mul(far, far)))
    # Fine suspended droplets above the inversion catch the warm sky
    # across the basin. Integrate the layer only out to the rock.
    inversion = mul(remap(view, 3870, 4760), remap(z, 191, -85))
    dust = add(dust, mul(0.031, inversion))
    tau = add(mul(0.007, path), mul(height, dust))
    weight = op(tree, "SUBTRACT", 1, op(tree, "EXPONENT", mul(-1, tau), 0))
    # Atmospheric scattering is integrated to the surface independently
    # of the illumination of the last few metres inside individual cracks.
    color = mix(SKYLIGHT, DUST, mul(halo, remap(view, 2400, 6900, 0.24, 1.0)))
    color = mix(color, (0.61, 0.251, 0.108, 1), mul(0.037, inversion))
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
    height = add(-275, mul(112, ramp(y, 3760, 4570)))
    height = add(height, mul(-49, ramp(x, -324, -23)))
    height = add(height, mul(55, ramp(x, 18, 180)))
    height = add(height, mul(-83, ramp(x, 192, 377)))
    height = add(height, mul(49, ramp(x, -210, -404)))
    height = add(height, mul(68, ramp(y, 4500, 4870)))
    bank_top = add(add(height, shear), drift)
    above = op(tree, "SUBTRACT", bank_top, z)
    # Thinning air at the edge of the basin leaves the projecting
    # buttresses dry. An eddy carries one tongue over the western spur.
    front = add(3650, mul(159, ramp(x, -201, 12)))
    front = add(front, mul(604, ramp(x, 80, 288)))
    front = add(front, mul(410, plume(470, 5)))
    mass = mul(ramp(above, -1, 15), ramp(op(tree, "SUBTRACT", y, front), -127, 96))
    # Thermals draw scraps of thinner cloud upward from the left.
    # A nearby layer trails the updraft through the western gap.
    lower = add(add(-201, mul(108, ramp(x, -216, -353))), mul(103, plume(147, 6)))
    wisp = ramp(op(tree, "SUBTRACT", lower, z), 0, 28)
    wisp = mul(wisp, mul(ramp(y, 3200, 3410), ramp(y, 3870, 3650)))
    wisp = mul(wisp, ramp(x, -70, -208))
    mass = add(
        mul(mass, ramp(plume(224, 4), -0.25, -0.021)),
        mul(0.041, mul(wisp, ramp(plume(168, 5), -0.119, 0.062))),
    )
    moisture = ramp(add(shear, drift), -73, 106)
    slot = mul(ramp(x, -208, -96), ramp(x, 108, 26))
    dry = mul(slot, mul(ramp(y, 3330, 3540), ramp(y, 4190, 3980)))
    mass = mul(mass, add(1, mul(-0.86, dry)))
    density = mul(mass, add(0.0021, mul(0.057, moisture)))
    # Low, dry air descends from the near saddle. A thinner layer
    # in the middle leaves space between the cloud fronts.
    lapse = ramp(add(mul(plume(383, 4), 2.73), mul(plume(96, 4), 0.84)), -0.36, 0.35)
    density = mul(density, add(0.15, mul(1.58, lapse)))
    # A cold pool under the drifting cap extends to the valley floor.
    # Limit its width to the sheltered basin. Where the wind picks
    # up across the shoulders, the remaining vapour separates into wisps.
    basin = mul(ramp(x, -284, -105), ramp(x, 273, 165))
    pool = mul(basin, mul(ramp(y, 3920, 4230), ramp(y, 4800, 4550)))
    level = add(-238, add(mul(0.68, shear), mul(0.36, drift)))
    level = add(level, mul(58, ramp(y, 4110, 4460)))
    fog = mul(ramp(op(tree, "SUBTRACT", level, z), -4, 31), pool)
    density = add(density, mul(0.020, fog))
    # Only the lower basin can sustain condensed water.
    ceiling = add(25, mul(8, ramp(x, -227, -421)))
    density = mul(density, ramp(op(tree, "SUBTRACT", ceiling, z), 0, 54))
    droplets = connect(
        tree,
        "VolumeScatter",
        Density=density,
        Color=(0.956, 0.984, 0.998, 1),
        Anisotropy=0.24,
    )
    # Skip turbulence samples where neither the rear bank nor the
    # foreground tongues can contain water. Keep the same step length.
    wet = mul(op(tree, "GREATER_THAN", y, 3000), op(tree, "LESS_THAN", z, 40))
    cloud = connect(tree, "MixShader", **{"0": wet, "2": droplets.outputs[0]})
    connect(tree, "OutputMaterial", Volume=cloud.outputs[0])
    scene.cycles.volume_bounces = 3
    scene.cycles.volume_max_steps = 380
    scene.cycles.volume_step_rate = 2.45
