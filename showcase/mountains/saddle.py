"""Re-section the two eastern folds and expose their fractured limestone."""

import numpy as np

if __package__:
    from . import rubble, spurs
    from .erosion import planar
    from .escarpment import fetch
else:
    import rubble
    import spurs
    from erosion import planar
    from escarpment import fetch


def limit(face, step=0.72):
    """Spread unresolved survey drops across their neighbouring samples."""
    # A pair of running envelopes bounds the grade on each transect.
    # Both coincide with the survey wherever the face is resolved.
    for a in (face, face.T):
        run = step * np.arange(len(a), dtype=np.float32)[:, None]
        low = np.minimum(
            np.minimum.accumulate(a - run, axis=0) + run,
            np.minimum.accumulate((a + run)[::-1], axis=0)[::-1] - run,
        )
        high = np.maximum(
            np.maximum.accumulate(a + run, axis=0) - run,
            np.maximum.accumulate((a - run)[::-1], axis=0)[::-1] + run,
        )
        a[:] = 0.5 * (low + high)
    return face


def broken_wall(section, east, rise, wall, cut, lip=None):
    """Follow one continuous surveyed face over the steep central buttress."""
    # Re-section the 0.5 m north wall directly in its inclined plane.
    # A single rotation preserves the shape and spacing of its contacts.
    # Remove only the long slope already fitted to the saddle.
    q = rise + 240.0
    face = fetch(section, 1712 + 2.73 * q + 1.08 * east, 1514 + 2.73 * east - 1.08 * q)
    ribs = spurs.blur(face, (1, 2, 4, 8, 16, 24)) - face
    chips = spurs.blur(face, (1, 2)) - face
    # Let the adjacent inclined face cut into the exposed rock where a
    # long survey jump would otherwise stretch a whole side of a rib.
    across = fetch(
        section, 1480 - 1.95 * q + 2.13 * east, 1980 + 2.13 * q + 1.95 * east
    )
    side = spurs.blur(across, (1, 2, 4, 8, 16)) - across
    side = np.clip(side, -4.2, 4.2)
    bench = spurs.blur(wall, (1, 2, 4, 8, 16, 32, 48))
    cap = np.minimum(ribs, 2.4 + 0.8 * side)
    central = 0.81 * bench + 0.72 * ribs + 0.53 * cap + 0.26 * chips + 0.24 * side

    # The exposed eastern return faces west. Its broken contacts turn
    # around the fold where the central section passes behind it.
    flank = np.clip((east - 44.0) / 38.0, 0.0, 1.0)
    fold = spurs.blur(cut, (1, 2, 4, 8))
    x = east + 0.68 * bench - 1.44 * fold
    y = q + 0.91 * bench + 0.58 * fold
    face = fetch(
        section, 1440 + 1.65 * y - 2.36 * (x - 105), 1780 + 2.36 * y + 1.65 * (x - 105)
    )
    joint = spurs.blur(face, (1, 2, 4, 8, 16, 32, 52)) - face
    joint = 8.3 * np.tanh(joint / 8.3)
    seam = 0.29 * flank * joint + 0.41 * cut
    return central + flank * (
        0.85 * joint + 0.33 * cut + np.minimum(seam, 1.2 + 0.87 * side)
    )


def upper_wall(name, section, east, rise):
    """Follow measured rock across the crown and around its exposed cheek."""
    # Sample in two inclined planes. The broad transect carries the
    # uninterrupted buttress. The second supplies the sides of its
    # joints and the broken rock on a steep face between benches.
    q = rise + 68.0
    if name == "High saddle":
        bank = fetch(
            section, 1127 + 2.79 * q + 1.50 * east, 2461 + 2.79 * east - 1.50 * q
        )
        fold = fetch(
            section, 814 - 1.71 * q - 2.67 * east, 1031 - 1.71 * east + 2.67 * q
        )
    else:
        bank = fetch(
            section, 1508 + 2.14 * q + 2.34 * east, 1102 + 2.14 * east - 2.34 * q
        )
        fold = fetch(
            section, 730 + 2.91 * q + 1.26 * east, 1125 + 2.91 * east - 1.26 * q
        )
    bank = spurs.blur(bank, (1, 2, 4, 8, 16, 32, 40)) - bank
    cross = spurs.blur(fold, (1, 2, 4, 8, 16)) - fold
    returns = np.minimum(bank, 1.85 + 0.77 * cross)
    wall = 0.65 * bank + 0.45 * returns + 0.42 * cross
    # Across gaps in a transect, restore small fractures from the
    # other face after spreading the unresolved drop. This prevents
    # the limiting slope from becoming a single extruded strip.
    chips = spurs.blur(fold, (1, 2)) - fold
    return limit(wall, 0.55) + 0.28 * np.clip(chips, -0.67, 0.67)


def strata(name, survey, section, east, rise, exposure):
    """Follow surveyed beds across the slope and cut back their exposed ends."""
    # The broad ribs come from the half-metre DEM. Read the second set of
    # fractures across the north wall in its own steeply inclined plane.
    if name == "East shoulder":
        wall = spurs.section(survey, east, rise, 0.63, 0.76, 4090, 1570)
        row = 1760 + 2.32 * rise - 0.71 * east
        col = 2020 + 2.32 * east + 0.71 * rise
    else:
        wall = spurs.section(survey, east, rise, -0.48, 0.88, 2060, 1710)
        row = 1600 + 2.15 * rise + 0.64 * east
        col = 1540 + 2.15 * east - 0.64 * rise
    cut = fetch(section, row, col)
    cut = spurs.blur(cut, (1, 2, 4, 8, 16, 32, 64)) - cut
    cut = 9 * np.tanh(cut / 9)
    chip = cut - spurs.blur(cut, (1, 2, 4))
    if name == "High saddle":
        # Only observed relief may introduce a break in this face.
        patch = np.s_[:, east.searchsorted(-232.0) : east.searchsorted(238.0)]
        rock = broken_wall(
            section, east[patch[1]], rise[patch], wall[patch], cut[patch]
        )
        relief = wall + 0.76 * cut + 0.32 * chip
        relief[patch] += exposure[patch] * (rock - relief[patch])
        return limit(relief, step=0.68)

    # Below the East shoulder, stagger the contacts. Each resistant bed has a
    # short overhanging lip and an undercut on its lower side. Where a
    # joint truncates the bed, expose the return of the adjacent block.
    dip = 0.43
    fault = spurs.blur(wall, (1, 2, 4, 8, 12))
    level = rise - dip * east + 0.52 * fault + 1.8 * np.tanh(0.78 * fault)
    level += 0.23 * cut + 0.16 * chip
    rng = np.random.default_rng(int(1000 * abs(dip)))
    beds = np.cumsum(rng.uniform(4, 16, 185)).astype(np.float32) - 1200
    throw = rng.uniform(0.8, 3.8, len(beds)).astype(np.float32)
    j = np.searchsorted(beds, level).clip(1, len(beds) - 1)
    above, below = level - beds[j - 1], beds[j] - level
    step = np.clip(0.59 * above, 0.0, 1.0) * np.maximum(0.0, 1.0 - 0.14 * above)
    notch = np.clip(1.0 - 0.46 * below, 0.0, 1.0)
    ledge = throw[j - 1] * step - 0.37 * throw[j] * notch
    intact = np.clip(0.56 + 0.22 * (wall - fault) + 0.17 * cut, 0.0, 1.0)
    lip = intact * ledge
    relief = wall + 0.76 * cut + 0.32 * chip + lip
    return limit(relief)


# Intersections on the exposed saddle. Across and down the inclined
# section (m), half span, trace length, dip, plunge and signed throw.
# Negative throws remove a slab, exposing the back of the next joint.
BREAKS = (
    (-42, 79, 12, 32, -0.39, -0.36, 3.6),
    (-19, 68, 15, 41, 0.17, 0.47, -3.5),
    (8, 78, 14, 29, 0.43, -0.36, 4.5),
    (-68, 111, 17, 47, 0.32, -0.44, 5.3),
    (-22, 118, 24, 57, -0.27, 0.24, 5.4),
    (31, 104, 18, 44, -0.32, 0.68, -4.8),
    (-103, 164, 20, 49, -0.51, 0.16, -5.8),
    (-67, 149, 22, 54, -0.19, 0.29, -5.5),
    (-38, 166, 13, 37, 0.29, -0.53, 4.2),
    (3, 143, 17, 64, 0.42, 0.18, -5.5),
    (32, 162, 21, 42, -0.27, -0.46, 6.2),
    (-123, 203, 19, 63, -0.46, -0.49, 4.5),
    (-84, 215, 24, 62, 0.25, -0.29, 5.1),
    (-36, 210, 23, 45, -0.31, 0.64, -6.0),
    (7, 206, 18, 69, 0.43, 0.37, 5.6),
    (82, 177, 12, 49, 0.28, -0.17, -4.9),
    (113, 214, 23, 42, -0.53, 0.47, 5.7),
    (-150, 274, 22, 54, 0.21, 0.41, -5.0),
    (-91, 272, 15, 65, -0.64, -0.24, 5.5),
    # The lower slab breaks along two oblique sets of joints.
    (-64, 259, 10, 22, 0.39, -0.26, 3.9),
    (-47, 263, 12, 17, -0.24, 0.31, -2.9),
    (-37, 272, 6, 14, 0.37, -0.48, 2.3),
    (-61, 278, 12, 29, -0.51, 0.24, 4.1),
    (-73, 288, 9, 23, 0.27, -0.29, -3.3),
    (-50, 304, 8, 17, 0.44, 0.32, -2.4),
    # End-on beds at the return of the eastern ridge.
    (91, 145, 7, 18, 0.38, -0.13, 2.8),
    (103, 151, 9, 26, -0.46, -0.37, -3.7),
    (115, 147, 11, 21, 0.25, -0.19, 3.8),
    (124, 164, 7, 16, -0.32, 0.31, -2.7),
    (107, 172, 10, 12, 0.41, -0.52, 3.2),
    (143, 151, 9, 24, 0.57, -0.37, 3.1),
    (-11, 280, 15, 44, -0.27, 0.28, -4.7),
    (75, 255, 22, 36, 0.38, -0.34, -4.5),
    (135, 258, 21, 52, 0.13, 0.55, 5.6),
)


def bed_ends(section, east, level):
    """Continue broken beds through both sides of the saddle crest."""
    # Measure two intersecting sections once. The shape of the exposed
    # ends, their side walls and the fragments below all follow these
    # sections, even where they cross the highest point of a transect.
    z = level + 107
    face = fetch(section, 1317 + 2.56 * z - 1.31 * east, 1160 + 1.31 * z + 2.56 * east)
    side = fetch(section, 1510 + 1.38 * z + 2.5 * east, 2207 - 2.5 * z + 1.38 * east)
    bank = spurs.blur(face, (1, 2, 4, 8, 16, 32)) - face
    joint = spurs.blur(side, (1, 2, 4, 8, 16)) - side
    trough = np.clip(joint, -2.8, 2.8)
    rock = np.clip(bank, -3.2, 3.2)
    result = np.zeros_like(level)
    # Easting, depth, half width, length, two joint slopes and throw.
    # The first group crosses the rim. The shorter outcrops below are
    # remnants of the same beds with a torn margin on their uphill side.
    for x, depth, width, length, lean, dip, height in (
        (-226, 363, 9, 36, 0.31, -0.67, 4.8),
        (-207, 344, 5, 25, -0.32, 0.24, -4.4),
        (-196, 319, 7, 34, 0.43, 0.52, 4.2),
        (-180, 296, 8, 29, -0.41, -0.38, -4.5),
        (-176, 282, 8, 49, 0.24, -0.58, 4.1),
        (-162, 265, 5, 36, 0.39, 0.42, -3.9),
        (-153, 251, 10, 39, -0.23, -0.31, 4.3),
        (-139, 214, 6, 33, 0.27, 0.54, -3.7),
        (-130, 194, 8, 44, -0.37, 0.14, 4.3),
        (-115, 177, 5, 26, 0.42, -0.73, -4.5),
        (-105, 143, 8, 37, 0.23, -0.42, 4.6),
        (-89, 119, 6, 29, -0.16, 0.57, -4.1),
        (-81, 94, 10, 40, 0.48, -0.33, 4.2),
        (-145, 310, 8, 23, -0.36, 0.44, 4.1),
        (-127, 278, 7, 18, 0.35, -0.54, -3.7),
        (-116, 315, 12, 37, 0.52, -0.34, 4.6),
        (-62, 67, 6, 33, 0.44, -0.33, 4.1),
        (-53, 55, 4, 23, 0.21, 0.54, -3.9),
        (-45, 44, 8, 37, -0.18, 0.63, 4.7),
        (-12, 36, 5, 25, -0.46, -0.27, -4.4),
        (2, 41, 9, 39, 0.25, -0.36, 3.5),
        (18, 47, 6, 30, -0.35, 0.56, -5.2),
        (29, 51, 7, 34, 0.47, -0.19, 4.8),
        (40, 61, 5, 52, -0.38, 0.43, -4.3),
        (48, 75, 8, 27, 0.19, 0.68, 5.1),
        (59, 93, 5, 42, -0.26, -0.23, -4.2),
        (67, 105, 7, 28, 0.46, 0.37, 3.9),
        (-36, 90, 6, 15, -0.37, 0.48, 3.5),
        (-53, 113, 9, 16, 0.52, -0.23, -3.9),
        (-26, 127, 6, 23, 0.13, 0.62, 3.7),
        (-15, 141, 9, 24, -0.38, 0.43, -4.2),
        (-4, 111, 7, 13, 0.15, -0.41, 3.6),
        (21, 95, 9, 16, -0.41, 0.57, 4.4),
        (27, 127, 12, 21, 0.38, -0.48, -3.7),
        (48, 136, 6, 23, -0.25, 0.75, 4.1),
        (-45, 172, 7, 16, -0.42, 0.28, 3.2),
        (13, 172, 9, 29, 0.29, -0.45, 4.3),
        (34, 188, 7, 14, 0.46, 0.32, -3.3),
        # Narrow splinters still attached to the foot of the fall.
        (-62, 187, 4, 14, 0.13, -0.58, 2.7),
        (-55, 196, 6, 9, -0.36, 0.44, 3.1),
        (-30, 158, 4, 11, 0.34, 0.73, 2.9),
        (-24, 170, 3, 8, -0.21, 0.35, 2.4),
        (-18, 206, 6, 19, 0.56, -0.39, 3.7),
        (-3, 211, 4, 10, -0.27, 0.57, 3.2),
        (25, 207, 6, 13, 0.21, -0.53, 3.4),
        (37, 211, 3, 8, 0.42, -0.49, 2.2),
        (56, 152, 5, 11, -0.41, 0.35, 3.2),
        (54, 168, 3, 8, 0.19, 0.38, 2.9),
    ):
        run = slice(*east.searchsorted([x - width - length, x + width + length]))
        cut = np.s_[:, run]
        a, b = east[run] - x, -level[cut] - depth
        s = a - lean * b + 0.68 * trough[cut]
        t = b - dip * a + 0.58 * rock[cut]
        edge = np.minimum(width + s, width - s - 0.21 * t)
        end = np.minimum(t + 0.37 * s, length - t + 0.18 * s)
        edge = np.minimum(edge, end)
        # Outward-facing cap and its broken heel. Retreat behind the
        # side joint, leaving a narrow opening that closes at the toe.
        cap = abs(height) + 0.74 * rock[cut] - 0.43 * trough[cut] - 0.046 * t
        slit = np.minimum(1.9 - abs(edge + 0.95), 0.4 * (length - t))
        step = np.maximum(0, np.minimum(1.73 * edge, cap)) - np.maximum(slit, 0)
        local = result[cut]
        np.copyto(local, np.sign(height) * step, where=abs(step) > abs(local))
    # The fracture follows measured relief and terminates in flat rock.
    return result * np.clip(spurs.blur(abs(bank) + abs(joint), (2, 4, 8)) * 1.5, 0, 1)


def undercuts(p, east, level, relief, support):
    """Recess soft seams beneath the resistant beds of the upper face."""
    # Easting and depth along the wall, half span, dip, exposed thickness
    # and reach of the undercut in metres. The backs of the recesses face
    # the camera, while the undersides of the slabs face down into them.
    for x, depth, span, dip, thickness, reach in (
        (-34.4, 77.5, 7, 0.38, 3.4, 6.6),
        (-11.9, 86.7, 14, -0.32, 5.7, 9.1),
        (37.6, 115.8, 10, 0.46, 4.9, 8.7),
        (-40.3, 134.1, 9, -0.53, 4.1, 7.6),
        (-11.2, 134.3, 13, 0.19, 5.1, 10.8),
        (45.1, 140.4, 6, -0.39, 3.6, 7.2),
        (8.6, 166.8, 12, -0.46, 4.7, 9.4),
    ):
        run = slice(*east.searchsorted([x - span - 7, x + span + 7]))
        j = east.searchsorted(x)
        if j >= len(east) or j == 0:
            continue
        i = level[:, j].searchsorted(-depth)
        if i >= len(level) or i == 0 or not support[i, j]:
            continue
        patch = np.s_[max(0, i - 110) : i + 110, run]
        stone = relief[patch]
        if stone.std() < 0.22:
            continue
        block = p[patch]
        # Work in the plane normal to the shear so that folds on
        # opposing sides of the same cleft slide together.
        dx, dy, dz = (block - p[i, j]).transpose(2, 0, 1)
        across = dx - 0.14 * dy
        flakes = planar(across / 3.1, dz / 3.7, 350 + int(x))
        bed = planar(across / 7.1, dz / 6, 710 + int(depth))
        up = 1.36 * dz + dip * across - 0.71 * bed + 0.65 * flakes
        # Let a second fracture close the opening from the sides. A
        # splinter remains at the exposed heel of the adjacent block.
        side = across - 0.37 * up + 0.44 * flakes
        margin = np.minimum(span + side, span - side - 0.22 * up)
        margin = np.minimum(margin, span - 0.69 * across + 0.58 * up)
        extent = np.clip(margin / 3.4, 0, 1)
        extent *= np.clip((span + 7 - abs(east[run] - x)) / 4, 0, 1)
        # Across a seam the upper bed projects out over a gap, then
        # recedes into its parent. The floor meets a smaller broken lip.
        lip = np.clip((up + 1.7) / 3.4, 0, 1)
        back = np.clip((up + thickness + 5.2) / 4.3, 0, 1)
        top = np.clip((thickness + 5.6 - up) / 5.4, 0, 1)
        offset = extent * (reach + 0.68 * flakes) * (lip - 0.57) * top * back
        offset = offset.astype(np.float32)
        block[..., 0] -= 0.14 * offset
        block[..., 1] -= offset
        stone += offset


def separate_folds(p, east, level):
    """Separate folded returns by easing lateral strain in their strike planes."""
    # Positions and half-spans of the pinched joints in survey metres.
    # The taper, orientation, sampling radius and dip describe the trace
    # across which neighbouring eastings converge.
    for x, depth, width, height, taper, axis, radius, dip in (
        (48.45, 106.5, 1.6, 2.7, 1.0, 2, 2, 0.0),
        (55.0, 137.2, 1.6, 6.0, 1.0, 2, 2, 0.0),
        (82.4, 125.2, 1.9, 2.7, 1.1, 0, 2, 0.25),
        (15.5, 51.8, 3.0, 5.7, 3.0, 0, 2, -0.25),
        (66.5, 100.8, 0.8, 1.6, 1.1, 0, 2, -0.25),
        (9.4, 47.3, 1.65, 3.0, 1.4, 2, 4, 0),
        (35.6, 56.7, 0.8, 1.7, 1.1, 2, 2, 0),
        (27.5, 50.2, 1.8, 3.5, 1.4, 1, 2, 0),
        (23.2, 48.2, 0.9, 1.8, 1.1, 1, 2, 0.25),
        (46.9, 59.6, 1.8, 1.8, 1.1, 0, 2, -0.5),
    ):
        j = east.searchsorted(x)
        if j == len(east):
            continue
        i = level[:, j].searchsorted(-depth)
        rows = slice(max(0, i - 38), i + 39)
        cols = slice(max(0, j - 33), j + 34)
        a = east[cols] - x
        b = level[rows, cols] + depth
        weight = np.clip((width - abs(a)) / taper, 0, 1) * np.clip(
            (height - abs(b)) / taper, 0, 1
        )
        easting = p[rows, cols, 0]
        north = p[rows, cols, 1]
        trace = easting + dip * north
        average = trace
        for step in (1, 2, 4):
            if step > radius:
                break
            for direction in (0, 1) if axis == 2 else (axis,):
                average = 0.25 * (
                    2 * average
                    + np.roll(average, -step, direction)
                    + np.roll(average, step, direction)
                )
        delta = average - trace
        # Keep depth, elevation and the sign of every undercut intact.
        bound = 0.95 * north / 14320
        easting += weight * np.clip(delta, -bound, bound)


def cleavage(p, east, level, relief, support, section=None):
    """Intersect inclined joint planes with the real surface in metres."""
    # Measure the attitude of each block across the whole rib. The
    # large cut flattens its surface but retains sub-metre weathering.
    flakes = relief - spurs.blur(relief, (1, 2, 4))
    throw = np.zeros_like(relief)
    for x, y, span, reach, dip, plunge, rise in BREAKS:
        j = east.searchsorted(x)
        if j >= len(east):
            continue
        i = level[:, j].searchsorted(-y)
        if (
            i >= len(level)
            or relief[max(0, i - 25) : i + 26, max(0, j - 25) : j + 26].std() < 0.22
        ):
            continue
        # Use the same displacement axis on both sides of the fracture.
        axis = np.float32([0.2 if x < 41 else -0.51, -0.87, 0.44])
        run = slice(*east.searchsorted([x - span - reach, x + span + reach]))
        patch = np.s_[max(0, i - 365) : i + 192, run]
        dx, dy = east[run] - x, -level[patch] - y
        weather = flakes[patch]
        # Two lateral joints, an oblique parting and a chipped corner.
        a = dx - plunge * dy + 0.36 * weather
        b = dy - dip * dx - 0.42 * weather
        bounds = np.minimum(1.42 * (span + a), 1.16 * (span - a - 0.16 * b))
        bounds = np.minimum(bounds, 0.84 * span + 0.57 * a + 0.66 * b)
        bounds = np.minimum(bounds, 1.24 * reach - b - 0.31 * a)
        # Fit the plane of this layer to its full footprint. A chipped
        # toe has a different local normal from the intact face above it.
        sample = np.s_[::6, ::6]
        keep = (bounds[sample] > 0) & (b[sample] > 0) & (support[patch][sample] > 0.25)
        points = p[patch][sample][keep]
        if len(points) < 8:
            continue
        center = points.mean(axis=0)
        points -= center
        n = np.linalg.eigh(points.T @ points)[1][:, 0]
        n = 0.87 * np.sign(n @ axis) * n + 0.13 * axis
        depth = (p[patch] - center) @ n / max(0.46, n @ axis)
        plane = 0.88 * rise - 0.036 * np.sign(rise) * b + 0.11 * dip * a
        plane += 0.21 * weather
        delta = np.sign(rise) * (plane - depth)
        lip = np.maximum(0.0, np.minimum(np.minimum(2.1 * b, bounds), delta))
        # Open the joint at the broken margin. Its throat dies where
        # the intersecting face has fallen away.
        notch = np.minimum(-1.65 * b, 0.47 * abs(rise) + 0.28 * b)
        slot = np.maximum(0.0, np.minimum(bounds, notch))
        offset = np.sign(rise) * (np.minimum(lip, 1.44 * abs(rise)) - slot)
        local = throw[patch]
        np.copyto(local, offset, where=np.abs(offset) > np.abs(local))
    if section is not None:
        # Trace the bedding through the freshly exposed blocks. The
        # fractures continue across a joint, including its steep sides.
        # At the return the beds meet the crest end-on.
        def transect(e, h, width, length, row, col, a, b, scale):
            run = slice(*east.searchsorted([e - width - 12, e + width + 12]))
            cut = np.s_[:, run]
            x, y = east[run] - e, level[cut] + h
            face = fetch(section, row + a * y - b * x, col + b * y + a * x)
            seam = spurs.blur(face, (1, 2, 4, 8, 16)) - face
            edge = np.clip((width - abs(x)) / 9, 0, 1)
            edge = edge * np.clip((length - abs(y)) / 12, 0, 1)
            throw[cut] += scale * edge * np.clip(seam, -2.4, 2.7)

        transect(-57, 281, 30, 37, 1126, 1077, 1.49, -2.41, 0.49)
        transect(115, 155, 40, 35, 1680, 1830, 2.41, 1.39, 0.92)
    throw *= support
    if section is not None:
        run = slice(*east.searchsorted([-256, 99]))
        patch = np.s_[level.max(axis=1).searchsorted(-438.0) :, run]
        ends = bed_ends(section, east[run], level[patch])
        throw[patch] += ends
    # Prevent a fractured lip from stretching one survey row over an
    # entire drop. Preserve each break as a sharp, continuous mesh.
    throw = limit(throw, 0.61)
    p[..., 0] += (0.2 - 0.71 * np.clip((east - 28.0) / 26.0, 0, 1)) * throw
    # On the western lip the joints daylight towards the valley.
    west = np.clip((-east - 58.0) / 20.0, 0, 1)
    p[..., 0] -= 0.39 * west * (1.0 - support) * throw
    p[..., 1] -= 0.87 * throw
    p[..., 2] += 0.44 * throw
    relief += throw
    undercuts(p, east, level, relief, support)
    separate_folds(p, east, level)
    # Shed chips from the foot of the actual step into short downhill fans.
    foot = np.maximum(0.0, np.roll(throw, -6, axis=0) - throw - 1.24)
    foot = spurs.blur(foot, (1, 2, 4, 7))
    return np.clip(
        0.6 * foot
        + 0.64 * np.roll(foot, -13, axis=0)
        + 0.33 * np.roll(foot, -27, axis=0),
        0.0,
        1.0,
    )


def exposed_ledges(p, relief):
    """Open the soft beds below six projecting limestone plates."""
    # Across strike, depth and elevation of the exposed lip, half span,
    # dip, joint rake, exposed thickness and recess, all in metres.
    x, y, z = np.moveaxis(p, -1, 0)
    across = x - 0.09 * y
    for e, north, height, span, dip, rake, thickness, reach in (
        (-55.4, 3691.8, -95.9, 13, 0.43, -0.34, 7.5, 8.0),
        (-15.9, 3635.5, -119.3, 20, -0.24, 0.42, 9, 10.2),
        (11.9, 3608.6, -136.1, 14, 0.32, -0.19, 10, 8.8),
        (-29.3, 3589.4, -164.4, 17, 0.54, 0.18, 7, 9.6),
        (36.8, 3583.1, -145.6, 11, -0.51, 0.36, 14, 10.4),
        (82.2, 3534.7, -131.3, 18, -0.38, -0.44, 8, 9.7),
    ):
        mask = (abs(across - e) < 36) & (abs(z - height) < 38)
        run, rise = across[mask] - e, z[mask] - height
        # An oblique parting takes one corner off the free end. Both
        # cheeks of the opening follow the same two planes.
        up = rise - dip * run + 0.31 * np.maximum(0, run - 0.38 * span)
        side = run - rake * up
        width = np.minimum(span - abs(side), 0.78 * span + 0.92 * side + 0.39 * up)
        heel = np.minimum(thickness + 4 - up, up + 9)
        weight = np.clip(np.minimum(width, heel) / 4.5, 0, 1)
        # Pull the cap toward its strike plane and recess the softer
        # layer below it. Keep depth ordered even at hidden returns.
        plane = north - (0.87 + 0.32 * dip) * run + 0.58 * rise
        weight *= np.clip((46 - abs(plane - y[mask])) / 18, 0, 1)
        fit = np.clip(0.68 * (plane - y[mask]), -4.1, 4.1)
        lip = np.clip((up + 1.1) / 2.2, 0, 1)
        shift = weight * (fit + reach * (0.61 - lip))
        y[mask] += shift
        x[mask] += 0.09 * shift
        relief[mask] -= shift


def daylight(p):
    """Four chipped joints where the west-facing beds reach the crown."""
    # Fracture feet and spans in metres. Split along an inclined plane
    # in rock coordinates and taper the throw away from the exposed end.
    for x, y, z, left, right, drop, rake in (
        (192.56, 3777.91, -172.09, 1.25, 2.68, 1.46, -0.22),
        (220.82, 3763.43, -127.94, 2.40, 1.05, 1.74, 0.14),
        (237.54, 3735.79, -100.18, 1.46, 2.02, 1.37, -0.09),
        (260.83, 3734.95, -66.64, 2.88, 1.17, 1.56, 0.21),
    ):
        a, b, h = np.moveaxis(p, -1, 0)
        select = (abs(a - x) < 12) & (abs(b - y) < 22) & (abs(h - z) < 11)
        depth = b[select] - y
        edge = a[select] - x + rake * depth
        chip = np.clip(np.minimum(1 + edge / left, 1 - edge / right), 0, 1)
        grip = np.clip((22 - abs(depth)) / 14, 0, 1)
        base = np.clip((11 - abs(h[select] - z)) / 8, 0, 1)
        h[select] -= drop * chip * grip * base


def _crossings(p, mesh, mask=None):
    """Use Blender's actual quad diagonals, even when rebuilding in place."""
    from mathutils import Matrix
    from mathutils.bvhtree import BVHTree

    mesh.vertices.foreach_set("co", p.ravel())
    # A bulk coordinate write can retain old tessellation in Blender 4.0.
    # An identity transform invalidates that cache without moving the rock.
    mesh.transform(Matrix.Identity(4))
    mesh.update()
    mesh.calc_loop_triangles()
    triangles = np.empty((len(mesh.loop_triangles), 3), np.int32)
    mesh.loop_triangles.foreach_get("vertices", triangles.ravel())
    points = p.reshape(-1, 3)
    local = triangles
    if mask is not None:
        # The original grid stores two triangles per quad, in row order.
        i, j = np.nonzero(mask[:-1, :-1] | mask[:-1, 1:] | mask[1:, 1:] | mask[1:, :-1])
        cells = i * (p.shape[1] - 1) + j
        triangles = triangles.reshape(-1, 2, 3)[cells].reshape(-1, 3)
        ids, indices = np.unique(triangles.ravel(), return_inverse=True)
        points, local = points[ids], indices.reshape(-1, 3)
    tree = BVHTree.FromPolygons(points.tolist(), local.tolist(), all_triangles=True)
    pairs = [(a, b) for a, b in tree.overlap(tree) if a < b]
    return triangles[np.asarray(pairs, dtype=np.int32).reshape(-1, 2)]


def _expand(mask, radii):
    for n in radii:
        for axis in (0, 1):
            indices = np.arange(mask.shape[axis])
            mask = np.maximum(
                mask,
                np.maximum(
                    mask.take(indices - n, axis, mode="clip"),
                    mask.take(indices + n, axis, mode="clip"),
                ),
            )
    return mask


def _average(a, radii):
    for n in radii:
        for axis in (0, 1):
            indices = np.arange(a.shape[axis])
            a = 0.25 * (
                2 * a
                + a.take(indices - n, axis, mode="clip")
                + a.take(indices + n, axis, mode="clip")
            )
    return a


def untangle(p, mesh):
    """Separate true self-crossings while keeping the projecting bed ends."""
    faces = _crossings(p, mesh)
    if not len(faces):
        return
    h, w = p.shape[:2]
    u, v = p[..., 0] / p[..., 1], p[..., 2] / p[..., 1]
    for step in range(40):
        mark = np.zeros((h, w), bool)
        mark.ravel()[faces.ravel()] = True
        r, c = divmod(faces, w)
        top, left = max(0, r.min() - 50), max(0, c.min() - 50)
        window = np.s_[top : r.max() + 51, left : c.max() + 51]
        q = p[window]
        if step < 12:
            # Separate the sheets in the order of the original transects.
            # Most displacement follows the sightline to keep the outline.
            centres = np.stack((r.mean(2), c.mean(2)), axis=-1)
            di, dj = (centres[:, 1] - centres[:, 0]).T
            span = np.maximum(1e-5, np.hypot(di, dj))
            force = np.stack((0.57 * dj / span, di / span, 0.10 * di / span), axis=-1)
            force *= np.minimum(0.09 * span, 0.57)[:, None]
            push = np.zeros_like(q)
            count = np.zeros(q.shape[:2], np.float32)
            for side in (0, 1):
                idx = r[:, side] - top, c[:, side] - left
                np.add.at(push, idx, (2 * side - 1) * force[:, None, :])
                np.add.at(count, idx, 1)
            a, b = np.nonzero(_expand(mark[window], (1, 2)))
            i, j = a + top, b + left
            shift = _average(push, (1,))[a, b] / np.maximum(
                0.22, _average(count, (1,))[a, b, None]
            )
            shift[:, 0] += u[i, j] * shift[:, 1]
            shift[:, 2] += v[i, j] * shift[:, 1]
            q[a, b] += shift + 0.37 * (_average(q, (1,))[a, b] - q[a, b])
            margin = (1, 2, 4, 8, 8)
        else:
            # A fold can close beyond the immediate pair. Fair the remaining
            # pinch over progressively wider neighbourhoods until it clears.
            radii = (1, 2, 4, 8, 16)[: 2 + (step - 12) // 4]
            weight = _average(
                _expand(mark[window], (1, *radii)).astype(np.float32), radii
            )
            change = _average(q, radii) - q
            q += change * np.minimum(0.91, weight[..., None] * 1.25)
            margin = (1, 2, 4, 8, 16, 16)
        faces = _crossings(p, mesh, _expand(mark, margin))
        if not len(faces):
            break


def shoulder_beds(p, section, east, level, along, relief):
    """Expose the long beds of the intermediate spur below its intact rim."""
    run = slice(*east.searchsorted([-62.0, 230.0]))
    if run.start == run.stop:
        return
    rows = along[:, run].max(axis=1).searchsorted(-155.0)
    if rows == len(along):
        return
    patch = np.s_[rows:, run]
    x, h = east[run] - 80, level[patch] + 63
    depth = -along[patch]
    blend = np.clip(np.minimum(depth - 9, 107 - depth) / 16, 0, 1)
    blend *= np.clip(np.minimum(107 + x, 108 - x) / 24, 0, 1)
    blend *= blend * (3 - 2 * blend)
    # A dipping section through intact limestone and a second, steep
    # section across the open joints. Terminate each cap at its fracture.
    face = fetch(section, 1170 - 0.64 * x + 1.53 * h, 1620 + 1.53 * x + 0.64 * h)
    seam = fetch(section, 1185 + 0.33 * x + 1.83 * h, 1650 + 1.83 * x - 0.33 * h)
    radii = (1, 2, 4, 8, 16, 32, 48)
    bed = spurs.blur(face, (1, 2, 4, 8, 16, 32, 64, 64)) - spurs.blur(face, (1, 2))
    fault = spurs.blur(seam, radii) - spurs.blur(seam, (1,))
    stone = (
        1.14 * bed
        + 0.56 * np.minimum(bed, 1.5 + 1.34 * fault)
        + 0.82 * np.minimum(fault, 0)
    )
    stone = limit(stone, 0.64)
    # Rebuild over the broad underlying slope, leaving the toe, back
    # and skyline untouched. Sheltered recesses receive the loose rock.
    local = p[patch]
    axis = np.float32([-0.10, -0.94, 0.32])
    local += blend[..., None] * (
        _average(local, radii) - local + stone[..., None] * axis
    )
    relief[patch] += blend * (spurs.blur(relief[patch], radii) - relief[patch] + stone)


def rebuild(name, p, survey, section, focal, horizon, mesh=None, debris=None):
    """Sample a pitched rock face in metres, with the original projected rim."""
    x, y, z = np.moveaxis(p, -1, 0)
    h, w = y.shape
    u, v = 960 + focal * x / y, horizon - focal * z / y
    depth, grade = (4260, 0.61) if name == "East shoulder" else (3750, 0.73)
    pixel = depth / focal
    slope = np.float32(np.sqrt(1.0 - grade**2))
    # Place an actual column on the summit. Account for the renderer's
    # internal diagonal where a folded quad forms the crest.
    summit = u.ravel()[v.argmin()]
    left = summit - 0.5 * round(2 * (summit - 1080))
    columns = left + 0.5 * np.arange(w, dtype=np.float32)
    rim = spurs.crest(2 * (u - left), v, w, mesh)
    broad = spurs.blur(rim, (1, 2, 4, 8, 16, 32, 48))
    # Keep the changing depth of the ridge. A projecting toe can lie
    # hundreds of metres in front of the neighbouring crest.
    index = np.rint(2 * (u - left)).astype(np.int32).clip(0, w - 1)
    below = v - rim[index]

    def profile(offset):
        take = (below >= offset) & (below < offset + 21)
        edge = np.full(w, np.inf, np.float32)
        np.minimum.at(
            edge,
            index[take],
            y[take] + (below[take] - offset) * (grade * pixel / slope),
        )
        good = np.isfinite(edge)
        edge = np.interp(columns, columns[good], edge[good]).astype(np.float32)
        return spurs.blur(edge, (1, 2, 4, 8, 16, 32, 40))

    front, toe = profile(0), profile(160)

    # Allocate most samples to the steep upper walls. The spacing
    # increases gradually on the long slopes underneath the pass.
    rows = np.arange(h, dtype=np.float32)[:, None] / h
    if name == "High saddle":
        # Extend the close spacing to the lower row of broken shelves.
        rise = pixel * (675 * (rows - 0.9) - 7850 * np.minimum(0, rows - 0.212) ** 2)
    else:
        rise = pixel * (505 * (rows - 0.89) - 2770 * np.minimum(0, rows - 0.43) ** 2)
    east = (columns - 1610) * pixel
    offset = (broad - 950) * (pixel / slope)
    along = rise + 0.39 * offset
    exposure = np.clip((-along - 28.0) / 42.0, 0, 1)
    exposure *= np.clip((east + 230.0) / 40.0, 0, 1) * np.clip(
        (235.0 - east) / 56.0, 0, 1
    )
    level = rise - 0.61 * offset
    relief = strata(name, survey, section, east, level, exposure)
    # Displace normally to the inclined plane. A shelf may project
    # over its base without stretching a row of samples down the cliff.
    back = np.maximum(0.0, along)
    depth_delta = toe - front + 160 * (grade * pixel / slope)
    weight = np.clip(-along * (slope / (225 * pixel)), 0.0, 1.0)
    north = front + grade * along + depth_delta * weight * (2 - weight)
    # Tilt the relief axis toward the camera on steep crags so that
    # an overhang casts a shadow on the measured rock below.
    pitch = grade
    if name == "High saddle":
        pitch = grade - 0.22 * exposure * np.clip((86.0 - east) / 36.0, 0, 1)

    def register():
        elevation = slope * along - 1.32 * back + pitch * relief
        return spurs.register(broad - elevation / pixel, rim)

    # Registration extends the broadest folds far below the crest.
    # Keep the original lower surface fixed as the crown is resampled.
    lower = register()
    crown = np.clip((level + 142.0) / 32.0, 0, 1)
    crown *= np.clip((east + 151.0) / 50.0, 0, 1) * np.clip((191.0 - east) / 44.0, 0, 1)
    crown *= crown * (3.0 - 2.0 * crown)
    i = level.max(axis=1).searchsorted(-200.0)
    patch = np.s_[i:, east.searchsorted(-194.0) : east.searchsorted(212.0)]
    rock = upper_wall(name, section, east[patch[1]], level[patch])
    relief[patch] += crown[patch] * (rock - relief[patch])
    pitch = pitch + crown * (0.49 - pitch)
    north -= np.sqrt(1.0 - pitch**2) * relief
    ground = lower + crown * (register() - lower)
    p[..., 0] = ((columns - 960) / focal) * north
    if name == "High saddle":
        # Displace along the oblique shear plane so overhanging lips
        # cross their footings instead of projecting in camera columns.
        # Follow the turn of the buttress. Beyond the bend the exposed
        # face looks west and an eastward thrust runs along its surface.
        flank = np.clip((east - 24.0) / 28.0, 0.0, 1.0)
        p[..., 0] += (0.33 - 0.92 * flank) * relief * exposure * (1.0 - crown)
    # Side relief fades to zero inside the supporting outline.
    inset = np.clip((ground - rim - 5.0) / 14.0, 0, 1)
    shear = 0.28 if name == "High saddle" else -0.31
    p[..., 0] += shear * crown * inset * relief
    p[..., 1] = north
    p[..., 2] = (horizon - ground) * north / focal

    if name == "High saddle":
        support = np.clip((ground - rim - 13.0) / 23.0, 0, 1) * np.clip(
            (-along - 5.0) / 12.0, 0, 1
        )
        # Along the eastern return the face starts just beneath a thin
        # rim. Keep the skyline fixed, then allow the rock to overhang.
        turn = np.clip((40 - abs(east - 115.0)) / 9, 0, 1)
        turn = turn * np.clip((ground - rim - 3.5) / 6.0, 0, 1)
        support = np.maximum(support, turn * np.clip((-along - 1) / 5.0, 0, 1))
        fans = cleavage(p, east, level, relief, support, section)
        if mesh is not None:
            daylight(p)
            exposed_ledges(p, relief)
            untangle(p, mesh)
    elif name == "East shoulder":
        shoulder_beds(p, section, east, level, along, relief)
        # Ease the depth of the last six metres before the shoulder
        # turns away. Keep every point on the near side on its camera
        # ray, and phase out lateral shear on the reverse slope.
        turn = np.clip((along + 6) / 4, 0, 1) * np.clip((east + 62) / 8, 0, 1)
        turn *= turn * (3 - 2 * turn)
        shift = 0.8 * turn * np.sqrt(1 - pitch**2) * relief
        x += shift * (x / y)
        z += shift * (z / y)
        y += shift
        x += ((columns - 960) / focal * y - x) * (turn * np.clip(along + 1, 0, 1))
    across = np.roll(p, -2, 1) - np.roll(p, 2, 1)
    up = np.roll(p, -2, 0) - np.roll(p, 2, 0)
    n = np.cross(across, up)
    flat = n[..., 2] / np.maximum(0.001, np.linalg.norm(n, axis=-1))
    hollow = spurs.blur(relief, (1, 2, 4, 8, 16)) - relief
    loose = np.clip((flat - 0.53) / 0.36, 0, 1) * np.clip(0.45 + hollow / 2.7, 0, 1)
    loose *= np.clip((ground - rim - 2) / 8, 0, 1)
    grain = 0.49 - 0.26 * np.tanh(hollow / 1.8)
    if name == "High saddle":
        fans *= np.clip((flat - 0.44) / 0.27, 0.0, 1.0)
        loose += fans * (1.0 - loose)
        if debris is not None:
            debris[:] = fans
    return loose, grain


def apply(scene, survey, section, focal=7160, horizon=956):
    """Run after alpine.build and before placing the near spurs."""
    for name in ("East shoulder", "High saddle"):
        mesh = scene.objects[name].data
        width = mesh.loops[3].vertex_index
        p = np.empty((len(mesh.vertices) // width, width, 3), np.float32)
        mesh.vertices.foreach_get("co", p.ravel())
        fans = np.empty(p.shape[:2], np.float32) if name == "High saddle" else None
        loose, grain = rebuild(name, p, survey, section, focal, horizon, mesh, fans)
        mesh.vertices.foreach_set("co", p.ravel())
        for label, values in (("Scree", loose), ("Bed joints", grain)):
            mesh.attributes[label].data.foreach_set(
                "value", values.astype(np.float32, copy=False).ravel()
            )
        for label in ("Shelf", "Fresh snow"):
            if label in mesh.attributes:
                mesh.attributes.remove(mesh.attributes[label])
        mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
        mesh.update()
        if hasattr(mesh, "set_sharp_from_angle"):
            mesh.set_sharp_from_angle(angle=0.39)
        else:
            mesh.use_auto_smooth = True
            mesh.auto_smooth_angle = 0.39
        scene.view_layers[0].update()
        rubble.build(
            scene, name, p, mesh.materials[0], loose, grain, focal, horizon, fans
        )
