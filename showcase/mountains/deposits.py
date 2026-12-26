"""Accumulate broken stone and residual spring snow on sheltered benches."""

import numpy as np


def drifts(name, coords, cover, grain, focal, horizon):
    """Move loose material into hollows, limiting settling on steep rock."""
    if __package__:
        from .alpine import neighbor
    else:
        from alpine import neighbor

    def blur(a, steps):
        for r in steps:
            for axis in (0, 1):
                a = (neighbor(a, r, axis) + 2 * a + neighbor(a, -r, axis)) * 0.25
        return a

    def ramp(value):
        v = np.clip(value, 0, 1)
        return v * v * (3 - 2 * v)

    x, y, z = np.moveaxis(coords, -1, 0)
    row = horizon - focal * z / y
    col = np.rint(960 + focal * x / y).astype(int).clip(0, 1919)
    peak = np.full(1920, np.inf)
    np.minimum.at(peak, col.ravel(), row.ravel())
    height = row - peak[col]
    protected = ramp((height - 14) / 34)
    if name == "Ochre ridge":
        # Sunlit stone stays clear. Fragments gather at the mouth of
        # shaded chutes and alluvial fans meet at the valley bottom.
        protected *= ramp((row - 823) / 92)

    weathered = blur(coords, (1, 2))
    east = neighbor(weathered, -2, 1) - neighbor(weathered, 2, 1)
    up = neighbor(weathered, -2, 0) - neighbor(weathered, 2, 0)
    normal = np.cross(east, up)
    normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1.0e-5)
    bank = blur(weathered, (4, 8))
    slope = normal[..., 2]
    # Along the outward normal, the mean nearby surface lies above
    # a hollow and below a projecting rib. Accumulate until it fills.
    hollow = np.sum((bank - weathered) * normal, axis=-1)
    outlet = blur(cover.astype(np.float32), (1, 2, 4))
    fill = ramp(0.34 + hollow * 0.38)
    cap = ramp((slope - 0.43) / 0.44)
    sheltered = 0.83 * outlet + 0.42 * fill + 0.1 * grain
    apron = cap * ramp((sheltered - 0.32) / 0.44) * protected
    cover[:] = np.maximum(cover, apron)
    # Fine talus progressively fills the lower end of each ravine.
    # Round over the substrate at its foot, leaving the coarser
    # projecting blocks further uphill intact.
    fall = ramp((height - 36) / 138)
    scree = fall * protected * ramp((outlet + 0.34 * fill - 0.31) / 0.54)
    scree *= ramp((blur(slope, (4, 8)) - 0.22) / 0.48)
    coords += (bank - coords) * (0.86 * scree)[..., None]
    cover[:] = np.maximum(cover, scree)
    # Small pieces of shale concentrate near the toe of benches. Snow
    # bridges short gaps and tapers at the edge of a ledge.
    # The bare side spurs are windward. Snow survives only on the
    # cooler, sheltered back wall of the basin.
    if name != "Ochre ridge":
        return np.zeros_like(cover, dtype=np.float32)
    threshold = 0.64
    deep = ramp((blur(sheltered, (2, 4)) - threshold) / 0.24)
    # Drift across hollows rather than following every tooth in the
    # underlying stone. A catchment gathering into a runnel produces
    # a longer tongue than snow trapped on an isolated step.
    upper = blur(cap * deep, (1, 2, 4, 8))
    catchment = np.zeros_like(deep)
    for r in (3, 7, 13, 21):
        catchment += neighbor(upper, -r, 0) / 4
    layer = 0.47 * upper + 0.31 * catchment + 0.22 * cap * deep
    drift = (
        ramp((layer - 0.19) / 0.47) * protected * ramp((cap + 0.3 * fill - 0.21) / 0.78)
    )
    thickness = drift * (0.91 + 1.67 * fill)
    thickness = np.minimum(thickness, 2.9 * y / focal)
    coords += normal * thickness[..., None]
    coords += (weathered - coords) * (drift**2 * 0.71)[..., None]
    coords += (bank - weathered) * (drift**2 * 0.43)[..., None]
    return drift


def scour(rock, cover):
    """Expose high ribs and steep rock that cannot retain old snow."""
    from numpy import clip

    if __package__:
        from .alpine import neighbor
    else:
        from alpine import neighbor

    bed = rock
    for r in (1, 2, 4):
        for axis in (0, 1):
            bed = (neighbor(bed, r, axis) + 2 * bed + neighbor(bed, -r, axis)) * 0.25
    east = neighbor(bed, -1, 1) - neighbor(bed, 1, 1)
    rise = neighbor(bed, -1, 0) - neighbor(bed, 1, 0)
    normal = np.cross(east, rise)
    normal /= np.maximum(1e-6, np.linalg.norm(normal, axis=-1, keepdims=True))
    scale = np.maximum(0.1, 0.5 * np.linalg.norm(east, axis=-1))
    # Integrate shelter across the slope. A protruding spur loses
    # its powder well before the protected gully immediately below it.
    hollow = np.zeros_like(cover)
    for r in (4, 9, 19, 33):
        delta = (neighbor(bed, -r, 1) + neighbor(bed, r, 1)) * 0.5 - bed
        hollow += np.sum(delta * normal, axis=2) / (r * scale)
    safe = 0.76 * normal[:, :, 2] + 0.27 * cover + 0.32 * np.tanh(1.7 * hollow)
    t = clip((safe - 0.66) / 0.295, 0, 1)
    return cover * t * t * (3.0 - 2.0 * t)


def _discharge(bed, snow):
    """Collect the last thaw along connected downhill paths on the arête."""
    pitch = snow.shape[1]
    r, c = np.nonzero(snow[1:-1, 1:-1] > 0.13)
    site = ((r + 1) * pitch + c + 1).astype(np.int32)
    index = np.zeros(snow.size, np.int32)
    index[site] = np.arange(1, len(site) + 1)
    source = bed.reshape(-1, 3)
    origin = source[site]
    flow = []
    # Water divides at a convex shoulder and concentrates where both
    # sides of a couloir drain to the same low point. Do not pass a sill.
    for k in (1, -1, pitch, -pitch, pitch + 1, pitch - 1, 1 - pitch, -1 - pitch):
        delta = origin - source[site + k]
        length = np.maximum(np.linalg.norm(delta, axis=1), 0.1)
        weight = np.maximum(delta[:, 2] / length, 0) ** 3 / length
        flow.append((index[site + k], weight))
    total = np.maximum(sum(w for _, w in flow), 1e-6)
    for _, weight in flow:
        weight /= total
    supply = snow.ravel()[site]
    water = supply
    for _ in range(26):
        pools = np.zeros(len(site) + 1, np.float32)
        for outlet, weight in flow:
            np.add.at(pools, outlet, water * weight)
        water = supply + 0.954 * pools[1:]
    result = np.zeros_like(snow)
    result.ravel()[site] = np.log1p(water)
    return result


def _east_beds(base, broken):
    """Trace jointed bed ends and wind ridges along the eastern cirque."""
    if __package__:
        from .erosion import planar
    else:
        from erosion import planar

    east, north, level = np.moveaxis(base, -1, 0)
    north = north - 7650
    along = level + 0.46 * north
    cross = east - 0.23 * north - 0.21 * level
    bend = planar(cross / 54, along / 89, 8217).astype(np.float32)
    cross += 9.5 * bend
    # Inclined beds are offset at the joints. Only beds on an already
    # broken slope can form a projecting prow through a blanket of snow.
    shear = planar(cross / 24, along / 68, 8223).astype(np.float32)
    strike = level + 0.16 * north + 0.39 * east + 5.8 * shear
    stone = planar(cross / 31, strike / 13, 8229).astype(np.float32)
    chip = planar(cross / 9, strike / 5, 8231).astype(np.float32)
    bed = np.tanh(5.6 * (stone + 0.21 * shear + 0.11 * chip))
    lip = broken * (3.7 * bed + 2.6 * shear + 0.92 * chip)
    # Snow transported across the grain piles up in elongated banks
    # behind the rock. Smaller ribs sweep into the main fall line.
    swell = planar((cross + 5 * shear) / 17, along / 52, 8243).astype(np.float32)
    spine = planar((cross + 2 * swell) / 8, along / 36, 8249).astype(np.float32)
    return lip, broken * (2.7 * swell + 1.02 * spine)


def _transects(coords, snow, base, weight, smooth):
    """Space points over the final relief and cross the beds obliquely."""
    if __package__:
        from .erosion import planar
    else:
        from erosion import planar

    rows, cols = snow.shape
    row = np.arange(rows, dtype=np.int32)
    col = np.arange(cols, dtype=np.int32)
    east, north, level = np.moveaxis(base, -1, 0)
    north = north - 7650
    dip = level - 0.57 * east + 0.34 * north
    strike = east + 0.28 * level + 0.17 * north
    joint = planar(strike / 23, dip / 8.4, 417).astype(np.float32)
    notch = planar((strike - 1.9 * joint) / 11, dip / 4.6, 420).astype(np.float32)
    # Replace column-to-column steps in the scan with cleavage across
    # the face. The top of a snow bank bridges most of a broken bed.
    z = coords[..., 2]
    step = smooth(z, (1,)) - z
    strata = 0.73 * np.tanh(4.6 * joint + notch) + 0.54 * notch
    z += weight * (0.92 * step + (1 - 0.84 * snow) * strata)

    # Equalise distances along each transect locally. The mean of
    # neighbouring arc lengths is monotone even across a steep break.
    arc = np.zeros_like(z)
    arc[1:] = np.linalg.norm(np.diff(coords, axis=0), axis=-1).cumsum(axis=0)
    mean = arc
    for k in (1, 2, 4):
        left = np.maximum(0, row - k)
        right = np.minimum(rows - 1, row + k)
        mean = 0.25 * (mean[left] + 2 * mean + mean[right])
    travel = np.empty_like(z)
    for i in range(cols):
        travel[:, i] = np.interp(mean[:, i], arc[:, i], row) - row
    travel = smooth(np.clip(travel, -2.5, 2.5), (1,))
    # A second pass crosses the stretched walls at a varying angle.
    # Move snow with its bed, keeping the outer rim and boundaries fixed.
    slant = planar(strike / 48, (level + 0.61 * north) / 11, 433).astype(np.float32)
    traverse = smooth(5.3 * slant, (1, 2))
    margin = np.minimum(
        np.minimum(row, rows - 1 - row)[:, None], np.minimum(col, cols - 1 - col)
    )
    weight *= np.minimum(margin / 8, 1)
    data = np.dstack((coords, snow))
    for axis, delta in enumerate((travel, traverse)):
        line = row[:, None] if axis == 0 else col
        # Bound displacement towards each pinned point. Two neighbouring
        # runs can then approach each other without crossing in a fold.
        offset = delta * weight
        run = 0.35 * line.astype(np.float32)
        left = np.minimum.accumulate(np.maximum(0, -offset) - run, axis=axis) + run
        positive = np.maximum(0, offset) + run
        right = np.minimum.accumulate(np.flip(positive, axis=axis), axis=axis)
        index = line.astype(np.float32) + (np.flip(right, axis=axis) - run) - left
        i = np.clip(np.floor(index).astype(np.int32), 0, data.shape[axis] - 2)
        frac = np.clip(index - i, 0, 1).astype(np.float32)[..., None]
        indices = i * cols + col if axis == 0 else i + row[:, None] * cols
        values = data.reshape(-1, 4)
        a = values[indices]
        data = a + (values[indices + (cols if axis == 0 else 1)] - a) * frac
    coords[:] = data[..., :3]
    return data[..., 3]


def frost_line(name, coords, cover, focal, horizon):
    """Settle a thin first fall on connected slopes, in the lee of ridges."""
    if name == "East arete" and min(cover.shape) < 2:
        # A lone transect has no facets on which to establish support.
        return np.zeros_like(cover, dtype=np.float32)
    if __package__:
        from .alpine import neighbor
    else:
        from alpine import neighbor

    def smooth(a, radii):
        for r in radii:
            for axis in (0, 1):
                a = (neighbor(a, r, axis) + 2 * a + neighbor(a, -r, axis)) * 0.25
        return a

    def ease(v):
        q = np.clip(v, 0, 1)
        return q * q * (3 - 2 * q)

    def grade(p):
        across = neighbor(p, -1, 1) - neighbor(p, 1, 1)
        rise = neighbor(p, -1, 0) - neighbor(p, 1, 0)
        n = np.cross(across, rise)
        return n / np.maximum(1.0e-5, np.linalg.norm(n, axis=-1, keepdims=True))

    bed = smooth(coords, (1, 2))
    base = smooth(bed, (4, 8, 12))
    n = grade(bed)
    up = n[..., 2]
    exposed = grade(base)[..., 2]
    hollow = np.sum((base - bed) * n, axis=-1)
    snow = smooth(cover, (1, 2, 4))
    x, y, z = np.moveaxis(coords, -1, 0)
    if name == "East arete":
        # The survey locates the old snowfields. Refit their perimeter
        # to the fractured bed, preserving the skyline above the drift.
        v = horizon - focal * z / y
        pad = ease((v - v.min(axis=0) - 5) / 14)
        # A slanted transect can reach the outline well below its own
        # summit. Measure its clearance to the projected rim as well.
        col = np.rint(960 + focal * x / y).astype(np.int32).clip(0, 1919)
        crest = np.full(1920, np.inf, np.float32)
        np.minimum.at(crest, col.ravel(), v.ravel())
        clearance = ease((v - crest[col] - 4) / 18)
        clearance = np.minimum(clearance, smooth(clearance, (1, 2)))
        gap = np.sum((bed - coords) * n, axis=-1)
        lee = np.tanh(hollow / 3.3)
        wind = ease((-n[..., 0] - 0.18) / 0.55) * ease((1.8 - hollow) / 4)
        runoff = _discharge(bed, snow)
        trough = 0.63 * runoff + 0.37 * smooth(runoff, (1,))
        wash = ease((trough - 2.96) / 1.26)
        broken = ease(smooth(np.abs(hollow), (3, 5)) / 1.6)
        broken *= ease((exposed - 0.28) / 0.41)
        channel = broken * ease((trough - smooth(trough, (2, 4)) - 0.09) / 0.58)
        slab, swell = _east_beds(base, broken)
        # A single flat tooth in a cliff cannot hold a drift. Permit a
        # shallow break under compact snow where the broader bench holds.
        support = 0.64 * up + 0.36 * exposed
        supply = 0.54 * cover + 0.46 * snow
        budget = supply - 0.42 + 0.19 * lee - 0.21 * wind - 0.34 * wash
        budget += 0.68 * (support - 0.76) + 0.17 * gap
        margin = np.minimum(budget, 1.65 * (support - 0.64 + 0.04 * lee))
        margin = np.minimum(margin, up - 0.49)
        field = 0.71 * margin + 0.29 * smooth(margin, (1,))
        # Stand bare islands above the adjoining banks. Outcrops that
        # continue under the snow emerge where their tops pierce the ice.
        stock = smooth(ease((field + 0.13) / 0.53), (1, 2, 3))
        exposed = smooth(1 - ease((budget + 0.14) / 0.46), (1, 2))
        rock = broken * (6.9 * exposed + 1.8 * wind - 2.2 * lee)
        rock += slab - 2.3 * channel
        # Snow caught downwind of each upstanding bed has a deep heel
        # and tapers off across the shelf. Cut runnels through the pack.
        shelter = np.zeros_like(rock)
        for distance in (3, 7, 13):
            wall = neighbor(rock, distance, 1) - rock
            shelter += ease((wall - 0.12 * distance) / 5.0) / 3
        lift = 1.3 + 3.4 * stock + 1.25 * lee - 1.6 * wind + 2.7 * shelter
        lift += swell + 0.92 * gap - 2.2 * wash - 1.95 * channel
        pack = np.clip(lift, 0, 9) * ease((field + 0.23) / 0.36)
        thickness = pack - rock
        rise = np.maximum(rock, pack)
        # Deep cleavage below a stripped ridge casts a shadow beneath
        # its lip. Extend the rock along the sight line to retain the crest.
        rib = np.tanh(1.6 * gap - 0.5) + 1.9 * lee
        bare = 1 - ease((field + 0.13) / 0.38)
        # Redistribute crowded samples below the skyline. Leave their
        # elevations intact so narrow rock steps keep their sharp break.
        plan = bed[..., :2] + 0.41 * (base[..., :2] - bed[..., :2])
        coords[..., :2] += pad[..., None] * (plan - coords[..., :2])
        relief = smooth(bare * (rib + wash), (1, 2, 3))
        coords *= (1 + pad * relief / y)[..., None]
        # Ease the horizontal spacing into the pinned rim before lifting
        # the bed. A crowded row at the transition can fold back on itself.
        xy = coords[..., :2]
        xy += pad[..., None] * (smooth(xy, (1, 2, 3)) - xy)
        coords[..., 2] += rise * pad * clearance
        # Grit in the last centimetres of wet ice darkens the contact.
        # Keep freshly exposed faces of broken rock clear below the lip.
        crust = ease((field + 0.052) / 0.125)
        crust *= ease((thickness + 0.06) / 0.58) * ease(cover / 0.21)
        snow = crust * (0.76 + 0.24 * stock - 0.27 * wash - 0.12 * wind)
        snow = _transects(coords, snow, base, pad * clearance, smooth)
        snow[cover <= 0] = 0
        # Untangle cells that turn back under a projecting lip. Relax
        # only the crowded neighbourhood. At the outline the correction
        # moves along the original ray, preserving the projected crest.
        for _ in range(3):
            across = np.gradient(coords, axis=1)
            uphill = np.gradient(coords, axis=0)
            area = across[..., 0] * uphill[..., 1] - across[..., 1] * uphill[..., 0]
            tight = smooth(np.clip((0.69 - area) / 0.68, 0, 1), (1,))
            relax = np.minimum(1.35 * tight, 1)
            centre = smooth(coords, (1,))
            coords += (centre - coords) * (relax * pad)[..., None]
            shift = (centre[..., 1] - y) * relax * (1 - pad)
            coords *= (1 + shift / y)[..., None]
        seat = grade(coords)[..., 2]
        return snow * ease((seat - 0.23) / 0.37)
    catch = 0.55 * up + 0.45 * exposed + 0.26 * snow + 0.16 * np.tanh(hollow / 2.7)
    # Wind strips the nearest, warmer shoulders. Snow on the high
    # ground fills hollows between shelves while larger blocks project.
    threshold = {
        "South col": 1.04,
        "Near buttress": 1.07,
        "Western spur": 0.89,
        "High saddle": 0.84,
        "East shoulder": 0.85,
        "Ochre ridge": 0.77,
    }.get(name, 0.64)
    snowline = threshold + 0.21 * ease((-z - 60) / 251)
    settling = ease((catch - snowline + 0.14) / 0.31)
    settling = smooth(settling, (1, 2)) * 0.55 + 0.45 * settling
    if name == "Far divide":
        # The far slopes carry an older drift. Bridge small depressions
        # once enough snow has gathered, without rounding the exposed ribs.
        mass = smooth(settling, (2, 4, 6))
        drift = ease((mass + 0.10 * np.tanh(hollow / 3) - 0.26) / 0.45)
        v = horizon - focal * z / y
        pad = ease((v - v.min(axis=0) - 6) / 18)
        depth = pad * drift
        # Compact snow tends to a common slope across small discontinuities
        # in the bed. Keep local peaks that stand proud of the drift.
        ridge = smooth(coords, (1, 2, 3, 5))
        gap = np.sum((ridge - coords) * n, axis=-1)
        sheltered = depth * ease((gap + 1.9) / 2.2)
        coords += (ridge - coords) * sheltered[..., None] * 0.88
        # Preserve drainage lines down the fall line. A blown-out rib
        # exposes the bed at the crest as well as between snowfields.
        if __package__:
            from .erosion import planar
        else:
            from erosion import planar
        contour = x + 0.21 * z + 5.8 * planar(x / 45, z / 36, 4402)
        grooves = planar(contour / 22, z / 86, 4407)
        tongue = np.tanh(5 * (grooves + 0.25 * planar(contour / 6, z / 17, 4408)))
        depth = depth * (5 * grooves + 1.6 * tongue)
        coords *= (1 - depth / y)[..., None]
        settling = ease((0.71 * drift + 0.29 * settling + 0.32 * tongue - 0.15) / 0.89)
        # A measured bare rib stays bare. Local shelter adjusts the
        # thickness on either side of the drifts in the aerial survey.
        retained = scour(coords, cover)
        settling = np.clip(0.65 * cover + 0.32 * retained + 0.19 * settling * cover, 0, 1)
    else:
        # Wind scours the top of the pass. Residual snow is wet with
        # meltwater and accumulates only below an overhanging lip.
        u, v = 960 + focal * x / y, horizon - focal * z / y
        col = np.clip(np.rint(u).astype(int), 0, 1919)
        top = np.full(1920, np.inf)
        np.minimum.at(top, col.ravel(), v.ravel())
        lee = ease((v - top[col] - 9) / 38)
        accumulation = ease((smooth(hollow, (4, 8)) + 0.29) / 1.4)
        settling *= lee * (0.39 + 0.54 * accumulation)
        if name == "Ochre ridge":
            # Retreat to the bottom of the warmer, shallow basin.
            settling *= ease((v - 904 - 0.16 * np.maximum(0, 1000 - u)) / 108)
    return settling.astype(np.float32)
