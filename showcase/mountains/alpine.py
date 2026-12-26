"""Arrange surveyed Swiss relief into an imaginary pass. Elevation data ©swisstopo."""

import numpy as np


def neighbor(values, offset, axis):
    """Extend the edge of each survey. The other edge may be kilometres away."""
    index = np.arange(values.shape[axis]) - offset
    return np.take(values, index, axis=axis, mode="clip")


def survey_layers(dem, color):
    """Return fractional firn cover and local stone contrast before resampling."""

    def lowpass(values, radii):
        for n in radii:
            for axis in (0, 1):
                values = 0.25 * (
                    neighbor(values, n, axis) + 2 * values + neighbor(values, -n, axis)
                )
        return values

    r, g, b = color.astype(np.float32, copy=False).transpose(2, 0, 1)
    # In deep shade, snow is still bright in blue and cooler than rock.
    # Cap the correction so a dark, blue-tinted rock stays bare.
    skylight = np.clip(1.65 * (b - r - 12), 0, 52)
    firn = np.clip((b + skylight - 164) / 34, 0, 1)
    # Estimate grade over a short run. Individual steps in the elevation
    # survey would otherwise punch small holes in continuous ice.
    grade = np.hypot(*np.gradient(lowpass(dem, (1, 2))))
    support = np.clip((4.65 - grade) / 2.1, 0, 1)
    cover = firn * support
    # Normalize by the brightness of nearby rock only. Including ice in
    # the average would darken the edges of stone next to a snow chute.
    tone = (r + g + b) / 3
    stone = np.maximum(0.04, 1 - firn)
    radii = (1, 2, 4, 8)
    mean = lowpass(tone * stone, radii) / lowpass(stone, radii)
    grain = np.clip((tone - mean) * 1.22 / (mean + 22), -0.45, 0.45)
    return cover, 0.5 + support * grain


def build(mesh, material, noise, focal, horizon, path):
    from erosion import channels, limestone, outcrops, planar, scarps, survey_detail

    dem = np.load(path, allow_pickle=False)
    if dem.shape != (2000, 3500):
        raise ValueError("Expected the 2019 survey extracted by terrain.py")
    # Use the registered orthophoto to estimate where ice survives on the
    # survey, including in blue shadow. Discard the capture's colors and
    # broad illumination before applying our own sun and sky in Cycles.
    color = np.load(path.with_name("ortho.npy"), allow_pickle=False).astype(np.float32)
    ice, chips = survey_layers(dem, color)
    # Lidar and photogrammetry cannot describe overhangs with one height
    # per cell. Spread isolated hundred-metre jumps across a fractured wall.
    # Keep the high-frequency detail on shallow rock and glacier beds.
    dem = dem.copy()
    for step in (6, 4, 2, 1):
        core = dem[step:-step, step:-step]
        avg = 0.25 * (
            dem[: -2 * step, step:-step]
            + dem[2 * step :, step:-step]
            + dem[step:-step, : -2 * step]
            + dem[step:-step, 2 * step :]
        )
        core += 0.84 * np.sign(avg - core) * np.maximum(np.abs(avg - core) - step * 1.6, 0)
    # Diffuse any remaining abrupt height steps along the direction of
    # incidence. Stop on gentler inclines to retain real crags and couloirs.
    for _ in range(2):
        for axis in (0, 1):
            jump = np.diff(dem, axis=axis)
            d = np.sign(jump) * np.maximum(np.abs(jump) - 7.0, 0) * 0.27
            slab = np.swapaxes(dem, axis, 0)
            slab[1:] -= np.swapaxes(d, axis, 0)
            slab[:-1] += np.swapaxes(d, axis, 0)
    relief_grid = survey_detail(dem)
    fields = np.stack([dem, ice, chips], axis=0)

    def massif(name, input_fields, depth, anchor, step, seed, tilt=0):
        # Uniform X, Y and Z scale for each survey tile. Tilt the lateral
        # ridges away from the pass so each occupies a different skyline.
        row, col, px, py = anchor
        data, cover, grain = input_fields
        r, c = np.ogrid[: data.shape[0], : data.shape[1]]
        unit = depth / focal
        x = unit * ((c - col) * step + px - 960)
        y = depth + unit * (r - row) * step
        u = 960 + focal * x / y
        height = (data - data[row, col]) * 0.5 - tilt * (c - col)
        v = horizon - (horizon - py + step * height) * depth / y
        # Taper short transects into the basin, below the lower crop.
        if depth < 5300:
            margin = np.minimum(c, data.shape[1] - 1 - c)
            v += np.maximum(110 - margin, 0) ** 2 * 0.069
        if depth == 7650:
            v += np.maximum(1440 - u, 0) ** 2 * 0.00195
        if depth == 9100:
            v += np.maximum(u - 385, 0) ** 2 * 0.0007
        if depth == 4400:
            v += np.maximum(u - 790, 0) ** 2 * 0.011
        # Extend the near edge of each transect below the frame. A far
        # survey can otherwise end in an abrupt vertical drop behind a col.
        v += np.maximum(76 - r, 0) ** 2 * 0.109
        # Keep the view through the arch clear of foreground summits.
        if depth < 5300:
            v += np.clip((u - 410) / 205, 0, 1) * np.clip((1540 - u) / 215, 0, 1) * 147
        # Reparameterize each transect by length over the surface. A steep
        # cliff needs more vertical samples than a flat stretch of the glacier.
        # Blend the distribution across adjacent transects to avoid shearing
        # triangles near a sudden change in slope.
        height_rise = np.diff(v, axis=0)
        length = np.hypot(step, np.clip(height_rise, -7, 7))
        for j in (1, 2, 4, 8, 16, 32, 16, 8, 4, 2):
            length = 0.5 * length + 0.25 * (neighbor(length, j, 1) + neighbor(length, -j, 1))
        paths = np.concatenate([np.zeros((1, v.shape[1])), np.cumsum(length, 0)])
        paths /= paths[-1]
        paths = paths * (r.size - 1)
        t = np.empty_like(v)
        for col_id in range(v.shape[1]):
            t[:, col_id] = np.interp(r[:, 0], paths[:, col_id], r[:, 0])
        rows = np.minimum(t.astype(np.int32), r.size - 2)

        def sample(data):
            return data[rows, c] * (1 - (t - rows)) + data[rows + 1, c] * (t - rows)

        v, u, cover, grain = map(sample, (v, u, cover, grain))
        # The distant drifts should follow the photographed boundaries
        # even after adding fracture relief to the surface underneath.
        observed = cover.copy() if depth > 5300 else None
        y = sample(np.broadcast_to(y, v.shape))
        # Keep steep walls steep. A small depth offset gives the mesh
        # enough space for ledges on nearly vertical survey samples.
        y -= 0.15 * (v - py) * unit
        east = (u - 960) * y / focal
        north = y - depth
        elevation = (horizon - v) * y / focal
        dip = 0.42 * np.sin(seed * 1.15)
        fault = east + dip * elevation + 0.37 * north
        bed = elevation - dip * east + 0.25 * north
        split = noise(fault / 62, bed / 91, seed + 35)
        seam = noise((fault + split * 11) / 25, (bed + split * 8) / 13, seed + 47)
        branch = noise((fault - 0.42 * bed) / 8, (bed + 3 * seam) / 5.1, seed + 48)
        chips = noise((east + 0.72 * north) / 2.4, (bed + branch) / 1.6, seed + 57)
        ledge = elevation + 0.34 * north + 0.25 * east + 1.8 * seam
        joints = noise((fault + 0.23 * bed) / 11, ledge / 3.8, seed + 77)
        blocks = noise(
            (east - 0.32 * bed + 0.12 * north) / 4.3,
            (bed + 0.6 * north + 0.31 * branch) / 2.45,
            seed + 85,
        )
        rib = 4.4 * split + 2.1 * np.tanh(2.4 * seam) + 1.4 * branch
        cuts = 1.15 * np.tanh(joints * 2.6) + 0.82 * blocks + 0.41 * chips
        # Incise the drainage network down the flank. Divide the broad
        # valleys into progressively steeper tributaries. Fan each family's
        # fall lines out from the summit and bend them around rock spurs.
        descent = (v - py) * unit
        lateral = (u - px) * unit
        spread = 1 + np.maximum(descent, 0) / 440
        cross = lateral / spread + descent * dip + 7 * split + 1.6 * branch
        slope_length = descent + 0.14 * (depth - y)
        gullies = np.zeros_like(y)
        shelter = np.zeros_like(y)
        for i, spacing in enumerate((116, 48, 20, 8, 3.5)):
            tributary = cross + (0.2 if i % 2 else -0.13) * slope_length + 0.28 * gullies
            wave = noise(tributary / spacing, slope_length / (spacing * 2.4), seed + 100 + i)
            cut = np.abs(wave)
            gullies += (0.39 - cut) * spacing * (1.16 if i < 2 else 0.90)
            shelter += (0.39 - cut) / (1 + i)
        y += 0.20 * unit * gullies
        v += (0.14 if depth > 5300 else 0.093) * gullies + 2.4 * seam + 1.82 * branch

        # A drift fills concave hollows. Its thickness and smoothing
        # respond to the footprint, leaving rock between chutes intact.
        def smooth(field, radii):
            for radius in radii:
                for axis in (0, 1):
                    field = (
                        field * 2 + neighbor(field, radius, axis) + neighbor(field, -radius, axis)
                    ) * 0.25
            return field

        # Intersect two sets of dipping, offset joint planes. A narrow
        # damaged band crumbles on the downhill side of each break.
        # Displace the surface itself, retaining the outline in the arch.
        across = lateral + 0.31 * descent + 5 * split + 1.2 * seam
        dip_plane = descent - lateral * 0.46 + 7 * split + 2.1 * seam
        joint = noise(across / 42, dip_plane / 86, seed + 223)
        crosscut = noise(
            (across - 0.54 * dip_plane) / 49,
            (dip_plane + 0.21 * across) / 17,
            seed + 228,
        )
        fracture = np.tanh(joint * 9) + 0.49 * np.tanh(crosscut * 8)
        ledges = 1 - np.clip(np.abs(crosscut) * 4.5, 0, 1)
        displacement = (1 - 0.79 * cover) * (0.43 * fracture + 0.67 * blocks)
        y += unit * displacement
        v += 0.28 * displacement
        shelter += 0.12 * ledges - 0.12 * np.tanh(joint * 4)
        crest = smooth(v, (1, 2, 4, 8))
        hollow = np.clip((v - crest) * unit * 0.13, -0.5, 0.5)
        grade = np.hypot(*np.gradient(smooth(v, (1, 2)))) / step
        retention = np.clip((1.75 - grade) / 1.06, 0, 1)
        deposited = np.clip(0.37 + hollow + 0.06 * seam + 0.60 * shelter, 0, 1)
        cover = np.maximum(cover, retention * deposited)
        drift = np.clip(0.27 + 1.14 * shelter + 0.23 * hollow - 0.15 * seam, 0, 1)
        cover = np.maximum(cover * 0.79, drift * (0.54 if depth < 4400 else 0.98))
        # Confine drift tails to the fall line, rather than smoothing
        # across narrow outcrops. Smaller, thicker caps form on ledges.
        downslope = 0.6 * cover + 0.4 * neighbor(cover, -2, 0)
        cover = np.clip((downslope - 0.08) * 1.17, 0, 1)
        if depth <= 3750:
            cover = np.maximum(cover, np.clip((smooth(cover, (1, 2, 4)) - 0.39) * 2.4, 0, 1))
        apron = smooth(cover, (1, 2, 1))
        bank = np.clip(0.34 * cover + 0.66 * apron, 0, 1)
        bare = 1 - 0.93 * apron
        y += bare * unit * (0.32 * rib + 0.52 * cuts)
        v += bare * (0.32 * branch + 0.27 * chips + 0.24 * joints)
        v -= bank * (0.72 + 1.13 * np.maximum(0, hollow) + 0.31 * seam) / max(0.56, unit)
        for values in (y, v):
            values += (smooth(values, (1, 2, 1)) - values) * bank**2 * 0.45
        # Tilt the fracture planes across the grid to avoid stretched
        # polygons when the elevation changes abruptly along a column.
        x = (u - 960) * y / focal + unit * bare * (0.17 * rib + 0.18 * cuts + 0.24 * fracture)
        z = (horizon - v) * y / focal
        # Bedrock intersects the cover where the loose sediment thins.
        # Allow small overhangs and exposed fracture lips above the saddle.
        rim = (1 - 0.69 * bank) * np.tanh(crosscut * 6.5)
        seam = noise(
            east / 20,
            (elevation + 0.17 * east - 0.32 * north + 1.4 * branch) / 4,
            seed + 60,
        )
        lip = np.tanh((seam + chips * 0.08) * 8) * (1 - 0.83 * bank)
        scale = 0.41 if depth > 5300 else 1.0
        z += scale * unit * (0.74 * rim + 0.62 * chips + 0.57 * blocks + 0.61 * lip)
        y += scale * unit * (0.6 * chips + 0.57 * blocks + 0.4 * joints - 2.02 * lip)
        grain = 0.5 + 1.8 * (grain - 0.5) + 0.19 * chips + 0.14 * blocks + 0.064 * lip
        if depth < 5300:
            face, cap, chip = scarps(east + 0.16 * north, -elevation + 0.17 * north, seed + 152)
            outcrop = face * (1.58 - 0.89 * bank)
            y -= 1.18 * outcrop
            x += 0.25 * outcrop
            z += 0.49 * outcrop
            cover *= 1 - 0.49 * cap
            grain += 0.29 * chip + 0.044 * face
        if depth < 5300:
            # Steep walls resolve much finer structures than a rounded
            # interpolation of the next land survey cell. Separate the
            # larger bank from those details and expose angular joints.
            bank_x, bank_y, bank_z = (smooth(p, (1, 2, 4, 8)) for p in (x, y, z))
            # Protect the exact local ridge contours where they meet sky
            # or further rock. Taper toward the surveyed shape at the rim.
            rim_x = np.rint(960 + focal * x / y).astype(np.int32)
            rim_z = horizon - focal * z / y
            skyline = np.full(1920, np.inf)
            columns = np.clip(rim_x, 0, 1919)
            np.minimum.at(skyline, columns.ravel(), rim_z.ravel())
            blend = np.clip((rim_z - skyline[columns] - 5) / 34, 0, 1)
            blend *= blend * (3 - 2 * blend)
            east = bank_x + 0.21 * (bank_y - depth) + 0.24 * bank_z
            fall = -bank_z - 0.16 * (bank_y - depth)
            slab, notch = channels(east * 2.5, fall * 2.5, 933 + seed)
            wall = east - 0.48 * fall + 0.44 * slab
            strike = fall + 0.45 * east + 0.17 * slab
            shelf = planar(wall / 6, strike / 4.3, seed + 203)
            seam = planar(wall / 2.6, strike / 1.6, seed + 204)
            joint = planar(wall / 0.92, strike / 0.74, seed + 205)
            chips = 0.53 * shelf + 0.34 * seam + 0.16 * joint
            # Break the angular caps at the bed boundaries. Catch loose
            # slivers in the hollows left along the foot of a ledge.
            overhang = np.maximum(0, 0.31 - np.abs(shelf + 0.17 * seam))
            relief = (0.31 * slab + chips - 0.78 * overhang) * (1 - 0.49 * bank)
            # Near the pass, larger bed boundaries cut through the
            # broken rock. Loose debris hides them on gentler slopes.
            ribs, steps, hardness = limestone(east, fall, seed + 331)
            face = 1 - 0.83 * retention
            # Taper broad ravines toward each summit. Sediment fans out
            # below the steeper chutes as the grade slackens.
            reach = np.clip((rim_z - skyline[columns]) * unit, 0, 380)
            spread = 1 + reach / 174
            chute, debris = channels(
                (bank_x + 0.18 * bank_y - 0.08 * bank_z) + 4 * shelf,
                -bank_z + 0.21 * bank_y,
                seed + 669,
            )
            scour = np.clip((debris - 12) / 23, 0, 1)
            fan = np.clip((debris - 16 / spread) * 0.064, 0, 1)
            fill = fan * np.clip(0.76 * retention + 0.54 * reach / 173, 0, 1)
            cover = np.maximum(cover, fill)
            relief *= 1 - 0.71 * fill
            relief += face * (0.13 * ribs + 1.93 * steps)
            relief += (0.53 * chute - 6.7 * scour) * np.clip(reach / 83, 0, 1)
            grain += 0.33 * fill - 0.28 * scour * (1 - fill)
            grain += 0.23 * face * (hardness - 0.57)
            # Each rock mass has an independent dip and joint size.
            scale = {1830: 0.24, 3120: 0.63, 3750: 0.51, 4260: 0.89, 4400: 0.77}[depth]
            orientation = -1 if depth in (3120, 4400) else 1
            origin = {
                1830: (1247, 2310),
                3120: (538, 2663),
                3750: (805, 2455),
                4260: (868, 2707),
                4400: (584, 2408),
            }[depth]
            proj = outcrops(
                relief_grid,
                orientation * (bank_x - unit * (px - 960)) + 0.29 * (bank_y - depth),
                (horizon - py) * unit - bank_z - 0.25 * (bank_y - depth),
                origin,
                scale,
            )
            # The closest buttress exposes a broken run of pale slabs.
            # A gentler apron meets the adjacent shaded wall.
            relief = 0.53 * relief + (0.71 - 0.33 * fill) * proj
            if depth == 1830:
                section = fall - 0.41 * east
                seam = planar(east / 28.6, section / 9.1, seed + 221)
                edge = np.clip((seam + 0.16 * joint) * 5, -1, 1)
                relief = 0.69 * relief + 2.03 * edge
                grain += 0.17 * edge
                cover = np.maximum(cover, np.clip(0.75 * edge, 0, 1))
            if depth in (3750, 4260):
                # A subsidiary arête on the left flank of the east col.
                cut = bank_x - 0.63 * bank_z + 2.1 * shelf + 4.21 * seam
                valley = np.exp(-(((cut - 301) / 14) ** 2))
                bulwark = np.maximum(0, 1 - np.abs(cut - 267) / 42)
                relief += (48 * bulwark - 13 * valley) * np.clip(reach / 85, 0, 1)
                cover = np.maximum(cover, valley * 0.91)
            relief = np.clip(relief, -reach * 0.72, reach * 0.72)
            y += blend * (bank_y - relief - y)
            x += blend * (bank_x + orientation * 0.29 * relief - x)
            z += blend * (bank_z + 0.34 * relief + 0.23 * chips - z)
            cover = np.maximum(cover, np.minimum(1, (notch * 0.042 + overhang) * retention))
        else:
            # Long weathered divides below the distant rim. Move the
            # surface toward the pass along the line of sight, so the
            # original contour of each of the far peaks stays fixed.
            ridges = outcrops(relief_grid, lateral, descent, (1170, 2240), 1.16)
            pattern = np.clip((descent - 8) / 94, 0, 1)
            change = 1 - (0.76 * ridges + 0.61 * gullies) * pattern / y
            x, y, z = x * change, y * change, z * change
        if observed is not None:
            cover = observed
        mesh(name, x, y, z, material(depth), None, cover, grain)

    massif("Far divide", fields[:, 925:, 1350:], 9100, (820, 1067, 186, 727), 0.86, 9, 0.29)
    massif(
        "East arete",
        fields[:, :, 2970:1480:-1].transpose(0, 2, 1),
        7650,
        (553, 1745, 1733, 594),
        1.16,
        7,
        -0.24,
    )
    massif(
        "Western spur",
        fields[:, :1000, 2020:],
        4400,
        (678, 704, 282, 862),
        1.21,
        41,
        0.08,
    )
    massif(
        "South col",
        fields[:, :, 1750:].transpose(0, 2, 1)[:, :, ::-1],
        3120,
        (667, 254, 218, 1164),
        1.13,
        4,
        0.23,
    )
    massif(
        "East shoulder",
        fields[:, :1150, 3470:1620:-1],
        4260,
        (678, 746, 1622, 943),
        1.02,
        97,
        -0.29,
    )
    massif(
        "High saddle",
        fields[:, 980:, 1250:],
        3750,
        (765, 1167, 1511, 1004),
        1.01,
        57,
        -0.17,
    )
    massif(
        "Near buttress",
        fields[:, :890, 3499:1490:-1],
        1830,
        (678, 775, 1712, 1280),
        1.29,
        2,
        -0.17,
    )
