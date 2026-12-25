"""Arrange surveyed Swiss relief into an imaginary pass. Elevation data ©swisstopo."""

import numpy as np


def neighbor(values, offset, axis):
    """Extend the edge of each survey. The other edge may be kilometres away."""
    index = np.arange(values.shape[axis]) - offset
    return np.take(values, index, axis=axis, mode="clip")


def build(mesh, material, noise, focal, horizon, profile, path):
    dem = np.load(path, allow_pickle=False)
    if dem.shape != (2000, 3500):
        raise ValueError("Expected the 2019 survey extracted by terrain.py")
    # Use the registered orthophoto to estimate where ice survives on the
    # survey, including in blue shadow. Discard the capture's colors and
    # broad illumination before applying our own sun and sky in Cycles.
    color = np.load(path.with_name("ortho.npy"), allow_pickle=False).astype(np.float32)
    tone = color.mean(axis=2)
    ice = np.clip((tone - 151) / 54, 0, 1)
    blue = np.clip((color[:, :, 2] - color[:, :, 0] - 12) / 30, 0, 1)
    ice = np.maximum(ice, blue * np.clip((tone - 59) / 69, 0, 1))
    smoothed = tone
    for n in (1, 2, 4, 8, 16):
        for axis in (0, 1):
            smoothed = 0.25 * (neighbor(smoothed, n, axis) + 2 * smoothed + neighbor(smoothed, -n, axis))
    chips = np.clip((tone - smoothed) / (smoothed + 28) * 1.47 + 0.5, 0, 1)
    # Lidar and photogrammetry cannot describe overhangs with one height
    # per cell. Spread isolated hundred-metre jumps across a fractured wall.
    # Keep the high-frequency detail on shallow rock and glacier beds.
    dem = dem.copy()
    for step in (9, 6, 4, 3, 2, 2, 1, 1, 1):
        core = dem[step:-step, step:-step]
        avg = 0.25 * (
            dem[: -2 * step, step:-step]
            + dem[2 * step :, step:-step]
            + dem[step:-step, : -2 * step]
            + dem[step:-step, 2 * step :]
        )
        core += 0.84 * np.sign(avg - core) * np.maximum(np.abs(avg - core) - step * 0.71, 0)
    grade = np.hypot(*np.gradient(dem))
    # Discard unreliable ortho colors when a 2m sample spans a cliff.
    valid = np.clip((5 - grade) / 3.5, 0, 1)
    ice *= valid
    chips = 0.5 + valid * (chips - 0.5)
    # Diffuse any remaining abrupt height steps along the direction of
    # incidence. Stop on gentler inclines to retain real crags and couloirs.
    for j in range(14):
        for axis in (0, 1):
            jump = np.diff(dem, axis=axis)
            d = np.sign(jump) * np.maximum(np.abs(jump) - 3.6, 0) * 0.27
            slab = np.swapaxes(dem, axis, 0)
            slab[1:] -= np.swapaxes(d, axis, 0)
            slab[:-1] += np.swapaxes(d, axis, 0)
    # Sintered snow bridges fine cracks. Keep the bare ribs sharply defined.
    flow = ice.copy()
    for n in (1, 2, 4):
        for axis in (0, 1):
            flow = 0.25 * (neighbor(flow, n, axis) + 2 * flow + neighbor(flow, -n, axis))
    ice = 0.63 * ice + 0.37 * flow
    for n in (1, 2, 3, 5, 3, 2, 1):
        for axis in (0, 1):
            dem += flow * 0.24 * (neighbor(dem, n, axis) + neighbor(dem, -n, axis) - 2 * dem)
    # Use the mean slope of a drift's footprint, independent of small chips.
    dz, dx = np.gradient(dem)
    stable = np.clip((4.1 - np.hypot(dz, dx)) / 1.92, 0, 1)
    cover_smooth = 0.5 * (flow + ice)
    ice = cover_smooth * stable
    # Close gaps smaller than a wind-loaded snow apron. In the survey,
    # blue crevasse shadows and isolated outcrops can look identical.
    blanket = ice.copy()
    for f in (np.maximum, np.minimum):
        for axis in (0, 1):
            for d in (1, 2, 4, 8, 8):
                blanket = f(blanket, f(neighbor(blanket, d, axis), neighbor(blanket, -d, axis)))
    ice = np.maximum(ice, blanket * np.clip(1.15 - grade * 0.25, 0, 1))
    fields = np.stack([dem, ice, chips], axis=0)

    def massif(name, input_fields, depth, anchor, step, vertical, seed, center=False):
        # Pin one elevation sample to its intended position in the camera,
        # retaining the survey's local occlusions, hanging valleys and folds.
        row, col, height, px, py = anchor
        data, cover, grain = input_fields
        r, c = np.ogrid[: data.shape[0], : data.shape[1]]
        unit = depth / focal
        x = unit * ((c - col) * step + px - 960)
        y = depth + unit * (r - row) * step
        u = 960 + focal * x / y
        v = horizon - (horizon - py + vertical * (data - height)) * depth / y
        if center:
            # Enforce the measured skyline only in the aperture. Make the
            # large-scale elevation adjustment progressively gentler downhill.
            bins = np.arange(1920)
            crest = np.minimum.reduce([np.interp(bins, rows, cols) for rows, cols in zip(u, v)])
            expected = (
                490 + (np.interp((bins - 960) / 1.33 + 623, np.arange(360, 890, 10), profile) - 608) * 1.33
            )
            delta = expected - crest
            falloff = np.clip(np.minimum((bins - 316) / 280, (1630 - bins) / 300), 0, 1)
            kernel = np.hanning(103)
            shift = np.convolve(delta, kernel / kernel.sum(), mode="same")
            gain = np.interp(u, bins, falloff**2 * (3 - 2 * falloff))
            move = np.interp(u, bins, shift)
            above = v - np.interp(u, bins, crest)
            # Roll off the offset below the high ridge. Smooth the measured
            # correction over the slopes instead of extending crest notches.
            v += gain * move * np.exp(-np.maximum(above, 0) / 475)
            # Limit the fine alignment term to the narrow wind cornice at
            # the skyline. Let the underlying buttresses retain their form.
            v += gain * np.interp(u, bins, delta - shift) * np.exp(-np.maximum(above, 0) / 14)
            v += gain * (1.83 * noise(u / 6, r / 10, 836) + 0.66 * noise(u / 2, r / 3, 821))
        else:
            # Keep the flanking summits out of the opening.
            if depth > 5300:
                v += (
                    np.clip((u - 354) / 310, 0, 1) ** 2 * 400
                    if px < 960
                    else np.clip((1530 - u) / 310, 0, 1) ** 2 * 400
                )
            if depth == 1830:
                v += 298 - 95 * np.clip((u - 1450) / 470, 0, 1)
                v += np.maximum(0, 190 - r) ** 2 * 0.013
            if depth == 3750:
                v += np.maximum(0, 142 - r) * 3
            if depth == 4400:
                v += np.clip((u - 435) / 390, 0, 1) * 93 + np.clip((u - 560) / 530, 0, 1) ** 2 * 280
            if depth == 3120:
                v += np.clip((u - 680) / 720, 0, 1) ** 2 * 431 + 65
        if depth == 4400:
            # Separate the lower buttress from the upper wall with a ravine.
            bench = np.clip((u - 424) / 169, 0, 1) * np.clip((v - 923) / 140, 0, 1)
            relief = noise(u / 53, r / 46, 292) + 0.38 * noise(u / 17, r / 15, 238)
            outcrop = np.exp(-(((r - 518) / 72) ** 2))
            v += bench * (relief * 73 + 56 - 178 * outcrop)
            y = y - bench * unit * (300 * outcrop + 63 * relief)
            x = (u - 960) * y / focal
        if depth in (4400, 9100, 7650):
            offset = noise(u / 87, r / 133, seed + 45) * 37 + noise(u / 23, r / 78, seed + 147) * 8
            v += offset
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

        if center:
            above = sample(above)
        v, u, cover, grain = map(sample, (v, u, cover, grain))
        y = sample(np.broadcast_to(y, v.shape))
        x = (u - 960) * y / focal
        r = t
        # Break the similar cross sections of nearby ridges. The high
        # saddle has a second horn, the nearest buttress has a recessed
        # bowl, and a sloping block has fallen away from the western crest.
        if depth == 3750:
            high = noise(u / 38, v / 83, 83)
            v += (
                np.interp(
                    u,
                    [900, 1066, 1120, 1163, 1207, 1245, 1301, 1385, 1474, 1512, 1609],
                    [37, -15, -56, -40, -14, 16, 14, -5, -48, -33, 20],
                )
                + 18 * high
            )
        if depth == 1830:
            v += np.interp(
                u, [1160, 1443, 1638, 1722, 1814, 1873, 1919], [27, -47, -20, -62, 24, 5, -64]
            ) + 15 * noise(u / 35, r / 25, 450)
        if depth == 4400:
            v += np.interp(u, [0, 108, 173, 230, 282, 344, 430, 550], [48, 68, -60, -14, 0, 26, -54, -62])
        # Resolve sub-grid fractures at a smaller scale than the field samples.
        fracture = noise(c * 0.71, r * 0.53, seed)
        # Broken bedding at and below the two-metre sample interval.
        seams = noise(c / 38, r / 29, seed + 10)
        breaks = noise((c + 0.42 * r + seams * 5) / 9, (r - 0.19 * c) / 6, seed + 23)
        crags = seams * 6.1 + np.abs(breaks) * 5 + noise(c / 2.5, r / 3.5, seed + 33) * 2.8
        weight = np.clip((above - 3) / 40, 0, 1) if center else 1
        if center:
            # Escarpments outside the surveyed outline of the doorway.
            cut = np.clip((590 - u) / 90, 0, 1)
            weight = np.maximum(weight, cut)
            v += cut * (noise(u / 39, r / 60, 462) * 28 + seams * 7)
        drift = noise(c / 33, (r - c * 0.35) / 15, seed + 42)
        chisels = noise((u - 0.45 * v) / 22, v / 56, seed + 37)
        back = 1 - np.abs(noise((u + v * 0.16) / 62, (v + seams * 24) / 119, seed + 44))
        spurs = np.abs(chisels) * 13 + (back - 0.86) * 44
        shield = np.clip(np.minimum((u - 552) / 48, (1372 - u) / 49), 0, 1) if center else 0
        # Expose rubble along the frost line and thin deposits on ridges.
        margin = np.clip(1 - np.abs(cover - 0.41) * 2.24, 0, 1)
        rubble = np.maximum(0, fracture + 0.57 * breaks + 0.27 * seams)
        # Keep material breakup independent of broad terrain displacement.
        # Drape a continuous snow layer over the rock and turn over its lip.
        crust = np.clip((cover - 0.12) / 0.58, 0, 1)
        thickness = crust * crust * (3 - 2 * crust)
        v -= weight * (thickness * (2.3 + 1.3 * drift) + margin * rubble * 0.69)
        bare = np.clip((0.58 - cover) * 2, 0, 1)
        v += spurs * (1 - shield + shield * weight) * (0.22 + 0.37 * bare)
        v += cover * (drift * 0.64 + seams * 0.86) * weight
        weight = weight * np.clip(1.08 - 1.86 * cover, 0.025, 1)
        fractures = noise((u + 0.75 * v) / 12, (v - u * 0.49) / 5.8, seed + 39)
        ramp = np.abs(fractures) * 2.6 + 0.74 * np.tanh(6 * fractures)
        v += fracture * (0.37 * (1 - cover * 0.96) + weight * 0.11) + weight * (crags * 0.17 + 0.28 * ramp)
        # Break up steep glacier walls with ledges at crossing bedding angles.
        # Sample the displacements in metres to avoid stretching on near cliffs.
        bank = noise((u + v * 0.43) / 20, (v - 0.41 * u) / 7, seed + 73)
        ledges = 1.8 * np.tanh(4 * bank) + 3 * breaks + 2 * fracture
        y = y - unit * weight * ledges * 0.44
        x = x + unit * weight * (seams + breaks)
        if depth == 9100:
            v += np.maximum(0, 100 - r) * 6
        if center:
            # Resolve the shoulder between the spur and the deeper bowl.
            v += weight * np.maximum(0, np.abs(seams) - 0.19) * 7
        if center:
            # Incise fans of talus below the shoulder. Branch the deep channels
            # and break out steps where they cross the dipping beds.
            # Follow changing drainage directions. A narrow spur grades
            # into a wide fan near the scree at the floor of the cirque.
            fall = np.maximum(0, v - 655)
            wavy = noise(u / 95, v / 131, 242)
            bed = noise(u / 44, (v + 0.27 * u) / 22, 247)
            fan = u + fall * (0.45 + 0.27 * np.tanh((1110 - u) / 246))
            fan += wavy * 38 + seams * 5 + noise(u / 22, v / 45, 358) * 6
            runoff = noise(fan / 122, v / 155, 313)
            cracks = noise((fan - 0.51 * fall + bed * 6) / 38, v / 72, 314)
            toe = weight * np.clip(1.5 - cover * 2, 0, 1)
            branching = np.abs(cracks) * (0.69 + noise(fan / 105, v / 130, 330) * 0.67)
            shift = toe * (70 * np.abs(runoff) + 23 * branching + 4 * fractures + 5 * bed)
            y = y + shift * unit
            v += shift * 0.14
            x = x + (u - 960) * shift * unit / focal
        else:
            # Strata of different hardness leave short shelves. A second set
            # of fractures splits the shelves into blocks with actual returns.
            lithology = noise((u - v * 0.17) / 27, (v + 0.42 * u) / 6, seed + 71)
            fault = noise((u * 1.12 + 0.34 * v) / 5, v / 11, seed + 76)
            scarp = weight * np.clip(0.26 + seams, 0, 1.3)
            y += scarp * unit * (np.tanh(5 * lithology) * 2.75 + 1.7 * fault)
            v += scarp * (np.abs(fault) * 3.6 + 1.4 * seams)
        if center:
            # Stacked rock beds dip into the mountain. An oblique set of
            # joints steps the face back, cutting across vertical DEM strips.
            slices = noise((u - v * 0.27) / 36, (v + u * 0.41) / 12, 305)
            front = noise((u - v * 0.71) / 9, (v + u * 0.34) / 5, 306)
            split = np.tanh(7 * (slices + 0.28 * front))
            ramp = (
                weight
                * np.clip(wavy + 0.49, 0.16, 1)
                * np.clip((1340 - u) / 210, 0, 1)
                * np.clip((1290 - v) / 255, 0, 1)
            )
            x += ramp * (4 * slices + 1.4 * front - 2.5 * split) * unit
            y += ramp * (6 * slices - 1.5 * split + 2 * front) * unit
            v += ramp * (3 * slices + 1.4 * front)
            # Divide the main western wall at major breaks in the bedrock.
            flank = weight * np.clip((1120 - u) / 240, 0, 1)
            azimuth = u + 0.61 * (v - 802) + 9 * front + 14 * slices
            axes = [(493, 70, 135), (704, 42, 167), (791, 24, 79), (885, 67, 161)]
            rock = np.zeros_like(v)
            for i, (line, width, volume) in enumerate(axes):
                centerline = line + (v - 770) * (0.32 * np.sin(i * 3.3 + 1.2))
                rock += volume * np.exp(-(np.abs((azimuth - centerline) / width) ** 1.35))
            growth = np.clip((above - 4) / 55, 0, 1)
            relief = flank * growth * (rock - 45)
            y -= unit * relief
            v -= relief * 0.34
            x -= unit * relief * 0.14
        if center:
            # Old snow follows the buttresses down from the high saddle.
            # Accumulate in converging talus fans beneath the cornice.
            below = np.maximum(0, v - 647)
            track = u + 0.82 * below + 39 * wavy + 8 * front + 2 * fracture
            fan = np.exp(-(((track - 1125) / 176) ** 2))
            apron = np.clip(
                0.73 - 0.84 * np.abs(runoff) - 0.63 * np.abs(cracks) + 0.38 * bed + 0.15 * front, 0, 1
            )
            cover = np.maximum(cover, apron * fan * np.clip((1045 - v) / 254, 0, 1))
        else:
            # Loose flakes settle beyond the broken lips of glacial steps.
            # Map horizontal fracture sets across the fall line on steep drops.
            layer = noise((u - v * 0.26) / 73, (v + 0.28 * u + 6 * seams) / 14, seed + 421)
            cross = noise((u + v * 0.17) / 16, (v - 0.17 * u) / 4, seed + 413)
            shelf = np.tanh((layer + 0.21 * cross) * 5)
            boulder = np.clip((0.86 - cover) * 1.36, 0, 1)
            y -= unit * boulder * (shelf * 4.2 + layer * 4.8 + cross * 1.4)
            v -= boulder * (shelf * 1.8 + cross * 0.94)
            cover = np.maximum(
                cover, np.clip(0.23 - 0.3 * np.abs(shelf) + 0.17 * cross + 0.08 * drift, 0, 0.4)
            )
        if center:
            # Deeper ice-carved bowls are flanked by projecting rock.
            # Channel bottoms divide upslope around the hard spurs and
            # collect snow. Keep the measured upper outline in projection.
            t = np.clip((v - 631) / 400, 0, 1.7)
            axis = u + (1080 - u) * t * 0.33 + 63 * t + 22 * wavy + 7 * slices + 1.5 * fracture
            pinch = axis + 14 * np.sin(t * 6 + u * 0.023)
            lines = [
                (604, 90, 1.3),
                (794, 67, 1.1),
                (952, 81, 0.73),
                (1098, 64, 0.96),
                (1260, 83, 0.78),
                (1443, 99, 1.1),
                (1532, 43, 1.6),
            ]
            depth_map = np.zeros_like(v)
            for i, (pos, width, strength) in enumerate(lines):
                path = pos + (36 + 23 * i) * np.sin(i * 7.5 + t * 2.9) * t * 0.49
                gap = np.abs(pinch - path)
                side = np.abs(pinch - path + (t - 0.6) * (110 + 13 * i))
                bedform = np.maximum(0, 1 - gap / width)
                feeder = np.maximum(0, 1 - side / (width * 0.49)) * np.clip((0.7 - t) * 2, 0, 1)
                depth_map = np.maximum(depth_map, (bedform + feeder * 0.64) * strength)
            g = np.clip((above - 2) / 74, 0, 1) * np.clip((v - 621) / 103, 0, 1)
            # The face breaks along a large transverse fracture. The western
            # half projects towards the camera, leaving a hanging valley.
            window = np.clip((1350 - u) / 260, 0, 1)
            crestface = np.clip((u + 0.83 * (v - 770) + 26 * bed - 929) / 98, -1, 1)
            ledge = np.clip((v - 0.31 * (u - 1090) + 11 * slices - 901) / 34, -1, 1)
            incision = g * ((depth_map - 0.39) * 1.57 + window * (crestface * 0.95 + ledge * 0.37))
            d = (y + unit * 153 * incision) / y
            y *= d
            x *= d
            snow_channel = np.clip((depth_map - 0.57) * 1.2, 0, 1)
            frost = np.clip((0.57 + 1.27 * incision + 0.27 * slices + 0.15 * front), 0.03, 1)
            cover = np.maximum(
                cover * np.clip(frost + 0.22, 0.38, 1), snow_channel * g * np.clip((1140 - v) / 286, 0, 1)
            )
            deposit = np.clip(0.74 - 0.38 * np.abs(slices) - 0.24 * np.abs(front) + 0.21 * bed, 0.01, 0.94)
            cover = np.maximum(cover, g * deposit * np.clip(0.49 + 0.57 * runoff + 0.31 * wavy, 0, 1))
            gully = np.abs(cracks + 0.22 * bed + 0.26 * runoff)
            cover = np.maximum(cover, g * np.clip(0.47 - gully, 0, 1) * np.clip((1100 - v) / 180, 0, 1))
        if not center:
            # Recline the lower walls and expose high terraces of ice.
            a = v - (py + (264 if depth == 1830 else 0))
            tilt = 0.29 if depth <= 4400 else 0.16
            y -= a * unit * tilt
            v -= a * tilt * 0.47
            if depth == 3120:
                # Broad shoulder and glacial ice flowing below the crest.
                trough = np.clip((u - 578) / 113, 0, 1) * np.clip((v - 1180) / 103, 0, 1)
                v += trough * (78 - 61 * seams)
                cover *= 1 - 0.62 * trough
            # Strata lie in three dimensions. Vary the bedding direction
            # across the pass and follow through to the exposed crest.
            P = x / unit
            Q = (y - depth) / unit
            R = (v - horizon) * y / depth
            phi = np.sin(27 * seed) * 0.51
            plane = R + phi * P + Q * 0.23 + seams * 6
            stripe = P - 0.15 * R + Q * 0.54
            block = noise(stripe / 45, plane / 18, seed + 834)
            collapse = noise((P + 0.76 * Q + 0.34 * R) / 19, (plane + 6 * block) / 8, seed + 809)
            shelf = noise((P - 0.44 * Q) / 16, (plane + 4 * collapse) / 3, seed + 830)
            face = noise((P + 0.36 * Q + 0.11 * R) / 63, (R + 0.47 * Q) / 107, seed + 77)
            rock = (
                24 * (np.abs(face + 0.28 * block) - 0.43)
                + 5 * np.tanh(6 * (block + 0.35 * collapse))
                + 3 * shelf
                + 2.6 * collapse
            )
            thick = np.clip(1.47 * cover - 0.16, 0, 1)
            outcrop = rock * (1 - 0.9 * thick)
            v += outcrop
            y += unit * outcrop * 1.09
            # Restore a concave snow surface across shallow folds. All
            # vertices of projecting rock retain their crisp fractures.
            for radius in (1, 2, 4, 3, 1):
                for axis in (0, 1):
                    for values in (v, y, x):
                        values += (
                            0.17
                            * thick**2
                            * (
                                neighbor(values, radius, axis)
                                + neighbor(values, -radius, axis)
                                - 2 * values
                            )
                        )
            scar = np.clip((block + 0.87 * collapse + 0.36 * shelf) * 1.7, 0, 1)
            cover = np.maximum(0, cover - 0.6 * scar)
            lip = np.clip((0.5 - cover) * 4, 0, 1) * np.clip(scar + block, 0, 1)
            y -= unit * lip * (6 + 2 * shelf)
            v -= lip * (3.5 + 2 * collapse)
            # Drop sharp scars through the exposed edge above the col.
            if depth > 5300:
                # Broad shoulders meet along branching faults. Flute the
                # exposed lip with smaller joints and leave the bowl intact.
                shoulder = (
                    np.clip((u - 245) / 158, 0, 1) if depth == 9100 else np.clip((1809 - u) / 154, 0, 1)
                )
                v += shoulder * (
                    34 * noise(u / 85, r / 110, seed + 98) + 7 * noise(u / 29, r / 29, seed + 69)
                )
                v += 17 * noise(stripe / 37, plane / 56, seed + 61) + 5 * noise(
                    stripe / 8, plane / 6, seed + 62
                )
        z = (horizon - v) * y / focal
        exposure = None
        if center:
            spine = np.interp(v, [641, 695, 750, 797, 853, 1040], [1128, 1080, 1000, 804, 525, -160])
            exposure = np.exp(-(((u - spine) / 96) ** 2)) * np.clip((989 - v) / 200, 0, 1)
        mesh(name, x, y, z, material(depth), exposure, cover, grain)

    massif(
        "Sunset ridge", fields[:, :845, 1720:3480], 5300, (670, 1000, 3966, 1128, 641), 1.32, 0.51, 11, True
    )
    massif("Glacier divide", fields[:, 955:, 1660:3420], 9100, (816, 751, 4109, 154, 586), 1.46, 0.73, 9)
    massif(
        "East arete",
        fields.transpose(0, 2, 1)[:, 1850:2910, :],
        7650,
        (856, 671, 3964, 1745, 498),
        1.26,
        0.61,
        7,
    )
    massif("Western spur", fields[:, :817, 3020:1310:-1], 4400, (652, 308, 3967, 350, 736), 1.12, 0.74, 41)
    massif(
        "South col",
        fields[:, :, 1810:2720].transpose(0, 2, 1)[:, :, ::-1],
        3120,
        (759, 252, 4048, 10, 921),
        1.09,
        0.64,
        4,
    )
    massif(
        "High saddle", fields[:, 1020:2000, 1360:3150], 3750, (740, 1053, 4110, 1241, 1002), 1.18, 0.72, 57
    )
    massif("Near buttress", fields[:, 1235:, 1380:3060], 1830, (519, 1037, 4109, 1810, 958), 1.45, 0.74, 2)
