"""Carve ledges, exposed outcrops and joints in the surveyed rock."""

import numpy as np

from .survey import FRONTS, blur, fetch


def ledges(name, east, rise, bedding, crosscut, knuckle):
    """Rock steps, ribs and runoff in metres along the local section.

    Surveyed relief sets the deviations in the strike of the bed and
    the crossfall. A continuous face is carved by converging channels
    on the west, raised along intersecting faults across the pass.
    """
    fall = -rise
    apron = np.zeros_like(bedding)
    relief = blur(bedding, (2, 3, 6, 12, 24))
    strike = east + 1.16 * relief + 0.39 * knuckle
    dip = fall + 0.72 * crosscut + 0.31 * relief
    broken = bedding - relief
    fine = broken - blur(broken, (1, 2, 4, 6))

    def ramp(v):
        v = np.clip(v, 0, 1)
        return v * v * (3.0 - 2.0 * v)

    if name == "Western spur":
        # Two elevated channels merge before the wall descends into cloud.
        center = -122.0 - 0.46 * dip + 0.79 * np.maximum(dip - 111.0, 0)
        bed = abs(strike - center)
        left = abs(strike - center + 0.87 * np.maximum(178.0 - dip, 0))
        right = abs(strike - center - 0.59 * np.maximum(118.0 - dip, 0))
        slope = ramp((dip - 13.0) / 67.0)
        width = 11.0 + 0.102 * np.clip(dip, 0, 230)
        depth = np.maximum.reduce(
            [
                width - 0.78 * bed,
                (width * 0.69 - 0.95 * left) * ramp((dip - 50.0) / 45.0),
                (width * 0.85 - 1.12 * right),
            ]
        )
        hollow = np.maximum(0, depth) * slope
        # Loose rubble fills the toes. Above the junction, a step in
        # the crossfall exposes a steeper wind-scoured cheek.
        apron = ramp(hollow / 17.0) * ramp((dip - 43.0) / 140.0)
        outcrop = np.clip(
            13.0 + 0.17 * dip - 0.85 * abs(strike + 79.0 + 0.19 * dip), 0, 23
        )
        outcrop *= ramp((dip - 46.0) / 56.0) * ramp((226.0 - dip) / 89.0)
        return (
            0.79 * relief
            + 0.78 * broken
            + 0.27 * fine
            + 0.33 * knuckle
            + outcrop
            - 1.11 * hollow
            + 0.67 * crosscut
        ), apron
    if name == "Near buttress":
        # Thick, inclined slabs are cut obliquely by two offset faults.
        fault = strike - 0.33 * dip + 4
        heave = np.clip(fault, -1.4, 1.4) + np.clip(fault + 19, -1, 1)
        flank = strike + 0.23 * dip - 0.92 * heave
        slab = np.minimum(
            12 - 0.47 * abs(dip - 0.62 * flank - 36.0), 8.3 - 1.1 * abs(flank - 2.0)
        )
        step = np.minimum(
            9.0 - 0.63 * abs(dip - 0.42 * flank - 24.0), 6.0 - 0.98 * abs(flank + 11.0)
        )
        notch = np.maximum(0.0, 3.5 - abs(strike + 0.32 * dip + 4.0))
        return (
            0.51 * relief
            + 0.61 * broken
            + 0.53 * crosscut
            + 0.31 * fine
            + 0.29 * knuckle
            + np.maximum(0, np.maximum(step, slab))
            - 0.9 * notch
            + 0.55 * heave
        ), apron
    if name == "South col":
        # A broken cap gives way to a short scree fan.
        width = 7 + np.clip(0.32 * dip, 0, 46)
        fan = ramp(1 - abs(strike + 25 + 0.27 * dip) / width) * ramp((dip - 19) / 40)
        return 0.91 * bedding + 0.48 * knuckle + 0.49 * crosscut - 10.0 * fan, fan
    raise ValueError(f"Unknown section {name!r}")


def outcrops(name, east, rise, wall, along, apron):
    """Expose clusters of fractured bedrock along natural spines.

    Work in the inclined section of the survey. Intersect each prism
    with the wall itself. All of the contact, including the run of one
    face beneath the next one, is part of a single continuous mesh.
    """
    from math import cos, sin

    # Relative joint spacing in metres and local dip from horizontal.
    spacing, dip, elongation, erosion = {
        "Western spur": (37.0, -0.69, 1.65, 0.44),
        "Near buttress": (9.4, -1.06, 1.43, 0.25),
        "South col": (13.7, 0.81, 1.79, 0.26),
    }[name]
    rng = np.random.default_rng(113 + FRONTS[name][2])
    # Bedding is strongest on the arms of the pass. On projecting slabs
    # the largest joints dominate, retaining just the measured fine chips.
    fine = wall - blur(wall, (1, 2, 3))
    smooth = blur(wall, (2, 4, 8, 10, 16))
    bed = smooth + erosion * (wall - smooth) + 0.34 * fine
    # Wide planes exposed by sliding lose more fine bedding than
    # the weathered edges of a cliff. Leave a transition of broken chips.
    run = blur(wall, (2, 4, 8))
    fall = blur(wall, (4, 7, 14, 28))
    slide = np.clip((run - fall + 1.41) / 3.32, 0, 1) * (1.0 - apron)
    bed += slide * 0.56 * (run - bed)
    skin = bed.copy()
    stride = east[1] - east[0]
    pitch = rise[1, 0] - rise[0, 0]
    radii = (spacing, spacing * 0.39)
    # Generate persistent crack directions in local coordinates. Adjacent
    # outcrops share their dip but fracture at different depths and angles.
    for size in radii:
        step = max(1, int(size / (stride * 2.4)))
        # Seed on exposed shoulders, avoiding active drainage.
        ribs = (wall - smooth) + 0.23 * (smooth - blur(smooth, (8, 14, 24)))
        valid = (along < -0.29 * size) & (apron < 0.3) & (ribs > -0.06 * size)
        r, c = np.nonzero(valid[::step, ::step])
        r *= step
        c *= step
        area = len(c) * step**2 * stride * pitch
        count = min(len(c), int(0.132 * area / (size**2)))
        if not count:
            continue
        for slot in rng.choice(len(c), size=count, replace=False):
            i, j = r[slot], c[slot]
            angle = dip + rng.uniform(-0.31, 0.31)
            ca, sa = cos(angle), sin(angle)
            long = size * rng.uniform(0.38, 1.04) * elongation
            short = size * rng.uniform(0.32, 0.78)
            height = short * rng.uniform(0.51, 1.11)
            # Two or three pieces of the same broken seam remain in situ.
            across = rng.uniform(-0.7, 0.7)
            for k in range(int(rng.integers(1, 4))):
                length = long * rng.uniform(0.52, 1.0)
                width = short * rng.uniform(0.38, 0.98)
                taper = height * rng.uniform(0.43, 0.94)
                offset = across * short
                run = rng.uniform(-0.74, 0.56) * length
                col = j + int((run * ca - offset * sa) / stride)
                row = i + int((run * sa + offset * ca) / pitch)
                across += width / short * rng.uniform(1.16, 1.87)
                if not (0 < row < len(rise) - 1 and 0 < col < len(east) - 1):
                    continue
                extent = 1.6 * (length + width)
                xind = slice(
                    max(0, col - int(extent / stride)),
                    min(len(east), col + 1 + int(extent / stride)),
                )
                yind = slice(
                    max(0, row - int(extent / pitch)),
                    min(len(rise), row + 1 + int(extent / pitch)),
                )
                patch = np.s_[yind, xind]
                dx = east[xind] - east[col]
                dy = rise[yind] - rise[row, 0]
                u = (dx * ca + dy * sa) / length
                v = (dy * ca - dx * sa) / width
                a, b = rng.uniform(-0.43, 0.43, 2)
                # Five sides and a sheared cap. The bottom of the prism
                # stays inside the wall, even on the steep side of a rib.
                fall = np.minimum(
                    1.0 - np.abs(u + 0.23 * b * v), 1.0 - np.abs(v + 0.19 * a * u)
                )
                fall = np.minimum(fall, 1.25 - 0.66 * u + 0.84 * v)
                slab = np.minimum(1.0 + a * u + b * v, 2.59 * fall)
                exposure = np.clip(1.0 - apron[patch], 0.0, 1.0)
                rise_m = bed[row, col] + taper * (slab - 0.33) - skin[patch]
                # A rib ends in a bevel where it overhangs an eroded channel.
                foot = 1.59 * min(length, width) * fall
                skin[patch] += np.maximum(0, np.minimum(rise_m, foot)) * exposure
    # A thin broken outer skin remains even where a slab has split off.
    return skin + 0.51 * fine * np.clip((skin - bed) / 0.73, 0, 1)


def joints(name, east, along, crag, top, pixel):
    """Open a set of dipping joints all the way through the nearest crags.

    Each line starts on a natural saddle, in metres east of the centre
    of this local section. Its flanks break at a different slope on each
    side. The largest fractures widen downslope until loose chips fill
    the toe. The notch and the cut have a shared centre at the rim.
    """
    if name == "South col":
        faults = (
            (-78.0, -0.31, 3.2, 4.2, 32.0, 1.87),
            (-43.0, 0.37, 9.45, 8.1, 118.0, 0.73),
            (-5.0, -0.16, 2.0, 3.4, 84.0, 1.6),
            (17.0, -0.36, 6.2, 4.1, 78.0, 1.22),
            (53.0, 0.41, 7.5, 7.7, 58.0, 0.47),
            (76.0, 0.27, 2.45, 3.9, 57.0, 0.51),
        )
    elif name == "Near buttress":
        faults = (
            (-27.0, 0.28, 3.0, 3.9, 38.0, 1.94),
            (-4.65, -0.31, 3.44, 3.22, 49.0, 0.64),
            (12.0, -0.44, 4.5, 3.0, 37.0, 0.76),
            (29.0, -0.43, 1.95, 2.1, 16.0, 0.57),
            (39.0, -0.13, 2.1, 2.8, 12.0, 1.85),
        )
    else:
        return crag, top

    crag = 0.43 * crag + 0.57 * blur(crag, (1, 2, 3))
    flake = crag - blur(crag, (1, 2, 4))
    bedding = crag - blur(crag, (4, 8, 12))
    # Weathering follows the exposed edge of each bed. Intersect
    # adjacent beds at several scales, with gaps where ribs survive.
    bends = np.tanh((crag - blur(crag, (5, 10, 19, 31))) * 0.47)
    weak = np.tanh(0.63 * bedding + 1.19 * flake)
    broken = np.zeros_like(crag)
    bite = np.zeros_like(top)
    for x, slope, radius, depth, reach, lean in faults:
        c = np.searchsorted(east, x)
        drop = -along[:, c : c + 1]
        branch = east - x
        zone = np.s_[:, abs(branch) < reach * abs(slope) + 4 * radius + 18]
        # The joint follows a plane until intersected by a weaker bed.
        path = branch[zone[1]] - slope * drop
        path += np.clip(drop - 0.43 * reach, 0.0, 0.38 * reach) * (0.13 - 0.41 * slope)
        path += radius * (0.14 * bends[zone] + 0.065 * weak[zone])
        path += np.clip(0.31 * flake[zone], -0.20 * radius, 0.20 * radius)

        def groove(distance, lean=lean):
            return np.maximum(-distance * lean, distance / lean)

        runout = np.clip(drop / reach, 0.0, 1.0)
        width = radius * (1.15 + 0.75 * runout - 0.09 * bends[zone])
        joint = np.maximum(0, 1.0 - groove(path) / width)
        # An offset, tighter slot splits the lower wall of the ravine.
        inner = np.maximum(0, 1.0 - groove(path + width * 0.115) / (0.30 * width))
        exposed = np.clip(0.79 - 0.085 * weak[zone] - 0.14 * bends[zone], 0.27, 1.0)
        cut = depth * (0.85 * joint + 0.28 * inner) * exposed * (1.0 - runout**3)
        cut += 0.57 * depth * joint * runout * (1.0 - runout)
        broken[zone] = np.maximum(broken[zone], cut)
        bite = np.maximum(bite, depth * np.maximum(0.0, 1.0 - groove(branch) / radius))
    # At the summit the bottom of the joint projects behind the lip.
    # Its shadowed return then becomes visible on the steep face.
    # Broken ledges collect debris. Only the hardest layer splits
    # cleanly at the crest, and the rim retreats by less than the cut.
    fragmented = blur(broken, (1, 2, 4))
    return crag - 0.46 * broken - 0.65 * fragmented, top + 0.48 * bite / pixel


def bedding(wall):
    """Isolate short ledges from the north wall in its own inclined plane."""
    # The survey measures inward distance at half-metre intervals. Remove
    # the large relief already represented by the two foreground masses.
    # Limit outliers where the survey crosses a near-vertical drop.
    middle = blur(wall, (1, 2, 4, 8, 16, 32, 64))
    edge = blur(wall, (1, 2, 4)) - wall
    return 9.0 * np.tanh((middle - wall) / 9.0) + 0.24 * np.clip(edge, -1.0, 1.0)


def cleavage(name, east, rise, crag, apron, pixel, strata):
    """Intersect two surveyed scarps along the exposed edges of the beds."""
    # Project several hundred metres of the surveyed wall into each
    # spur. Both the principal beds and the cross joints change dip
    # across the pass. Their coordinates stay inside the survey.
    x, y = east / pixel, rise / pixel
    if name == "South col":
        row = 1820 + 2.76 * y - 0.48 * x
        col = 1540 + 2.76 * x + 0.48 * y
        cut = fetch(strata, 1350 + 2.46 * x + 0.76 * y, 1480 + 0.76 * x - 2.46 * y)
    else:
        row = 1630 + 3.04 * y + 0.88 * x
        col = 1810 + 3.04 * x - 0.88 * y
        cut = fetch(strata, 1350 - 2.08 * x + 1.61 * y, 1390 + 1.61 * x + 2.08 * y)
    slab = fetch(strata, row, col)
    # A less persistent joint set crosses the projecting ends of the
    # beds. Terminate one surface against the other along a sharp edge.
    shelf = np.minimum(slab, 0.21 * slab + 0.79 * cut + 1.35)
    # The exposed end of the upper bed steps back at the contact.
    # Follow the strike over several metres to avoid stepping around
    # each projecting chip on the face.
    contact = blur(slab - cut, (1, 2, 4, 6))
    shelf -= np.clip(1.39 * (contact - 1.2), 0.0, 2.1)
    detail = shelf - blur(shelf, (1, 2, 4, 8, 16, 32, 48))
    # Replace the rounded shoulders of the earlier erosion at this
    # scale. Retain the large fault planes and the lips of the gullies.
    wall = blur(crag, (1, 2, 4, 8, 16, 32))
    wall += 0.47 * (crag - wall) + 0.18 * (crag - blur(crag, (1, 2)))
    return wall + (0.59 * pixel) * detail * (1.0 - 0.72 * apron)
