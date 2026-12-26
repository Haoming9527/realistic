"""Weather the rock spurs on a grid tilted into the local slope, in metres."""

import numpy as np

if __package__:
    from .escarpment import fetch
else:
    from escarpment import fetch

# In-frame margins, crest depth, baseline elevation in the camera,
# centre of the 2025 sample (column and row), its orientation and scale.
FRONTS = {
    "South col": (-80, 604, 3120, 1164, 2031, 1560, 0.43, 0.47),
    "Near buttress": (1352, 2048, 1830, 1284, 4360, 990, 0.49, 0.37),
    "Western spur": (-112, 1080, 4400, 854, 1527, 1772, 0.58, 0.93),
}


def blur(field, radii):
    for step in radii:
        for axis in range(field.ndim):
            i = np.arange(field.shape[axis])
            field = (
                2 * field
                + field.take(i - step, axis, mode="clip")
                + field.take(i + step, axis, mode="clip")
            ) * 0.25
    return field


def crest(u, v, count, mesh=None):
    """Upper hull in the projection, including spans between survey samples."""
    edge = np.full(count, np.inf, np.float32)
    edges = [(u, v), (u.T, v.T)]
    if mesh is not None:
        # Where a quad folds in projection, its diagonal can form part
        # of the visible crest. Use the same triangulation as Cycles.
        mesh.calc_loop_triangles()
        tris = np.empty((len(mesh.loop_triangles), 3), dtype=np.int32)
        mesh.loop_triangles.foreach_get("vertices", tris.ravel())
        # Each pair of triangles covers one survey quad. Only the first
        # triangle is needed to recover the common diagonal.
        faces = tris[::2]
        faces = faces[np.min(v.ravel()[faces], axis=1) < 1640]
        other = np.roll(faces, 1, axis=1)
        span = np.abs(faces - other)
        cross = (span != 1) & (span != u.shape[1])
        diagonal = np.stack((faces[cross], other[cross]))
        edges.append((u.ravel()[diagonal], v.ravel()[diagonal]))
    for a, b in edges:
        keep = (
            (np.maximum(a[:-1], a[1:]) >= 0)
            & (np.minimum(a[:-1], a[1:]) <= count - 1)
            & (np.minimum(b[:-1], b[1:]) < 1640)
        )
        x, y, dx, dy = (
            c[keep] for c in (a[:-1], b[:-1], np.diff(a, axis=0), np.diff(b, axis=0))
        )
        lo = np.ceil(np.minimum(x, x + dx)).astype(np.int32).clip(0, count)
        hi = np.floor(np.maximum(x, x + dx)).astype(np.int32).clip(-1, count - 1)
        span = hi - lo + 1
        j = np.repeat(np.arange(len(x)), span)
        q = np.arange(len(j)) + (lo + span - np.cumsum(span))[j]
        t = np.divide(
            q - x[j], dx[j], out=np.zeros(len(j), np.float32), where=dx[j] != 0
        )
        np.minimum.at(edge, q, y[j] + t * dy[j])
    return np.minimum(edge, 1640)


def register(ground, top):
    """Restore progressively finer contour features near the actual ridge.

    Each correction vanishes a few feature widths down the face. The
    transformation is monotone in height so it cannot fold a slope or
    turn a cliff into a horizontal cap.
    """
    for radii, reach in [
        ((1, 2, 4, 8, 16, 32), 128),
        ((1, 2, 4, 8), 48),
        ((1, 2, 2), 14),
        ((), 4),
    ]:
        tip = ground.min(axis=0)
        change = blur(top - tip, radii)
        width = reach + 1.65 * np.abs(change)
        distance = (ground - tip) / width
        # End the adjustment within three widths. Blend out the tail
        # so an angular peak does not leave a hard boundary lower down.
        taper = np.clip((3.0 - distance) / 1.5, 0, 1)
        ground += change * np.exp(-distance) * taper**2 * (3 - 2 * taper)
    return ground


def section(sample, east, rise, angle, scale, x, y):
    """Displace along the normal of a pitched section, never along camera columns."""
    a, b = np.float32(np.sin(angle) * 2 / scale), np.float32(np.cos(angle) * 2 / scale)
    c = x + b * east - a * rise
    r = y + a * east + b * rise
    # Fetch only this patch. Use measured facets at 0.5m, retaining
    # differences up to the scale of an entire broken buttress.
    lo = max(0, int(c.min()) - 168)
    up = max(0, int(r.min()) - 168)
    patch = sample[up : int(r.max()) + 169, lo : int(c.max()) + 169]
    # The upper surface of a discontinuity can be hundreds of metres
    # above the base. Replace only missing samples across those jumps.
    data = patch.copy()
    for step in (6, 3, 2, 1, 1):
        mid = blur(data, (step,))
        val = data - mid
        limit = step * 1.8
        data = mid + val / (1 + np.abs(val / limit) ** 3) ** (1 / 3)
    local = data - blur(data, (1, 2, 3))
    block = data - blur(data, (1, 2, 4, 8, 16, 32))
    # Compress only the longest jumps. Preserve the fine facets across
    # them and taper the shoulder over a few metres at the base.
    furrow = data - blur(data, (1, 2, 4, 7))
    crag = (
        13 * np.tanh(block / 16)
        + 0.33 * np.tanh(local / 0.98)
        + 0.84 * np.tanh(furrow / 3.3)
    )
    return fetch(crag, r - up, c - lo) * scale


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


def western_shelves(east, rise, along, crag, apron, strata):
    """Split the projecting ribs of the western spur along short cross joints."""
    # Work only on the exposed cheek, in metres along its inclined section.
    patch = (
        slice(*rise[:, 0].searchsorted([-270.0, 0.0])),
        slice(*east.searchsorted([-260.0, 95.0])),
    )
    x, fall = east[patch[1]], -rise[patch[0]]
    rock = crag[patch]
    # Use the short returns of the surveyed wall to break the lip of
    # each joint. The two faces share the same trace along the contact.
    layer = fetch(strata, 1770 - 4.4 * fall - 1.62 * x, 2110 + 4.8 * x - 1.5 * fall)
    fracture = blur(layer, (1, 2, 4, 8))
    flake = layer - fracture
    wall = blur(rock, (1, 2, 4, 8, 16, 32))
    across = np.gradient(wall, x, axis=1)
    down = np.gradient(wall, fall[:, 0], axis=0)
    high = np.zeros_like(rock)
    low = np.zeros_like(rock)
    # East and fall at each contact, dip of the joint, plunge of the rib,
    # half span, length and throw. Adjacent ribs share a break but the
    # lip is offset across the intervening fault.
    for u, v, dip, plunge, width, length, throw in (
        (-198, 82, -0.38, 0.71, 17, 34, 5.2),
        (-166, 49, 0.24, 0.53, 12, 23, 4.3),
        (-143, 30, -0.52, 0.76, 16, 30, 5.8),
        (-115, 39, -0.17, 0.35, 12, 19, 3.7),
        (-96, 76, 0.31, 0.54, 18, 48, 7.2),
        (-126, 99, -0.46, 0.78, 24, 39, 7.1),
        (-97, 133, -0.41, 0.51, 17, 27, 4.8),
        (-69, 108, -0.34, 0.39, 12, 31, 5.4),
        (-43, 67, -0.45, 0.71, 15, 26, 5.9),
        (-30, 102, 0.14, 0.53, 19, 35, 7.0),
        (-1, 121, -0.52, 0.65, 12, 24, 4.7),
        (10, 165, -0.48, 0.34, 18, 21, 5.6),
    ):
        i, j = np.argmin(abs(fall[:, 0] - v)), np.argmin(abs(x - u))
        dx, dy = x - u, fall - v
        a = dx - plunge * dy + 0.22 * fracture
        b = dy - dip * dx + 0.29 * fracture + 0.16 * flake
        sides = np.minimum(1.6 * (width + a), 1.1 * (width - a - 0.17 * b))
        # A steeper conjugate fracture bevels one projecting corner.
        sides = np.minimum(sides, 0.86 * width - 0.64 * a + 0.71 * b + 0.6 * fracture)
        # Continue the local bedding plane out to the free edge. Bound
        # it by a steeper cross joint and the sheared side of the rib.
        plane = wall[i, j] + across[i, j] * dx + down[i, j] * dy
        cap = throw * (1.0 - b / length) - 0.14 * a
        cap += np.clip(plane - rock, -0.39 * throw, 0.29 * throw)
        lip = np.minimum(np.minimum(3.68 * b, sides), np.minimum(cap, length - b))
        high = np.maximum(high, lip)
        # Recess the return behind the lip so a sliver of the upper bed
        # disappears in projection, even in the shade of the peak.
        slot = np.minimum(-2.8 * b, 0.49 * throw + 0.43 * b + 0.073 * a)
        low = np.maximum(low, np.minimum(slot, sides))
    exposure = np.clip((-along[patch] - 1.0) / 9.0, 0.0, 1.0) * (1.0 - apron[patch])
    crag[patch] += exposure * (high - low + 0.35 * flake * np.clip(high, 0.0, 1.0))


def western_face(east, rise, along, crag, apron, strata):
    """Trace two sets of surveyed joints down the long diagonal of the spur."""
    if __package__:
        from .saddle import limit
    else:
        from saddle import limit

    patch = (
        slice(*rise[:, 0].searchsorted([-471.0, 0.0])),
        slice(*east.searchsorted([-347.0, 132.0])),
    )
    x, y = east[patch[1]], rise[patch[0]]
    spur = crag[patch]
    # Both inclined sections span the whole face, including the lower
    # outcrops in the inversion. Keep the long folds of the parent ridge.
    q, h = x + 185.0, y + 133.0
    bed = fetch(strata, 1500 + 2.35 * h + 1.68 * q, 1880 + 2.35 * q - 1.68 * h)
    fault = fetch(strata, 1550 + 1.43 * h - 2.57 * q, 1230 + 2.57 * h + 1.43 * q)
    bed -= blur(bed, (1, 2, 4, 8, 16, 32, 40))
    fault -= blur(fault, (1, 2, 4, 8, 16, 24))
    chip = bed - blur(bed, (1, 2, 3))
    bend = blur(fault, (1, 2, 4))
    splinter = fault - bend

    # Cross joints truncate the east-dipping beds. Along each contact a
    # recess opens where the transverse face bulges out past the lip.
    contact = blur(bed - 0.83 * fault, (1, 2, 3, 4))
    lip = np.minimum(bed, 0.82 * fault + 0.92)
    slot = np.clip(1.0 - abs(contact - 0.98), 0.0, 1.0) * np.clip(
        0.28 + 0.33 * bend, 0.0, 0.95
    )
    relief = (
        0.49 * bed + 0.57 * lip + 0.27 * fault + 0.58 * chip + 0.30 * splinter - slot
    )
    fold = 0.73 * blur(spur, (1, 2, 4, 8, 16, 24)) + 0.27 * blur(spur, (1, 2, 4, 7))
    wall = limit(fold + (0.90 - 0.18 * apron[patch]) * relief, step=0.69)
    # Retain measured chips on the steepest returns after spreading any
    # unresolved drop over adjacent posts. Keep the crest and anchors fixed.
    wall += 0.09 * np.tanh(2.56 * (chip + 0.45 * splinter))

    def ramp(t):
        t = np.clip(t, 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t)

    weight = ramp((-along[patch] - 10.0) / 24.0) * ramp((y + 470.0) / 72.0)
    weight *= ramp((x + 342.0) / 42.0) * ramp((131.0 - x) / 62.0)
    spur += weight * (wall - spur)


def western_bench(east, rise, crag, strata):
    """Expose the larger beds on the middle cheek of the west spur."""
    patch = (
        slice(*rise[:, 0].searchsorted([-194.0, -35.0])),
        slice(*east.searchsorted([-158.0, -27.0])),
    )
    x, y = east[patch[1]], rise[patch[0]]
    spur = crag[patch]
    q, h = x + 98.0, y + 123.0
    # Follow two longer returns in the north wall. Bed and joint are
    # measured in its inclined section, before projection on the spur.
    bed = fetch(strata, 1890 + 1.12 * h + 0.63 * q, 2470 + 1.12 * q - 0.63 * h)
    joint = fetch(strata, 1550 + 0.47 * h - 1.36 * q, 740 + 0.47 * q + 1.36 * h)
    bed = blur(bed, (1, 2))
    joint = blur(joint, (1, 2, 3))
    bed -= blur(bed, (2, 4, 8, 16, 32, 48))
    joint -= blur(joint, (2, 4, 8, 16, 32, 40))
    # Leave broad intact planes alongside the open cross joint. Its
    # two walls have different grades below the projecting bed.
    distance = bed - 0.87 * joint - 0.95
    lip = np.minimum(bed, 0.87 * joint + 0.95)
    gap = np.maximum(0.0, 3.25 - np.maximum(2.9 * distance, -1.26 * distance))
    relief = 0.66 * bed + 1.22 * lip + 0.48 * joint - gap
    # Redistribute abrupt survey jumps only where the relief would
    # otherwise be stretched across a single post.
    for radius in (5, 3, 2, 1, 1):
        spread = np.zeros_like(relief)
        for a, b in ((relief, spread), (relief.T, spread.T)):
            drop = a[radius:] - a[:-radius]
            slip = 0.23 * (drop - np.clip(drop, -0.55 * radius, 0.55 * radius))
            b[:-radius] += slip
            b[radius:] -= slip
        relief += spread

    def ramp(t):
        t = np.clip(t, 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t)

    weight = ramp((x + 139.0) / 15.0) * ramp((-x - 42.0) / 22.0)
    weight = weight * ramp((y + 171.0) / 23.0) * ramp((-y - 49.0) / 29.0)
    fold = blur(spur, (1, 2, 4, 8, 14))
    return patch, weight * (0.79 * (fold - spur) + relief), weight


def south_bands(survey, q, h, fold):
    """Resolve bedding and cross joints from two walls in the half-metre survey."""
    if __package__:
        from .saddle import limit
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
    if __package__:
        from .saddle import limit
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


def remodel(
    name,
    coords,
    focal=7160,
    horizon=956,
    survey=None,
    mesh=None,
    strata=None,
    sites=None,
):
    left, right, depth, datum, x0, y0, angle, scale = FRONTS[name]
    step = 0.55 if depth > 3200 else 0.42
    pixel = depth / focal
    cols = np.arange(left, right, step, dtype=np.float32)
    x, y, z = np.moveaxis(coords, -1, 0)
    u = (960 + focal * x / y - left) / step
    v = horizon - focal * z / y
    top = crest(u, v, len(cols), mesh)
    # Retain the mean depth of the rim and broad counter-slopes.
    pick = np.argmin(v, axis=0)
    index = np.arange(len(pick))
    stable = np.argsort(u[pick, index])
    rim = np.interp(
        np.arange(len(cols)), u[pick, index][stable], y[pick, index][stable]
    )
    broad = blur(top, (1, 2, 4, 8, 16, 32, 64))
    crest_north = blur(rim.astype(np.float32), (1, 2, 4, 8, 16, 32, 64, 64))
    # The stride follows the dip, so even a vertical face can resolve
    # many distinct strata. A section continues over to the far slope.
    east = pixel * (cols - (left + right) * 0.5)
    rise = (
        np.arange(-(1530 - datum) / 0.69, 145, 0.52, dtype=np.float32)[:, None] * pixel
    )
    along = rise + (broad - datum) * pixel * 1.08
    crag = section(survey, east, rise, angle, scale, x0, y0)
    # Where runoff has exposed the side of the beds, shorter oblique
    # joints cut the projecting rock. Their crossfall follows the same
    # survey with less weathering in the accumulated scree.
    cut = section(survey, east, rise, angle + 1.19, scale * 0.52, 3850, 1420)
    turn = section(survey, east, rise, angle - 0.72, scale * 0.74, 2890, 1820)
    furrows = blur(crag, (2, 4, 8, 12, 12)) - crag
    joint = np.minimum(0.0, cut + pixel * 0.46)
    joint -= blur(joint, (2, 4, 6, 9, 14))
    weather = np.clip(0.61 - furrows / (7 * pixel), 0.24, 1)
    crag, apron = ledges(name, east, rise, crag, joint * weather, turn)
    crag = outcrops(name, east, rise, crag, along, apron)
    crag, top = joints(name, east, along, crag, top, pixel)
    if name == "Western spur":
        western_shelves(east, rise, along, crag, apron, strata)
        western_face(east, rise, along, crag, apron, strata)
    else:
        crag = cleavage(name, east, rise, crag, apron, pixel, strata)
        # Hard veins intersect narrow bed ends at an angle to the fault.
        # Where rock is covered by a bed of loose fines these disappear.
        seam = cut - blur(cut, (1, 2, 4, 7))
        vein = turn - blur(turn, (1, 3, 5, 8))
        rough = 0.59 * np.tanh(seam / (1.37 * pixel)) + 0.41 * np.tanh(
            vein / (1.79 * pixel)
        )
        crag += (
            pixel
            * (1.0 - 0.86 * apron)
            * (0.57 * rough + 0.42 * np.clip((seam + 0.11 * vein) / pixel, -0.61, 0.66))
        )
        if name == "South col":
            crag = southern_face(east, rise, along, crag, apron, strata, survey)
    # Broad ridges face the camera with a natural retreat beyond the rim.
    # Normals can point up to form benches or down to form overhangs.
    t = np.minimum(0, along)
    back = np.maximum(0, along)
    # The crest bends into the buttress. With depth the neighbouring
    # gullies, rather than a repeated extrusion, determine its shape.
    base = blur(crest_north, (32, 64, 72, 100, 133))
    facing = base + (crest_north - base) * np.exp(t / (79 * pixel))
    grade = {"Western spur": 0.53, "South col": 0.74, "Near buttress": 0.41}[name]
    height = np.sqrt(np.float32(1 - grade**2))
    north = facing + grade * t + 0.82 * back - height * crag
    vertical = height * t - 1.44 * back + grade * crag
    rows = broad - vertical / pixel
    rows = register(rows, top)
    rays = (cols - 960) / focal
    p = np.empty((*rows.shape, 3), np.float32)
    p[..., 0] = rays * north
    p[..., 1] = north
    p[..., 2] = (horizon - rows) * north / focal
    # Slope and local curvature control the exposed joints and the
    # hollows in which powdered rock and small chips persist.
    across = np.roll(p, -2, 1) - np.roll(p, 2, 1)
    upslope = np.roll(p, -2, 0) - np.roll(p, 2, 0)
    n = np.cross(across, upslope)
    grade = n[..., 2] / np.maximum(0.001, np.linalg.norm(n, axis=2))
    hollows = blur(crag, (1, 2, 4, 8, 16)) - crag
    loose = np.clip((grade - 0.585) / 0.33, 0, 1) * np.clip(
        0.37 + hollows / (4 * pixel), 0, 1
    )
    loose = np.maximum(loose, apron * np.clip((grade - 0.22) / 0.6, 0.0, 1.0))
    if name in ("South col", "Near buttress"):
        # Shelter on the uphill side of a bench can hold small chips
        # even where the steeper slope beyond it remains bare.
        shelter = np.clip((hollows / pixel - 0.24) / 1.8, 0.0, 1.0)
        loose = np.maximum(loose, shelter * np.clip((grade - 0.49) / 0.36, 0.0, 1.0))
    loose *= np.clip((rows - top - 2) / 8, 0, 1)
    grain = 0.46 - 0.22 * np.tanh(hollows / (3.0 * pixel))
    if name == "Western spur":
        patch, shift, weight = western_bench(east, rise, crag, strata)
        if sites is not None:
            # Retain the same individual falls on the rest of the ridge.
            v = horizon - focal * p[..., 2] / p[..., 1]
            r, c = np.nonzero(
                (v < 1465) & (v <= np.minimum.accumulate(v, axis=0)) & (loose > 0.37)
            )
            moved = np.zeros_like(loose, dtype=bool)
            moved[patch] = weight > 0.0
            sites.update(
                points=p[r, c],
                cover=loose[r, c],
                tint=grain[r, c],
                moved=moved[r, c],
                patch=patch,
                weight=weight,
            )
        # Displace along the inclined face, keeping each column on the
        # original camera ray and retaining the full crest registration.
        rock = p[patch]
        depth = rock[..., 1].copy()
        rock[..., 1] -= height * shift
        rock[..., 0] *= rock[..., 1] / depth
        rock[..., 2] += 0.53 * shift
        # Loose chips collect on upward-facing returns below a gully.
        east_step = np.roll(rock, -2, 1) - np.roll(rock, 2, 1)
        up_step = np.roll(rock, -2, 0) - np.roll(rock, 2, 0)
        normal = np.cross(east_step, up_step)
        normal /= np.maximum(0.001, np.linalg.norm(normal, axis=2, keepdims=True))
        bench = crag[patch] + shift
        hollow = blur(bench, (1, 2, 4, 8, 16, 24)) - bench
        fill = np.clip((normal[..., 2] - 0.46) / 0.4, 0.0, 1.0) * np.clip(
            0.36 + 0.65 * hollow, 0.0, 1.0
        )
        loose[patch] += weight * (fill - loose[patch])
        grain[patch] += weight * (
            0.46 - 0.22 * np.tanh(hollow / (3.0 * pixel)) - grain[patch]
        )
    return p, loose, grain


def deposits(p, loose, grain, visible, rng, pixel, gritty=False):
    """Settle angular chips along the actual edges of the inclined mesh."""
    mask = visible & (loose > 0.26)
    mask[:3] = mask[-3:] = False
    mask[:, :3] = mask[:, -3:] = False
    r, c = np.nonzero(mask)
    # Rockfall sorts into pockets. Keep bedrock between them exposed.
    pocket = blur(loose, (2, 4, 8, 16))[r, c]
    # A narrow pocket on a cliff catches a denser scatter than an open fan.
    cover = loose[r, c]
    probability = (
        0.023 + 0.048 * pocket + 0.096 * np.maximum(0.0, cover - pocket)
    ) * cover
    east = p[r, c + 3] - p[r, c - 3]
    rise = p[r + 3, c] - p[r - 3, c]
    normal = np.cross(east, rise)
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-8)
    if gritty:
        # A steep change of gradient just uphill of a shelf supplies
        # splinters. Measure the wall's height above the shelf tangent.
        back = p[np.minimum(r + 8, len(p) - 1), c] - p[r, c]
        toe = np.clip((np.sum(back * normal, axis=1) - 0.12) / 0.63, 0.0, 1.0)
        probability *= 0.46 + 1.64 * pocket**1.6 + 3.08 * toe
    keep = rng.random(len(r)) < probability
    r, c, normal = r[keep], c[keep], normal[keep]
    here = p[r, c]
    # The centre of a closed fragment lies on a real edge, independent
    # of which diagonal the renderer selects for either adjacent quad.
    delta = np.where(
        rng.random((len(r), 1)) < 0.5, p[r, c + 1] - here, p[r + 1, c] - here
    )
    origin = here + rng.random((len(r), 1)) * delta
    stable = (normal[:, 2] > 0.62) & (normal[:, 1] < -0.1)
    roll = rng.uniform(-np.pi, np.pi, (len(r), 1))
    along = np.cross(normal, (0.0, 0.0, 1.0))
    along /= np.maximum(np.linalg.norm(along, axis=1, keepdims=True), 1e-8)
    along = np.cos(roll) * along + np.sin(roll) * np.cross(normal, along)
    axes = np.stack((along, np.cross(normal, along), normal), axis=1)
    width = (
        pixel * (0.90 + 3.84 * rng.random(len(r)) ** 5) * (0.72 + 0.39 * cover[keep])
    )
    if gritty:
        # Larger clasts travel farther down the slope. Retain the fines
        # caught in the open seams, even at the distal end of the fan.
        runout = np.clip((-origin[:, 2] - 132.0) / 76.0, 0.0, 1.0)
        width *= 0.51 + 0.24 * runout + (0.39 + 0.37 * runout) * (width / 2.1) ** 1.5
        width *= 1.0 - 0.36 * toe[keep] * np.minimum(1.0, width)
    # Work from the largest fallen blocks down to their small neighbours.
    order = np.argsort(-width[stable])
    return tuple(field[stable][order] for field in (origin, width, grain[r, c], axes))


def fragments(name, p, loose, grain, focal, horizon, sites=None):
    """Anchor larger pieces in thick deposits and leave intact limestone bare."""
    if __package__:
        from .talus import fracture, weather_block
    else:
        from talus import fracture, weather_block

    rng = np.random.default_rng(FRONTS[name][2])
    x, y, z = np.moveaxis(p, -1, 0)
    v = horizon - focal * z / y
    top = v.min(axis=0)
    visible = (v < 1465) & (v <= np.minimum.accumulate(v, axis=0))
    if name in ("Near buttress", "South col"):
        origin, widths, tints, axes = deposits(
            p,
            loose,
            grain,
            visible,
            rng,
            FRONTS[name][2] / focal,
            gritty=name == "South col",
        )
    elif sites:
        cover = sites["cover"]
        size = (0.48 + 3.47 * rng.random(len(cover)) ** 5) * (0.7 + 0.5 * cover)
        keep = rng.random(len(cover)) < 0.032 * cover
        origin, widths = sites["points"][keep], size[keep]
        tints, replaced = sites["tint"][keep], sites["moved"][keep]
        axes = None
    else:
        r, c = np.nonzero(visible & (loose > 0.37))
        size = (0.48 + 3.47 * rng.random(len(r)) ** 5) * (0.7 + 0.5 * loose[r, c])
        keep = rng.random(len(r)) < 0.032 * loose[r, c]
        origin = p[r[keep], c[keep]]
        widths = size[keep]
        tints = grain[r[keep], c[keep]]
        axes = None
    if name == "South col":
        if __package__:
            from . import blocks
        else:
            import blocks
    unit = x[0] * focal / y[0]
    pieces, indices, tone = [], [], []
    placed = np.empty((len(origin), 4))
    count = 0
    for slot, (point, length, tint) in enumerate(
        zip(origin, widths, tints, strict=True)
    ):
        distance = np.linalg.norm(placed[:count, :3] - point, axis=1)
        if np.any(distance < (placed[:count, 3] + length) * 0.42):
            continue
        if name == "South col":
            block, faces = blocks.weather(rng, 2 * length * focal / point[1])
            # The origin is a real point on a mesh edge. Intersect the
            # local vertical with the convex underside, then leave only
            # the bottom of the fragment embedded at this contact.
            a, b, c = block[faces].transpose(1, 0, 2)
            normals = np.cross(b - a, c - a)
            lower = normals[:, 2] < -1e-10
            depth = np.sum(a[lower] * normals[lower], axis=1) / normals[lower, 2]
            block[:, 2] -= rng.uniform(0.49, 0.81) * depth.max()
        else:
            block, faces = fracture(rng)
            if length > 1.53:
                block, faces = weather_block(block, faces, rng, 1)
        if axes is None:
            angle = rng.uniform(0, 2 * np.pi)
            a, b = np.sin(angle), np.cos(angle)
            rotation = ((a, b, 0), (-b, a, 0), (0, 0, 1))
        else:
            rotation = axes[slot]
        block *= (1.0, rng.uniform(0.41, 0.78), rng.uniform(0.26, 0.61))
        if name == "South col":
            block *= (1.18, 0.92, 1.14)
        block = point + 0.5 * length * (block @ rotation)
        u = focal * block[:, 0] / block[:, 1]
        lo = max(0, unit.searchsorted(u.min()) - 2)
        hi = min(len(unit), unit.searchsorted(u.max()) + 3)
        if (horizon - focal * block[:, 2] / block[:, 1]).min() < top[lo:hi].max() + 2:
            continue
        placed[count] = (*point, length)
        count += 1
        if sites and replaced[slot]:
            continue
        indices.extend((f + len(pieces)).tolist() for f in faces)
        pieces.extend(block)
        tone.extend([tint] * len(block))
    if sites:
        if __package__:
            from . import blocks
        else:
            import blocks
        patch = sites["patch"]
        rng = np.random.default_rng(4723)
        falls = deposits(
            p[patch],
            loose[patch] * sites["weight"],
            grain[patch],
            visible[patch],
            rng,
            FRONTS[name][2] / focal,
        )
        contacts = np.empty((len(falls[0]), 4))
        count = 0
        for point, length, tint, frame in zip(*falls, strict=True):
            distance = np.linalg.norm(contacts[:count, :3] - point, axis=1)
            if np.any(distance < (contacts[:count, 3] + length) * 0.44):
                continue
            fragment, faces = blocks.weather(rng, 2 * length * focal / point[1])
            fragment *= (0.5 * length) * np.array(
                [1.0, rng.uniform(0.55, 0.87), rng.uniform(0.42, 0.72)]
            )
            indices.extend((faces + len(pieces)).tolist())
            pieces.extend(point + fragment @ frame)
            tone.extend([tint] * len(fragment))
            contacts[count] = (*point, length)
            count += 1
    return pieces, indices, tone


def western_ends(p, focal):
    """Continue the outer beds past the weathered edge of the spur."""
    if __package__:
        from .talus import fracture, weather_block
    else:
        from talus import fracture, weather_block

    # Use the same eastings as western_shelves. The ridge runs obliquely
    # across the section, so find the crest separately on each transect.
    left, right, depth = FRONTS["Western spur"][:3]
    origin = (0.5 * (left + right) - 960) / focal
    east = depth * (p[0, :, 0] / p[0, :, 1] - origin)
    rng = np.random.default_rng(755)
    # Easting, survey rows below the lip, three spans in metres, dip
    # and crossfall. The origin of each closed slab is a vertex of the
    # parent rock, leaving the back of the slab buried in the face.
    for x, offset, spans, dip, crossfall in (
        (-16, 16, (9, 7, 8), 0.15, 0.44),
        (-3, 19, (17, 9, 8), 0.14, 0.81),
        (14, 17, (9, 7, 7), 0.12, 0.55),
        (34, 19, (11, 8, 10), -0.38, 0.60),
        (44, 22, (6.5, 6, 7), 0.28, 0.84),
    ):
        j = np.argmin(abs(east - x))
        i = np.argmax(p[:, j, 2] / p[:, j, 1]) - offset
        block, faces = fracture(rng)
        block, faces = weather_block(block, faces, rng, 2)
        block *= 0.5 * np.asarray(spans)
        block[:, 2] -= dip * block[:, 0]
        block[:, 1] -= crossfall * block[:, 0]
        yield p[i, j] + block, faces, i, j


# Cross joints on the exposed slopes. Each entry gives the position of
# an exposed bed in the registered survey view, span in metres and dip.
BEDS = {
    "Western spur": (
        (147, 993, 8, -0.62),
        (171, 1016, 10, -0.48),
        (192, 1021, 7, -0.81),
        (215, 1008, 9, -0.33),
        (233, 1049, 13, -0.68),
        (224, 1078, 7, -0.86),
        (254, 1081, 10, -0.58),
        (286, 1103, 7, -0.32),
        (309, 1156, 11, -0.74),
        (351, 1173, 8, -0.52),
        (373, 1220, 12, -0.62),
        (402, 1242, 9, -0.83),
        (414, 1263, 8, -0.41),
        (456, 1249, 12, -0.67),
        (470, 1280, 7, -0.58),
        (494, 1305, 11, -0.85),
    ),
    "High saddle": (
        (1555, 1097, 13, 0.66),
        (1520, 1127, 10, 0.51),
        (1545, 1132, 16, 0.95),
        (1515, 1167, 14, 0.76),
        (1475, 1162, 9, 0.88),
        (1460, 1187, 17, 1.03),
        (1500, 1192, 12, 0.61),
        (1465, 1217, 10, 0.48),
        (1420, 1287, 17, 0.84),
        (1395, 1257, 10, 0.53),
        (1450, 1242, 14, 0.62),
        (1502, 1322, 15, 0.79),
        (1563, 1265, 18, 0.83),
        (1588, 1193, 12, 0.44),
        (1643, 1226, 17, 0.60),
        (1671, 1175, 10, 0.70),
        (1690, 1287, 11, 0.56),
        (1715, 1252, 16, 0.95),
        (1740, 1272, 12, 0.47),
        (1760, 1252, 17, 0.64),
        (1795, 1217, 10, 0.92),
        (1835, 1192, 14, 0.74),
        (1805, 1172, 11, 0.52),
        (1780, 1152, 9, 0.69),
        (1875, 1242, 13, 0.77),
        (1870, 1297, 17, 0.56),
        (1814, 1279, 14, 0.85),
    ),
    "South col": (
        (77, 1264, 12, -0.49),
        (122, 1245, 9, -0.68),
        (194, 1225, 10, -0.39),
        (217, 1251, 11, -0.56),
        (245, 1260, 14, -0.77),
        (270, 1280, 10, -0.86),
        (300, 1335, 15, -0.66),
        (327, 1311, 9, -0.82),
        (350, 1366, 13, -0.49),
        (325, 1405, 10, -0.69),
        (255, 1315, 13, -0.42),
        (286, 1371, 9, -0.79),
        (260, 1410, 15, -0.58),
        (208, 1354, 13, -0.89),
        (182, 1311, 9, -0.45),
        (100, 1330, 13, -0.31),
        (68, 1395, 10, -0.64),
        (112, 1433, 14, -0.45),
        (211, 1430, 11, -0.61),
        (317, 1440, 16, -0.52),
    ),
    "Near buttress": (
        (1569, 1391, 6, 0.69),
        (1597, 1425, 9, 0.81),
        (1610, 1380, 6, 0.46),
        (1645, 1354, 8, 0.73),
        (1650, 1390, 5, 0.93),
        (1670, 1430, 8, 0.66),
        (1697, 1365, 8, 0.87),
        (1705, 1323, 7, 0.49),
        (1731, 1352, 5, 0.76),
        (1745, 1420, 10, 0.64),
        (1789, 1385, 7, 0.38),
        (1817, 1426, 8, 0.62),
        (1846, 1398, 6, 0.77),
        (1883, 1436, 6, 0.65),
    ),
}


def chute_blocks(ground, contact, focal, horizon, crest):
    """Seat broken cross-joints and stack loose plates beneath their free ends."""
    from mathutils.bvhtree import BVHTree

    if __package__:
        from . import blocks
    else:
        import blocks

    rng = np.random.default_rng(7315)

    def unit(a):
        return a / np.linalg.norm(a)

    def make_tree(vertices, faces):
        return BVHTree.FromPolygons(
            vertices.tolist(), faces.tolist(), all_triangles=True
        )

    def inside(vertices):
        x, y, z = vertices.T
        u = 995 + focal * x / y
        return (horizon - focal * z / y).min() > crest[
            int(u.min()) - 2 : int(u.max()) + 4
        ].max() + 3.0

    def rest(p, n, length, angle, thickness):
        # Tilt each plate across the strike of its supporting face. Settle
        # along the local normal, so one corner can catch on the bank
        # while the opposite end projects over a real air gap.
        strike = unit(np.cross(n, [0.0, 0.0, 1.0]))
        tangent = np.cos(angle) * strike + np.sin(angle) * np.cross(n, strike)
        width = np.cross(n, tangent)
        spine = unit(tangent + rng.uniform(-0.34, 0.38) * n)
        axes = np.stack((spine, width, np.cross(spine, width)))
        form, faces = blocks.weather(rng, 2 * length * focal / p[1])
        form *= 0.5 * length * np.array((1.0, rng.uniform(0.42, 0.79), thickness))
        shape = form @ axes
        # Sample the underside at real corners and in the middle. The
        # highest supporting point sets the resting plane.
        projected = shape @ n
        order = np.argsort(projected)
        indices = order[: max(1, len(order) // 2) : max(1, len(order) // 36)]
        lift = 0.0
        for j in indices:
            corner = p + shape[j]
            q, _, _, dist = ground.ray_cast(corner + length * n, -n, 1.7 * length)
            if q is not None:
                lift = max(lift, length - dist)
        lift = np.clip(lift - 0.047 * length, 0.04 * length, 0.37 * length)
        for k in (1.0, 0.81, 0.54, 0.27, 0.0):
            stone = p + shape + k * lift * n
            tree = make_tree(stone, faces)
            if tree.overlap(ground) and inside(stone):
                return stone, faces, tree, p + k * lift * n, tangent, width
        return None

    def prop(center, n, tangent, width, tree, length):
        # Span the measured space beneath the slab with a second stone.
        # Both interfaces require contact. Leave the outer ends free.
        previous = []
        for offset in (0.24, -0.23, 0.09, -0.31, 0.34, -0.08):
            offset += rng.uniform(-0.065, 0.065)
            if any(abs(slot - offset) < 0.26 for slot in previous):
                continue
            origin = center + length * (
                offset * tangent + rng.uniform(-0.09, 0.09) * width
            )
            q, _, _, _ = tree.ray_cast(origin - length * n, n, length * 1.35)
            if q is None:
                continue
            bottom = np.array(q)
            q, _, _, gap = ground.ray_cast(bottom, -n, length * 0.36)
            if q is None or gap < length * 0.046:
                continue
            midpoint = 0.5 * (bottom + np.array(q))
            size = max(1.47 * gap, 0.17 * length)
            shape, tri = blocks.weather(rng, 2 * size * focal / midpoint[1])
            shape *= 0.5 * np.array([size, 0.78 * size, 1.42 * gap])
            block = shape @ np.stack((width, -tangent, n))
            for factor in (1.0, 1.23, 1.48):
                support = midpoint + factor * block
                bvh = make_tree(support, tri)
                if bvh.overlap(ground) and bvh.overlap(tree) and inside(support):
                    previous.append(offset)
                    yield support, tri
                    break

    # Heads of the falls and pockets in the lee of exposed joints.
    # Coordinates use the registered overscan frame, lengths are metres.
    for u, v, span, dip in (
        (184, 1235, 4.9, 0.32),
        (169, 1251, 3.4, -0.86),
        (188, 1265, 6.2, 0.61),
        (156, 1282, 4.7, -0.43),
        (181, 1289, 3.1, -0.68),
        (163, 1299, 2.8, 0.07),
        (140, 1309, 5.5, 0.57),
        (191, 1318, 5.3, -0.47),
        (151, 1329, 3.6, 0.22),
        (125, 1335, 6.5, -0.32),
        (177, 1344, 6.8, 0.58),
        (167, 1359, 3.7, -0.27),
        (131, 1367, 2.8, 0.61),
        (166, 1378, 5.7, -0.56),
        (180, 1384, 4.2, 0.42),
        (141, 1391, 4.3, -0.15),
        (169, 1403, 6.3, 0.71),
        (119, 1411, 3.2, -0.58),
        (149, 1418, 3.4, 0.32),
        (157, 1434, 6.0, -0.51),
        (136, 1445, 3.7, -0.27),
        (150, 1277, 3.8, 0.36),
        (161, 1321, 4.7, -0.62),
        (143, 1352, 3.6, -0.54),
        (151, 1376, 3.7, 0.43),
        (122, 1398, 4.2, -0.69),
        (145, 1429, 4.6, -0.22),
        (185, 1405, 6.3, -0.63),
        # Two falls beneath the west bank spread into the runout.
        (109, 1406, 7.6, -0.58),
        (101, 1418, 5.5, 0.22),
        (115, 1422, 4.3, -0.42),
        (128, 1426, 8.1, 0.68),
        (121, 1438, 6.7, -0.17),
        (107, 1445, 4.9, 0.42),
    ):
        root = contact(u, v)
        if root is None:
            continue
        scale = span * focal / root[0][1]
        placed = []
        for j in range(rng.integers(17, 35)):
            if j:
                length = span * (0.105 + 0.51 * rng.random() ** 2.2)
                point = contact(
                    u + scale * rng.normal(0.0, 0.44),
                    v + scale * rng.uniform(-0.15, 0.93),
                )
                if point is None:
                    continue
            else:
                point, length = root, span
            p, n, grain = point
            if j and (n[2] < 0.38 or np.linalg.norm(p - root[0]) > 1.55 * span):
                continue
            if any(
                np.linalg.norm(p - q) < 0.35 * (length + size) for q, size in placed
            ):
                continue
            angle = dip + (rng.uniform(-1.3, 1.3) if j else 0.0)
            item = rest(p, n, length, angle, rng.uniform(0.34, 0.62))
            if item is None:
                continue
            stone, faces, tree, center, tangent, width = item
            placed.append((p, length))
            yield stone, faces, grain, 0.39 if j else 0.16
            if length > 1.42:
                for block, tri in prop(center, n, tangent, width, tree, length):
                    yield block, tri, grain, 0.53


def weather_foot(
    ground, block, faces, point, normal, axes, length, rng, focal, horizon, crest
):
    """Set the lower end of a bed into the slope and pack the exposed foot."""
    from mathutils.bvhtree import BVHTree

    if __package__:
        from . import blocks
    else:
        import blocks

    def tree(v, f):
        return BVHTree.FromPolygons(v.tolist(), f.tolist(), all_triangles=True)

    def unit(vec):
        return vec / max(np.linalg.norm(vec), 1e-9)

    def inside(pts):
        x, y, z = pts.T
        u = 995 + focal * x / y
        return (horizon - focal * z / y).min() > crest[
            int(u.min()) - 2 : int(u.max()) + 4
        ].max() + 2.0

    # A long cap can bridge a concavity on a steep slope. Probe the real
    # surface across both ends, then settle the more exposed end farther.
    local = block - point
    arm = local @ axes[0]
    probe = np.linspace(0, len(block) - 1, min(96, len(block))).astype(int)
    free = []
    for p in block[probe]:
        q, n, _, _ = ground.find_nearest(p)
        free.append(np.dot(p - q, n) > 0.0)
    free = np.asarray(free)
    exposed = free.mean()
    left, right = arm[probe] < 0.0, arm[probe] >= 0.0
    lean = rng.uniform(-0.075, 0.075)
    if left.any() and right.any():
        lean += 0.15 * (free[right].mean() - free[left].mean())
    reach = np.clip(0.056 + 0.28 * (exposed - 0.35), 0.024, 0.15)
    tilt = lean * arm + rng.uniform(-0.11, 0.11) * (local @ axes[1])
    settled = local - (tilt + reach * length)[:, None] * normal

    # A shallow isolated plate needs less settlement than an exposed
    # boulder. Keep a substantial portion of each upper bed uncovered.
    def exposure(pts):
        above = 0
        for corner in pts[probe]:
            distance = np.linalg.norm(corner)
            hit = ground.ray_cast((0.0, 0.0, 0.0), corner / distance)[3]
            above += hit is not None and hit > distance
        return above

    remaining = 0.63 * exposure(block)
    for amount in (1.0, 0.74, 0.52, 0.36, 0.21, 0.0):
        rock = point + local + amount * (settled - local)
        if amount and exposure(rock) < remaining:
            continue
        slab = tree(rock, faces)
        joint = slab.overlap(ground)
        if joint and inside(rock):
            break
    else:
        return block, []
    # Find separate contacts on the actual intersection line. A cracked
    # chip leans into both the slab and the supporting rock at its foot.
    debris, placed = [], []
    ids = np.unique(np.array(joint)[:, 0])
    rng.shuffle(ids)
    for i in ids[:96]:
        tri = rock[faces[i]]
        centre = tri.mean(axis=0)
        foot, n, _, _ = ground.find_nearest(centre)
        base, n = np.array(foot), np.array(n)
        if n @ base > 0:
            n = -n
        flank = unit(np.cross(tri[1] - tri[0], tri[2] - tri[0]))
        if flank @ centre > 0.13 * centre[1] or n[2] < -0.18:
            continue
        size = length * rng.uniform(0.071, 0.245)
        if any(np.linalg.norm(base - p) < 0.51 * (size + r) for p, r in placed):
            continue
        away = unit(flank - n * (flank @ n))
        if np.linalg.norm(away) < 0.99:
            continue
        tangent = unit(np.cross(n, away))
        axis = unit(
            tangent + rng.uniform(-0.74, 0.74) * away + rng.uniform(-0.25, 0.24) * n
        )
        tilt = unit(n + rng.uniform(0.13, 0.57) * away)
        side = unit(np.cross(tilt, axis))
        frame = np.stack((axis, side, np.cross(axis, side)))
        shape, chips = blocks.weather(rng, 2 * size * focal / base[1])
        shape *= (
            0.5
            * size
            * np.array([1.0, rng.uniform(0.57, 0.92), rng.uniform(0.49, 0.85)])
        )
        for gap in (0.24, 0.13, 0.04):
            piece = base + size * (gap * away + 0.09 * n) + shape @ frame
            bvh = tree(piece, chips)
            if bvh.overlap(ground) and bvh.overlap(slab) and inside(piece):
                debris.append((piece, chips))
                placed.append((base, size))
                break
        if len(placed) >= 11:
            break
    return rock, debris


def broken_beds(obj, focal, horizon):
    """Fit groups of adjoining, weathered slabs to the exposed bedrock."""
    if __package__:
        from . import blocks
    else:
        import blocks

    mesh = obj.data
    points = np.empty((len(mesh.vertices), 3), np.float32)
    mesh.vertices.foreach_get("co", points.ravel())
    x, y, z = points.T
    crest = np.full(1991, np.inf)
    column = np.rint(995 + focal * x / y).astype(int).clip(0, 1990)
    np.minimum.at(crest, column, horizon - focal * z / y)
    support = np.flatnonzero(np.isfinite(crest))
    crest = np.interp(np.arange(len(crest)), support, crest[support])
    joints = mesh.attributes["Bed joints"].data
    seed = {
        "High saddle": 634,
        "South col": 627,
        "Near buttress": 609,
        "Western spur": 751,
    }
    rng = np.random.default_rng(seed[obj.name])
    foreground = obj.name in ("South col", "Near buttress")
    if foreground:
        import bpy
        from mathutils.bvhtree import BVHTree

        ground = BVHTree.FromObject(obj, bpy.context.evaluated_depsgraph_get())
        foot_rng = np.random.default_rng(124 + seed[obj.name])

    def unit(v):
        return v / np.linalg.norm(v)

    def contact(x, y, span=0.0):
        ray = ((x + 0.5 - 960) / focal, 1.0, (horizon - y - 0.5) / focal)
        hit, point, normal, index = obj.ray_cast((0, 0, 0), ray)
        if not hit:
            return None
        p, n = np.array(point), np.array(normal)
        if n @ p > 0:
            n = -n
        vertex = mesh.polygons[index].vertices[0]
        if obj.name == "South col" and span > 3.0:
            # Measure bedding across the slab's embedded end. A single
            # narrow splinter at the contact cannot tip a whole slab.
            width = mesh.loops[3].vertex_index
            radius = round(0.10 * span * focal / (0.46 * p[1]))
            i, j = divmod(vertex, width)
            if (
                radius <= i < len(points) // width - radius
                and radius <= j < width - radius
            ):
                patch = points.reshape(-1, width, 3)[
                    i - radius : i + radius + 1, j - radius : j + radius + 1
                ]
                across = np.mean(patch[:, -1] - patch[:, 0], axis=0)
                up = np.mean(patch[-1] - patch[0], axis=0)
                n = unit(np.cross(across, up).astype(float))
                if n @ p > 0:
                    n = -n
        return p, n, joints[vertex].value

    for u, v, span, dip in BEDS[obj.name]:
        # Start the eastern outcrop on its own two survey streams. Its
        # slabs and chips must stay fixed as the west bank erodes.
        if obj.name == "South col" and (u, v) == (245, 1260):
            rng = np.random.default_rng(seed[obj.name])
            rng.bit_generator.advance(2235)
            rng.integers(0, 2**32, dtype=np.uint32)
            rng.random(27)  # Keep the half-word used by the next weathering cut.
            foot_rng = np.random.default_rng(124 + seed[obj.name])
            foot_rng.bit_generator.advance(2750)
        base = contact(u, v, span)
        if base is None:
            continue
        # Include the broken shoulders either side of the intact bed.
        span *= rng.uniform(0.79, 1.21)
        scale = span * focal / base[0][1]
        # A long slab, shorter neighbours on a common strike and a splinter
        # of the underlying bed. Find each centre on the actual rock face.
        along = unit(np.array([1.0, -dip]))
        down = np.array([-along[1], along[0]])
        for side, drop, size in (
            (0, 0, 1.0),
            (-0.63, 0.14, 0.49),
            (0.58, -0.08, 0.44),
            (0.12, 0.39, 0.63),
        ):
            root = base
            if side:
                size *= rng.uniform(0.65, 1.28)
                offset = along * side * rng.uniform(0.77, 1.17)
                offset += down * (drop + rng.uniform(-0.13, 0.13))
                root = contact(*(np.array([u, v]) + offset * scale), span=span * size)
                if root is None or np.linalg.norm(root[0] - base[0]) > span * 1.55:
                    continue
            point, normal, grain = root
            if side and size < 0.5 and rng.random() < 0.42:
                continue
            # Orient the cap to the measured face. A cross joint turns
            # the fracture away from the surface, leaving a projecting lip.
            axis = unit(
                np.array(
                    [1.0, rng.uniform(-0.28, 0.28), dip + rng.uniform(-0.17, 0.17)]
                )
            )
            # Follow the local bedding plane, keeping the back inside the
            # parent rock. The cap can tilt away from that plane at a joint.
            axis -= normal * (normal @ axis)
            if np.linalg.norm(axis) < 0.06:
                continue
            width = unit(np.cross(normal, axis))
            tilt = rng.uniform(-0.24, 0.27)
            axis = unit(unit(axis) + tilt * normal)
            axes = np.stack((axis, width, np.cross(axis, width)))
            length = span * size
            block, sides = blocks.weather(rng, 2 * length * focal / point[1])
            block *= (0.5 * length) * np.array(
                [1.0, rng.uniform(0.39, 0.86), rng.uniform(0.24, 0.54)]
            )
            block = point + block @ axes + rng.uniform(-0.039, 0.012) * length * normal
            # Limit the entire projected bounds, including the high
            # corners, to the inside of this particular ridge.
            x, y, z = block.T
            col = 995 + focal * x / y
            lo, hi = max(0, int(col.min()) - 2), min(len(crest), int(col.max()) + 4)
            if lo < hi and (horizon - focal * z / y).min() > crest[lo:hi].max() + 2:
                toe = []
                if foreground and 2 * length * focal / point[1] > 34.0:
                    block, toe = weather_foot(
                        ground,
                        block,
                        sides,
                        point,
                        normal,
                        axes,
                        length,
                        foot_rng,
                        focal,
                        horizon,
                        crest,
                    )
                yield block, sides, grain, 0.10
                for fragment, triangles in toe:
                    yield fragment, triangles, grain, 0.48
                # Small, denser splinters slide from the lip into pockets
                # below. Find a real supporting face for every fragment.
                if size < 0.55:
                    continue
                front = np.array(
                    [
                        960 + focal * point[0] / point[1],
                        horizon - focal * point[2] / point[1],
                    ]
                )
                for _ in range(rng.integers(7, 20)):
                    off = along * rng.uniform(-0.51, 0.56) + down * rng.uniform(
                        0.14, 0.68
                    )
                    support = contact(*(front + off * size * scale))
                    if support is None:
                        continue
                    foot, n, tint = support
                    if (
                        n[2] < 0.34
                        or np.linalg.norm(foot - point) > length * 1.16
                        or foot[2] > point[2]
                    ):
                        continue
                    dim = length * rng.uniform(0.048, 0.236)
                    axis = unit(np.cross(n, rng.normal(size=3)))
                    form, tri = blocks.weather(rng, 2 * dim * focal / foot[1])
                    form *= (
                        0.5
                        * dim
                        * np.array(
                            [1.0, rng.uniform(0.39, 0.83), rng.uniform(0.34, 0.77)]
                        )
                    )
                    small = foot + form @ np.stack((axis, np.cross(n, axis), n))
                    x, y, z = small.T
                    col = (995 + focal * x / y).astype(int).clip(0, len(crest) - 1)
                    if (horizon - focal * z / y - crest[col]).min() > 3:
                        yield small, tri, tint, 0.68

    if obj.name == "South col":
        yield from chute_blocks(ground, contact, focal, horizon, crest)


def limestone(material):
    """Let a diffuse mineral film soften specular points on the raw facets."""
    tree = material.node_tree
    face = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    sand = next(
        n for n in tree.nodes if n.type == "ATTRIBUTE" and n.attribute_name == "Scree"
    )
    albedo = face.inputs["Base Color"].links[0].from_socket
    grade = tree.nodes.new("ShaderNodeMixRGB")
    tree.links.new(sand.outputs["Fac"], grade.inputs[0])
    grade.inputs[1].default_value = (0.049, 0.039, 0.033, 1)
    grade.inputs[2].default_value = (0.139, 0.121, 0.104, 1)
    grade.location = (face.location.x - 480, face.location.y - 1080)
    colour = tree.nodes.new("ShaderNodeMixRGB")
    colour.inputs[0].default_value = 0.19
    tree.links.new(albedo, colour.inputs[1])
    tree.links.new(grade.outputs[0], colour.inputs[2])
    colour.location = (face.location.x - 240, face.location.y - 1080)
    for node in tree.nodes:
        if node.type == "BSDF_PRINCIPLED":
            node.inputs["Specular IOR Level"].default_value = 0.13
            tree.links.new(colour.outputs[0], node.inputs["Base Color"])
        if node.type == "BSDF_DIFFUSE":
            tree.links.new(colour.outputs[0], node.inputs["Color"])


def apply(scene, survey, section, focal=7160, horizon=956):
    """Run once after alpine.build, before saving a new Blender file."""
    import bpy

    def attribute(data, label, array):
        attr = data.attributes.new(label, "FLOAT", "POINT")
        attr.data.foreach_set("value", np.asarray(array, dtype=np.float32).ravel())

    strata = bedding(section)
    for name in FRONTS:
        obj = scene.objects[name]
        source = obj.data
        width = source.loops[3].vertex_index
        coords = np.empty((len(source.vertices), 3), dtype=np.float32).reshape(
            -1, width, 3
        )
        source.vertices.foreach_get("co", coords.ravel())
        sites = {} if name == "Western spur" else None
        p, loose, grain = remodel(
            name,
            coords,
            focal,
            horizon,
            survey,
            mesh=source,
            strata=strata,
            sites=sites,
        )
        material = source.materials[0]
        limestone(material)
        data = bpy.data.meshes.new(name)
        data.vertices.add(loose.size)
        data.vertices.foreach_set("co", p.ravel())
        start = (
            np.arange(loose.size, dtype=np.int32).reshape(loose.shape)[:-1, :-1].ravel()
        )
        width = p.shape[1]
        quad = np.stack((start, start + 1, start + width + 1, start + width), axis=-1)
        data.loops.add(quad.size)
        data.polygons.add(len(start))
        data.loops.foreach_set("vertex_index", quad.ravel())
        data.polygons.foreach_set(
            "loop_start", np.arange(len(start), dtype=np.int32) * 4
        )
        data.polygons.foreach_set("use_smooth", np.ones(len(start), dtype=bool))
        data.update()
        # Preserve fracture edges. Shallow internal folds share shading
        # normals across multiple samples of a single limestone facet.
        if hasattr(data, "set_sharp_from_angle"):
            data.set_sharp_from_angle(angle=0.39)
        else:
            data.use_auto_smooth = True
            data.auto_smooth_angle = 0.39
        attribute(data, "Scree", loose)
        attribute(data, "Bed joints", grain)
        data.materials.append(material)
        obj.data = data
        if not source.users:
            bpy.data.meshes.remove(source)
        data.name = name

        vertices, faces, tone = fragments(name, p, loose, grain, focal, horizon, sites)
        fallen = len(vertices)
        if name == "Western spur":
            for block, sides, i, j in western_ends(p, focal):
                faces.extend((sides + len(vertices)).tolist())
                vertices.extend(block)
                tone.extend([grain[i, j]] * len(block))
        if vertices:
            gravel = bpy.data.meshes.new(name + " · Talus")
            gravel.from_pydata(vertices, [], faces)
            attribute(gravel, "Bed joints", tone)
            # The attached ends share the parent bed's mineral surface.
            scree = np.zeros(len(tone), np.float32)
            scree[:fallen] = 0.36
            attribute(gravel, "Scree", scree)
            gravel.materials.append(material)
            scene.collection.objects.link(bpy.data.objects.new(gravel.name, gravel))
    scene.view_layers[0].update()

    if __package__:
        from . import blocks
    else:
        import blocks
    for name in BEDS:
        obj = scene.objects[name]
        vertices, faces, tone, dust = [], [], [], []
        count = 0
        for block, sides, grain, scree in broken_beds(obj, focal, horizon):
            faces.append(sides + count)
            vertices.append(block)
            count += len(block)
            tone.append(np.full(len(block), grain, np.float32))
            dust.append(np.full(len(block), scree, np.float32))
        if vertices:
            ledges = bpy.data.meshes.new(name + " · Broken beds")
            blocks.populate(ledges, vertices, faces)
            attribute(ledges, "Bed joints", np.concatenate(tone))
            attribute(ledges, "Scree", np.concatenate(dust))
            attribute(ledges, "Fracture", np.ones(count, np.float32))
            ledges.materials.append(obj.data.materials[0])
            scene.collection.objects.link(bpy.data.objects.new(ledges.name, ledges))
    scene.view_layers[0].update()
