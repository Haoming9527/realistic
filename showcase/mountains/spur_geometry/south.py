"""Cut the south col gully through the surveyed rock beds."""

import numpy as np

from . import IN_MOUNTAINS_PACKAGE
from .survey import blur, fetch


def south_bands(survey, q, h, fold):
    """Resolve bedding and cross joints from two walls in the half-metre survey."""
    if IN_MOUNTAINS_PACKAGE:
        from ..saddle import limit
    else:
        from saddle import limit

    def scarp(row, col):
        elevation = fetch(survey, row, col)
        # Work in the wall's own inclined plane. Remove both the long
        # incline and isolated vertical jumps across missing survey posts.
        plane = blur(elevation, (1, 2, 4, 7))
        step = elevation - plane
        spread = blur(abs(step), (2, 4, 8, 16))
        step /= 0.62 + 0.86 * spread
        step = np.clip(step, -1.84, 1.84)
        return 0.41 * step + 0.59 * blur(step, (1,))

    # The first wall projects along the bedding dip. The second crosses
    # it at the transverse joints. Both displace with the parent folds.
    rise = -h + 0.32 * fold
    strike = scarp(1800 + 1.89 * rise - 1.85 * q, 3020 + 1.83 * rise + 2.16 * q)
    cross = scarp(2490 + 2.69 * q + 0.86 * rise, 2360 + 0.94 * q - 2.94 * rise)
    # The projecting bed ends at an oblique plane. Cut a short step
    # behind the resistant layer and leave the opposing side exposed.
    seam = blur(strike - 0.64 * cross, (1, 2))
    hard = np.clip(2.42 * (seam - 0.14), 0.0, 1.0)
    cap = np.minimum(strike, 0.68 * cross + 0.46)
    grain = 0.32 * cap + 0.16 * cross + 0.13 * strike + 0.39 * hard
    return limit(grain - blur(grain, (2, 4, 8)), step=0.31)


def southern_face(east, rise, along, crag, apron, strata, survey):
    """Intersect surveyed rock faces above the widening south col gully."""
    if IN_MOUNTAINS_PACKAGE:
        from ..saddle import limit
    else:
        from saddle import limit

    # Split the surveyed wall into the long fold, the crossfall of the
    # beds and their remaining surface chips. All distances are in metres.
    fold = blur(crag, (1, 2, 4, 8, 16, 24, 36))
    bed = blur(crag, (1, 2, 4, 7)) - fold
    chips = crag - fold - bed
    fall = -rise

    def ramp(t):
        t = np.clip(t, 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t)

    # Continue the fractures at the existing crest notches across the
    # ledges underneath. Slip offsets each bed on opposite sides of the
    # split. Each fault turns where it enters the next resistant stratum.
    opening = np.zeros_like(crag)
    slip = np.zeros_like(crag)
    for x, dip, reach, throw, lean, turn in (
        (-101.0, 0.24, 63.0, 3.2, -0.60, -0.35),
        (-78.0, -0.31, 65.0, 4.1, 0.34, 0.28),
        (-62.0, 0.14, 42.0, 2.8, 0.57, -0.29),
        (-43.0, 0.37, 124.0, 6.7, -0.47, -0.23),
        (-29.0, 0.24, 72.0, 3.1, 0.46, -0.39),
        (-5.0, -0.16, 105.0, 4.8, -0.39, 0.27),
        (17.0, -0.36, 89.0, 4.2, 0.56, 0.32),
        (33.0, 0.19, 60.0, 2.5, -0.28, -0.42),
        (53.0, 0.41, 86.0, 5.4, -0.55, -0.26),
        (76.0, 0.27, 59.0, 3.1, 0.43, 0.24),
    ):
        j = np.searchsorted(east, x)
        drop = -along[:, j : j + 1]
        take = np.s_[:, abs(east - x) < reach * (abs(dip) + abs(turn)) + 23.0]
        path = east[take[1]] - x - dip * drop
        path -= turn * np.maximum(0.0, drop - 0.39 * reach)
        path += 0.37 * bed[take] + 0.12 * chips[take]
        run = ramp((reach - drop) / (0.53 * reach))
        seam = np.maximum(0.0, throw - 1.18 * abs(path) - lean * path)
        core = np.maximum(0.0, 0.39 * throw - 0.87 * abs(path - 0.14 * throw))
        opening[take] = np.maximum(opening[take], run * (0.65 * seam + 0.76 * core))
        slip[take] += (
            run
            * lean
            * np.clip(0.92 * path, -throw, throw)
            * ramp((22.0 - abs(path)) / 13.0)
        )

    # The two sections of the measured north wall meet at different
    # angles. Keep their natural, finite cross joints and let one slab
    # truncate another where a more resistant bed projects through it.
    q = east + 37.0 + 0.24 * slip
    h = fall - 86.0 + 0.37 * slip
    major = fetch(strata, 1740 - 2.18 * h + 1.67 * q, 1860 + 2.18 * q + 1.67 * h)
    cross = fetch(strata, 1570 - 1.17 * h - 3.06 * q, 2210 + 1.17 * q - 3.06 * h)
    major -= blur(major, (1, 2, 4, 8, 16, 32, 48))
    cross -= blur(cross, (1, 2, 4, 8, 16, 24))
    face = blur(major, (1, 2, 3))
    side = blur(cross, (1, 2))
    lip = np.minimum(face, 0.87 * side + 0.59)
    contact = blur(face - 0.87 * side, (1, 2, 4))
    slot = np.maximum(0.0, 1.0 - abs(contact - 0.62)) * np.clip(
        0.34 + 0.28 * side, 0.0, 1.0
    )
    # The fractured edge steps back only on the exposed side. Lose the
    # lip where it reaches the rear of the neighbouring block.
    step = np.clip(1.45 * (contact - 0.48), 0.0, 1.78) * ramp((side + 2.5) / 3.4)
    rock = 0.54 * face + 0.78 * lip + 0.41 * side - 0.82 * slot - 1.02 * opening - step
    rock -= blur(rock, (1, 2, 4, 8, 16, 32, 48))
    flakes = 0.34 * (major - face) + 0.23 * (cross - side) + 0.31 * chips
    wall = fold + 0.46 * bed + (1.04 - 0.33 * apron) * rock

    # Trace each bank separately from the throat to the toe of the fan.
    # The west bank opens faster as the gully enters the lower slope.
    def profile(values):
        return np.interp(fall, (0, 22, 47, 66, 97, 118, 144, 176, 235), values).astype(
            np.float32
        )

    axis = profile((-31, -33, -38, -43, -46, -52, -55, -63, -72))
    west = profile((1, 2, 4, 7, 12, 17, 23, 27, 29))
    east_bank = profile((1, 3, 5, 8, 11, 12, 17, 20, 30))
    offset = east - axis
    width = np.where(offset < 0.0, west, east_bank)
    edge = abs(offset) + 0.55 * side + 0.31 * face
    # Short cross joints enter from either bank. Each has a fresh
    # protruding shoulder and an open slot extending back into the wall.
    # Terminate these cuts at the debris floor to leave the runout clear.
    split = np.zeros_like(crag)
    shoulder = np.zeros_like(crag)
    bank = abs(offset) - width
    for hand, drop, slope, span, reach, throw in (
        (1, 51.0, -0.73, 2.7, 8.2, 1.9),
        (-1, 61.0, 0.54, 4.1, 11.0, 2.4),
        (1, 74.0, -0.41, 3.6, 9.4, 2.6),
        (1, 86.0, 0.68, 2.2, 6.7, 1.4),
        (-1, 93.0, -0.37, 3.4, 8.9, 2.1),
        (1, 103.0, -0.54, 4.3, 13.0, 3.1),
        (-1, 119.0, 0.81, 2.3, 6.7, 1.6),
        (1, 127.0, 0.34, 3.7, 8.2, 2.7),
        (1, 144.0, -0.69, 2.5, 12.0, 2.1),
        (-1, 154.0, -0.55, 4.3, 9.0, 2.8),
        (1, 166.0, -0.38, 3.8, 9.4, 2.6),
    ):
        patch = np.s_[abs(fall[:, 0] - drop) < reach + 2 * span, :]
        across = bank[patch]
        along_bed = (
            fall[patch]
            - drop
            - slope * across
            + 0.28 * side[patch]
            + 0.13 * chips[patch]
        )
        taper = ramp((reach - across) / (0.68 * reach)) * ramp((across + 5.0) / 4.0)
        taper *= ramp((hand * offset[patch] - 1.0) / 3.0)
        cut = np.maximum(0.0, 1.0 - abs(along_bed) / span)
        lip = np.maximum(0.0, 1.0 - abs(along_bed + 1.28 * span) / (0.84 * span))
        split[patch] = np.maximum(split[patch], throw * taper * cut)
        shoulder[patch] = np.maximum(shoulder[patch], throw * taper * lip)
    # Split the inner lip at the real cross-joints instead of blending
    # the bank into an uninterrupted border around the debris.
    erosion = ramp((fall - 28.0) / 18.0) * ramp((196.0 - fall) / 20.0)
    broken = np.clip(0.96 * side - 0.71 * face, -1.18, 1.24)
    edge += 0.94 * (shoulder - split) + erosion * broken
    wall += 0.69 * shoulder - 1.29 * split
    channel = ramp((fall - 12.0) / 23.0) * ramp((1.44 * width - edge) / (0.76 * width))
    floor = profile((-3.4, -6.8, -10.5, -11.0, -10.4, -9.8, -9.2, -8.9, -8.6))
    floor = floor + 0.106 * np.sqrt(offset**2 + 1.3) - 0.036 * offset
    run = offset + 0.48 * side + 0.23 * face
    floor -= np.maximum(0.0, 0.91 - 0.29 * abs(run)) * ramp((121.0 - fall) / 63.0)
    fill = 0.13 * face + 0.16 * bed + 0.08 * side
    # A hard return at the outside of each exposed bed opens a recess
    # behind the fallen blocks. Fines preserve the smallest survey chips.
    recess = np.maximum(0.0, 1.0 - abs(bank - 0.58 * side) / 2.8)
    wall -= erosion * recess * np.clip(1.38 * side - 0.51 * face, -0.81, 1.17)
    fill += 0.085 * erosion * np.tanh(3.8 * (chips + 0.43 * (cross - side)))
    wall += channel * (floor + fill - wall)
    # Collect splinters in the lee of a projecting bed.
    bed_foot = np.clip(0.39 * shoulder + 0.18 * split, 0.0, 1.0) * channel
    # Let the measured crossfall divide the rubble into pockets.
    caught = np.clip(0.86 + 0.17 * bed - 0.10 * side + 0.07 * face, 0.38, 1.0)
    apron[:] = np.maximum(0.46 * apron, channel * ramp((fall - 24.0) / 34.0) * caught)
    apron[:] = np.maximum(apron, bed_foot)
    wall = limit(wall, step=0.38) + flakes * (1.0 - 0.63 * channel)

    # Intersect inclined sections through the two outcrops. Each ends at
    # two oblique joint planes. The unsupported edge projects over a
    # shorter return cut whose floor follows the second survey section.
    projection = np.zeros_like(crag)
    undercut = np.zeros_like(crag)
    for center, drop, dip, lean, span, reach, throw in (
        (-63, 31, 0.54, -0.13, 11, 16, 4.7),
        (-49, 41, -0.32, 0.37, 8, 11, 3.2),
        (-69, 55, -0.72, 0.25, 13, 19, 5.2),
        (-57, 71, 0.41, 0.18, 9, 23, 4.6),
        (-78, 83, -0.28, -0.36, 11, 13, 3.1),
        (-66, 99, 0.69, -0.19, 14, 21, 5.6),
        (-84, 112, -0.62, 0.29, 8, 15, 3.5),
        (-80, 136, 0.29, -0.45, 12, 26, 4.8),
        (-26, 29, -0.56, -0.13, 7, 11, 3.3),
        (-28, 52, 0.71, -0.46, 9, 18, 4.9),
        (-22, 71, -0.43, 0.14, 10, 14, 3.8),
        (-29, 90, -0.59, 0.36, 12, 21, 5.3),
        (-33, 113, 0.28, -0.17, 8, 17, 3.9),
        (-27, 129, -0.82, 0.36, 14, 22, 5.7),
        (-36, 153, -0.52, -0.24, 11, 16, 4.1),
    ):
        patch = np.s_[abs(fall[:, 0] - drop) < 2 * reach + 2 * span, :]
        dx = east - center
        df = fall[patch] - drop
        u = dx - lean * df + 0.36 * face[patch]
        depth = df - dip * dx + 0.42 * side[patch] + 0.16 * face[patch]
        abutment = np.minimum(1.32 * (span + u), 1.14 * (span - u + 0.21 * depth))
        abutment = np.minimum(
            abutment, 0.91 * span - 0.62 * u + 0.25 * depth + 0.34 * side[patch]
        )
        roof = np.minimum(throw * (1.0 + depth / reach) - 0.09 * u, -2.46 * depth)
        roof = np.minimum(roof, reach + depth)
        gap = np.minimum(2.08 * depth, 0.77 * throw - 0.54 * depth + 0.10 * u)
        projection[patch] = np.maximum(projection[patch], np.minimum(roof, abutment))
        undercut[patch] = np.maximum(undercut[patch], np.minimum(gap, abutment))

    # A broken drainage slot passes between the exposed ends. Pinch it
    # out beneath the two wider gravel bars at the foot of the slope.
    course = run + profile((0, 0.3, -0.6, 1.0, -2.0, 3.0, -4.0, 4.0, 5.0))
    slot = np.maximum(0.0, 2.44 - 0.83 * abs(course) + 0.29 * side)
    slot *= np.clip(0.92 + 0.36 * face - 0.28 * bed, 0.0, 1.0)
    slot *= channel * ramp((171.0 - fall) / 54.0)
    boundary = ramp((east + 96.0) / 11.0) * ramp((-east - 17.0) / 8.0)
    boundary = boundary * ramp((fall - 9.0) / 14.0) * ramp((188.0 - fall) / 21.0)
    relief = (projection - undercut) * (1.0 - 0.86 * channel) - slot
    wall += boundary * (limit(wall + relief, step=0.46) - wall)
    apron *= 1.0 - 0.68 * boundary * np.clip(slot + 0.39 * projection, 0.0, 1.0)

    # Keep the short beds on the exposed wall. They die away in the
    # packed gravel and on the softer rock below the east shoulder.
    grain = south_bands(survey, q, h, fold)
    wall += (
        grain
        * (1.0 - 0.73 * channel)
        * (1.0 - 0.37 * apron)
        * (1.0 - 0.28 * ramp((q - 18.0) / 52.0))
    )

    # Keep the exact surveyed rim. The nearest part of each joint tapers
    # only in the final metres beneath its notch, where no new edge can
    # project above the summit or change the far slope.
    height = np.sqrt(np.float32(1.0 - 0.74**2))
    altitude = (
        height * np.minimum(0.0, along) - 1.44 * np.maximum(0.0, along) + 0.74 * crag
    )
    inset = altitude.max(axis=0) - altitude
    weight = ramp((inset - 0.51) / 5.5) * ramp(-along / 2.6)
    return crag + weight * np.minimum(wall - crag, 0.70 * inset)
