"""Trace runoff, sheltered shelves and the descent from the upper basin."""

import numpy as np

# The central survey is parameterized on a plane climbing at 3:4.
# Stay on its normal so the thick banks do not fold over the steeper rock.
OUT = np.array((0, -0.6, 0.8), dtype=np.float32)


def _ramp(x, start, end):
    a = np.clip((x - start) / (end - start), 0, 1)
    return a * a * (3 - 2 * a)


def _smooth(field, steps):
    # Along strike there are roughly two samples for each metre uphill.
    for s in steps:
        for axis, step in ((0, s), (1, s), (1, s)):
            i = np.arange(field.shape[axis])
            field = 0.5 * field + 0.25 * (
                field.take(i - step, axis, mode="clip")
                + field.take(i + step, axis, mode="clip")
            )
    return field


def _runoff(p, supply, catchment):
    """Route meltwater across actual facets, sharing discharge between downhill paths."""
    rows, cols = np.nonzero(catchment[1:-1, 1:-1] > 0.013)
    ii = (rows + 1) * supply.shape[1] + cols + 1
    pitch = supply.shape[1]
    neighbours = ii[:, None] + np.array(
        (-pitch, -1, 1, pitch, -pitch - 1, -pitch + 1, pitch - 1, pitch + 1)
    )
    indices = np.zeros(supply.size, dtype=np.int32)
    indices[ii] = np.arange(1, len(ii) + 1)
    dest = indices[neighbours].ravel()
    site = p.reshape(-1, 3)
    delta = site[ii, None] - site[neighbours]
    distance = np.maximum(np.linalg.norm(delta, axis=2), 0.15)
    downhill = np.maximum(0, delta[..., 2] / distance)
    flux = downhill**3 / distance
    flux /= np.maximum(flux.sum(axis=1, keepdims=True), 1e-5)
    # Drain only a finite apron. Lower outlets receive discharge from
    # both flanks of the same catchment, gradually lost to percolation.
    water = 0.28 + 0.72 * supply.ravel()[ii]
    flow = water
    for _ in range(22):
        out = np.bincount(
            dest, weights=(flux * flow[:, None]).ravel(), minlength=len(ii) + 1
        )
        flow = water + 0.93 * out[1:].astype(np.float32)
    field = np.zeros_like(supply)
    field.ravel()[ii] = np.log1p(flow)
    return field


def _upper_shelf(p):
    """The two limestone steps immediately above the release chute."""
    x, y, z = np.moveaxis(p, -1, 0)
    return (
        _ramp(x, 80, 84)
        * _ramp(x, 129, 123)
        * _ramp(y, 5141, 5148)
        * _ramp(z, 111, 114)
    )


def _chute(p):
    """The thawing ledges and their runout below the central face."""
    x, _, z = np.moveaxis(p, -1, 0)
    ledges = _ramp(x, 37, 49) * _ramp(x, 157, 143)
    return ledges * _ramp(z, -4, 12) * _ramp(z, 136, 130)


def _bed_sections(facets, normal, site):
    """Measure recesses across a set of bedding and joint directions."""
    row, col = site
    centre = facets[site]
    slope = normal[site]

    def chord(dr, dc):
        # Height under a line joining two points of the same bed. Use
        # true distances on each side since samples bunch near scarps.
        def offset(i, j):
            r = np.clip(row + i, 0, facets.shape[0] - 1)
            c = np.clip(col + j, 0, facets.shape[1] - 1)
            return facets[r, c] - centre

        a, b = offset(dr, dc), offset(-dr, -dc)
        left = np.linalg.norm(a, axis=1)
        right = np.linalg.norm(b, axis=1)
        t = left / np.maximum(0.1, left + right)
        return np.sum((a + (b - a) * t[:, None]) * slope, axis=1)

    return chord


def _joint_pockets(p, normal, wash, field, depth):
    """Part the upper banks along exposed ribs and the heels of the steps."""
    active = _upper_shelf(p) * _ramp(p[..., 2], 116, 119)
    row, col = site = np.nonzero((active > 0) & (field > 0))
    recess = _bed_sections(p, normal, site)
    # A rib can split a broad deposit even if the uphill wall is high.
    # The last runoff slots cut through the shallowest part of the bed.
    rib = 0.62 * recess(1, 4) + 0.38 * recess(2, 6)
    step = 0.61 * recess(3, -1) + 0.39 * recess(5, -2)
    seat = np.minimum(rib + 0.06, step + 0.04) - 0.18 * wash[site]
    field[site] += active[site] * np.minimum(0, seat - field[site])
    # A lone sample on an exposed rib melts through. Keep even a
    # one-sample-wide finger if it connects back along the joint.
    neighbours = sum(
        field[row + dr, col + dc] > 0 for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1))
    )
    field[row[neighbours == 0], col[neighbours == 0]] = -0.12
    cap = 0.54 + 1.24 * np.maximum(0, seat) + 0.32 * np.maximum(0, step)
    depth[site] += active[site] * np.minimum(0, cap - depth[site])


def _shelf_banks(p, bench, normal, correction, wash, field, depth, mass, purity):
    """Settle the overflow from three upper hollows on their lower steps."""
    # Survey northing, easting and half-width in metres along the
    # drainage lines. The western chute opens on a low bench. Farther
    # east the two steep outlets terminate at different rock breaks.
    channels = (
        (
            (5107, 68, 0),
            (5122, 71, 1.5),
            (5136, 72, 3.2),
            (5154, 76, 1.2),
            (5161, 78, 0),
        ),
        ((5118, 75, 0), (5127, 74, 1.1), (5139, 72, 1.8)),
        (
            (5127, 111, 0),
            (5141, 110, 2.1),
            (5156, 112, 1.4),
            (5173, 108, 3.6),
            (5188, 112, 0),
        ),
        (
            (5138, 207, 0),
            (5157, 204, 3.6),
            (5171, 201, 2.7),
            (5190, 200, 7.0),
            (5206, 205, 0),
        ),
    )
    x, y, z = bench.transpose(2, 0, 1)
    for line in channels:
        north, east, widths = np.asarray(line).T
        zone = (y >= north[0]) & (y <= north[-1]) & (z > 90) & (z < 132)
        zone &= (x > east.min() - widths.max()) & (x < east.max() + widths.max())
        site = np.nonzero(zone)
        across = np.abs(x[site] - np.interp(y[site], north, east))
        width = np.interp(y[site], north, widths)
        chord = _bed_sections(p, normal, site)
        recess = 0.6 * chord(0, 4) + 0.4 * chord(0, 7)
        # Projecting blocks divide the runout. Narrow shoulders can
        # catch a little crust, but an open scarp sheds the whole bank.
        floor = _ramp(normal[site][:, 2], 0.59, 0.88)
        hollow = np.clip(0.55 * recess + 0.68 * correction[site], -1, 0.75)
        load = 0.44 * (width - across) + hollow - 0.46 * (1 - floor)
        lip = np.minimum(load, 1.6 * (floor - 0.21))
        lip = np.minimum(lip, 0.58 * width - 0.28 * across)
        # The west fork crosses a convex riser between the two bowls.
        # Expose its projecting corners and leave a tongue in the joint.
        if east.max() < 80:
            notch = np.minimum(chord(4, -1) + 0.19, chord(1, 4) + 0.18)
            lip = np.minimum(lip, notch - 0.14 * wash[site])
        drift = _ramp(lip - field[site], 0, 0.44)
        field[site] = np.maximum(field[site], lip)
        cap = np.maximum(0.2, 0.47 + 0.72 * load + 0.28 * hollow)
        depth[site] += drift * (cap - depth[site])
        mass[site] = np.maximum(mass[site], _ramp(load, -0.4, 1.4) * floor)
        purity[site] += drift * (0.42 + 0.34 * floor - 0.29 * wash[site] - purity[site])


def _drift_beds(points):
    """The upper release chute and the lower limestone terraces east of it."""
    x, y, z = np.moveaxis(points, -1, 0)
    upper = _ramp(x, 99, 104) * _ramp(x, 126, 119)
    upper *= _ramp(z, 101, 106) * _ramp(z, 134, 129)
    lower = _ramp(x, 211, 220) * _ramp(x, 337, 330)
    lower *= _ramp(z, 49, 55) * _ramp(z, 97, 89) * _ramp(y, 5070, 5080)
    return upper + lower


def _pool_behind_lips(p, normal, correction, field, depth, coverage):
    """Bridge shallow steps and taper the flanks of the downhill fingers."""
    weight = _drift_beds(p)
    row, col = site = np.nonzero((weight > 0) & (coverage > 0.01))
    chord = _bed_sections(p, normal, site)
    trough = 0.64 * chord(1, 4) + 0.36 * chord(2, 7)
    rise = 0.60 * chord(3, -1) + 0.40 * chord(5, -2)
    hollow = _ramp(0.47 * trough + 0.53 * rise, -0.26, 0.86)
    # Ice stacks up against a lip on the valley side. Where a rib
    # divides the tongue, let its crest pierce the shallow runout.
    back = coverage[np.minimum(row + 3, len(field) - 1), col]
    front = coverage[np.maximum(row - 4, 0), col]
    toe = _ramp(back - front, 0.06, 0.70)
    margin = 1 - _ramp(coverage[site], 0.27, 0.79)
    step = _ramp(np.minimum(trough, rise) + 0.28 * correction[site], -0.06, -0.57)
    exposed = _ramp(p[site][:, 2], 117, 110)
    catch = _ramp(coverage[site], 0.12, 0.45) * (1 - step) * (1 - toe)
    field[site] += (
        weight[site]
        * exposed
        * (0.14 * catch * hollow - 0.072 * margin * toe - 0.19 * step)
    )
    depth[site] += weight[site] * (0.13 + 0.50 * hollow - 0.39 * margin * toe)


def _seepage(p, field, correction, wash):
    """Spread melt from the clipped bed along downhill facets for a few metres."""
    # Only flowing gullies stain the upper ledges. Most of the margin
    # drains into a joint without spreading over the face of the rock.
    seep = _ramp(wash, 0.14, 0.76) * _ramp(correction, -0.13, 0.19)
    wet = (field > 0) * _chute(p) * (1 - _upper_shelf(p) * (1 - seep))
    r, c = np.nonzero(wet > 0)
    if not len(r):
        return wet
    # A high corner dries first. Water spreads in a fissure but cannot
    # jump an abrupt drop or cross back over a local rise.
    strip = np.s_[max(0, r.min() - 6) : r.max() + 7, max(0, c.min() - 6) : c.max() + 7]
    bed = p[strip]
    film = wet[strip]
    hollow = _ramp(correction[strip], -0.24, 0.22)
    soak = 0.40 + 0.43 * hollow + 0.17 * wash[strip]
    edges = []
    for a, b in (
        (np.s_[:-1, :], np.s_[1:, :]),
        (np.s_[:, :-1], np.s_[:, 1:]),
        (np.s_[:-1, :-1], np.s_[1:, 1:]),
        (np.s_[:-1, 1:], np.s_[1:, :-1]),
    ):
        delta = bed[b] - bed[a]
        length = np.linalg.norm(delta, axis=2)
        for source, dest, fall in ((a, b, -delta[..., 2]), (b, a, delta[..., 2])):
            grade = _ramp(fall, -0.22, 0.24)
            loss = length * (0.53 - 0.37 * soak[dest]) + (1 - grade)
            edges.append((source, dest, loss))
    for _ in range(5):
        previous = film.copy()
        for source, dest, loss in edges:
            np.maximum(film[dest], previous[source] - loss, out=film[dest])
    return _ramp(wet, 0.04, 0.82)


def _banks(bench):
    """Height of the banks above a channel, measured on the inclined survey."""
    _, y, z = bench.transpose(2, 0, 1)
    h = 0.8 * z - 0.6 * (y - 4990)
    across = np.arange(h.shape[1])

    def section(k):
        left = h.take(across - k, axis=1, mode="clip") - h
        right = h.take(across + k, axis=1, mode="clip") - h
        # Wind scours the open side of a spur. A pair of enclosing walls
        # retains much more snow than a cut on one side of a slope.
        return 0.33 * (left + right) + 0.34 * np.minimum(left, right)

    return 0.42 * section(9) + 0.35 * section(18) + 0.23 * section(31)


def _gully(bench, field, mass, support, banks=None):
    """Find the best sheltered descent from the high basin on the east wall."""
    x, _, z = bench.transpose(2, 0, 1)
    if banks is None:
        banks = _banks(bench)
    shelter = _ramp(banks, -0.65, 1.54)
    cover = _smooth((field > 0).astype(np.float32), (2, 4))
    # Only release from the upper cold shelf. The low bench is the thaw
    # zone. Both regions are in survey metres, independent of the camera.
    basin = (field > 0.05) & (cover > 0.39) & (mass > 0.48) & (support > 0.5)
    basin &= (z > 110) & (z < 129) & (x > 0) & (x < 270)
    thaw = (z > 64) & (z < 73)
    if not basin.any() or not thaw.any():
        return None
    # Each step loses height along the smoothed bed. Snow moving through
    # a confined gully persists longer, while traverses, cliffs and
    # spilling into other snow beds dissipate the sliding layer.
    offsets = np.arange(-2, 3)
    across = np.arange(z.shape[1])[:, None] + offsets
    across = np.clip(across, 0, z.shape[1] - 1)
    prev = np.zeros(z.shape, np.int8)
    energy = np.where(basin, 8 * mass + 4 * shelter, -np.inf)
    capture = 0.78 * shelter - 0.17 - 1.35 * cover - 0.25 * (1 - support)
    top = np.nonzero(basin)[0].max()
    bottom = np.nonzero(thaw)[0].min()
    for r in range(top - 1, bottom - 1, -1):
        delta = bench[r + 1, across] - bench[r, :, None]
        run = np.maximum(np.linalg.norm(delta, axis=2), 0.1)
        grade = delta[..., 2] / run
        loss = (
            0.18 * (run - 0.8 + offsets**2)
            + 2.6 * np.maximum(0, 0.2 - grade)
            + 1.75 * np.maximum(0, grade - 0.79)
        )
        flux = energy[r + 1, across] + capture[r, :, None] + 0.8 * (grade - 0.5) - loss
        flux[grade <= 0] = -np.inf
        best = flux.max(axis=1)
        prev[r] = offsets[flux.argmax(axis=1)]
        energy[r] = np.maximum(energy[r], best)
    pools = np.where(thaw, energy, -np.inf)
    if pools.max() <= 0:
        return None
    row, col = np.unravel_index(pools.argmax(), pools.shape)
    trail = []
    while not basin[row, col]:
        trail.append((row, col))
        col += prev[row, col]
        row += 1
    trail.append((row, col))
    return np.array(trail[::-1]).T, shelter


def _tongue(bench, field, depth, mass, purity, support, correction, fracture, banks):
    """Spread the sliding layer and return its release point on the bench."""
    gully = _gully(bench, field, mass, support, banks)
    if gully is None:
        return
    (r, c), shelter = gully
    # Spread from the centreline to a diminishing cross-slope head.
    # A projecting rock resists lateral spread. A hollow on the same
    # bank holds a thicker deposit and can be bridged near the surface.
    x, y, z = bench.transpose(2, 0, 1)
    h = 0.8 * z - 0.6 * (y - 4990)
    strip = np.s_[r[-1] : r[0] + 1, max(0, c.min() - 28) : c.max() + 29]
    axis = (r[::-1], c[::-1])
    fall = z[axis][-1] - z[axis]
    age = (fall / fall[0])[:, None]
    across = np.abs(x[strip] - x[axis][:, None])
    bank = np.clip(h[strip] - h[axis][:, None], -1.35, 2.6)
    # The low toe thins before reaching the bench, while an overlapping
    # lift at the source lets the tongue blend into the older snowpack.
    taper = _ramp(fall[0] - fall, 0, 6)[:, None]
    feed = (_ramp(fall, -0.5, 2.8) * 0.55 + 0.45)[:, None]
    # Break the remnant where a scarp leaves no seat for the ice.
    seat = _smooth(support, (1, 2, 3))[strip]
    # The tongue leaves a succession of shallow beds. It accumulates
    # behind a step, then thins abruptly where the floor pitches down.
    # Read the local fall on both sides of the break in slope.
    slope = np.gradient(bench, axis=0)[strip]
    sine = slope[..., 2] / np.maximum(np.linalg.norm(slope, axis=2), 0.1)
    shelf = _ramp(sine, 0.72, 0.26)
    retention = _ramp(seat, 0.16, 0.76) * (0.26 + 0.74 * shelf)
    fill = (1.46 - 0.84 * age + 0.37 * shelter[strip]) * taper * feed * retention
    drag = 0.13 + 0.10 * age + 0.09 * (1 - support[strip]) + 0.06 * (1 - shelter[strip])
    lift = (
        fill
        - drag * across**1.19
        - 0.67 * bank * taper
        - 0.24 * fracture[strip]
        + 0.39 * np.minimum(0.1, correction[strip])
    )
    drift = np.maximum(0, lift + 0.86 * correction[strip])
    cold = np.clip(
        0.37
        + 0.39 * shelf
        + 0.10 * shelter[strip]
        - 0.23 * age
        - 0.23 * fracture[strip],
        0.18,
        0.90,
    )
    margin = np.minimum(lift - 0.28, drift - 0.17)
    margin = np.minimum(margin, 1.9 * (seat - 0.30))
    contribute = _ramp(margin - field[strip], 0, 0.37)
    field[strip] = np.maximum(field[strip], margin)
    # Leave some of the debris from the old bed in the sliding layer.
    purity[strip] += 0.79 * contribute * (cold - purity[strip])
    depth[strip] += contribute * (np.maximum(0.22, drift) - depth[strip])
    mass[strip] = np.maximum(mass[strip], np.minimum(1, 0.36 * drift))
    return bench[r[0], c[0]]


def _scour_basin(
    source, bench, facets, normal, aspect, stock, wash, correction, field, depth
):
    """Expose rock ribs in the release bowl and drain its scoured outlet."""
    east, north, elevation = source
    x, y, z = bench.transpose(2, 0, 1)
    # Trace the local scar in survey metres. Beyond the two shoulders
    # the neighbouring beds keep their undisturbed cover.
    reach = _ramp(np.abs(x - east), 24, 19) * _ramp(np.abs(y - north), 75, 53)
    reach *= _ramp(np.abs(z - elevation), 42, 34)
    site = np.nonzero(reach > 0)
    slope = normal[site]
    chord = _bed_sections(facets, normal, site)

    # Test across the chute and along the fall separately. A projecting
    # spur can divide a basin even if the stone behind it rises steeply.
    trough = 0.7 * chord(0, 5) + 0.3 * chord(0, 10)
    bend = 0.7 * chord(4, 0) + 0.3 * chord(8, 0)
    rise = z[site] - elevation
    toe = _ramp(rise, 11, -4)
    floor = 0.6 * aspect[site] + 0.4 * slope[:, 2]
    # Only low-angle shelves can hold the wet remnant below the scar.
    # Where runoff converges, open the throat down to bare stone.
    seat = np.minimum(trough + 0.074, bend + 0.16) - 0.12 * toe
    margin = np.minimum(seat, 4.7 * (floor - 0.83 - 0.12 * toe))
    stream = _ramp(wash[site], 0.33, 0.92) * _ramp(rise, 15, 5)
    margin -= 0.38 * stream * _ramp(floor, 0.99, 0.91)
    cap = 0.39 + 0.42 * stock[site] + 0.18 * np.minimum(trough, bend)
    cap += correction[site] - 0.19 * toe
    field[site] += reach[site] * np.minimum(0, margin - field[site])
    depth[site] += reach[site] * np.minimum(0, cap - depth[site])


def _bridge(field, depth):
    """A bank can cover small closed pockets as long as no rock breaks through."""
    wet = field > 0
    width = wet.shape[1]
    steps = (1, -1, width, -width)
    occupied = wet.ravel()
    margin = np.logical_or.reduce([np.roll(occupied, k) for k in steps])
    # Only inspect dry sites immediately surrounded by snow. Any path
    # into open rock, or larger exposures, disqualifies the whole pocket.
    rim = set(np.flatnonzero(margin & ~occupied).tolist())
    while rim:
        bowl = [rim.pop()]
        closed = True
        for i in bowl:
            for k in steps:
                j = i + k
                if j in rim:
                    rim.remove(j)
                    bowl.append(j)
                elif not (occupied[j] or margin[j]):
                    closed = False
        if closed and len(bowl) <= 12 and depth.flat[bowl].min() > 0.36:
            field.flat[bowl] = 0.07
