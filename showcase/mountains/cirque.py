"""Re-survey the east arête on a continuous section pitched up the cirque."""

import numpy as np

if __package__:
    from . import escarpment, spurs
else:
    import escarpment
    import spurs


def ease(x):
    t = np.clip(x, 0, 1)
    return t * t * (3 - 2 * t)


def grid(lo, hi, pitch, lower, upper):
    """Keep the whole return slope, spending most samples on the front."""
    core = np.arange(lo, hi, pitch, dtype=np.float32)

    def ends(count, reach):
        i = np.arange(1, count + 1, dtype=np.float32)
        return pitch * i + (reach - pitch * count) * (i / count) ** 2

    return np.r_[lo - ends(*lower)[::-1], core, core[-1] + ends(*upper)]


def foundation(u, height, depth, catch, cols, rise):
    """Recover the old spurs and drainage basins in a pitched coordinate frame.

    Survey rows cross the view obliquely. Intersect each row with the
    same set of vertical planes before measuring the uphill distance.
    Keep the nearest wall at a jump and discard detail below about 7 m.
    """
    rays = np.arange(cols[0] - 1, cols[-1] + 2, 2, dtype=np.float32)
    y, z, old = np.empty((3, len(u), len(rays)), np.float32)
    for i, line in enumerate(u):
        y[i] = np.interp(rays, line, depth[i])
        z[i] = np.interp(rays, line, height[i])
        old[i] = np.interp(rays, line, catch[i])
    along = 0.80 * y + 0.60 * z
    out = -0.60 * y + 0.80 * z
    levels = np.arange(rise[0] - 1, rise[-1] + 2, 1, dtype=np.float32)
    wall, firn = np.empty((2, len(levels), len(rays)), np.float32)
    for j, line in enumerate(along.T):
        ind = np.flatnonzero(np.diff(np.maximum.accumulate(line), prepend=-1e6) > 0)
        wall[:, j] = np.interp(levels, line[ind], out[ind, j])
        firn[:, j] = np.interp(levels, line[ind], old[ind, j])
        # Beyond a truncated transect continue down the return slope.
        wall[:, j] -= 1.18 * np.maximum(0, levels - line[ind[-1]])
        wall[:, j] += 0.55 * np.minimum(0, levels - line[ind[0]])
    r = rise[:, None] - levels[0]
    c = (cols - rays[0]) * 0.5
    wall = escarpment.fetch(spurs.blur(wall, (1, 2, 4, 6, 7)), r, c)
    firn = escarpment.fetch(spurs.blur(firn, (1, 2, 3)), r, c)
    return wall, firn


def fracture(survey, section, east, rise):
    """Intersect surveyed benches with a second set of dipping bed ends."""
    x = east.clip(-276, 273)
    h = (rise[:, None] + 165).clip(-424, 420)
    # The half-metre section stores distance *into* the limestone.
    # Its broad folds follow the old watershed, its beds retain the
    # original relative heights and step back along the second strike.
    bedding = spurs.bedding(section)
    slab = escarpment.fetch(
        bedding, 1200 + 2.32 * h + 0.56 * x, 1550 + 2.32 * x - 0.56 * h
    )
    joint = spurs.section(survey, x, h, -0.61, 0.59, 3660, 1650)
    # In a raw height survey, a vertical wall can appear as a jump
    # of many metres at a single post. Spread these steps over the
    # slope, retaining individual flakes where the bed is resolved.
    ramp = spurs.blur(joint, (1, 2, 4))
    shoulder = spurs.blur(ramp, (6, 10))
    flakes = joint - ramp
    joint = shoulder + 1.32 * np.tanh((ramp - shoulder) / 1.32)
    joint += 0.39 * np.tanh(flakes / 0.39)
    contact = spurs.blur(slab - joint, (1, 2, 4, 7))
    relief = 0.84 * slab - 0.44 * np.maximum(slab - joint - 0.82, 0)
    relief -= 1.30 * ease((contact - 0.95) / 1.25)
    # Fine broken lips remain exposed on both sides of the contact.
    splinter = joint - spurs.blur(joint, (1, 2, 4))
    relief += 0.44 * splinter
    relief -= spurs.blur(relief, (1, 2, 4, 8, 16, 32, 48))
    return relief, splinter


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


def avalanche_tracks(bed, pack, rock, chips, east, rise, exposed):
    """Split the descending snow around hard beds and cut through the crust."""

    # Cross sections are in metres in the inclined survey. Follow the
    # broken bed ends, then route the flumes past their projecting noses.
    def strip(path, margin):
        ex, levels = np.asarray(path, dtype=np.float32).T
        area = np.s_[
            slice(*rise.searchsorted([levels[-1], levels[0]])),
            slice(*east.searchsorted([ex.min() - margin, ex.max() + margin])),
        ]
        x, h = east[area[1]], rise[area[0], None]
        centre = np.interp(h, levels[::-1], ex[::-1]).astype(np.float32)
        t = (levels[0] - h) / (levels[0] - levels[-1])
        return area, x - centre, t

    # A dipping slab has a broad west face and an abrupt broken return.
    # Track the exposed strike below the ice, removing only the volume
    # of snow displaced by solid limestone. Keep the loose upper blocks.
    beds = (
        (5.5, 9.7, [(-46, 94), (-54, 83), (-58, 75), (-73, 63)]),
        (3.6, 7.1, [(126, -22), (120, -39), (116, -44), (110, -64)]),
        (3.1, 6.2, [(-18, -45), (-24, -72), (-36, -100)]),
        (4.2, 7.8, [(-59, -26), (-76, -55), (-86, -62)]),
        (4.5, 11.4, [(128, -121), (120, -147), (103, -164), (96, -192)]),
        (3.2, 8.7, [(109, -141), (104, -152), (92, -163)]),
        (5.3, 10.5, [(164, -148), (151, -161), (146, -175), (135, -191)]),
        (4.7, 8.6, [(95, -179), (87, -196), (69, -211), (61, -236)]),
        (5.2, 10.8, [(114, -227), (121, -248), (120, -258), (130, -283)]),
        (5.7, 9.4, [(95, -257), (102, -272), (103, -287), (115, -308)]),
        (3.8, 7.9, [(161, -267), (171, -291), (177, -301)]),
        (4.7, 7.5, [(95, -311), (82, -344), (68, -356), (58, -386)]),
    )
    for width, height, path in beds:
        site, across, t = strip(path, 15)
        blocks = rock[site]
        joint = spurs.blur(blocks, (1, 2, 4, 6))
        seams = np.tanh(blocks - joint + chips[site])
        d = across + 1.48 * joint + 0.42 * seams
        edge = np.maximum(-d / width, d / (0.48 * width))
        tip = np.minimum(t * 5, (1 - t) * 2.8)
        blade = np.clip(np.minimum(tip, 1.02 - edge), 0, 1)
        ridge = blade * (0.88 * height + 1.42 * seams + 1.72 * np.tanh(joint))
        # A foot emerges in steps along transverse joints of the bed.
        ridge += 0.91 * np.minimum(1, 3 * blade) * np.maximum(0, seams)
        bed[site] += ridge
        bank = np.clip(1 - np.abs(d / width - 0.59) / 0.88, 0, 1)
        load = ease(tip) * bank * ease(pack[site] / 1.33)
        pack[site] = np.maximum(0, pack[site] + 0.21 * height * load - ridge)

    # Late slides strip the loose winter load down to older compacted
    # ice. Material displaced to the outside of the bend accumulates as
    # a raised lateral levee and falls out at the toe in a wider apron.
    tracks = (
        (3.4, 1.9, [(-44, 102), (-50, 85), (-51, 73), (-57, 52)]),
        (3.1, 2.2, [(-54, 110), (-64, 86), (-79, 73)]),
        (4.1, 2.9, [(140, -22), (129, -36), (127, -49), (121, -67)]),
        (3.1, 1.9, [(-9, -32), (-21, -64), (-32, -86), (-52, -110)]),
        (3.7, 2.1, [(-61, -21), (-73, -32), (-85, -54), (-101, -68)]),
        (
            4.8,
            3.5,
            [
                (126, -111),
                (113, -134),
                (103, -145),
                (98, -160),
                (80, -182),
                (70, -203),
                (42, -237),
            ],
        ),
        (3.2, 2.6, [(121, -120), (107, -130), (95, -148), (80, -158), (72, -188)]),
        (
            5.7,
            3.9,
            [
                (140, -124),
                (129, -146),
                (126, -164),
                (105, -182),
                (91, -207),
                (64, -232),
            ],
        ),
        (3.7, 2.8, [(144, -140), (136, -158), (131, -177), (116, -198)]),
        (
            4.4,
            3.3,
            [
                (149, -229),
                (134, -246),
                (114, -265),
                (109, -283),
                (116, -311),
                (119, -343),
            ],
        ),
        (3.2, 2.5, [(134, -231), (126, -254), (104, -265), (99, -289)]),
        (
            4.1,
            3.2,
            [
                (184, -222),
                (177, -245),
                (157, -261),
                (143, -300),
                (150, -332),
                (165, -376),
            ],
        ),
        (3.8, 2.3, [(81, -290), (68, -317), (72, -337), (54, -361), (39, -384)]),
    )
    for width, depth, path in tracks:
        site, across, t = strip(path, 24)
        ice = pack[site]
        joint = spurs.blur(rock[site], (1, 2, 4, 8, 12))
        fine = rock[site] - spurs.blur(rock[site], (1, 2, 4))
        axis = across + 0.89 * joint + 0.13 * fine
        breadth = width * (0.85 + 0.74 * t + 0.14 * np.tanh(joint))
        d = axis / breadth
        flow = ease(t * 4.6) * ease((1 - t) * 3.5)
        floor = np.clip(np.minimum(1 + d, 1 - 1.42 * d), 0, 0.87)
        shoulder = np.clip(1 - np.abs(d - 0.83) / 0.52, 0, 1)
        shoulder += 0.41 * np.clip(1 - np.abs(d + 1.13) / 0.36, 0, 1)
        fill = np.clip(1 - np.abs(d) / 1.8, 0, 1)
        supply = ease((ice - 0.06) / 0.98)
        cut = depth * flow * floor * (0.91 + 0.14 * np.tanh(fine))
        shoulder *= 0.41 * depth * flow
        apron = depth * fill * ease((t - 0.65) * 4.6) * ease((1 - t) * 6.3)
        ice += supply * (shoulder + 0.45 * apron - cut)
        np.maximum(ice, 0, out=ice)
        old = ease((cut - 0.11 - 0.14 * fine) / 1.09) * ease(ice / 0.58)
        np.maximum(exposed[site], old, out=exposed[site])


def lower_shelf(x, h):
    """Leave the summit, the west shoulder and the deep apron intact."""
    ends = ease((x + 85) / 13) * ease((182 - x) / 13)
    foot = -336 - 25 * ease((x + 8) / 78)
    return ends * ease((h - foot) / 22) * ease((-h - 26) / 21)


def slab_releases(bed, pack, rock, chips, east, rise, section, exposed):
    """Release unsupported slabs over broken transverse ribs of limestone."""
    # Each fracture starts at an exposed bed end. Its path crosses the
    # gullies, widening below the break, then terminates on the next shelf.
    # Coordinates and the uphill and downhill widths are in metres.
    joints = (
        (2.7, 4.4, [(-15, -31), (-16, -58), (-21, -74), (-20, -94)]),
        (5.5, 2.0, [(-50, -59), (-45, -71), (-34, -82), (-31, -103)]),
        (4.1, 8.5, [(-65, -145), (-78, -166), (-92, -174), (-107, -199)]),
        (3.7, 2.2, [(-91, -201), (-83, -223), (-69, -236), (-55, -243)]),
        (2.4, 6.2, [(-41, -276), (-33, -287), (-29, -305), (-14, -319)]),
        (7.9, 3.5, [(-6, -278), (-4, -302), (4, -324), (2, -343), (9, -358)]),
        (4.2, 7.3, [(14, -274), (22, -292), (36, -302), (45, -324)]),
        (7.8, 2.3, [(77, -291), (65, -308), (61, -324), (45, -347), (42, -363)]),
        (3.4, 5.9, [(40, -216), (53, -230), (55, -250), (71, -267)]),
        (2.2, 6.1, [(76, -151), (83, -178), (77, -202), (81, -226)]),
        (6.6, 4.7, [(112, -198), (108, -217), (93, -236), (94, -257), (80, -280)]),
        (2.3, 4.8, [(144, -171), (133, -197), (125, -205)]),
        (7.1, 4.6, [(130, -250), (121, -277), (121, -295), (108, -317)]),
        (3.3, 9.2, [(151, -252), (162, -274), (162, -298), (177, -313)]),
        (5.7, 3.2, [(128, -298), (134, -316), (147, -325), (150, -343)]),
    )
    for head, toe, path in joints:
        ex, levels = np.asarray(path, np.float32).T
        site = np.s_[
            slice(*rise.searchsorted([levels[-1], levels[0]])),
            slice(*east.searchsorted([ex.min() - 29, ex.max() + 29])),
        ]
        x, h = east[site[1]], rise[site[0], None]
        wall, drift = bed[site], pack[site]
        bank = spurs.blur(ease(drift / 1.52), (1, 2, 4, 8, 12, 18))
        reach = lower_shelf(x, h) * ease(bank / 0.20)
        axis = np.interp(h, levels[::-1], ex[::-1]).astype(np.float32)
        stone = escarpment.fetch(
            section, 1680 + 2.53 * h + 0.59 * x, 1820 + 2.61 * x - 1.18 * h
        )
        rubble = spurs.blur(stone, (1, 2, 4, 8)) - stone
        fold = spurs.blur(rock[site], (1, 2, 4, 8))
        split = np.tanh(0.71 * rubble + 0.54 * chips[site])
        t = (levels[0] - h) / (levels[0] - levels[-1])
        d = x - axis + 1.48 * fold + 0.82 * split
        width = head + (toe - head) * t + 1.37 * np.tanh(fold)
        # Triangular section, steep on the dip side. Frost shatters
        # individual corners along the cross joint. Dislodge the snow
        # above the rib, leaving deep drifts beyond the broken slab.
        side = np.maximum(-0.79 * d, 1.27 * d)
        end = np.minimum(t * 4.8, (1 - t) * 3.9)
        crest = np.clip(np.minimum(end, 1.17 - side / width), 0, 1)
        fragments = np.maximum(0, split + 0.45 * chips[site])
        blade = reach * crest * (4.4 + 2.6 * np.tanh(fold) + 1.96 * fragments)
        apron = reach * ease((width + 4.9 - side) / 5.8) * ease(end)
        cut = apron * (4.6 + 1.86 * split + 1.48 * np.tanh(rubble))
        wall += blade + apron * (1.27 * fragments + 0.54 * split)
        lost = np.minimum(drift, cut + blade)
        drift -= lost
        # Chunks pile up lower down the runout against the wider
        # shoulder. The deposited snow covers any old exposed ice.
        caught = ease((width + 9 - np.abs(d - 2.8)) / 8)
        caught *= ease((t - 0.67) / 0.15) * ease((1 - t) / 0.19)
        fill = reach * caught * ease(drift / 1.14) * (1.94 + 0.84 * split)
        drift += fill
        exposed[site] *= 1 - ease(fill / 0.58)


def spring_thaw(bed, pack, rock, chips, east, rise, section, exposed):
    """Open the sunward ends of fractures and shed ice into their lee."""
    site = np.s_[
        slice(*rise.searchsorted([-423, 14])),
        slice(*east.searchsorted([-123, 201])),
    ]
    x, h = east[site[1]], rise[site[0], None]
    b, ice = bed[site], pack[site]
    span = lower_shelf(x, h)
    fissure = escarpment.fetch(
        section, 1850 + 2.86 * h - 0.71 * x, 1570 + 3.65 * x + 1.85 * h
    )
    flake = spurs.blur(fissure, (1, 2, 4, 8)) - fissure
    tooth = np.tanh(0.86 * flake + 0.39 * chips[site])
    crack = spurs.blur(rock[site], (1, 2, 4))
    crack -= spurs.blur(crack, (4, 8, 13))
    # Wider ice resists heating. Beneath a thin shelf the sun warms
    # individual broken blocks and meltwater follows their open joints.
    cover = ease(ice / 1.52)
    close = spurs.blur(cover, (1, 2, 4, 8, 11))
    margin = span * ease((0.87 - close) / 0.47) * ease(close / 0.24)
    heat = ease((0.69 * crack + tooth - 0.04) / 0.86)
    melt = np.minimum(ice, margin * heat * (1.48 + 1.18 * tooth))
    ice -= melt
    b += margin * heat * (0.68 + 0.53 * tooth)
    # Small pieces come to rest down-slope in open joints. A thick
    # bank extends onto ledges under it and shelters ice from ablation.
    ahead = np.arange(len(ice)) + 8
    bank = spurs.blur(cover, (1, 2, 4)).take(ahead, axis=0, mode="clip")
    seat = ease((-0.52 * crack - tooth - 0.08) / 0.62)
    fill = bank * seat * margin * ease((close - 0.18) / 0.28)
    ice += 1.36 * fill
    exposed[site] *= 1 - ease(fill / 0.63)


def settle_banks(bed, pack, east, rise, exposed):
    """Settle the broad snowfields between the two exposed shoulders."""
    x, h = east, rise[:, None]
    west = ease((-x - 21) / 23) * ease((h + 351) / 38) * ease((58 - h) / 32)
    east_bank = ease((x - 46) / 23) * ease((h + 438) / 38) * ease((7 - h) / 24)
    span = (west + east_bank) * ease((x + 245) / 21) * ease((210 - x) / 22)
    # Loose powder bridges short breaks. A large continuous catchment
    # is required before the pack can cover a projecting block.
    cover = ease(pack / 1.37)
    seat = spurs.blur(cover, (1, 2, 4, 6))
    field = spurs.blur(seat, (5, 9, 14))
    bank = span * ease((field - 0.33) / 0.49)
    surface = bed + pack
    top = spurs.blur(surface, (1, 2, 4, 6, 8))
    fill = 1.42 * ease((seat - 0.55) / 0.37)
    # The centre settles into a long hollow. A sharper shoulder survives
    # beside the rock where wind loading exceeds the rate of settlement.
    hollow = spurs.blur(field, (9, 16, 22))
    drop = 1.78 * ease((hollow - 0.57) / 0.43)
    target = top - bed + fill - drop
    pack += bank * (np.maximum(0, target) - pack)
    # Small patches unsupported across more than one block slough off.
    pack *= 1 - span * (1 - ease((seat - 0.11) / 0.25))
    exposed *= 1 - 0.71 * bank * ease(pack / 2.1)
    return bank


def drift(wall, firn, rock, chips, east, rise, section=None, exposed=None):
    """Fill sheltered ground to a smoother surface. High ribs pierce the pack."""
    bed = wall + rock
    seat = spurs.blur(bed, (1, 2, 4, 8, 12))

    def support(field):
        dx = np.gradient(field, axis=1) / np.gradient(east)
        dr = np.gradient(field, axis=0) / np.gradient(rise)[:, None]
        return (0.80 - 0.60 * dr) / np.sqrt(1 + dx * dx + dr * dr)

    # A bench must support the snow across several metres. The measured
    # snowfields determine where enough material reaches it to accumulate.
    hollow = np.tanh((spurs.blur(seat, (8, 16, 32)) - seat) / 2.6)
    grade = support(seat)
    stock = firn + 0.19 * hollow + 0.64 * (grade - 0.74)
    stock = np.minimum(stock, 0.48 + 1.64 * (grade - 0.59))
    # The exposed ends of competent beds survive above the eroded
    # shelf. Follow their surveyed strike over a few metres, cutting
    # the ends back along individual cross joints.
    swell = spurs.blur(rock, (1, 2, 4))
    ledge = swell - spurs.blur(swell, (8, 12, 18))
    rib = ease((ledge + 0.16 * (rock - swell) - 0.38) / 0.99)
    tip = ease((rock - swell + 0.25 * chips + 0.35) / 0.80)
    bed += rib * (2.35 + 0.64 * tip + 0.27 * chips)
    if section is not None:
        patch, reach, bedding, loose = upper_shelf(
            bed, rock, chips, section, east, rise
        )

    # A westerly wind crosses the dipping beds, dropping snow in
    # the lee of each spur. Measure shelter above the local bench
    # along the wind's path. The far edge of each wind shadow falls
    # by about 18 cm for every metre downwind.
    obstacle = spurs.blur(bed - seat, (1, 2, 3))
    shelter = np.zeros_like(bed)
    for span in (4, 8, 14, 23, 36, 50):
        drop = (span + 3) // 4
        upwind = obstacle[drop:, :-span]
        lee_side = shelter[:-drop, span:]
        np.maximum(lee_side, upwind - 0.048 * span, out=lee_side)
    lee = spurs.blur(np.maximum(0, shelter - 0.26 * obstacle), (1, 2, 4, 6))
    charge = ease((stock - 0.34) / 0.39)
    ice = seat + 5.1 * (stock - 0.47) + 0.19 * swell
    ice += charge * (0.41 + 0.65 * hollow + 1.74 * np.tanh(lee / 1.85))
    ice -= 0.40 * rib
    ice += 0.105 * chips + 0.073 * (rock - swell)
    # The exposed upper shelf retains a thinner mantle. Snow lodges
    # behind individual projecting beds, leaving the windward ends
    # and loose fragments protruding through the narrow drifts.
    if section is not None:
        shadow = spurs.blur(shelter[patch] - obstacle[patch], (1, 2, 4))
        tucked = ease((shadow - 0.14) / 1.86)
        ice[patch] += reach * (1.07 * tucked - 1.64 - 0.16 * bedding - 0.23 * loose)
        headwalls(bed, ice, rock, chips, stock, east, rise, section)
        split_chute(bed, ice, stock, rock, east, rise, section)
        # At the lower benches the ice retreats from projecting noses
        # of stone. Measure both convexity and support on the finished
        # bed so that a steep runnel can still trap a continuous bank.
        lip = spurs.blur(bed, (1, 2, 4))
        nose = lip - spurs.blur(lip, (3, 6, 10))
        lower = ease((-rise[:, None] - 61 - 84 * ease((east + 28) / 65)) / 43)
        lower *= ease((rise[:, None] + 412) / 65) * ease((east + 158) / 53)
        scour = lower * ease((nose - 0.07) / 0.94) * ease((0.74 - support(lip)) / 0.43)
        ice -= 1.54 * scour
        plucked_beds(bed, ice, rock, chips, east, rise, section)

    # The chalky ice edge rounds over to a steep toe above the rock.
    # Preserve the heel of a bank where it meets an uphill obstacle.
    depth = np.maximum(ice - bed, 0) * ease((stock - 0.26) / 0.22)
    pack = depth + 0.51 * ease(depth / 0.63)
    if section is not None:
        pack -= 0.38 * scour * ease(depth / 0.63)
        pack[patch] -= reach * (0.47 - 0.29 * tucked) * ease(depth[patch] / 0.63)
        # A remnant needs a continuous supporting shelf. Slough away
        # isolated pockets and taper the broken lips into the wall.
        area, weight = fork_bounds(east, rise)
        slope = support(spurs.blur(bed + pack, (1, 2, 4)))[area]
        stable = ease((slope - 0.49) / 0.2) * ease((pack[area] - 0.14) / 1.05)
        bearing = spurs.blur(stable, (1, 2, 4, 6))
        pack[area] *= 1 - weight * (1 - ease((bearing - 0.10) / 0.34))
        if exposed is not None:
            avalanche_tracks(bed, pack, rock, chips, east, rise, exposed)
            slab_releases(bed, pack, rock, chips, east, rise, section, exposed)
            spring_thaw(bed, pack, rock, chips, east, rise, section, exposed)
            settled = settle_banks(bed, pack, east, rise, exposed)
    terrain = bed + pack
    snow = ease(pack / 0.34) * (0.74 + 0.26 * ease(pack / 2.4))
    retention = ease((support(terrain) - 0.20) / 0.32)
    if exposed is not None:
        # Compacted ice survives the steep cut against the outer bank
        # when the old layer continues for metres beneath the channel.
        wall = spurs.blur(exposed, (1, 2, 4))
        retention = np.maximum(retention, ease(wall / 0.16) * ease(pack / 1.8))
        if section is not None:
            retention = np.maximum(retention, settled * ease(pack / 1.71))
    snow *= retention

    # Meltwater wets the exposed stone below a drift. Sample the ice
    # uphill of this point so only its foot carries a strong contact.
    bank = spurs.blur(ease(pack / 1.48), (1, 2, 3))
    above = bank.take(np.arange(len(bank)) + 5, axis=0, mode="clip")
    contact = ease((0.64 * above + 0.36 * bank) / 0.71)
    contact *= 1.0 - ease(pack / 1.05)
    scree = ease((grade - 0.62) * 3.4) * ease(0.43 + 0.57 * hollow)
    if section is not None:
        contact[patch] *= 1.0 - reach * (1.0 - 0.64 * tucked)
        scree[patch] = np.maximum(scree[patch], reach * np.minimum(1, loose))
    grain = 0.47 + 0.26 * np.tanh(0.51 * rock + chips)
    return terrain, snow, scree, grain, contact


def fit_rim(rows, top):
    """Carry the long folds of the watershed into the face.

    Match each wavelength of the rim to a ridge of the same scale.
    Using the unsmoothed rim to measure the distance to a broad fold
    would emboss every tooth of that rim on the snow below it. A short
    bed end instead dies out over its own width. A Gaussian falloff has
    zero slope at the join and the width bound keeps levels in order.
    """
    for radii, reach in (
        ((1, 2, 4, 8, 16, 24, 32, 48, 54, 58, 47), 108),
        ((1, 2, 4, 8, 16, 24, 32, 36), 34),
        ((1, 2, 4, 8, 12, 15), 11),
        ((1, 2, 4, 6), 5),
        ((), 1.6),
    ):
        tip = rows.min(axis=0)
        correction = spurs.blur(top - tip, radii)
        line = spurs.blur(tip, radii)
        extent = reach + 1.42 * np.abs(correction)
        distance = np.maximum(0, rows - line) / extent
        rows += correction * np.exp(-distance * distance)
    return rows


def retain_on_shelf(p, snow, east, rise):
    """Check the final direction of gravity on both arms of the chute."""
    # Use the actual adjacent faces after fitting the rim. A steep
    # projecting edge cannot retain powder from an upward-facing
    # neighbour through interpolation across their shared vertices.
    area, weight = fork_bounds(east, rise)
    q = p[area]
    across = np.diff(q, axis=1)
    uphill = np.diff(q, axis=0)
    # Test both diagonals of a non-planar quad. An average normal
    # can miss a downward-facing triangular lip.
    up = np.ones((len(q) - 1, q.shape[1] - 1), np.float32)
    for a in (across[:-1], across[1:]):
        for b in (uphill[:, :-1], uphill[:, 1:]):
            n = np.cross(a, b)
            z = n[..., 2] / np.maximum(np.linalg.norm(n, axis=2), 1e-6)
            np.minimum(up, z, out=up)
    corners = np.ones_like(weight)
    for i, j in ((0, 0), (1, 0), (0, 1), (1, 1)):
        adjacent = corners[i : i + len(up), j : j + up.shape[1]]
        np.minimum(adjacent, up, out=adjacent)
    seat = ease((corners - 0.45) / 0.10) * snow[area]
    # The shelf needs support over several metres. A scatter of
    # individual upward facets in a wall cannot anchor a drift.
    extent = spurs.blur(seat, (1, 2, 4, 6, 8))
    snow[area] += weight * (seat * ease((extent - 0.44) / 0.24) - snow[area])


def melt_margin(p, snow, rock, east, rise, section):
    """Open a melt channel along the actual foot of the exposed beds."""
    patch = np.s_[
        slice(*rise.searchsorted([-450, 48])),
        slice(*east.searchsorted([-143, 199])),
    ]
    x, h = east[patch[1]], rise[patch[0], None]
    q = p[patch]
    field = snow[patch]
    fold = spurs.blur(rock[patch], (1, 2, 4, 8))
    # Keep the winter deposits above the heated rock intact. Distance
    # along the pitched section is measured in metres on either side
    # of the continuous snow, ignoring individual exposed grains.
    extent = ease((x + 132) / 26) * ease((196 - x) / 17)
    extent = extent * ease((h + 438) / 45)
    extent *= ease((-h - 4 - 83 * ease((x + 41) / 75)) / 46)
    bank = spurs.blur(field, (1, 2, 3))
    cover = bank > 0.43
    edge = np.abs(np.gradient(bank, axis=0)) + np.abs(np.gradient(bank, axis=1))
    distance = np.minimum(8, np.abs(bank - 0.43) * 0.33 / (edge + 0.001))
    # Propagate the shortest crossfall to the rim. The two directions
    # have different post spacings. Stop beyond the width of a drift.
    for _ in range(22):
        next_d = distance.copy()
        for r, c, ds in ((1, 0, 0.34), (0, 1, 0.262), (1, 1, 0.43), (1, -1, 0.43)):
            here = np.s_[r:, max(0, c) : distance.shape[1] + min(0, c)]
            there = np.s_[
                : len(distance) - r, max(0, -c) : distance.shape[1] - max(0, c)
            ]
            np.minimum(next_d[here], distance[there] + ds, out=next_d[here])
            np.minimum(next_d[there], distance[here] + ds, out=next_d[there])
        distance = next_d
    d = np.where(cover, distance, -distance)
    # The darker rock sheds heat into the ice. A sharp bank stands
    # behind the channel and rounds off gradually towards the interior.
    # Follow the strike of the individual beds as they turn downhill.
    bedding = escarpment.fetch(
        section, 1570 + 0.92 * h + 0.61 * x, 1350 + 3.75 * x - 0.94 * h + fold
    )
    groove = spurs.blur(bedding, (1, 2, 4, 7, 11)) - bedding
    seam = np.tanh(groove / 1.3)
    weather = np.tanh(0.5 * fold - 0.33 * seam)
    wall = np.clip(np.minimum((d + 7) / 4.8, (-d + 0.28) / 1.66), 0, 1)
    moat = np.clip(1 - np.abs(d - 0.79) / 1.19, 0, 1)
    ridge = d - 0.38 * weather - 0.24 * seam
    lip = np.clip(np.minimum((ridge - 1.18) / 1.26, (7.7 - ridge) / 5.26), 0, 1)
    runnel = np.clip((-seam - 0.12) / 0.8, 0, 1) * ease((d - 0.9) / 3.5)
    lift = wall * (2.1 + 0.87 * weather) - moat * (0.60 + 0.21 * weather)
    lift += lip * (1.02 + 0.45 * weather) - 0.66 * runnel
    # Only snow loaded behind an upwind obstruction forms a cornice.
    # Leave exposed noses and the thin downhill runout entirely bare.
    across = np.arange(bank.shape[1])
    wind = spurs.blur(bank, (1, 2, 4, 8))
    change = wind.take(across + 15, axis=1, mode="clip")
    change -= wind.take(across - 15, axis=1, mode="clip")
    lee = ease((change + 0.12 * weather - 0.13) / 0.47)
    lee *= ease((h + 332 + 11 * fold) / 67)
    shelf = ease((wind - 0.12) / 0.56)
    crest = wall * ease((change - 0.22) / 0.52)
    shoulder = ease((np.abs(x - 12) - 34) / 22)
    old = lift * lee * 1.32 - 0.26 * runnel
    settled = lift * lee * 1.24 + 0.91 * crest - 0.08 * runnel * (1 - shelf)
    lift = extent * spurs.blur(old + shoulder * (settled - old), (1,))
    # Move the contact along the normal of the same inclined section.
    # The cut exposes the side of a coherent bank, not a fresh fall.
    ratio = q[..., 1] / 7500
    q[..., 1] -= 0.60 * lift
    q[..., 0] *= q[..., 1] / (7500 * ratio)
    q[..., 2] = (q[..., 2] / ratio + 0.80 * lift) * (q[..., 1] / 7500)
    return patch, extent


def local_shelter(p, patch, extent):
    """Estimate near-field occlusion above the snow's tangent plane."""
    q = p[patch]
    n = np.cross(np.gradient(q, axis=1), np.gradient(q, axis=0))
    n /= np.maximum(1e-6, np.linalg.norm(n, axis=2, keepdims=True))
    shade = np.zeros_like(extent)
    rows, cols = extent.shape
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
        forward, back = np.zeros_like(extent), np.zeros_like(extent)
        for step in (2, 4, 7, 12, 19):
            y, x = dy * step, dx * step
            i = np.s_[y:, max(0, x) : cols + min(0, x)]
            j = np.s_[: rows - y, max(0, -x) : cols - max(0, x)]
            delta = q[i] - q[j]
            delta /= np.maximum(1e-6, np.linalg.norm(delta, axis=2, keepdims=True))
            np.maximum(
                forward[j], np.einsum("ijk,ijk->ij", n[j], delta), out=forward[j]
            )
            np.maximum(back[i], -np.einsum("ijk,ijk->ij", n[i], delta), out=back[i])
        shade += forward**2 + back**2
    result = np.zeros(p.shape[:2], np.float32)
    result[patch] = extent * np.minimum(1, spurs.blur(shade / 3.2, (1, 2)))
    return result


def remodel(source, coords, catch, survey, section, focal, horizon):
    # Coordinates use the original lens and twice the original sampling.
    # The inclined plane has an orthogonal companion pointing up and
    # towards the pass. Moving along that normal permits overhangs.
    pixel = 7500 / (2 * focal)
    cols = grid(3010, 3890, 0.50, (125, 1290), (48, 174))
    rise = grid(-576, 234, 0.34, (78, 442), (54, 330))
    east = (cols - 3466) * pixel
    x, y, z = np.moveaxis(coords, -1, 0)
    u = 1920 + 2 * focal * x / y
    v = 2 * horizon - 2 * focal * z / y
    # Include triangle diagonals where the old surface folds in projection.
    edge = spurs.crest(2 * (u - 1700), v - 1400, 4801, source)
    top = 1400 + np.interp(2 * (cols - 1700), np.arange(len(edge)), edge)
    height = (2 * horizon - v) * pixel - 260
    wall, firn = foundation(u, height, y - 7500, catch, cols, rise)
    crag, chips = fracture(survey, section, east, rise)
    exposed = np.zeros_like(wall)
    face, snow, scree, grain, contact = drift(
        wall, firn, crag, chips, east, rise, section, exposed
    )
    # Register the crest in elevation, with successively shorter ranges
    # of influence. Invert the same basis at fixed uphill distance to
    # retain a regular surface through every projecting ledge.
    line = rise[:, None]
    rows = 2 * horizon - (260 + 0.60 * line + 0.80 * face) / pixel
    rows = fit_rim(rows, top.astype(np.float32))
    height = (2 * horizon - rows) * pixel
    north = 7500 + (line - 0.60 * (height - 260)) / 0.80
    p = np.empty((*face.shape, 3), np.float32)
    p[..., 0] = north * ((cols - 1920) / (2 * focal))
    p[..., 1] = north
    p[..., 2] = north * ((2 * horizon - rows) / (2 * focal))
    retain_on_shelf(p, snow, east, rise)
    patch, extent = melt_margin(p, snow, crag, east, rise, section)
    shelter = local_shelter(p, patch, extent)
    return p, snow, scree, grain, contact, shelter, exposed * ease(snow / 0.66)


def apply(scene, survey, section, focal=7160, horizon=956):
    """Replace the eastern survey, preserving the object and its material."""
    import bpy

    obj = scene.objects["East arete"]
    source = obj.data
    width = source.loops[3].vertex_index
    coords = np.empty((len(source.vertices), 3), np.float32).reshape(-1, width, 3)
    source.vertices.foreach_get("co", coords.ravel())
    catch = np.empty(coords.shape[:2], np.float32)
    source.attributes["Scree"].data.foreach_get("value", catch.ravel())
    # Use the old extent as a catchment estimate. The new bed
    # determines the actual depth and position of every snow margin.
    old = np.empty_like(catch)
    source.attributes["Fresh snow"].data.foreach_get("value", old.ravel())
    catch = 0.48 * catch + 0.52 * old
    p, snow, scree, grain, contact, shelter, exposed = remodel(
        source, coords, catch, survey, section, focal, horizon
    )
    mesh = bpy.data.meshes.new(obj.name)
    mesh.vertices.add(snow.size)
    mesh.vertices.foreach_set("co", p.ravel())
    w = p.shape[1]
    starts = np.arange(snow.size, dtype=np.int32).reshape(snow.shape)[:-1, :-1].ravel()
    indices = np.stack((starts, starts + 1, starts + w + 1, starts + w), axis=-1)
    mesh.loops.add(indices.size)
    mesh.polygons.add(starts.size)
    mesh.loops.foreach_set("vertex_index", indices.ravel())
    mesh.polygons.foreach_set("loop_start", np.arange(starts.size, dtype=np.int32) * 4)
    mesh.polygons.foreach_set("use_smooth", np.ones(starts.size, dtype=bool))
    mesh.update()
    if hasattr(mesh, "set_sharp_from_angle"):
        mesh.set_sharp_from_angle(angle=0.36)
    else:
        mesh.use_auto_smooth = True
        mesh.auto_smooth_angle = 0.36
    for name, values in (
        ("Fresh snow", snow),
        ("Scree", scree),
        ("Bed joints", grain),
        ("contact", contact),
        ("Snow shelter", shelter),
        ("Scoured ice", exposed),
    ):
        attr = mesh.attributes.new(name, "FLOAT", "POINT")
        attr.data.foreach_set("value", values.ravel())
    mesh.materials.append(source.materials[0])
    obj.data = mesh
    if not source.users:
        bpy.data.meshes.remove(source)
    mesh.name = obj.name
