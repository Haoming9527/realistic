"""Shape the headwalls, shelves and branching chute below the eastern summit."""

import numpy as np

# Blender loads snow directly from the mountains directory.
if "." in __package__:
    from .. import escarpment, spurs
else:
    import escarpment
    import spurs


def ease(x):
    t = np.clip(x, 0, 1)
    return t * t * (3 - 2 * t)


def upper_shelf(bed, rock, chips, section, east, rise):
    """Trace the broken eastern spur and the bedding that crosses it."""
    patch = np.s_[
        slice(*rise.searchsorted([-209, 70])),
        slice(*east.searchsorted([10, 200])),
    ]
    x, h = east[patch[1]], rise[patch[0], None]
    # The buttress runs obliquely into the upper bench. A lower,
    # cross-dipping fault buries it again under the main snowfield.
    limit = ease((x - 24) / 25) * ease((182 - x) / 29)
    reach = limit * ease((43 - h) / 32) * ease((h + 241 - 1.14 * x) / 32)
    across, along = x - 104, h + 34
    survey = escarpment.fetch(
        section,
        1180 + 2.24 * along - 0.88 * across,
        1900 + 4.04 * across + 1.34 * along,
    )
    bedding = spurs.blur(survey, (1, 2, 4, 8, 16, 20)) - survey
    bedding = 3.8 * np.tanh(bedding / 3.8)
    blocks = bedding - spurs.blur(bedding, (1, 2, 4, 6))
    split = spurs.blur(rock[patch], (1, 2, 4, 7))
    # A short, steep scarp on the lee side and a wider dip slope
    # on the other. Fractures offset the crest and truncate the ends.
    strike = across - 0.44 * along - 0.00067 * along**2
    strike += 1.25 * split + 0.51 * bedding
    lower = ease((-along - 62) / 29)
    width = np.where(strike < 0, 8.6, 4.2) * (1.0 - 0.40 * lower)
    spine = np.clip(1.22 - np.abs(strike) / width, 0, 1)
    # A cross fracture severs the rib. A narrower bed end emerges
    # below the break before descending under the scree.
    spine *= ease((55 - along - 3 * split) / 23)
    spine *= ease((along + 52) / 22) + lower
    loose = np.clip(blocks + 0.36 * chips[patch] - 0.31, 0, 1.2)
    outcrop = 5.2 * spine + 1.01 * bedding + 0.84 * loose
    bed[patch] += reach * outcrop
    return patch, reach, bedding, loose


def headwalls(bed, ice, rock, chips, stock, east, rise, section):
    """Cut the lower benches back under the resistant limestone beds."""
    # Survey coordinates in metres. The broken ledges dip across the
    # pass and turn down at the walls of the individual gullies.
    # Each transect gives the exposed height, the width of the scarp
    # in the inclined section, and the trace of the foot of the wall.
    ledges = (
        (
            14,
            6.3,
            [
                (-124, -174),
                (-101, -143),
                (-88, -126),
                (-79, -128),
                (-66, -112),
                (-51, -91),
            ],
        ),
        (
            9,
            5.1,
            [(-112, -29), (-88, -18), (-72, -27), (-64, -25), (-46, -47), (-20, -38)],
        ),
        (
            16,
            7.6,
            [
                (-65, -228),
                (-49, -220),
                (-36, -218),
                (-16, -246),
                (-9, -269),
                (17, -282),
                (35, -283),
            ],
        ),
        (
            11,
            5.8,
            [(20, -190), (41, -183), (57, -191), (82, -164), (94, -140), (113, -126)],
        ),
        (
            12,
            5.5,
            [
                (92, -210),
                (113, -231),
                (135, -232),
                (156, -248),
                (164, -244),
                (187, -226),
            ],
        ),
    )
    for height, width, trace in ledges:
        ex, level = np.array(trace, np.float32).T
        patch = np.s_[
            slice(*rise.searchsorted([level.min() - 51, level.max() + 49])),
            slice(*east.searchsorted(ex[[0, -1]])),
        ]
        x, h = east[patch[1]], rise[patch[0], None]
        if not x.size or not h.size:
            continue
        fracture = rock[patch]
        fold = spurs.blur(fracture, (1, 2, 4, 8, 14))
        joint = spurs.blur(fracture, (1, 2, 3)) - fold
        offset = h - np.interp(x, ex, level).astype(np.float32)
        distance = offset + 1.75 * fold + 0.52 * joint
        span = ease((x - ex[0]) / 15) * ease((ex[-1] - x) / 18)
        span = span * ease((44 - np.abs(offset)) / 18)
        # Quarrying removes the softer bed under the lip. The upper
        # wall still projects over the ice, shading the heel of the
        # drift. Preserve a fractured return at the exposed bed ends.
        strength = span * (1.0 + 0.24 * np.tanh(0.72 * fold + 0.67 * joint))
        plane = np.clip(0.37 + distance / width, 0, 1)
        toe = 0.73 * plane + 0.27 * ease(plane)
        rise_back = ease((distance + 30) / 26)
        cap = ease((32 - distance) / 23)
        cliff = strength * height * (0.62 * toe * cap - 0.38 * (1 - toe) * rise_back)
        # Resolve the steep returns in metres along the exposed face.
        # Using only uphill distance here would stretch narrow seams
        # across the height of the scarp.
        face = escarpment.fetch(
            section, 1530 + 1.88 * (h + cliff) + 0.62 * x, 2120 + 2.53 * x - 0.67 * h
        )
        split = np.tanh(spurs.blur(face, (1, 2, 4)) - face)
        bed[patch] += cliff + strength * cap * rise_back * (
            0.51 * split + 0.33 * chips[patch]
        )
        # The inner surface falls into the recess while a broader wind
        # lip accumulates below. It thins where the surrounding rock
        # is too steep to feed the bank, leaving exposed buttresses.
        below = np.maximum(-distance, 0)
        heel = np.exp(-below / 9.4)
        drift = np.exp(-(((below - width * 2.3 - 1.7 * fold) / 6.3) ** 2))
        supply = ease((stock[patch] - 0.31) / 0.48)
        bank = (1.35 + 0.86 * np.tanh(joint + fold)) * drift * supply
        ice[patch] += strength * (bank - 0.24 * height * heel * cap)
        ice[patch] -= span * np.maximum(0, joint + 0.42 * fold) * 0.84


def fork_bounds(east, rise):
    """Limits of the bifurcated snow chute on the middle bench."""
    patch = np.s_[
        slice(*rise.searchsorted([-393, 57])),
        slice(*east.searchsorted([-114, 81])),
    ]
    x, h = east[patch[1]], rise[patch[0], None]
    weight = ease((x + 108) / 20) * ease((76 - x) / 19)
    weight = weight * ease((h + 383) / 26) * ease((48 - h) / 32)
    return patch, weight


def split_chute(bed, ice, stock, rock, east, rise, section):
    """Cut the two arms of the snow chute against a faulted buttress."""
    patch, weight = fork_bounds(east, rise)
    x, h = east[patch[1]], rise[patch[0], None]
    if not x.size or not h.size:
        return
    blocks = escarpment.fetch(
        section, 1860 + 2.48 * h + 0.85 * x, 1270 + 3.12 * x - 0.94 * h
    )
    joints = spurs.blur(blocks, (1, 2, 4, 8, 14)) - blocks
    joints = 2.8 * np.tanh(joints / 2.8)
    fracture = joints - spurs.blur(joints, (1, 2, 4))
    fold = spurs.blur(rock[patch], (1, 2, 4, 8))
    # The hard bed breaks into asymmetric blades about its crest.
    # A cross joint cuts the western blade short. Its lower end is
    # exposed again under the rock on the other side of the chute.
    axis = x + 19 - 0.26 * (h + 181) + 1.53 * fold + 0.69 * joints
    spine = np.maximum(0, 1 - np.maximum(axis / 5.1, -axis / 13.2))
    core = weight * ease((h + 231) / 24) * ease((-h - 121) / 23)
    core *= ease((42 - np.abs(axis)) / 17)
    breakage = ease((h + 189 - 0.54 * x + joints) / 6)
    bed[patch] += core * (
        (7.4 + 3.4 * breakage) * spine + 1.18 * joints + 0.46 * fracture
    )
    # At each change of dip, the foot of the rock can undercut the
    # bank. The prevailing wind loads the lee (east) chute more deeply.
    supply = ease((stock[patch] - 0.28) / 0.44)
    for side, levels, trace, width, load in (
        (
            -1,
            [-244, -215, -185, -151, -124, -112, -94, -66],
            [-46, -57, -65, -61, -44, -34, -30, -12],
            10.7,
            3.72,
        ),
        (
            1,
            [-299, -270, -240, -218, -183, -165, -144, -111],
            [29, 24, 11, 9, 11, 3, -8, -18],
            8.7,
            4.86,
        ),
    ):
        wall = np.interp(h, levels, trace).astype(np.float32)
        d = side * (x - wall) + 0.81 * fold + 0.73 * joints
        span = ease((h - levels[0]) / 24) * ease((levels[-1] - h) / 27)
        span = span * weight * ease((36 - np.abs(d)) / 10)
        blade = np.clip(np.minimum((d + 17) / 11, (3 - d) / 5), 0, 1)
        gully = np.clip(np.minimum((d - 0.4) / 2.8, (17 - d) / 10), 0, 1)
        lip = d - 0.55 * fold
        toe = np.clip(np.minimum(lip / width, (32 - lip) / (32 - width)), 0, 1)
        projection = blade * (6.8 + 0.84 * joints + 0.65 * fracture)
        bed[patch] += span * (projection - 3.2 * gully)
        ice[patch] += span * (
            supply * toe * (load + 0.48 * fold) - 1.42 * gully - 0.88 * blade
        )
    # The two chutes share an upper lip and converge on a shelf
    # below the central spur. The lower bank runs out over a longer
    # apron and has a narrow heel against the fractured wall.
    head = h + 89 + 1.60 * (x + 19) + 1.31 * fold
    foot = h + 274 + 0.86 * (x + 19) + 1.12 * fold
    crown = np.clip(np.minimum((head + 21) / 21, (42 - head) / 42), 0, 1)
    apron = np.clip(np.minimum((foot + 38) / 38, (13 - foot) / 13), 0, 1)
    crown *= ease((x + 60) / 19) * ease((16 - x) / 21)
    apron *= ease((x + 68) / 19) * ease((49 - x) / 22)
    bed[patch] -= (1.68 * crown + 2.22 * apron) * weight
    ice[patch] += (3.2 * crown + 3.65 * apron) * supply * weight


def plucked_beds(bed, ice, rock, chips, east, rise, section):
    """Cut the broken heads of two benches and the chute below the spur."""
    area, fade = fork_bounds(east, rise)
    x, h = east[area[1]], rise[area[0], None]
    b, s = bed[area], ice[area]
    survey = escarpment.fetch(
        section, 1530 + 2.42 * h + 0.41 * x, 2020 + 3.91 * x - 1.72 * h
    )
    joint = spurs.blur(survey, (1, 2, 4, 7, 11)) - survey
    fold = spurs.blur(rock[area], (1, 2, 4, 8))
    split = np.tanh(joint * 0.76 + 0.58 * chips[area])
    # Resistant slabs hang above a scooped floor. The ledge closes
    # sharply at its western end and dies away into the lee slope.
    for start, level, dip, width, height in (
        (-89, -122, -0.65, 36, 10.7),
        (-54, -74, 0.87, 25, 7.6),
        (12, -201, -0.34, 41, 8.7),
        (-84, -197, -1.04, 28, 6.6),
    ):
        along = x - start
        below = level + dip * along - h + 1.9 * fold + 0.65 * split
        behind = along + 0.29 * below - 0.73 * fold
        d = np.minimum(below, behind * 1.45)
        span = fade * ease((along + 14) / 9) * ease((width - along) / 12)
        span *= ease((below + 20) / 12) * ease((38 - below) / 16)
        ledge = np.clip((2.3 - d) / 4.5, 0, 1)
        floor = np.clip(np.minimum(d / 2.9, (25 - d) / 20), 0, 1)
        b += span * (height * (0.72 * ledge - 0.57 * floor) + 0.96 * split)
        # Several metres of consolidated snow back up against the
        # scarp. The windward end melts first along the open cross joint.
        pile = np.clip(np.minimum((d + 1.7) / 12, (37 - below) / 24), 0, 1)
        s += span * (height * (0.35 * pile - 0.32 * ledge) - 0.64 * floor)
    # A slab fell down the diagonal joint below the buttress. At the
    # foot of the chute the track broadens into separated debris lobes.
    drop = -h - 212
    centre = np.interp(
        drop, [-35, 10, 33, 77, 119, 169], [-26, -35, -50, -65, -76, -82]
    ).astype(np.float32)
    across = x - centre + 1.07 * fold + 0.41 * split
    half = 5.5 + 0.072 * drop
    span = fade * ease((drop + 24) / 27) * ease((162 - drop) / 44)
    trace = span * ease((half + 4 - np.abs(across)) / 6.4)
    pluck = np.clip(np.minimum((drop + 21) / 22, (49 - drop) / 39), 0, 1)
    gouge = np.clip(np.minimum((across + 7) / 10, (6 - across) / 3.6), 0, 1)
    fragments = np.maximum(0, split + 0.61 * fold + 0.34 * chips[area])
    exposed = trace * (1.16 + 1.03 * np.tanh(fold + 0.54 * split))
    b += trace * (pluck * (3.2 - 12.5 * gouge) + 1.41 * fragments)
    s -= 5.4 * exposed + trace * (2.13 * fragments + 8.9 * pluck)
