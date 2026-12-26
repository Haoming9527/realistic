"""Preserve the arch's measured crest and follow the surveyed fall line beneath it."""

import numpy as np

if __package__:
    from . import escarpment, spurs
else:
    import escarpment
    import spurs


def ramp(x, lo, hi):
    f = np.clip((x - lo) / (hi - lo), 0, 1)
    return f * f * (3 - 2 * f)


def _drainage(east, level, recess, rain, fragments=None):
    """Route water & rockfall to lower neighbours of each sloping cell."""
    z = 0.6 * level - 0.8 * recess
    post = np.arange(z.size, dtype=np.int32).reshape(z.shape)
    offsets = ((1, 0), (0, 1), (1, 1), (1, -1), (1, -2), (1, 2))
    receivers = np.empty((z.size, 2 * len(offsets)), np.int32)
    weights = np.zeros_like(receivers, dtype=np.float32)
    # The closer cross-strike samples permit two extra diagonal directions.
    # Each link uses its 3-D length and true drop. Skip level crossings.
    for k, (dr, dc) in enumerate(offsets):
        a = post[: len(z) - dr, max(-dc, 0) : z.shape[1] - max(dc, 0)].ravel()
        b = post[dr:, max(dc, 0) : z.shape[1] - max(-dc, 0)].ravel()
        dz = z.ravel()[a] - z.ravel()[b]
        d2 = sum((f.ravel()[a] - f.ravel()[b]) ** 2 for f in (east, level, recess))
        grade = dz / np.sqrt(np.maximum(0.01, d2))
        receivers[a, 2 * k] = b
        receivers[b, 2 * k + 1] = a
        weights[a, 2 * k] = np.maximum(grade, 0.0)
        weights[b, 2 * k + 1] = np.maximum(-grade, 0.0)
    weights[weights < 0.08] = 0.0
    slope = weights.max(axis=1)
    weights **= 7
    weights /= np.maximum(1.0e-10, weights.sum(axis=1, keepdims=True))
    # A cell forwards its load once its last uphill donor arrives.
    indegree = np.bincount(receivers[weights > 0], minlength=z.size)
    ready = np.flatnonzero(indegree == 0)
    area = rain.ravel().copy()
    load = np.zeros_like(area)
    settled = np.zeros_like(area)
    settle = (0.018 + 0.058 * ramp(slope, 0.64, 0.37)) * ramp(
        level.ravel(), 57.0, -178.0
    )
    settle[slope == 0] = 1.0
    while len(ready):
        from_up = load[ready]
        settled[ready] = from_up * settle[ready]
        load[ready] = (
            from_up
            - settled[ready]
            + rain.ravel()[ready]
            * ramp(slope[ready], 0.38, 0.76)
            * ramp(area[ready], 8.0, 94.0)
        )
        if fragments is not None:
            # Rock detached here can first settle at a downhill receiver.
            load[ready] += fragments.ravel()[ready]
        row, k = np.nonzero(weights[ready])
        src = ready[row]
        dst = receivers[src, k]
        w = weights[src, k]
        np.add.at(area, dst, w * area[src])
        np.add.at(load, dst, w * load[src])
        np.subtract.at(indegree, dst, 1)
        ready = np.unique(dst[indegree[dst] == 0])
    return area.reshape(z.shape), settled.reshape(z.shape), slope.reshape(z.shape)


def ravines(east, level, rock, dist, supply, broken):
    """Fit nested eroded channels and their deposits on the measured face."""
    s = 5
    take = (slice(None, None, s),) * 2
    smooth = escarpment.smooth
    x, q, base, relief, rain, steps = (
        np.ascontiguousarray(f[take]) for f in (east, level, dist, rock, supply, broken)
    )
    land = smooth(base + 0.39 * steps + 0.72 * relief, (1, 2, 3, 3))
    land += 0.61 * (smooth(base, (4, 7, 10, 14, 17)) - smooth(base, (1, 2, 3, 3)))
    area, settled, slope = _drainage(x, q, land, rain)
    trunk = smooth(area, (1, 2, 3, 3, 4))
    broad = smooth(trunk, (4, 6, 8))
    bed = smooth(area, (1, 1, 2))
    stage = 0.78 + 0.37 * ramp(q, 122.0, -126.0)
    power = 0.44 + 0.75 * ramp(smooth(slope, (1, 2, 3)), 0.42, 0.77)

    # The area in the centre of a couloir is many times that along
    # either bank. A hard upper limit cuts a flat floor across the whole
    # width. Integrate successively narrower reaches of the drainage
    # basin and let the concentrated load cut a final notch down the bed.
    def scour(catchment, origin, scale):
        excess = np.maximum(catchment / stage - origin, 0.0)
        return np.log1p(excess / scale)

    lips = smooth(area, (1,))
    edge = np.maximum(0.0, lips - 0.71 * bed)
    chute = 11.1 * scour(lips, 16.0, 63.0) + 6.0 * scour(edge, 9.0, 43.0)
    bank = 8.4 * scour(bed, 10.0, 47.0) + 9.2 * scour(trunk, 15.0, 55.0)
    incision = (0.33 + 0.67 * power) * (chute + bank) + 12.0 * scour(broad, 18.0, 58.0)
    resistant = smooth(relief, (1, 2, 3)) - smooth(relief, (1, 2, 3, 5, 7))
    depth = (
        incision
        - 8.0
        + (1.0 - 0.51 * ramp(incision, 7.0, 44.0)) * 14.0 * np.tanh(resistant / 6.0)
    )
    # Deposits accumulate against the margins of the active stream.
    # A fan may cover the bed of an older channel. The deepest part of
    # the current one still has enough flow to carry fine sediment away.
    fan = ramp(smooth(np.minimum(settled, 19.0), (1, 2, 3, 5, 6)), 0.008, 0.43)
    mobile = ramp(lips, 55.0, 368.0) * ramp(trunk, 31.0, 89.0)
    fan *= 1.0 - 0.56 * mobile
    depth -= fan * 13
    rows = np.arange(len(east), dtype=np.float32)[:, None] / s
    cols = np.arange(east.shape[1], dtype=np.float32)[None, :] / s
    # Restrict damp streaks to active beds with a substantial catchment.
    # A wet strip follows the locally strongest drainage even after
    # the broad basin has collected water from an entire flank.
    flow = ramp(lips - 0.85 * trunk, 11.0, 54.0) * ramp(trunk, 10.0, 58.0)
    return tuple(escarpment.fetch(field, rows, cols) for field in (depth, fan, flow))


def limestone(east, level, dist, grain, cross, flow, fan):
    """Cut a series of limestone beds dipping obliquely into the headwall."""
    # In a strike section the upper surface of a bed recedes towards
    # the wall. Its lower contact can overhang a softer seam by metres.
    # Work on the metre-scale dip of the wall, not the exposed rubble.
    smooth = escarpment.smooth
    rock = smooth(dist, (2, 4, 8, 13))
    step = smooth(cross, (1, 3, 6))
    depth = smooth(grain, (1, 3, 5, 8))
    dip = 0.60 * level - 0.16 * rock - 0.153 * east + 0.00028 * (east - 90) ** 2
    fault = east + 0.30 * level - 1.28 * rock + 0.59 * step
    # Translation across a fault breaks the trace of a single bed.
    # Give the main breaks some breccia instead of vertical knife edges.
    dip += (
        9.5 * ramp(fault, -61.0, -54.0)
        - 13.0 * ramp(fault, 123.0, 127.0)
        + 5.3 * ramp(fault, 239.0, 247.0)
    )
    dip += 0.61 * step + 0.25 * depth
    rng = np.random.default_rng(1752)
    lengths = np.clip(rng.gamma(2.7, 4.9, 210), 3.5, 42.0).astype(np.float32)
    contacts = np.cumsum(lengths) - 1098
    strength = rng.uniform(0.17, 1.0, len(lengths)).astype(np.float32)
    i = np.clip(np.searchsorted(contacts, dip), 1, len(lengths) - 1)
    h = lengths[i]
    height = np.clip(dip - contacts[i - 1], 0, h)
    # Use long joint traces, with narrow gaps at intersecting faults.
    edge = 1.33 * step + 0.74 * cross
    flaw = rock - smooth(rock, (6, 11, 17, 24))
    bridge = ramp(0.34 * flaw + 1.16 * depth + 0.41 * edge, -2.7, 1.6)
    strength *= np.where(lengths > 18.0, 1.0, 0.74)
    # Short lengths pinch out. The survey still supplies the bounding
    # rock where a bed ends against a cross joint.
    trace = ramp(2.7 * depth + step + 0.26 * flaw, -1.4, 1.6)
    exposed = (
        (0.085 + 0.79 * bridge)
        * (0.38 + 0.62 * trace)
        * (1.0 - 0.93 * flow)
        * (1.0 - 0.76 * fan)
    )
    depth_scale = strength[i] * exposed * np.minimum(11.7, 0.58 * h)
    lip = np.minimum(0.19 * h, 1.50)
    overhang = ramp(height, 0.0, lip)
    return_face = 1.0 - np.clip((height - lip) / (0.97 * h - lip), 0.0, 1.0)
    step_back = overhang * return_face
    # A secondary bed partway up a thick layer carries short, thin
    # shelves. Let the joints run across them as well as the main face.
    lamina = ramp(height, 0.63 * h, 0.63 * h + 0.74) * ramp(height, 0.94 * h, 0.66 * h)
    shelf = (step_back + 0.27 * lamina) * depth_scale
    joint = np.abs(edge + 0.21 * flaw)
    separated = ramp(np.hypot(*np.gradient(edge)), 0.019, 0.32)
    split = (
        0.72
        * depth_scale
        * ramp(joint, 0.62, 0.06)
        * ramp(height, 0.0, 1.25)
        * return_face
        * separated
    )
    stone = strength[i] * exposed * (0.18 + 0.82 * step_back)
    return split - shelf, stone


def shoulder(p, survey, flow, joints, ledge):
    """Expose the returns of the beds that cross the upper shoulder."""
    # The original diagonal is bounded by fine rock splinters. The lower
    # wall uses a different strike section and meets the shoulder at a fault.
    area = np.s_[865:1340, 713:1770]
    x, y, z = p[area].transpose(2, 0, 1)
    top = (956 - 7160 * p[:, 713:1770, 2] / p[:, 713:1770, 1]).min(axis=0)
    below = 956 - 7160 * z / y - top
    width = ramp(x, -262.0, -132.0) * ramp(x, 268.0, 158.0)
    # Keep the divide untouched. Taper the new beds into the darker
    # wall above the first snow pockets.
    active = ramp(below, 2.0, 17.0) * ramp(below, 130.0, 72.0) * width
    active *= ramp(z, 77.0, 119.0) * ramp(y, 5370.0, 5310.0)
    # Sample obliquely so the joint set follows the rock around
    # projections. The upper surface and the returns dip differently.
    east = x - 0.19 * (y - 5230.0)
    rise = 0.73 * (z - 177) + 0.68 * (y - 5230.0)
    layer = spurs.section(survey, east, rise, 1.21, 0.63, 2700, 1594)
    broad = escarpment.smooth(layer, (1, 2, 3, 6, 9))
    splinter = layer - broad
    # Cross joints taper and close on competent rock. Each exposed
    # shoulder loses a narrow sliver where the opposite wall has slipped.
    trace = 0.48 * east + 0.78 * rise + 0.37 * broad + 0.31 * splinter
    slots = np.array(
        [
            -162.0,
            -126.0,
            -101.0,
            -78.0,
            -66.0,
            -23.0,
            -9.0,
            8.0,
            16.0,
            41.0,
            73.0,
            103.0,
            115.0,
            134.0,
            163.0,
        ],
        np.float32,
    )
    k = np.searchsorted((slots[:-1] + slots[1:]) * 0.5, trace)
    off = trace - slots[k]
    along = rise - 0.57 * east + 0.43 * broad
    # The same measured structure determines where joints are open.
    cut = spurs.section(survey, east, rise, -0.27, 0.44, 1934, 1796)
    reach = ramp(cut + 0.38 * np.sin(along * 0.137), -0.69, 1.76)
    channel = ramp(abs(off), 2.18, 0.14) * reach
    return_wall = ramp(off, -6.3, -1.45) * ramp(off, -0.26, -1.42) * reach
    stone = 0.39 * broad + 0.78 * splinter + 0.35 * cut
    step = active * (0.87 * np.tanh(stone * 0.61) - 1.34 * channel + 0.76 * return_wall)
    y -= step * 0.69
    z += step * 0.73
    ledge[area] += active * (0.23 * return_wall + 0.12 * ramp(splinter, 0.04, 0.79))
    flow[area] = np.maximum(flow[area], active * channel * 0.93)
    joints[area] = np.clip(joints[area] + 0.34 * active * splinter, 0.0, 1.0)


def _joint_fall(x, level, depth, altitude, cover, chips, ribs):
    """Remove wedges along two sets of intersecting joints in the lower wall."""
    smooth = escarpment.smooth
    grain = depth - smooth(depth, (1, 2))
    block = depth - smooth(depth, (1, 2, 4, 8))
    zone = ramp(x, 38, 81) * ramp(x, 335, 294)
    zone *= ramp(altitude, 79, 54) * ramp(altitude, -89, -51)
    zone *= ramp(level, 134, 92) * ramp(level, -155, -98)
    zone *= 1 - ramp(cover, 0.14, 0.45)

    # Each pair of end points follows a break on the measured rock
    # in east, uphill and inward metres. The return and exposed slab
    # dip independently. Later breaks can truncate either plane.
    removed = np.zeros_like(x)
    broken = np.zeros_like(x)
    chip = 0.16 * np.tanh(block / 2.1) + 0.11 * np.tanh(grain / 0.43)
    for start, end, left, right, width, throw in (
        ((83, 79, -21), (166, -42, 7), 0.34, 1.47, 1.7, 4.8),
        ((118, 14, -7), (225, 61, 3), 0.38, 1.74, 1.3, 4.1),
        ((153, 31, 9), (228, -62, 13), 0.56, 1.75, 1.2, 3.5),
        ((169, -55, 12), (250, 67, 12), 1.53, 0.27, 2.1, 5.4),
        ((260, 66, 20), (302, -49, 35), 1.43, 0.39, 1.4, 4.0),
        ((248, -39, 17), (291, 20, 21), 1.46, 0.42, 1.1, 2.6),
    ):
        x0, q0, d0 = start
        x1, q1, d1 = end
        dx, dq = x1 - x0, q1 - q0
        extent = np.float32(np.hypot(dx, dq))
        length = ((x - x0) * dx + (level - q0) * dq) / extent
        across = ((level - q0) * dx - (x - x0) * dq) / extent
        top = d0 + (d1 - d0) * length / extent + throw
        opening = np.minimum(left * across, -right * across)
        endwall = np.minimum(
            0.97 * length - 0.61 * across, 1.32 * (extent - length) + 0.39 * across
        )
        plane = top + np.minimum(opening, endwall) + chip
        # A fissure pinches shut where the wall is competent. The
        # chipped margins fragment first and feed scree below the gap.
        seam = across + 0.12 * block + 0.23 * grain
        aperture = width * (0.53 + 0.72 * ramp(ribs - chips, -3.1, 1.5))
        slot = np.maximum(0, 1 - abs(seam) / aperture)
        gap = slot * np.maximum(0.3, 0.81 * throw + 0.29 * ribs)
        pocket = np.maximum(0, plane - depth + gap)
        reach = ramp(length, -8.0, 7.0) * ramp(extent - length, -7.0, 11.0)
        reach *= ramp(abs(across), 43.0, 26.0)
        cut = reach * np.minimum(pocket, 15.0 + 0.08 * pocket)
        broken = np.where(cut > removed, slot * ramp(cut, 0.15, 2.1), broken)
        removed = np.maximum(removed, cut)
    return zone * removed, zone * broken, zone


def _broken_returns(x, level, depth, altitude, snow, survey):
    """Restore the inner walls of oblique survey jumps and trace rockfall."""
    smooth = escarpment.smooth
    # A steep return may be a sound edge. Only rebuild the long,
    # downward-facing spans between the upper and lower sets of posts.
    dip = -np.gradient(smooth(depth, (1, 2, 4, 8)), axis=0)
    unsupported = smooth(ramp(dip, 0.23, 0.76), (1, 2, 4, 8, 11))
    window = ramp(x, 31, 74) * ramp(x, 295, 248)
    window *= ramp(level, 145, 96) * ramp(level, -137, -72)
    window *= ramp(altitude, 83, 58) * ramp(altitude, -95, -65)
    window *= 1 - ramp(snow, 0.22, 0.56)
    restore = window * ramp(unsupported, 0.012, 0.38)

    # Lay one intact exposure across the fracture, with its own
    # oblique strike. Separate the rib, plate and chip scales so a
    # survey jump in one never wipes out detail in the others.
    arc = smooth(depth, (1, 2, 4, 8, 16, 32, 48))
    rise = level - 20 - 0.22 * arc
    east = x - 150 - 0.21 * arc
    turn = np.float32(-0.36)
    a, b = 2 * np.cos(turn), 2 * np.sin(turn)
    stone = escarpment.fetch(
        survey, 1890 + a * rise + b * east, 1750 + a * east - b * rise
    )
    small = smooth(stone, (1, 2))
    mid = smooth(stone, (1, 2, 4, 8))
    large = smooth(stone, (1, 2, 4, 8, 16, 24))

    def bounded(v, span):
        return v / np.sqrt(1 + (v / span) ** 2)

    chips = bounded(small - stone, 1.48)
    ribs = bounded(mid - small, 3.35) + 0.81 * bounded(large - mid, 5.32)
    support = smooth(depth, (1, 2, 4, 8, 16, 24, 31))
    shift = restore * (0.71 * (support - depth) + 1.62 * (ribs + chips))
    cut, broken, zone = _joint_fall(
        x, level, depth + shift, altitude - 0.8 * shift, snow, chips, ribs
    )
    shift += cut

    # Trace the debris on the new bed. Fragments from the high breaks
    # stop on concave ledges or collect at the outlet of a steep chute.
    sample = np.s_[::3, ::3]
    supply = (1 - zone) * restore * ramp(-chips - 0.32 * ribs, -0.2, 0.95)
    shed = smooth(broken, (1, 2)) * ramp(level, -88, 24)
    land = smooth(depth + shift, (1,))
    _, loose, _ = _drainage(
        x[sample], level[sample], land[sample], supply[sample], fragments=shed[sample]
    )
    row = np.arange(len(x), dtype=np.float32)[:, None] / 3
    col = np.arange(x.shape[1], dtype=np.float32)[None, :] / 3
    rubble = escarpment.fetch(smooth(np.minimum(loose, 4), (1, 2)), row, col)
    debris = np.maximum(window, zone) * ramp(rubble, 0.002, 0.14)
    return shift, restore, chips, ribs, debris, zone, cut


def crossbeds(p, survey, snow, flow, joints, ledge, scree=None, fan=None):
    """Replace the fluted east face with a continuous half-metre rock section."""
    patch = np.s_[470:1190, 1220:2090]
    x, y, z = p[patch].transpose(2, 0, 1)
    level = 0.8 * (y - 4990) + 0.6 * z
    depth = 0.6 * (y - 4990) - 0.8 * z
    smooth = escarpment.smooth

    # Retain just the long arc of the pass. Register this exposure on
    # the inclined survey, with a change in strike across the fold.
    arc = smooth(depth, (1, 2, 4, 8, 16, 32, 48))
    east = x - 226 + 0.27 * arc
    rise = level - 12 - 0.38 * arc
    turn = np.float32(0.92)
    a, b = 2 * np.cos(turn), 2 * np.sin(turn)
    row = 1520 + a * rise + b * east
    col = 3680 + a * east - b * rise
    section = escarpment.fetch(survey, row, col)

    # Remove the source mountain's own tilt. At a survey discontinuity
    # a single metre can span much of a cliff. Limit the throw at each
    # scale separately to keep the fine chips on both sides of the gap.
    def resolved(value, span):
        return value / np.sqrt(1 + (value / span) ** 2)

    base = smooth(section, (1, 2, 4, 8, 16, 32, 48))
    ridge = smooth(section, (1, 2, 4, 8, 11))
    plate = smooth(section, (1, 2, 4))
    stone = smooth(section, (1,))
    relief = resolved(base - ridge, 21) + resolved(ridge - plate, 10)
    chips = resolved(plate - stone, 4.5) + resolved(stone - section, 1.3)
    # Preserve the converging runoff on the shoulders of the new rock.
    # Incise only the concentrated stream, leaving the wider basin alone.
    channel = smooth(flow[patch], (1, 2, 4))
    stream = channel - smooth(channel, (4, 6, 11, 16))
    target = arc + 1.25 * (relief + chips) + 3.1 * stream
    for _ in range(2):
        slope = np.hypot(*np.gradient(target))
        gap = smooth(ramp(slope, 1.4, 4.4), (1,))
        target += gap * (smooth(target, (1, 2)) - target)

    # The replacement ends at the high snow shelf and beneath the
    # scree. Use the broad elevation for the transition around the ribs.
    elevation = 0.6 * level - 0.8 * arc
    active = ramp(x, 48, 108) * ramp(x, 412, 337)
    active *= ramp(elevation, 86, 48) * ramp(elevation, -145, -82)
    active *= ramp(z, 90, 69) * ramp(z, -150, -113)
    cover = smooth(snow[patch], (1, 2, 4))
    active *= 1 - ramp(z, 42, 66) * ramp(cover, 0.08, 0.44)
    change = active * (target - depth)
    y += 0.6 * change
    z -= 0.8 * change
    shift, restore, fragments, ribs, debris, zone, cut = _broken_returns(
        x, level, depth + change, z, cover, survey
    )
    y += 0.6 * shift
    z -= 0.8 * shift
    active = np.maximum(active, restore)
    chips += restore * (fragments - chips)
    relief += restore * (ribs - relief)
    stripped = ramp(cut, 0.1, 1.23)
    chips *= 1 - 0.78 * stripped
    relief *= 1 - 0.74 * stripped

    # Bright chips occur on broken, convex rock only. Derive their
    # exposure from the new facets, including the return into shadow.
    face = p[patch]
    n = np.cross(np.gradient(face, axis=1), np.gradient(face, axis=0))
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 0.001)
    recess = np.sum((smooth(face, (1, 2, 4)) - face) * n, axis=2)
    open_face = ramp(-recess, 0.05, 1.4) * ramp(n[..., 2], 0.04, 0.76)
    calcite = 0.19 * open_face * ramp(-chips, -0.1, 1.1) * (1 - channel)
    ledge[patch] += active * (calcite - ledge[patch])
    grain = np.clip(0.48 - 0.22 * chips - 0.025 * relief, 0.04, 0.96)
    joints[patch] += active * (grain - joints[patch])
    if scree is not None and fan is not None:
        mantle = ramp(recess, -0.1, 0.93) * ramp(n[..., 2], 0.43, 0.92)
        mantle *= 1 - channel
        scree[patch] += active * (0.62 * mantle - scree[patch])
        fan[patch] *= 1 - active * (1 - mantle)
        scree[patch] *= 1 - zone
        fan[patch] *= 1 - zone
        deposit = debris * ramp(n[..., 2], 0.36, 0.83) * ramp(recess, -0.37, 0.45)
        scree[patch] += 0.87 * deposit * (1 - scree[patch])
        fan[patch] += deposit * (1 - fan[patch])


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


def _rib_beds(p, survey, strata, bed, flow, ledge, scree, fan, snow):
    """Fit a continuous section of the north wall to the high divide."""
    patch = np.s_[665:1390, 1320:1720]
    x, y, z = p[patch].transpose(2, 0, 1)
    q = 0.8 * (y - 4990) + 0.6 * z
    depth = 0.6 * (y - 4990) - 0.8 * z
    profile = 956 - 7160 * z / y
    front = profile.argmin(axis=0) - np.arange(len(q), dtype=np.float32)[:, None]
    below = profile - profile.min(axis=0)
    smooth = escarpment.smooth
    # The existing ice sits in two rows of sheltered benches. Preserve
    # those beds and their overhanging lips as well as the actual divide.
    crown = ramp(front, 8, 25) * ramp(below, 6, 18)
    west = ramp(x, 114, 122)
    high = ramp(q, 263, 288) * west * ramp(x, 249, 224)
    high *= np.maximum(ramp(x, 190, 184), ramp(q, 371, 352))
    high *= np.maximum(ramp(x, 204, 198), ramp(q, 320, 298))
    low = ramp(q, 181, 155) * ramp(q, -60, -21)
    low *= np.maximum(ramp(x, 126, 138), ramp(x, 80, 103) * ramp(q, 94, 62))
    low *= np.maximum(ramp(x, 207, 191), ramp(x, 247, 224) * ramp(z, 44, 26))
    reach = crown * (high + 0.77 * low)
    reach *= 1 - ramp(smooth(snow[patch], (1, 2, 4)), 0.13, 0.52)

    # Rotate the half-metre transects into the local strike. The small
    # cirque at the foot of this buttress drains between two long ribs.
    # Remove just its regional dip before fitting it to the shoulder.
    a = np.float32(0.49)
    cs, sn = np.cos(a), np.sin(a)
    strip = strata[760:2280, 1220:2460]
    plane = smooth(strip, (1, 2, 4, 8, 16, 32, 64, 48))
    # Small offsets of the beds follow a second surveyed set of joints
    # cutting across the grain of the wall.
    cross = spurs.section(survey, x - 154, q - 290, -0.68, 0.91, 1360, 1900)
    chip = cross - smooth(cross, (1, 2, 4))
    slip = 3.3 * np.tanh(cross / 3.3)
    row = 1150 + 2 * (cs * (q - 308) + sn * (x - 151)) - 1.18 * slip
    col = 420 + 2 * (cs * (x - 151) - sn * (q - 308)) + 0.67 * slip
    measured = escarpment.fetch(strip - plane, row, col)
    # Where the survey jumps a sharp return, distribute that jump over
    # adjacent posts and expose the finer beds of the transverse wall.
    dy, dx = np.gradient(measured)
    hole = smooth(ramp(np.hypot(dy, dx), 1.85, 3.7), (1, 2))
    measured += np.minimum(1, 1.66 * hole) * (smooth(measured, (1, 2)) - measured)
    block = smooth(measured, (1, 2, 4, 8))
    split = measured - block
    bedding = 3.65 * np.tanh(block / 7) + 0.81 * split
    bedding += (0.29 + 0.35 * hole) * cross + 0.32 * chip
    sweep = smooth(depth, (1, 2, 4, 8, 16))
    shift = 0.35 * (sweep - depth) + bedding
    land = depth + reach * shift / (1 + (shift / 5.8) ** 4) ** 0.25

    # Follow the natural hollow through the shelf of old snow to the
    # upper end of the eastern rockfall chute. Erode only obstructions
    # above its broken bed, leaving the deeper pockets and side branches.
    stations = np.array(
        (
            (-48, 146, 15, 24),
            (-16, 139, 12, 20),
            (6, 134, 11, 16),
            (46, 157, 10, 11),
            (77, 146, 9, 7),
            (111, 144, -6, 5),
            (140, 144, -4, 6),
            (164, 138, -1, 6),
            (183, 136, 2, 5),
            (204, 141, 8, 8),
            (225, 145, 16, 7),
            (251, 146, 21, 9),
            (277, 140, 15, 6),
            (303, 134, 10, 5),
            (323, 146, 6, 3),
            (341, 139, 4, 2),
        ),
        np.float32,
    )
    axis, floor, width = (
        np.interp(q, stations[:, 0], v).astype(np.float32) for v in stations.T[1:]
    )
    across = x - axis + 1.62 * np.tanh(split / 2) + 0.56 * cross
    width *= 1 + 0.19 * np.tanh(cross / 3)
    distance = np.abs(across) / width
    channel = ramp(q, -43, 4) * ramp(q, 339, 285) * ramp(distance, 1.54, 0.38)
    open_bed = np.maximum(ramp(q, 259, 278), ramp(q, 185, 169))
    channel *= crown * open_bed
    gravel = floor + 0.62 * split + 0.77 * cross - 1.7 * distance
    incision = channel * np.clip(gravel - land, 0, 2.4 + 2.8 * ramp(q, 76, 118))
    land += incision
    # Keep the highest posts and a web of stone between the two sides
    # where the back wall turns under the near slope.
    cut = np.clip(
        land - depth, -0.69 * np.maximum(0, below - 0.42), 0.31 * np.maximum(front, 0)
    )
    active = np.maximum(reach, channel)
    edge = measured - smooth(measured, (1, 2)) + 0.61 * chip
    scar = reach * ramp(-split - 0.48 * chip, 0.81, 2.75) * ramp(-edge, 0.05, 0.86)
    joint = reach * ramp(split + 0.49 * chip, 0.62, 2.66) * ramp(edge, 0.02, 0.69)
    donor = scar + ramp(incision, 0.07, 2.5)
    _, loose, grade = _drainage(x, q, depth + cut, np.zeros_like(q), fragments=donor)
    stock = smooth(np.minimum(loose, 3), (1, 2))
    catch = active * ramp(stock, 0.012, 0.34) * ramp(smooth(grade, (1, 2)), 0.97, 0.47)
    catch *= ramp(q, 340, 255)
    # Spread loose rock where the narrow couloir opens into the
    # eastern fan. Steep projections remain bare inside the apron.
    apron = channel * ramp(q, 74, 8) * ramp(distance, 1.15, 0.35)
    apron *= ramp(smooth(grade, (1, 3)), 0.9, 0.4)
    catch = np.maximum(catch, apron * ramp(stock, 0.002, 0.11))
    cut -= catch * (0.88 + 0.33 * np.tanh(chip))

    # Trace a continuous spillway through the loose stone. Each row
    # chooses a neighbour on the next lower row, favouring the natural
    # fall of the rock and staying in the surveyed hollow. Breach just
    # the lips that would dam its downhill path after deposition.
    height = z - 0.8 * cut
    band = np.flatnonzero(
        np.any((q > 13) & (q < 308) & (distance < 1.2) & (front > 12), axis=1)
    )
    cols = np.arange(x.shape[1])
    near = np.clip(cols[:, None] + np.arange(-1, 2), 0, len(cols) - 1)
    cost = distance[band[0]] ** 2
    downstream = np.empty_like(x, dtype=np.int32)
    for i in range(band[0] + 1, band[-1] + 1):
        step = np.maximum(height[i - 1, near] - height[i, :, None] + 0.035, 0)
        loss = cost[near] + 0.09 * (near - cols[:, None]) ** 2 + 12 * step**2
        downstream[i] = near[cols, loss.argmin(axis=1)]
        cost = loss.min(axis=1) + distance[i] ** 2
    rows = np.arange(band[-1], band[0] - 1, -1)
    path = np.empty_like(rows)
    path[0] = cost.argmin()
    for i, r in enumerate(rows[:-1]):
        path[i + 1] = downstream[r, path[i]]
    bedrock = height[rows, path] - 0.035 * rows
    breach = (bedrock - np.minimum.accumulate(bedrock)) / 0.8
    bank = abs(x[rows] - x[rows, path, None])
    cut[rows] += breach[:, None] * ramp(bank, 3.2, 0.22)
    y += 0.6 * cut
    z -= 0.8 * cut
    flow[patch] += np.maximum(channel, joint) * (0.89 - flow[patch])
    flow[patch] *= 1 - 0.88 * catch
    scree[patch] += catch * (1 - scree[patch])
    fan[patch] += catch * (1 - fan[patch])
    ledge[patch] += scar * (0.69 + 0.15 * np.tanh(chip) - ledge[patch])
    bed[patch] += reach * (0.53 + 0.26 * np.tanh(chip + 0.41 * split) - bed[patch])


def wall(p, scree, bed, snow, survey, strata):
    """Use a single 0.5 m survey to tie the crags, joints, scree and drainage together."""
    x, y, z = p.transpose(2, 0, 1)
    k = np.arange(len(y), dtype=np.float32)[:, None]
    v = 956 - 7160 * z / y
    a = v.argmin(axis=0)
    top = v.min(axis=0)
    cols = np.linspace(-168, 1415, len(a), dtype=np.float32)
    rib = 490 + 1.33 * (
        np.interp(
            cols,
            [200, 360, 405, 505, 605, 665, 710, 725, 750, 815, 960],
            [920, 871, 855, 840, 812, 790, 765, 752, 720, 730, 792],
        ).astype(np.float32)
        - 608
    )
    guard = np.maximum(top + 15, rib + 24)
    # Allocate a regular, continuous plane in strike and dip coordinates.
    # Blend only at the margins where the old arch needs to stay fixed.
    low = escarpment.smooth(p, (1, 2, 4, 8, 16, 32, 48))
    _, north, height = low.transpose(2, 0, 1)
    q = 0.8 * (north - 4990) + 0.6 * height
    inward = 0.6 * (north - 4990) - 0.8 * height
    # Keep straight transects on the open face and allow them to
    # converge gently towards the sloping wings of the pass.
    stripe = 1.33 * (cols - 623) / 7160
    left = 960 + stripe * 7160
    x0 = stripe * north
    q0 = q * 0.43 + (0.835 * (k - 814)) * 0.57
    dist = inward * 0.81 + (0.00046 * (x0 - 66) ** 2 - 8) * 0.19
    grade = 956 - 7160 * height / north
    weight = ramp(grade - guard, 0, 73) * ramp(a - k, 18, 134)
    weight *= ramp(left, 260, 530) * ramp(left, 1690, 1430)
    weight *= ramp(v - guard, -4, 43)
    broad = escarpment.smooth(strata, (1, 2, 4, 8, 16, 32, 64, 107, 173))
    contrast = strata - broad
    # Recess the upper ledges. Strata meet the light obliquely, with
    # asymmetric shoulders that turn towards the bottom of the valley.
    # Keep only the broad sweep of the high spur above the ice.
    # On steeper faces oblique rays leave long gaps in the survey.
    # The lower east ramp has continuous measurements of the same
    # joint system from the upper ribs down to the aprons below.
    old = escarpment.fetch(
        contrast, 1390 + 1.75 * q0 - 0.246 * x0, 1400 + 2.27 * x0 + 0.38 * q0
    )
    old = escarpment.smooth(old, (4, 7, 14, 28, 45))
    m = 898 + 2.12 * q0 + 0.19 * x0
    n = 2200 + 2.14 * x0 - 0.19 * q0
    # Preserve the old outline where the transects run off the survey.
    valid = (
        ramp(n, 1550, 1920)
        * ramp(n, 3188, 2950)
        * ramp(m, 5, 355)
        * ramp(m, 1750, 1460)
    )
    authentic = escarpment.fetch(contrast, m, n)
    reach = 0.92 * valid
    depths = (1.0 - reach) * old + reach * authentic
    seams = strata - escarpment.smooth(strata, (1, 2, 4, 8))
    fine = escarpment.fetch(seams, m, n) * valid
    # A second set of joints breaks across the bedding on the steepest
    # walls. Read them in a different direction in the survey plane.
    cross = escarpment.fetch(
        seams, 1200 + 1.8 * (q0 * 0.68 + x0 * 0.8), 1600 + 1.9 * (x0 * 0.65 - q0 * 0.77)
    )
    # Keep one measured wall continuous all the way to its foot. Fit
    # only the large-scale curvature of the pass to the old shoulder.
    supply = ramp(grade - guard, -28, 9) * ramp(a - k, 12, 57)
    sweep = escarpment.smooth(dist, (8, 16, 33, 52, 70, 88))
    reach = ramp(grade - guard, -12.0, 87.0)
    dist += reach * 0.91 * (sweep - dist)
    # The finer survey also captures fractures on a steep, oblique
    # rock terrace. A cut through that terrace gives the side of
    # each step a different inclination from its upper surface.
    terrace = spurs.section(
        survey,
        np.clip(x0 - 99, -510, 510),
        np.clip(q0 - 40, -416, 410),
        0.91,
        0.88,
        2700,
        1670,
    )
    # Protect intact horizontal ledges where the rock is compressed.
    # Near a joint, expose the second plane instead of continuing the
    # entire shelf through the fault.
    scar = escarpment.smooth(terrace, (1, 3, 6, 11))
    fresh = ramp(np.abs(scar) + 0.36 * np.abs(terrace - scar), 0.42, 4.9)
    twist = ramp(q0, 200.0, 24.0) * ramp(x0, -304.0, -60.0)
    fracture = (0.18 + 0.78 * twist) * (0.56 + 0.44 * fresh)
    # Water cuts the channels of this wall. The deposits below each
    # fall line partly bury its finest steps and broken strata.
    carving, fan, flow = ravines(x0, q0, depths, dist, supply, fine)
    cut = escarpment.smooth(carving, (1, 2))
    # The measured cross joints also continue across the recessed rock
    # on each side of a stream. Make room for the narrow fork above the
    # channel before increasing the grade below it.
    soft = escarpment.smooth(depths, (1, 3, 6, 12, 24, 36))
    steps = depths - soft
    high = escarpment.smooth(fine, (1, 2, 4))
    joints = cross - escarpment.smooth(cross, (1, 2, 4, 8))
    wash = escarpment.smooth(flow, (1, 2, 4, 8, 14))
    dist += reach * (0.226 * cut + 3.65 * flow - 3.19 * wash + 0.40 * old)
    dist += (1.16 - 0.24 * fan) * soft
    dist += reach * (
        (1.06 - 0.98 * fracture) * steps + (0.26 - 0.21 * fracture) * fine + 0.12 * high
    )
    dist += reach * (0.3 + 1.52 * fracture) * terrace
    # Preserve the wall's angular overhangs and exposed broken stone
    # inside the branching tributaries.
    step, ledge = limestone(x0, q0, dist, fine, cross, flow, fan)
    dist += reach * (
        (0.28 + 0.50 * ramp(np.abs(steps), 1.5, 6.0)) * joints
        + 0.23 * step
        + 0.30 * steps * (1.0 - fan) * (1.0 - fracture)
    )
    # The rock breaks obliquely across the fold. Project the fault
    # planes in the local strike section. The exposed lip and recess
    # occupy opposite sides of each fissure. Talus hides the bases.
    tilt = escarpment.smooth(dist, (4, 7, 11, 17, 23))
    crushed = 0.0
    for plane, breaks in (
        (
            x0 + 0.37 * q0 - 0.46 * tilt + 0.41 * terrace,
            [
                -179.0,
                -62.0,
                -48.0,
                12.0,
                54.0,
                114.0,
                151.0,
                159.0,
                202.0,
                291.0,
                311.0,
            ],
        ),
        (
            x0 - 0.63 * q0 + 0.29 * tilt + 0.32 * high,
            [-252.0, -79.0, -22.0, 41.0, 113.0, 126.0, 205.0, 238.0, 374.0],
        ),
    ):
        gaps = np.asarray(breaks, dtype=np.float32)
        j = np.searchsorted((gaps[1:] + gaps[:-1]) / 2.0, plane)
        d = plane - gaps[j]
        length = escarpment.smooth(tilt, (11, 18, 35)) - tilt
        g = ramp(length + 0.78 * terrace, -9.0, 5.0) * reach
        taper = ramp(d, -1.9, 1.2) * ramp(d, 12.1, 1.2)
        flank = ramp(d, 1.2, -1.7) * ramp(d, -19.0, -1.7)
        dist += g * (5.6 * taper - 4.45 * flank)
        crushed += g * taper
    ledge += ramp(-fine, 0.35, 2.35) * 0.15
    ledge *= 1.0 - np.minimum(0.91, crushed)
    flow = np.maximum(flow, np.clip(0.68 * crushed, 0.0, 1.0))
    apron = ramp(steps, 0.45, 4.2) * ramp(q0, 155.0, -95.0)
    washed = ramp(wash, 0.09, 0.31) * (1.0 - flow) * ramp(q0, 99.0, -69.0)
    fan = np.maximum(fan, np.minimum(1.0, 0.94 * apron + 0.8 * washed))
    # Large jumps between adjacent survey transects can span ten metres
    # in a single column. Distribute only those scarps over nearby rock.
    for _ in range(2):
        dr, dc = np.gradient(dist)
        seam = escarpment.smooth(ramp(np.hypot(dr, dc), 2.45, 4.65), (1,))
        dist += np.minimum(1.0, 1.65 * seam) * (escarpment.smooth(dist, (1, 2)) - dist)
    y1 = 4990 + 0.8 * q0 + 0.6 * dist
    z1 = 0.6 * q0 - 0.8 * dist
    # Don't let the elevated lip of a new bank cover a protected ridge.
    z1 = np.minimum(z1, (956 - guard) * y1 / 7160)
    x += (x0 - x) * weight
    y += (y1 - y) * weight
    z += (z1 - z) * weight
    pocket = ramp(fine, -0.2, 2.6) * ramp(depths, -6, 19)
    # Snow remains in the shadow of the last wall, and disappears
    # before reaching the lower scree. Keep the exposed crest dry.
    across = np.roll(p, -3, 1) - np.roll(p, 3, 1)
    up = np.roll(p, -3, 0) - np.roll(p, 3, 0)
    normal = np.cross(across, up)
    nz = normal[:, :, 2] / np.maximum(0.001, np.linalg.norm(normal, axis=2))
    wedge = ramp(nz, 0.64, 0.91) * ramp(depths, -1, 16)
    pack = np.clip(0.93 * wedge + 0.42 * pocket, 0, 1) * ramp(z, -170, 24)
    pack *= ramp(nz, 0.38, 0.74)
    # Melt and accumulation at the scale of a whole bench. Bridge
    # hollows with snow and let steep faces emerge from the drift.
    filling = np.maximum(escarpment.smooth(z, (1, 2, 3)) - z, 0)
    z += weight * pack * np.clip(0.31 + filling * 1.23, 0.2, 1.17)
    snow += weight * (np.clip(pack * 1.55, 0, 1) - snow)
    scree += weight * (ramp(fine, -1.8, 1.3) * ramp(nz, 0.25, 0.84) - scree)
    scree += weight * fan * 0.97 * (1.0 - scree)
    bed += weight * (np.clip(0.44 - 0.23 * fine, 0, 1) - bed)
    flow *= weight
    ledge *= weight
    shoulder(p, survey, flow, bed, ledge)
    crossbeds(p, survey, snow, flow, bed, ledge, scree, fan)
    _chute(p, survey, scree, bed, flow, fan, ledge)
    _headwall(p, survey, scree, bed, snow, flow, fan, ledge)
    _rockfall(p, survey, scree, bed, flow, fan, ledge)
    return flow, weight * fan, ledge


def _rim_stones(scene, rock, p):
    """Seat the broken ends of the headwall and shoulder beds on the divide."""
    import bpy

    if __package__:
        from . import blocks
    else:
        import blocks

    x, y, z = p[:, 1130:1660].transpose(2, 0, 1)
    rim = (z / y).argmax(axis=0), np.arange(x.shape[1])
    east, north, height = x[rim], y[rim], z[rim]
    bearing, pitch = east / north, height / north
    rng = np.random.default_rng(731)
    vertices, faces, joints = [], [], []
    count = 0
    # The three steep headwall joints reach the divide at different
    # angles. The broken ends of the first and last beds are staggered
    # in depth, so one cheek of the eastern joint hides the other.
    # Width, reach, thickness, free height, lateral and uphill offsets
    # are in metres. Rake leans the stone across the joint, and the
    # last two numbers give the length and gradient of the bevel.
    for head, lean, plates in (
        (
            133.0,
            0.18,
            (
                (-3.8, 5.8, 3.3, 1.28, -0.46, 5.7, -0.50, 0.62, 1.20),
                (12.2, 5.2, 5.6, 2.04, 0.48, -3.25, 0.57, 1.71, 1.16),
            ),
        ),
        (
            163.8,
            0.13,
            (
                (-11.1, 9.6, 5.6, 2.18, 0.52, 0, 0, 3.1, 0.94),
                (4.9, 7.2, 4.2, 1.12, 0.62, 0, 0.12, 1.73, 0.83),
            ),
        ),
        (
            183.7,
            -0.05,
            (
                (-5.8, 7.7, 4.3, 1.58, -1.71, 8.8, -0.16, 1.7, 0.64),
                (10.2, 7.4, 4.9, 2.21, -1.57, -3.6, 0.23, 1.9, 0.75),
            ),
        ),
        # The shoulder joints at 16, 73 and 103 m turn east towards
        # the viewer. Only one low, sloping lip remains on each bed.
        (-24.6, -0.53, ((-8.7, 4.3, 3.4, 1.24, -0.5, 1.6, -0.42, 1.6, 0.69),)),
        (52.9, -0.88, ((11.6, 5.6, 3.8, 1.52, -0.75, 1.1, 0.38, 2.8, 0.55),)),
        (98.1, -0.56, ((7.8, 3.5, 2.7, 1.27, -0.3, 1.15, 0.21, 1.7, 0.72),)),
    ):
        j = np.argmin(abs(east - head))
        for width, run, thick, free, offset, drift, rake, bevel, slope in plates:
            point, tri = blocks.weather(rng, 2.75 * abs(width))
            along, across, up = point.T
            side = np.sign(width)
            near = side * along
            t = (near - near.min()) / np.ptp(near)
            advance = run * (across - 0.59)
            rise = 0.17 * advance + thick * (up - 0.61 * t)
            rise -= slope * np.maximum(0, bevel - abs(width) * t)
            dy = advance + drift
            dx = side * offset + width * t + lean * dy + rake * rise
            k = np.argmin(abs(east - head - width))
            dip = (height[k] - height[j]) / (east[k] - east[j])
            dz = dip * dx + rise
            stone = np.stack((east[j] + dx, north[j] + dy, height[j] + dz), axis=1)
            # Follow the local skyline. The lower bed remains buried
            # without displacing any of the underlying headwall.
            base = stone[:, 1] * np.interp(stone[:, 0] / stone[:, 1], bearing, pitch)
            stone[:, 2] += free - np.max(stone[:, 2] - base)
            vertices.append(stone)
            faces.append(tri + count)
            joints.extend([rng.uniform(0.31, 0.68)] * len(stone))
            count += len(stone)
    name = rock.name + " · Summit beds"
    mesh = bpy.data.meshes.new(name)
    blocks.populate(mesh, vertices, faces)
    grain = mesh.attributes.new("Bed joints", "FLOAT", "POINT")
    grain.data.foreach_set("value", np.asarray(joints, np.float32))
    sky = mesh.attributes.new("Sky exposure", "FLOAT", "POINT")
    sky.data.foreach_set("value", np.full(count, 0.92, np.float32))
    mesh.materials.append(rock.data.materials[0])
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.matrix_world = rock.matrix_world.copy()


def apply(scene, survey, strata):
    if __package__:
        from . import ledge as ledges
        from . import talus
    else:
        import ledge as ledges
        import talus
    name = "Ochre ridge"
    obj = scene.objects[name]
    data = obj.data
    cols = data.loops[3].vertex_index
    p = np.empty((len(data.vertices) // cols, cols, 3), np.float32)
    data.vertices.foreach_get("co", p.ravel())
    arrays = {}
    for key in ("Scree", "Bed joints", "Fresh snow"):
        arr = arrays[key] = np.empty(p.shape[:2], np.float32)
        data.attributes[key].data.foreach_get("value", arr.ravel())
    runoff, spread, ledge = wall(p, *arrays.values(), survey, strata)
    _rib_beds(
        p,
        survey,
        strata,
        arrays["Bed joints"],
        runoff,
        ledge,
        arrays["Scree"],
        spread,
        arrays["Fresh snow"],
    )
    ledges.apply(p, survey, strata, arrays["Bed joints"], ledge)
    data.attributes.new("Runoff", "FLOAT", "POINT")
    arrays["Runoff"] = runoff
    data.attributes.new("Deposited stone", "FLOAT", "POINT")
    arrays["Deposited stone"] = spread
    data.attributes.new("Limestone bed", "FLOAT", "POINT")
    arrays["Limestone bed"] = ledge
    data.vertices.foreach_set("co", p.ravel())
    for label, v in arrays.items():
        data.attributes[label].data.foreach_set("value", v.ravel())
    data.update()
    scene.view_layers[0].update()
    talus.build(
        scene, name, p, data.materials[0], arrays["Scree"], arrays["Bed joints"]
    )
    _rim_stones(scene, obj, p)
