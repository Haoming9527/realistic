"""Follow limestone beds through the shoulder, eastern returns and high divide."""

import numpy as np

from . import escarpment, spurs
from .drainage import _drainage, ramp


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
