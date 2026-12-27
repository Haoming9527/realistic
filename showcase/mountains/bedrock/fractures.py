"""Open joints and undercut exposed limestone on the eastern saddle."""

import numpy as np

from . import fetch, planar, spurs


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
