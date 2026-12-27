"""Cut avalanche tracks and settle the remaining snow on the lower shelves."""

import numpy as np

from .cirque_beds import ease, escarpment, spurs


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
