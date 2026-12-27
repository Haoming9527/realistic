"""Trace the broken headwall down through the chutes and their debris fans."""

import numpy as np

from . import escarpment, spurs
from .drainage import _drainage, ramp


def _broken_slab(x, q, survey):
    """Fracture the shallow footwall of the first joint in _joint_fall."""
    # Work along the descending joint and across its exposed bed. The
    # seam is at zero and the wider, upward-facing bank lies west of it.
    extent = np.float32(np.hypot(83, 121))
    down = (83 * (x - 83) - 121 * (q - 79)) / extent
    across = (121 * (x - 83) + 83 * (q - 79)) / extent
    reach = ramp(down, -9, 9) * ramp(down, 119, 102)
    reach *= ramp(across, -21, -12) * ramp(across, 11, 4)

    # Carry measured ribs across the former plane. Split off the chips
    # so a broad survey step cannot produce an unbroken straight edge.
    rock = spurs.section(survey, across, down - 55, 0.67, 0.83, 2700, 1670)
    slab = escarpment.smooth(rock, (1, 2, 4))
    rib = np.tanh((slab - escarpment.smooth(slab, (5, 8, 12))) / 1.9)
    chip = np.tanh((rock - slab) / 0.68)
    split = np.zeros_like(q)
    lip = np.zeros_like(q)
    # Opposed cross joints bifurcate on one bank. The second opening
    # narrows uphill of the main fracture, trapping a wedge between them.
    for station, bank, dip, run, throw, width in (
        (11, -7, 0.65, 10, 2.1, 1.5),
        (26, -1, -0.43, 13, 3.7, 2.4),
        (43, -9, 0.28, 9, 3.2, 1.7),
        (53, 2, -0.81, 8, 2.4, 1.3),
        (68, -6, -0.35, 14, 4.3, 2.2),
        (87, -10, 0.56, 9, 2.3, 1.4),
        (101, -2, 0.34, 13, 3.7, 2.1),
    ):
        along = across - bank
        offset = down - station - dip * along + 0.86 * rib + 0.36 * chip
        end = ramp(abs(along - 0.19 * offset), run, 0.32 * run)
        branch = along * np.sign(dip)
        fork = ramp(abs(offset + 0.68 * branch), 0.67 * width, 0.09)
        gap = np.maximum(
            ramp(abs(offset), width, 0.12), 0.68 * fork * ramp(branch, 0, 3)
        )
        shoulder = ramp(offset, -7, -1) * ramp(offset, 0, -1.7)
        split = np.maximum(split, throw * end * gap)
        lip = np.maximum(lip, 0.64 * throw * end * shoulder)
    return reach, lip, split, chip, rib


def _chute(p, survey, scree, bed, flow, fan, ledge):
    """Break the two close faults below the snow shelf into short rock steps."""
    patch = np.s_[780:1080, 1300:1560]
    face = p[patch]
    x, y, z = face.transpose(2, 0, 1)
    q = 0.8 * (y - 4990) + 0.6 * z
    d = 0.6 * (y - 4990) - 0.8 * z
    # The upper clefts merge, then spill west of the low buttress.
    strike = x + 0.37 * q
    axis = np.interp(
        q, (0, 31, 60, 87, 112, 148, 178, 209), (136, 145, 151, 153, 150, 150, 153, 159)
    ).astype(np.float32)
    bank = strike - axis
    span = ramp(abs(bank), 15, 6) * ramp(q, 209, 179) * ramp(q, -4, 27)
    reach = span * ramp(z, 118, 109) * ramp(z, -2, 14)
    smooth = escarpment.smooth
    chip = escarpment.fetch(
        survey, 1640 + 1.85 * q + 0.76 * bank, 2470 + 1.85 * bank - 0.76 * q
    )
    grain = np.tanh((chip - smooth(chip, (1, 2, 4))) / 1.48)

    # Competent beds stand proud on alternate banks. A transverse
    # fracture opens at each foot and dies away inside the other wall.
    ledges = np.zeros_like(q)
    splits = np.zeros_like(q)
    lateral = np.zeros_like(q)
    for base, side, dip, length, height in (
        (183, 4, 0.57, 7, 2.2),
        (163, -2, -0.31, 10, 3.4),
        (138, 3, 0.43, 8, 3.7),
        (128, -5, 0.52, 5, 1.8),
        (107, -3, -0.48, 11, 3.1),
        (83, 5, 0.32, 6, 2.6),
        (58, -2, 0.68, 9, 3.2),
        (32, 3, -0.34, 8, 2.3),
    ):
        rise = q - base
        along = bank - side
        contact = rise - dip * along + 0.49 * grain
        end = ramp(abs(along + 0.16 * rise), 11, 2)
        tooth = ramp(contact, -0.9, 1.4) * ramp(contact, length, 1.4)
        ledges += height * tooth * end
        splits += 0.61 * height * ramp(abs(contact + 1.2), 2.3, 0.12) * end
        lateral += np.sign(side) * height * ramp(rise, -2, 2) * ramp(rise, length, 2)
    # Shift each cross section as a whole. This also breaks the edge
    # of the nearly vertical bank where a depth change alone is hidden.
    x += 0.49 * span * lateral
    relief = reach * (ledges - splits + (0.56 + 0.25 * ledges) * grain)
    # The lower break collects fragments from both high channels. Fit
    # its relief before routing rockfall so deposits can cross the join.
    foot, lip, cut, chip, rib = _broken_slab(x, q, survey)
    relief += foot * (lip - cut + 1.67 * rib + 0.66 * chip)
    sources = reach * splits + foot * cut
    ledges += foot * lip
    grain += foot * (chip - grain)
    reach = np.maximum(reach, foot)
    y -= 0.6 * relief
    z += 0.8 * relief

    # Route spalls on the new bed, building wedges behind obstructions.
    # A fracture supplies loose stone only below the point of release.
    _, settled, _ = _drainage(x, q, d - relief, np.zeros_like(q), fragments=sources)
    n = np.cross(np.gradient(face, axis=1), np.gradient(face, axis=0))
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 0.001)
    recess = np.sum((smooth(face, (1, 2)) - face) * n, axis=2)
    catch = reach * ramp(n[..., 2], 0.37, 0.85) * ramp(recess, -0.43, 0.49)
    catch *= ramp(smooth(np.minimum(settled, 2), (1, 2)), 0.001, 0.076)
    fill = catch * (0.65 + 0.41 * grain)
    y -= 0.6 * fill
    z += 0.8 * fill
    fresh = reach * ramp(ledges + 0.54 * grain, 0.1, 1.9) * ramp(n[..., 2], 0.04, 0.71)
    flow[patch] *= 1 - 0.77 * np.maximum(fresh, catch)
    bed[patch] += reach * (0.48 + 0.34 * grain - bed[patch])
    ledge[patch] += 0.46 * fresh * (1 - ledge[patch])
    fan[patch] += catch * (1 - fan[patch])
    scree[patch] += catch * (1 - scree[patch])


def _headwall(p, survey, scree, bed, snow, flow, fan, ledge):
    """Open the steep joints between the high divide and the snow shelf."""
    patch = np.s_[920:1370, 1270:1660]
    face = p[patch]
    x, y, z = face.transpose(2, 0, 1)
    q = 0.8 * (y - 4990) + 0.6 * z
    d = 0.6 * (y - 4990) - 0.8 * z
    smooth = escarpment.smooth
    # Keep the ridge intact and taper across the old west-facing spur.
    profile = 956 - 7160 * z / y
    below = profile - profile.min(axis=0)
    front = profile.argmin(axis=0) - np.arange(len(q), dtype=np.float32)[:, None]
    reach = ramp(front, 2, 15) * ramp(below, 1.8, 10)
    reach *= ramp(x, 32, 62) * ramp(x, 238, 212) * ramp(q, 173, 228)
    spur = 137 + 0.86 * (x - 68)
    reach *= np.maximum(ramp(x, 111, 120), ramp(z, spur, spur - 12))
    reach *= 1 - ramp(smooth(snow[patch], (1, 2)), 0.11, 0.51)

    # In the inclined survey plane the steep joints converge into two
    # main clefts. Shorter, oblique breaks expose the underside of a bed.
    rock = spurs.section(survey, x - 132, q - 300, -0.56, 0.92, 2750, 1600)
    plate = smooth(rock, (1, 2, 4, 8))
    chip = np.tanh((rock - plate) / 1.4)
    fold = np.tanh(plate / 4)
    split = np.zeros_like(d)
    lip = np.zeros_like(d)
    for start, end, width, throw, side in (
        ((134, 385), (101, 247), 5.1, 10.8, 1),
        ((159, 374), (128, 300), 3.3, 7.2, -1),
        ((126, 307), (172, 198), 5.7, 11.3, 1),
        ((183, 388), (165, 247), 6.0, 12.5, 1),
        ((208, 357), (169, 285), 3.9, 8.1, -1),
        ((192, 320), (225, 219), 4.3, 8.8, 1),
        ((108, 274), (53, 205), 3.8, 7.8, 1),
        ((102, 252), (125, 185), 3.6, 8.4, -1),
        ((154, 244), (141, 192), 3.3, 6.4, 1),
        ((125, 323), (178, 346), 2.4, 5.5, -1),
        ((143, 271), (213, 296), 3.3, 7.4, -1),
        ((163, 247), (201, 228), 2.2, 5.2, -1),
    ):
        dx, dq = end[0] - start[0], end[1] - start[1]
        length = np.float32(np.hypot(dx, dq))
        east, up = x - start[0], q - start[1]
        along = (east * dx + up * dq) / length
        cross = (up * dx - east * dq) / length
        cross += 1.78 * fold + 0.57 * chip
        cross *= side
        fault = ramp(along, -6, 10) * ramp(length - along, -9, 7)
        fault *= 0.84 + 0.16 * fold
        # The shallow flank dips into a slot with a steep broken return.
        seat = np.maximum(0, 1 - np.maximum(-0.69 * cross, 1.46 * cross) / width)
        spur = ramp(cross, 0.2, width) * ramp(cross, 2.54 * width, width)
        split = np.maximum(split, fault * throw * seat)
        lip = np.maximum(lip, fault * throw * spur * (0.31 + 0.11 * chip))

    # Preserve the inclined grid and the skyline when raising a lip.
    cut = reach * (split - lip)
    cut = np.maximum(cut, -0.67 * below)
    y += 0.6 * cut
    z -= 0.8 * cut
    broken = reach * ramp(split, 0.1, 4.1)
    _, settled, _ = _drainage(x, q, d + cut, np.zeros_like(d), fragments=broken)
    normal = np.cross(np.gradient(face, axis=1), np.gradient(face, axis=0))
    normal /= np.maximum(0.001, np.linalg.norm(normal, axis=2, keepdims=True))
    recess = np.sum((smooth(face, (1, 2)) - face) * normal, axis=2)
    catch = reach * ramp(recess, -0.2, 0.76) * ramp(normal[..., 2], 0.47, 0.87)
    catch *= ramp(smooth(np.minimum(settled, 2), (1, 2)), 0.002, 0.18)
    fill = catch * (0.68 + 0.42 * chip)
    y -= 0.6 * fill
    z += 0.8 * fill
    fresh = reach * ramp(lip, 0.24, 2.7) * (1 - broken)
    ledge[patch] += 0.52 * fresh * (1 - ledge[patch])
    flow[patch] += 0.93 * broken * (1 - flow[patch])
    bed[patch] += fresh * (0.61 + 0.3 * chip - bed[patch])
    scree[patch] += catch * (1 - scree[patch])
    fan[patch] += catch * (1 - fan[patch])


def _rockfall(p, survey, scree, bed, flow, fan, ledge):
    """Link the lower breaks to two widening rockfall chutes and their fans."""
    patch = np.s_[470:1040, 1150:1680]
    face = p[patch]
    x, y, z = face.transpose(2, 0, 1)
    q = 0.8 * (y - 4990) + 0.6 * z
    depth = 0.6 * (y - 4990) - 0.8 * z
    smooth = escarpment.smooth
    rock = spurs.section(survey, x - 85, q + 60, 0.86, 1.05, 2390, 1710)
    block = smooth(rock, (1, 2, 4, 7))
    rib = np.tanh(block / 3.6)
    chips = np.tanh((rock - block) / 1.5)
    active = ramp(z, 81, 62) * ramp(z, -151, -107)

    # At the western outlet the survey spans a deep return in a handful
    # of rows. Resolve its head, slipped blocks and foot independently,
    # spreading the same drop over a wider section of the inclined grid.
    crest = np.interp(x, (-8, 14, 30, 53, 79), (-205, -170, -154, -131, -111)).astype(
        np.float32
    )
    fault = x + 0.29 * (q - crest) + 1.6 * rib
    seat = crest + 3.6 * rib + 1.1 * chips
    seat += 9 * ramp(fault, 9, 12) - 12 * ramp(fault, 24, 27)
    seat += 7 * ramp(fault, 39, 42) - 8 * ramp(fault, 56, 61)
    rise = q - seat
    head = -28 - 11 * ramp(x, 8, 40)
    toe = 11 - 16 * ramp(x, 19, 66)
    drop = np.clip((8 - rise) / 21, 0, 1)
    scar = head + (toe - head) * drop + 3.3 * rib + 1.24 * chips
    scar -= 5.6 * ramp(rise, -6, -2) * ramp(rise, 3, -1)
    rim = ramp(x, -12, 8) * ramp(x, 85, 60) * ramp(abs(q - crest), 42, 15)
    land = depth + active * rim * (scar - depth)

    # Each transect specifies uphill distance, east, inward depth and
    # half-width in metres. The two tributaries meet their receiving
    # channels at the same bed elevation. Clip the intersecting planes
    # against the rock rather than stamping a constant-depth groove.
    # Beds displaced along the fault narrow the chute on intact plates
    # and release a wedge where a transverse joint enters from the side.
    bedding = q + 0.34 * x - 0.21 * smooth(land, (1, 2, 4)) + 1.9 * rib
    breaks = np.array((-168, -139, -90, -74, -23, 18, 65, 118), np.float32)
    nearest = np.searchsorted((breaks[1:] + breaks[:-1]) * 0.5, bedding)
    offset = bedding - breaks[nearest]
    gap = ramp(abs(offset), 3.2, 0.28) * ramp(chips + rib, -0.81, 0.94)
    shelf = ramp(offset, -9, -2) * ramp(offset, 0.2, -2)
    removed = np.zeros_like(q)
    outlet = np.zeros_like(q)
    for side, stations in (
        (
            1,
            (
                (-222, 36, 16, 22),
                (-163, 26, 12, 17),
                (-137, 35, -8, 15),
                (-93, 57, -6, 12),
                (-43, 54, -3, 10),
                (15, 66, 8, 8),
                (47, 56, 3, 7),
                (74, 42, -7, 6),
                (118, 50, -16, 3),
            ),
        ),
        (
            -1,
            (
                (-184, 119, -10, 21),
                (-106, 126, 5, 17),
                (-50, 146, 15, 14),
                (4, 134, 11, 10),
                (46, 157, 10, 11),
                (77, 146, 9, 6),
                (114, 141, -8, 3),
            ),
        ),
        (
            -1,
            (
                (-93, 57, -6, 10),
                (-61, 81, -8, 8),
                (-13, 95, 13, 7),
                (45, 82, 2, 5),
                (97, 99, -13, 2),
            ),
        ),
        (1, ((46, 157, 10, 7), (70, 175, 2, 5), (104, 185, -10, 2))),
    ):
        levels, *values = np.asarray(stations, np.float32).T
        axis, floor, width = (
            np.interp(q, levels, t).astype(np.float32) for t in values
        )
        width *= 1 + 0.14 * rib + 0.09 * gap - 0.11 * shelf
        across = side * (x - axis + 1.6 * rib + 0.53 * chips)
        flank = np.maximum(-0.78 * across, 1.31 * across)
        wall = 0.29 * flank + 1.76 * np.maximum(flank - 0.43 * width, 0)
        plane = floor - wall + 1.96 * rib + 0.84 * chips + 3.4 * gap - 1.7 * shelf
        reach = ramp(q, levels[0] - 9, levels[0] + 15)
        reach *= ramp(q, levels[-1] + 4, levels[-1] - 17)
        reach *= active * ramp(flank / width, 1.63, 0.72)
        removed = np.maximum(removed, reach * np.clip(plane - land, 0, 31))
        outlet = np.maximum(outlet, reach * ramp(flank / width, 0.92, 0.35))
    land += removed

    # Release material from broken walls and settle it on the actual
    # downhill mesh. Broad gravel aprons bury the narrowest fractures.
    donor = ramp(removed, 0.3, 10) + 0.55 * rim * ramp(land - depth, 0.6, 9)
    _, loose, slope = _drainage(x, q, land, np.zeros_like(q), fragments=donor)
    stock = smooth(np.minimum(loose, 4), (1, 2, 4))
    catch = active * ramp(stock, 0.012, 0.34) * ramp(smooth(slope, (1, 2)), 0.91, 0.46)
    catch *= ramp(q, 38, -59) * ramp(q, -236, -200)
    catch *= ramp(x, -31, -10) * ramp(x, 209, 181)
    fill = catch * (1.31 + 0.57 * chips)
    # Angular fragments lodge in groups. Grow each stone from its
    # supporting facet, with an independently tilted fractured crown.
    rng = np.random.default_rng(916)
    sites = np.argwhere((catch > 0.28) & (slope < 0.63))
    rubble = np.zeros_like(q)
    for r, c in sites[rng.random(len(sites)) < 0.12]:
        part = np.s_[r - 5 : r + 6, c - 7 : c + 8]
        angle = rng.uniform(-1.3, 1.3)
        a, b = np.cos(angle), np.sin(angle)
        dx, dq = x[part] - x[r, c], q[part] - q[r, c]
        along, across = a * dx + b * dq, a * dq - b * dx
        size = 0.65 + 2.31 * rng.random() ** 3
        edge = np.maximum(abs(along), 1.5 * abs(across + 0.25 * along))
        top = 0.63 * size + 0.16 * across - 0.11 * along
        stone = np.minimum(top, 1.74 * (size - edge))
        rubble[part] = np.maximum(rubble[part], stone)
    shift = land - depth - fill - rubble
    y += 0.6 * shift
    z -= 0.8 * shift
    exposed = np.maximum(rim, ramp(removed, 0.1, 3))
    bed[patch] += exposed * (0.47 + 0.36 * chips - bed[patch])
    flow[patch] += outlet * (0.91 - flow[patch])
    flow[patch] *= 1 - 0.89 * catch
    ledge[patch] += 0.49 * ramp(rubble, 0.09, 1.15) * (1 - ledge[patch])
    scree[patch] += catch * (1 - scree[patch])
    fan[patch] += catch * (1 - fan[patch])
