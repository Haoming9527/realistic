"""Drape a closed layer of old snow over the ledges of the Ochre ridge."""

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


def _clip(p, field, depth, mass, purity, rock, box, bank=None):
    """Clip the triangles at the melt line, sharing crossings on every edge."""
    wet = field > 0
    r, c = np.where(wet[:-1, :-1] | wet[:-1, 1:] | wet[1:, 1:] | wet[1:, :-1])
    width = wet.shape[1]
    if rock is None:
        a = (r * width + c).astype(np.int32)
        cells = a[:, None] + np.array((0, 1, width + 1, width), dtype=np.int32)
        triangles = cells[:, ((0, 1, 2), (0, 2, 3))].reshape(-1, 3)
    else:
        # The two possible diagonals of a warped survey quad may differ
        # by over half a metre. Anchor the thaw line to the actual split.
        row, col = box[0].start, box[1].start
        stride = rock.loops[3].vertex_index
        cells = (r + row) * (stride - 1) + c + col
        rock.calc_loop_triangles()
        table = rock.loop_triangles
        ids = (2 * cells[:, None] + np.arange(2)).ravel()
        corners = np.array([table[int(k)].vertices[:] for k in ids], dtype=np.int32)
        rr, cc = np.divmod(corners, stride)
        triangles = (rr - row) * width + cc - col
    source = p.reshape(-1, 3)
    # A doubled-back triangle cannot support a continuous drift. Dry its
    # three corners before clipping so even a small hole has a closed lip.
    a, b, c = source[triangles].transpose(1, 0, 2)
    projected = np.cross(b - a, c - a) @ OUT
    field = field.ravel()
    field[triangles[projected < 0.055]] = -0.31
    inside = field[triangles] > 0
    count = inside.sum(axis=1)
    full = triangles[count == 3]
    cut = (count == 1) | (count == 2)
    partial = triangles[cut]
    one = count[cut] == 1
    # Rotate cyclically to place the lone wet or dry corner first.
    pivot = np.argmax(inside[cut] == one[:, None], axis=1)
    order = (pivot[:, None] + np.arange(3)) % 3
    a, b, c = np.take_along_axis(partial, order, axis=1).T
    ends = np.concatenate((np.stack((a, b), axis=1), np.stack((a, c), axis=1)))
    edge, ids = np.unique(np.sort(ends, axis=1), axis=0, return_inverse=True)
    i, j = edge.T
    crossing = np.clip(field[i] / (field[i] - field[j]), 0.035, 0.965)

    keep = np.flatnonzero(field > 0)
    index = np.full(len(source), -1, dtype=np.int32)
    index[keep] = np.arange(len(keep))
    a, b, c = index[a], index[b], index[c]
    ab, ac = ids.reshape(2, -1).astype(np.int32) + len(keep)
    faces = np.concatenate(
        (
            index[full],
            np.stack((a, ab, ac), axis=1)[one],
            np.stack((ab, b, c), axis=1)[~one],
            np.stack((ab, c, ac), axis=1)[~one],
        )
    )
    # Directed edges follow the winding of the upper surface.
    rim = np.stack((np.where(one, ab, ac), np.where(one, ac, ab)), axis=1)
    if bank is None:
        bank = np.zeros_like(depth)
    attributes = np.column_stack(
        (source, depth.ravel(), mass.ravel(), purity.ravel(), bank.ravel())
    )
    lip = attributes[i] + (attributes[j] - attributes[i]) * crossing[:, None]
    # When two lips nearly meet around a stone, each must leave room for
    # the other. Confine each turn to its own side of the cut survey edge.
    span = np.linalg.norm(np.cross(source[i] - source[j], OUT), axis=1)
    clearance = 0.29 * np.minimum(crossing, 1 - crossing) * span
    return np.vstack((attributes[keep], lip)), faces, rim, len(keep), clearance


def _supported_patches(samples, faces, rim, first, clearance, field):
    """Melt isolated remnants without a low-angle seat at their foot."""
    # Follow the clipped triangles, including the actual diagonal of
    # each survey cell. Two close drifts cannot support one another
    # across an exposed rib.
    group = np.arange(len(samples), dtype=np.int32)
    while True:
        previous = group.copy()
        lowest = group[faces].min(axis=1)
        for vertex in faces.T:
            np.minimum.at(group, vertex, lowest)
        group = group[group]
        if np.array_equal(previous, group):
            break

    # Measure the stone underneath the ice. A flat triangle high on a
    # steep strip does not catch the snow sliding off its lower end.
    a, b, c = samples[faces, :3].transpose(1, 0, 2)
    normal = np.cross(b - a, c - a)
    area = 0.5 * np.linalg.norm(normal, axis=1)
    level = (a[:, 2] + b[:, 2] + c[:, 2]) / 3
    patch = group[faces[:, 0]]
    bottom = np.full(len(group), np.inf)
    top = np.full(len(group), -np.inf)
    np.minimum.at(bottom, patch, level)
    np.maximum.at(top, patch, level)
    foot = level - bottom[patch] < np.clip(0.25 * (top[patch] - bottom[patch]), 0.65, 2)
    seat = normal[:, 2] >= 2 * area * 0.88

    def surface(weight):
        return np.bincount(patch, area * weight, minlength=len(group))

    # For small isolated patches require at least a survey cell of
    # rock gentler than 28 degrees and support across part of the toe.
    # Extensive banks bridge local breaks in slope.
    total = surface(1)
    rests = surface(seat & foot) >= np.maximum(0.4, 0.10 * surface(foot))
    supported = (total >= 100) | (rests & (surface(seat) >= 0.10 * total))
    # On the high, windward terraces an isolated ledge needs a supply
    # from the bowl above to last through the thaw.
    x, _, z = samples[faces[:, 0], :3].T
    terrace = (x > 53) & (x < 236) & (z > 96)
    supply = surface(samples[faces, 4].mean(axis=1))
    exposed = surface(terrace) > 0.5 * total
    supported &= ~exposed | (total >= 100) | ((total > 35) & (supply > 0.57 * total))
    keep = supported[group]
    if not keep.any():
        return None
    if keep.all():
        return samples, faces, rim, first, clearance

    # Drop entire components so the original triangulation, winding
    # and rock attachments of every surviving bank remain unchanged.
    field.flat[np.flatnonzero(field > 0)[~keep[:first]]] = -0.31
    ids = np.cumsum(keep, dtype=np.int32) - 1
    return (
        samples[keep],
        ids[faces[keep[faces[:, 0]]]],
        ids[rim[keep[rim[:, 0]]]],
        np.count_nonzero(keep[:first]),
        clearance[keep[first:]],
    )


def _weathering(ground, field, normal, top, clean):
    """Estimate the exposed ice and dust from the horizon over the snow."""
    row, col = np.nonzero(field > 0)
    slope = normal[row, col]
    open_sky = np.zeros(len(top), np.float32)
    contact = np.zeros_like(open_sky)
    headwall = np.zeros_like(open_sky)
    # Sample the actual stone, including the breaks in the bench above
    # each drift. Distance is measured from the raised cap, so projecting
    # blocks can screen a hollow while leaving the exposed lip clear.
    for angle in np.arange(16) * (np.pi / 8):
        east, up = np.cos(angle), np.sin(angle)
        high = np.zeros_like(open_sky)
        near = np.zeros_like(open_sky)
        for radius in (1.1, 2.2, 3.7, 5.6, 8, 12, 18, 26, 39, 54):
            r = np.clip(row + round(up * radius / 0.88), 0, len(ground) - 1)
            c = np.clip(col + round(east * radius / 0.58), 0, ground.shape[1] - 1)
            delta = ground[r, c] - top
            distance = np.maximum(np.linalg.norm(delta, axis=1), 0.01)
            sine = np.sum(delta * slope, axis=1) / distance
            high = np.maximum(high, sine * _ramp(distance, 72, 35))
            near = np.maximum(near, sine * _ramp(distance, 8, 2))
        # The brightest part of the diffuse sky is above the eastern wall.
        open_sky += (1 - high) * (1 + 0.46 * east + 0.35 * up)
        contact += near
        # A narrow overhang screens light well before it fills the
        # hemisphere. Weight the uphill part of the local horizon.
        headwall += max(0, up) ** 2 * np.maximum(near, 0.56 * high)
    # Dirt from the nearest walls collects along their sheltered margins.
    # High ledges keep a lighter scattering crust above the thaw zone.
    exposure = _ramp(open_sky / 16, 0.50, 0.96)
    grit = _ramp(contact / 16, 0.003, 0.12)
    recess = _ramp(headwall / 4, 0.11, 0.42)
    frost = _ramp(top[:, 2], 40, 110)
    # Look through the actual snow bed towards the valley. A bare
    # downhill step exposes the crest of the drift to the sky. The
    # recess behind it gathers wash from the rock and stays dull.
    cover = _smooth((field > 0).astype(np.float32), (1, 2))
    rear = cover[np.minimum(row + 3, len(field) - 1), col]
    front = cover[np.maximum(row - 4, 0), col]
    lip = _ramp(rear - front, -0.02, 0.78) * _ramp(open_sky / 16, 0.40, 0.76)
    heel = _ramp(front - rear, 0.05, 0.81)
    crust = clean * (0.31 + (0.52 + 0.23 * frost) * exposure)
    crust *= (1 - 0.51 * grit) * (1 - 0.48 * recess) * (1 - 0.64 * heel)
    return crust + (1 - crust) * 0.79 * lip * (1 - 0.82 * grit)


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


def _shell(samples, faces, rim, first, clearance, terrain=None):
    """Roll over the top, expose the melt rim, then close below the rock."""
    bed, cap, mass, purity = samples[:, :3], samples[:, 3], samples[:, 4], samples[:, 5]
    n = len(bed)
    # Grow the drift inwards from the exposed perimeter. Snow banks up
    # quickly against an uphill wall but runs out gradually on a lip.
    # Include edges around every protruding island of bedrock.
    a, b = faces.ravel(), np.roll(faces, -1, axis=1).ravel()
    length = np.linalg.norm(bed[a] - bed[b], axis=1)
    rise = 0.28 * (bed[b, 2] - bed[a, 2]) + 0.32 * (bed[b, 1] - bed[a, 1])
    to_a, to_b = length + rise, length - rise
    distance = np.full(n, 8.0, dtype=np.float32)
    distance[first:] = 0
    for _ in range(12):
        np.minimum.at(distance, a, distance[b] + to_a)
        np.minimum.at(distance, b, distance[a] + to_b)
    # Turn the outer skin slightly over its support and back into the rock.
    # The small overhang shades its own foot in grazing sky light.
    a, b = rim.T
    edge = bed[b] - bed[a]
    outward = np.cross(edge, OUT)
    width = np.linalg.norm(outward, axis=1)
    outward /= np.maximum(width[:, None], 1e-5)
    side = np.zeros_like(bed)
    radius = np.full(n, 0.13, dtype=np.float32)
    radius[first:] = np.minimum(radius[first:], clearance)
    for ends in (a, b):
        np.add.at(side, ends, outward)
        np.minimum.at(radius, ends, 0.19 * width)
    side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-5)
    # Keep a thicker bank at the upper edge. Meltwater undercuts the
    # thin lower edge and exposes a darker face below.
    uphill = 0.8 * side[:, 1] + 0.6 * side[:, 2]
    shelf = _upper_shelf(bed)
    lip = np.minimum(cap, 0.15 + 0.15 * mass + 0.083 * purity + 0.13 * uphill)
    lip += shelf * (np.minimum(cap, 0.09 + 0.59 * _ramp(uphill, -0.74, 0.95)) - lip)
    # A broken face of compacted snow stands above the melt seam where
    # there is a bank behind it. Blend back into the ordinary upper skin.
    bank = samples[:, 6] * _ramp(uphill, 0.51, -0.21)
    cap = cap + 0.48 * bank
    lip += 0.72 * bank
    # The uphill skin dies into the wall. At the lower edge a short,
    # steep face casts a shadow on the underlying stone. Let the crest
    # of this face round into the bank within the first metre.
    drift = _drift_beds(bed)
    front = _ramp(uphill, 0.05, -0.74)
    rear = _ramp(uphill, 0.16, 0.82)
    load = _ramp(cap, 0.35, 1.45)
    lip += drift * (front * (0.13 + 0.36 * load) - 0.88 * rear * lip)
    lip += drift * _ramp(distance, 0, 0.94) * (0.22 + 0.18 * load)
    face = lip + distance * (0.26 + 0.37 * purity)
    height = (
        np.minimum(face, cap) - 0.07 * np.maximum(0, 1 - np.abs(face - cap) / 0.28) ** 2
    )
    top = bed + height[:, None] * OUT
    base = bed - 0.31 * OUT
    side *= radius[:, None]
    turn = (top + side - 0.42 * lip[:, None] * OUT)[first:]
    points = np.concatenate((top, base, turn))
    ra, rb = a + 2 * n - first, b + 2 * n - first
    pieces = np.concatenate(
        (
            faces,
            np.stack((b, a, ra), axis=1),
            np.stack((b, ra, rb), axis=1),
            np.stack((rb, ra, a + n), axis=1),
            np.stack((rb, a + n, b + n), axis=1),
            faces[:, ::-1] + n,
        )
    )
    # Melt concentrates debris on the thin toe. The dirt reaches farther
    # into the ice on a shallow bank than on a deep, sheltered drift.
    # The high shelf keeps a brittle crust up to the broken edge.
    # Confine the exposed dirty ice there to a narrow seam.
    frozen = _ramp(bed[:, 2], 109, 122)
    edge = _ramp(distance, -0.15, (2.35 - 0.72 * mass) * (1 - 0.69 * frozen))
    clean = (1 - (0.88 - 0.26 * frozen) * (1 - edge)) * purity
    clean[first:] += 0.22 * _ramp(-uphill[first:], 0.15, 0.82)
    if terrain is not None:
        clean[:first] = _weathering(*terrain, top[:first], clean[:first])
    # Dust washed down the headwall settles into the thin ice at the
    # contact. It continues over the exposed melt face below the crust.
    crust = _ramp(distance, 0, 1.18 + 0.93 * (1 - purity))
    crust *= _ramp(height, 0.12, 0.84)
    cleft = _ramp(bed[:, 0], 97, 92)
    clean *= 1 - shelf * (0.40 - (0.36 - 0.12 * cleft) * crust)
    # Washed grit reaches farther into narrow remnants and a thin crust.
    # Keep the high, clean crowns while breaking up the blue-white toe.
    thaw = _ramp(height, 0.94, 0.16)
    stain = _ramp(distance, 0.92 + 1.24 * thaw, 0)
    clean *= 1 - _chute(bed) * (1 - 0.83 * shelf) * (0.43 + 0.22 * thaw) * stain
    # Dust on windward shelves stays in the thin crust while the
    # deeper accumulation behind a rib still scatters diffuse light.
    high = _ramp(bed[:, 0], 158, 174) * _ramp(bed[:, 0], 241, 232)
    high *= _ramp(bed[:, 2], 91, 106)
    clean *= 1 - high * (0.76 - 0.57 * _ramp(height, 0.32, 1.76))
    # The lower western pocket takes more wash from the bare face.
    west = _ramp(bed[:, 0], 64, 68) * _ramp(bed[:, 0], 81, 77)
    west *= _ramp(bed[:, 2], 93, 103) * _ramp(bed[:, 2], 125, 118)
    clean *= 1 - west * (0.61 - 0.31 * _ramp(height, 0.5, 1.5))
    clean *= 1 - drift * (0.018 + 0.022 * shelf)
    tint = np.concatenate((clean, np.zeros(n, np.float32), 0.42 * clean[first:]))
    return points, pieces, tint, len(faces) + 2 * len(a)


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


def drape(p, snow, rock=None, outcrops=None, contact=None, ledges=None):
    """Return vertices, triangles, snow purity and the smooth face count."""
    x, y, z = np.moveaxis(p, -1, 0)
    u, v = 960 + 7160 * x / y, 956 - 7160 * z / y
    # Match face.wall's registered exposed diagonal, with clearance for
    # the physical height of the snow. The entire upper divide stays dry.
    rib = 490 + 1.33 * (
        np.interp(
            623 + (u - 960) / 1.33,
            (200, 360, 405, 505, 605, 665, 710, 725, 750, 815, 960),
            (920, 871, 855, 840, 812, 790, 765, 752, 720, 730, 792),
        ).astype(np.float32)
        - 608
    )
    zone = _ramp(u, 385, 541) * _ramp(u, 1590, 1450) * _ramp(z, -80, -29)
    zone *= _ramp(v - np.maximum(rib, v.min(axis=0)), 26, 39)
    seed = snow * zone
    r, c = np.nonzero(seed > 0.13)
    if not len(r):
        return None
    box = np.s_[
        max(0, r.min() - 18) : r.max() + 19, max(0, c.min() - 25) : c.max() + 26
    ]
    p, seed = p[box], seed[box]
    # Fit a local tangent to the broad bench. Sample that plane above
    # the actual surface, allowing the snow to bridge smaller hollows.
    bench = _smooth(p, (1, 2, 2))
    normal = np.cross(np.gradient(bench, axis=1), np.gradient(bench, axis=0))
    normal /= np.maximum(np.linalg.norm(normal, axis=2, keepdims=True), 1e-5)
    outward = normal @ OUT
    correction = np.sum((bench - p) * normal, axis=2) / np.maximum(outward, 0.43)
    shelter = np.sum((_smooth(bench, (3, 5)) - bench) * normal, axis=2)
    supported = _ramp(normal[..., 2], 0.44, 0.73) * _ramp(outward, 0.47, 0.82)
    local = _smooth(seed, (1, 1))
    broad = _smooth(local, (2, 3))
    facets = _smooth(p, (1,))
    fine = np.cross(np.gradient(facets, axis=1), np.gradient(facets, axis=0))
    fine /= np.maximum(np.linalg.norm(fine, axis=2, keepdims=True), 1e-5)
    flow = _runoff(facets, local, broad)
    edge = np.linalg.norm(fine - normal, axis=2)
    aspect = fine[..., 2]
    reach = _smooth(flow, (1,))
    # Local slope breaks retain the polygonal outline of the measured
    # stone. Proud corners emerge through the firn first. Concentrated
    # runoff separates tongues on either side of a rock rib.
    runoff = 0.45 * flow + 0.55 * reach
    wash = _ramp(runoff, 2.03, 3.31)
    plate = _ramp(aspect, 0.67, 0.98)
    fracture = _ramp(edge, 0.06, 0.37)
    exposure = (
        -0.67 * correction
        - 0.33 * shelter
        + 0.39 * edge
        + 0.74 * np.maximum(0, 0.81 - aspect)
    )
    fan = _ramp(reach, 1.29, 2.54) * plate
    # A pocket of old snow can feed the bench below through a narrow
    # gully. Trace the supply uphill for about 18 metres. Exclude snow
    # behind a rise and stop the runout where the banks open out.
    banks = _banks(bench)
    notch = _ramp(banks, -1.53, 2.84)
    row = np.arange(len(bench))
    donor = _smooth(broad * notch, (1, 2, 3))
    altitude = bench[..., 2]
    incoming = np.zeros_like(donor)
    trough = 0.53 * notch
    for steps, weight in ((5, 0.26), (13, 0.14), (22, 0.07)):
        above = np.minimum(row + steps, len(bench) - 1)
        fall = altitude[above] - altitude
        incoming += weight * donor[above] * _ramp(fall, 0, 0.24 * steps)
        trough += weight * notch[above]
    runout = np.maximum(0, incoming - 0.47 * donor) * trough

    # Settle against steep uphill faces. A shallow bench exposed on
    # either side melts through first, even under a large local supply.
    lee = _ramp(shelter, -0.6, 1.12)
    pocket = 0.68 * trough + 0.32 * lee
    store = _smooth(broad, (3, 5, 7))
    stock = 0.48 * broad + 0.25 * local + 0.27 * store + runout
    mass = np.clip(0.78 * stock + 0.17 * pocket + 0.12 * fan - 0.16 * wash, 0, 1)
    cold = _ramp(p[..., 2], -42, 86)
    fill = 2.16 * stock + 1.32 * pocket + 0.45 * fan + 0.58 * cold
    thaw = 2.56 + 0.63 * (1 - supported) + 0.28 * wash
    head = fill - thaw
    # Fit an upper surface first, then let the rock pierce it. Conserve
    # the full relief of each point relative to the smooth local plane.
    field = _smooth(head, (1, 2)) + 0.68 * correction + 0.26 * shelter
    field = np.minimum(field, 2.4 * (stock - 0.16))
    field = np.minimum(field, 1.3 * (supported - 0.22))
    depth = 0.65 + 0.86 * _smooth(head, (2, 3)) + 0.29 * shelter + correction
    # Meltwater gathers grit in the lower branches. Keep the deposits
    # on the old stream beds darker than clean ice on the raised banks.
    grit = wash * (0.36 + 0.12 * (1 - cold)) + 0.24 * runout
    purity = np.clip(
        0.56
        + 0.2 * mass
        + 0.17 * plate
        + 0.09 * pocket
        - grit
        - 0.18 * fracture
        - 0.15 * _ramp(exposure, -0.19, 0.34),
        0.19,
        0.95,
    )
    source = _tongue(
        bench, field, depth, mass, purity, supported, correction, fracture, banks
    )
    # Resolve the metre-scale stone steps inside a broad, snow-bearing
    # bench. Even a full basin loses snow on projecting ribs and the
    # steep faces below them. A deep pocket can bury a small break.
    incline = _ramp(0.63 * aspect + 0.37 * normal[..., 2], 0.86, 0.56)
    proud = _ramp(-correction - 0.26 * shelter, 0.03, 0.48)
    scour = 0.72 * incline + 0.40 * proud + 0.14 * fracture
    field = np.minimum(field, 0.48 + 0.29 * mass - scour)
    field -= 0.18 * scour
    depth -= _smooth(0.52 * scour + 0.19 * wash, (1,))
    purity *= 1 - 0.52 * incline
    if source is not None:
        _scour_basin(
            source, bench, facets, normal, aspect, stock, wash, correction, field, depth
        )
        # On the west step the rock pitches into the cleft below the
        # shelf. Keep the drift on its wider floor, just above the break.
        site = np.nonzero(_upper_shelf(p) > 0)
        shelf = _upper_shelf(p[site])
        east, _, level = p[site].T
        west = _ramp(east, 97, 92)
        drop = _ramp(level, 122, 117)
        floor = _ramp(aspect[site], 0.76, 0.91)
        field[site] += shelf * west * (0.14 * floor - 0.94 * drop)
        # Rebuild the drift from its bed, banking up into the sheltered
        # step. The convex lip at the front keeps only the last thin ice.
        cover = _smooth((field > 0).astype(np.float32), (1, 2))
        downhill = cover[np.maximum(site[0] - 4, 0), site[1]]
        lee = _ramp(shelter[site], -0.14, 0.76)
        bank = (0.47 + 0.59 * lee + 0.22 * west) * _ramp(downhill, 0.04, 0.73)
        depth[site] += shelf * (bank - 0.21 * (1 - downhill))
        purity[site] *= 1 - 0.32 * shelf * lee * downhill
    field = np.minimum(field, depth - 0.13)
    field = np.minimum(field, zone[box] - 0.52)
    # Isolated flecks thaw faster than the interior of a drift.
    coverage = _smooth((field > 0).astype(np.float32), (1, 2))
    field = np.minimum(field, 1.4 * (coverage - 0.27))
    field[:2] = field[-2:] = -1
    field[:, :2] = field[:, -2:] = -1
    _bridge(field, depth)
    if source is not None:
        _joint_pockets(p, normal, wash, field, depth)
        _shelf_banks(p, bench, normal, correction, wash, field, depth, mass, purity)
        field = np.minimum(field, zone[box] - 0.52)
    if not np.any(field > 0):
        return None
    # On the three steps above the chute, trace cover a few metres uphill
    # from each break. Thin the ice where a rib projects through the bed.
    east, _, level = np.moveaxis(p, -1, 0)
    floor = 113 + 8 * _ramp(east, 85, 97)
    steps = _ramp(east, 77, 80) * _ramp(east, 119, 116)
    steps *= _ramp(level - floor, 0, 2.2)
    coverage = _smooth((field > 0).astype(np.float32), (1, 2))
    _pool_behind_lips(p, normal, correction, field, depth, coverage)
    bank = np.zeros_like(field)
    r, c = site = np.nonzero(steps > 0)
    rear = coverage[np.minimum(r + 3, len(field) - 1), c]
    front = coverage[np.maximum(r - 3, 0), c]
    hold = _ramp(rear - 0.62 * front, 0.10, 0.69)
    seat = _ramp(correction[site] + 0.26 * shelter[site], -0.39, 0.13)
    bank[site] = steps[site] * hold * seat
    clipped = _clip(p, field, np.clip(depth, 0.18, 4.87), mass, purity, rock, box, bank)
    clipped = _supported_patches(*clipped, field)
    if clipped is None:
        return None
    if ledges is not None:
        inside = clipped[0][: clipped[3], :3]
        ledges.extend(inside[_drift_beds(inside) > 0.25])
    if contact is not None:
        contact[box] = _seepage(p, field, correction, wash)
    if outcrops is not None and source is not None:
        # The cut vertices lie on the actual bedrock triangles. Use
        # them as attachment points on the shoulders of the upper bowl.
        rim = clipped[0][clipped[3] :, :3]
        x, y, z = (rim - source).T
        shoulder = (x > -30) & (x < 15) & (y > 12) & (y < 55) & (z > 9)
        shoulder |= (_upper_shelf(rim) > 0.95) & (z > 7.5)
        east, _, level = rim.T
        shoulder |= (east > 62) & (east < 79) & (level > 99) & (level < 121)
        shoulder |= (east > 193) & (east < 211) & (level > 104) & (level < 126)
        outcrops.extend(rim[shoulder])
    return _shell(*clipped, terrain=(p, field, normal))


def _rim_stone(scene, rock, anchors, ledges):
    """Embed jointed ends of the limestone bed through the frozen rim."""
    import bpy
    from mathutils.bvhtree import BVHTree

    if __package__:
        from . import blocks
    else:
        import blocks

    rng = np.random.default_rng(418)
    vertices, faces, joints, placed = [], [], [], []
    occupied = []

    def fits(stone, triangles):
        # A narrow exposed rib can now carry ice on both flanks.
        # Retain a single outcrop where two joint ends would collide.
        tree = BVHTree.FromPolygons(
            stone.tolist(), triangles.tolist(), all_triangles=True
        )
        if tree.overlap(tree) or any(tree.overlap(other) for other in occupied):
            return False
        occupied.append(tree)
        return True

    count = 0
    # At the drop expose the long ends of the supporting limestone bed.
    # Follow the lowest ice in each joint interval. The slab extends
    # out of the wall below the snow, with its inner end buried in stone.
    ledge = np.asarray(anchors).reshape(-1, 3)
    ledge = ledge[_upper_shelf(ledge) > 0.95]
    for start, end in ((84, 87), (87, 91), (91, 95), (97, 102), (104, 108), (114, 119)):
        toe = ledge[(ledge[:, 0] >= start) & (ledge[:, 0] < end)]
        if not len(toe):
            continue
        anchor = toe[toe[:, 2].argmin()]
        radius = 0.76 * (end - start)
        along = np.array((radius, 0.21 * radius, 0.08 * radius))
        across = np.array((-0.45, 2.45, 0.64))
        rise = np.array((0, -0.34, rng.uniform(0.87, 1.24)))
        slab, triangles = blocks.weather(rng, 5.5 * radius)
        stone = anchor + (0, -0.78, -0.56) + slab @ (along, across, rise)
        if not fits(stone, triangles):
            continue
        vertices.append(stone)
        faces.append(triangles + count)
        joints.extend([rng.uniform(0.24, 0.68)] * len(stone))
        count += len(stone)
        placed.append((anchor, 0.75 * radius))
    # The long axes follow the local dip of the limestone. Leave runs
    # of intact crust between the groups of exposed ends.
    for p in rng.permutation(anchors):
        if rng.random() > 0.26:
            continue
        radius = 0.44 + 1.42 * rng.random() ** 2
        if any(np.linalg.norm(p - q) < radius + r for q, r in placed):
            continue
        angle = rng.normal(0.25, 0.24)
        along = np.array((np.cos(angle), 0.8 * np.sin(angle), 0.6 * np.sin(angle)))
        width = radius * rng.uniform(0.45, 0.83)
        height = radius * rng.uniform(0.62, 0.97)
        slab, triangles = blocks.weather(rng, 5.5 * radius)
        slab[:, 2] += 0.28
        stone = p + slab @ (along * radius, np.cross(OUT, along) * width, OUT * height)
        if not fits(stone, triangles):
            continue
        vertices.append(stone)
        faces.append(triangles + count)
        count += len(stone)
        joints.extend([rng.uniform(0.17, 0.78)] * len(stone))
        placed.append((p, radius))
    # Ends of the inclined beds cross the runout. Snap each to an
    # actual vertex beneath the ice, keeping its root inside the rock.
    ledges = np.asarray(ledges).reshape(-1, 3)
    for x, y, z, run, dip, width, height in (
        (111.8, 5159, 118, 3.2, -0.31, 1.12, 1.54),
        (110.9, 5136, 107, 1.7, 0.26, 0.88, 1.25),
        (222.3, 5102, 74, 2.5, -0.20, 1.18, 1.65),
        (275.2, 5141, 79, 3.6, 0.31, 1.28, 1.92),
        (283.4, 5132, 77, 2.0, 0.18, 1.02, 1.47),
        (313.0, 5121, 76, 2.2, -0.34, 1.17, 1.44),
    ):
        distance = np.linalg.norm(ledges - (x, y, z), axis=1)
        if not len(distance) or distance.min() > 3:
            continue
        base = ledges[distance.argmin()]
        along = np.array((1, 0.24, dip))
        slab, triangles = blocks.weather(rng, 5.5 * run)
        slab[:, 2] += 0.19
        stone = base + slab @ (along * run, np.cross(OUT, along) * width, OUT * height)
        if not fits(stone, triangles):
            continue
        vertices.append(stone)
        faces.append(triangles + count)
        count += len(stone)
        joints.extend([rng.uniform(0.22, 0.53)] * len(stone))
        anchors.append(base)
    if not vertices:
        return
    name = rock.name + " · Frost-shattered limestone"
    mesh = bpy.data.meshes.new(name)
    blocks.populate(mesh, vertices, faces)
    grain = mesh.attributes.new("Bed joints", "FLOAT", "POINT")
    grain.data.foreach_set("value", np.asarray(joints, np.float32))
    # The embedded slabs touch the same wet seam. Keep their outer,
    # projecting ends dry, with the stain trailing below the contact.
    rim = np.asarray(anchors)
    moisture = []
    for stone in vertices:
        near = (rim[:, 0] > stone[:, 0].min() - 2.4) & (
            rim[:, 0] < stone[:, 0].max() + 2.4
        )
        delta = stone[:, None] - rim[near]
        delta[..., 2] *= np.where(delta[..., 2] > 0, 2.8, 0.62)
        closest = np.argmin(np.sum(delta * delta, axis=2), axis=1)
        offset = delta[np.arange(len(stone)), closest]
        distance = np.linalg.norm(offset, axis=1)
        below = _ramp(offset[:, 2], 0.0, -0.5)
        moisture.append(_ramp(distance, 1.36, 0.21) * below)
    seep = mesh.attributes.new("contact", "FLOAT", "POINT")
    seep.data.foreach_set("value", np.concatenate(moisture).astype(np.float32))
    mesh.materials.append(rock.data.materials[0])
    obj = scene.objects.get(name)
    if obj is None:
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
    else:
        old = obj.data
        obj.data = mesh
        if not old.users:
            bpy.data.meshes.remove(old)
        mesh.name = name
    obj.matrix_world = rock.matrix_world.copy()


def _material(rock):
    """Retain the same atmospheric path as the rock, replacing its surface."""
    mat = rock.copy()
    mat.name = "Firn · Ochre ridge"
    tree = mat.node_tree
    output = next(
        n for n in tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output
    )
    target = output.inputs["Surface"]
    final = target.links[0].from_node
    if (
        final.type == "MIX_SHADER"
        and final.inputs[2].links[0].from_node.type == "EMISSION"
    ):
        target = final.inputs[1]

    def add(kind, x, y):
        node = tree.nodes.new("ShaderNode" + kind)
        node.location = (target.node.location.x + x, y)
        return node

    # Steep, washed ice darkens and becomes less diffuse. Sheltered
    # upper faces retain a pale scattering layer over the older firn.
    purity = add("Attribute", -1980, 1380)
    purity.attribute_name = "Clean snow"
    normal = add("SeparateXYZ", -2230, 1050)
    geometry = next((n for n in tree.nodes if n.type == "NEW_GEOMETRY"), None)
    if geometry is None:
        geometry = add("NewGeometry", -2490, 1050)
    tree.links.new(geometry.outputs["Normal"], normal.inputs["Vector"])

    def remap(socket, x, y, limits):
        node = add("MapRange", x, y)
        for index, value in enumerate(limits, 1):
            node.inputs[index].default_value = value
        tree.links.new(socket, node.inputs["Value"])
        return node.outputs[0]

    def multiply(left, right, x, y):
        node = add("Math", x, y)
        node.operation = "MULTIPLY"
        node.use_clamp = True
        tree.links.new(left, node.inputs[0])
        tree.links.new(right, node.inputs[1])
        return node.outputs[0]

    grade = remap(normal.outputs["Z"], -1980, 1050, (0.32, 0.91, 0.46, 1.0))
    crust = multiply(purity.outputs["Fac"], grade, -1720, 1260)
    # The horizon sampling above sees the continuous wall. Test the
    # actual Cycles geometry as well for the loose blocks and undercuts
    # that interrupt the first few metres of light above a low shelf.
    occlusion = add("AmbientOcclusion", -1980, 1850)
    occlusion.inputs["Distance"].default_value = 6.2
    occlusion.samples = 12
    daylight = remap(occlusion.outputs["AO"], -1720, 1850, (0.48, 1, 0.15, 1))
    exposed = multiply(crust, daylight, -1470, 1370)
    # The last melt exposes oblique bands of dust in the snow. Sample
    # along the beds in metres so they continue across separate drifts.
    beds = add("Mapping", -1980, 700)
    beds.inputs["Rotation"].default_value = (0.05, 0.17, -0.16)
    beds.inputs["Scale"].default_value = (0.53, 0.94, 2.10)
    tree.links.new(geometry.outputs["Position"], beds.inputs["Vector"])
    grains = add("TexNoise", -1720, 890)
    tree.links.new(beds.outputs["Vector"], grains.inputs["Vector"])
    grains.inputs["Scale"].default_value = 0.21
    grains.inputs["Detail"].default_value = 2.7
    grains.inputs["Roughness"].default_value = 0.58
    flecks = remap(grains.outputs["Fac"], -1470, 890, (0.31, 0.66, 0.50, 1.42))
    mottled = multiply(exposed, flecks, -1220, 1240)
    fraction = add("Math", -960, 1180)
    fraction.operation = "POWER"
    fraction.inputs[1].default_value = 0.81
    tree.links.new(mottled, fraction.inputs[0])
    colour = add("MixRGB", -640, 1190)
    colour.inputs[1].default_value = (0.076, 0.065, 0.054, 1)
    colour.inputs[2].default_value = (0.862, 0.899, 0.921, 1)
    tree.links.new(fraction.outputs[0], colour.inputs[0])
    rough = add("MapRange", -640, 814)
    rough.inputs["To Min"].default_value = 0.42
    rough.inputs["To Max"].default_value = 0.84
    tree.links.new(fraction.outputs[0], rough.inputs["Value"])
    surface = add("BsdfPrincipled", -360, 1200)
    tree.links.new(colour.outputs[0], surface.inputs["Base Color"])
    tree.links.new(rough.outputs[0], surface.inputs["Roughness"])
    # Dark grains absorb more sunlight and melt a little below the crust.
    pits = add("Bump", -640, 455)
    pits.inputs["Strength"].default_value = 0.35
    pits.inputs["Distance"].default_value = 0.11
    tree.links.new(grains.outputs["Fac"], pits.inputs["Height"])
    tree.links.new(pits.outputs["Normal"], surface.inputs["Normal"])
    surface.inputs["IOR"].default_value = 1.31
    surface.inputs["Specular IOR Level"].default_value = 0.24
    surface.inputs["Subsurface Weight"].default_value = 0.075
    surface.inputs["Subsurface Radius"].default_value = (0.19, 0.27, 0.34)
    surface.inputs["Subsurface Scale"].default_value = 0.21
    tree.links.new(surface.outputs[0], target)
    # Leave only the snow shader and the scattering branch in the copy.
    keep, pending = set(), [output]
    while pending:
        node = pending.pop()
        if node not in keep:
            keep.add(node)
            pending.extend(
                link.from_node for socket in node.inputs for link in socket.links
            )
    for node in list(tree.nodes):
        if node not in keep:
            tree.nodes.remove(node)
    return mat


def apply(scene, keep_paint=False):
    """Call after face.apply(scene, survey, section). Keep the original snow mask editable."""
    import bpy

    rock = scene.objects["Ochre ridge"]
    data = rock.data
    cols = data.loops[3].vertex_index
    coords = np.empty((len(data.vertices) // cols, cols, 3), dtype=np.float32)
    data.vertices.foreach_get("co", coords.ravel())
    snow = np.empty(coords.shape[:2], dtype=np.float32)
    data.attributes["Fresh snow"].data.foreach_get("value", snow.ravel())
    outcrops = []
    contact = np.zeros_like(snow)
    ledges = []
    shell = drape(
        coords, snow, rock=data, outcrops=outcrops, contact=contact, ledges=ledges
    )
    if shell is None:
        return
    seep = data.attributes.get("contact") or data.attributes.new(
        "contact", "FLOAT", "POINT"
    )
    seep.data.foreach_set("value", contact.ravel())
    points, faces, tint, smooth = shell
    name = "Ochre ridge · Firn"
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(points))
    mesh.vertices.foreach_set("co", points.ravel())
    mesh.loops.add(faces.size)
    mesh.loops.foreach_set("vertex_index", faces.ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set("loop_start", np.arange(len(faces), dtype=np.int32) * 3)
    mesh.polygons.foreach_set("use_smooth", np.arange(len(faces)) < smooth)
    mesh.update()
    purity = mesh.attributes.new("Clean snow", "FLOAT", "POINT")
    purity.data.foreach_set("value", tint)
    source = data.materials[0]
    mesh.materials.append(_material(source))
    obj = scene.objects.get(name)
    if obj is None:
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
    else:
        previous = obj.data
        obj.data = mesh
        if not previous.users:
            bpy.data.meshes.remove(previous)
        mesh.name = name
    obj.matrix_world = rock.matrix_world.copy()
    _rim_stone(scene, rock, outcrops, ledges)
    if not keep_paint:
        # The geometry now supplies the visible snow. Mute only the
        # central rock's previous tint, leaving the survey field intact.
        tree = source.node_tree
        for node in tree.nodes:
            if node.type == "ATTRIBUTE" and node.attribute_name == "Fresh snow":
                for link in list(node.outputs["Fac"].links):
                    socket = link.to_socket
                    tree.links.remove(link)
                    socket.default_value = 0.0
    scene.view_layers[0].update()
    return obj
