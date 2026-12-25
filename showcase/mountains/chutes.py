"""Local drainage and debris aprons on the flanks of the pass."""

import numpy as np


# Head bearing (frame column), elevation, fall, lateral run, half-width,
# incision and tributary side. Distances and elevations are in metres.
_BEDS = {
    "Ochre ridge": (
        (820, 77, 252, -91, 46, 60, -1),
        (1080, 126, 314, -154, 32, 88, 1),
        (1219, 118, 270, 121, 54, 90, -1),
        (1273, 84, 261, 61, 26, 57, 1),
        (966, 92, 221, -122, 21, 51, 1),
        (1498, 162, 238, 69, 33, 49, -1),
        (1637, 125, 141, -32, 21, 46, 1),
        (1814, 78, 83, -18, 36, 36, -1),
    ),
    "Western spur": (
        (259, 39, 110, -43, 14, 16, -1),
        (346, 27, 153, 49, 21, 20, 1),
    ),
    "High saddle": (
        (1474, -79, 89, -37, 13, 14, 1),
        (1553, -62, 97, -15, 18, 26, -1),
        (1638, -55, 146, 48, 19, 35, 1),
        (1594, -47, 130, -35, 12, 20, -1),
        (1787, -43, 100, -33, 25, 25, -1),
        (1818, -96, 65, -22, 10, 11, 1),
    ),
    "East shoulder": (
        (1606, -4, 56, -26, 9, 10, -1),
        (1667, -10, 59, 20, 11, 13, 1),
    ),
}


def _fade(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def carve(name, coords, cover, grain, focal, horizon):
    """Cut ravines along the camera rays, preserving the projected outline."""
    if name not in _BEDS:
        return

    x, y, z = np.moveaxis(coords, -1, 0)
    u, v = 960 + focal * x / y, horizon - focal * z / y
    col = np.clip(np.rint(u).astype(np.int32), 0, 1919)
    crest = np.full(1920, np.inf, dtype=v.dtype)
    np.minimum.at(crest, col.ravel(), v.ravel())
    below = v - crest[col]
    change = np.zeros_like(y)

    for head, top, fall, run, width, depth, side in _BEDS[name]:
        # Leave the first seven pixels of each local crest untouched.
        area = (
            (below > 7)
            & (z < top)
            & (z > top - 1.58 * fall)
            & (np.abs((u - head) * y / focal) < 1.6 * abs(run) + 4 * width)
        )
        down = top - z[area]
        t = down / fall
        rim = _fade((below[area] - 7) / 26)
        if name == "Ochre ridge":
            rim *= _fade((v[area] - 780) / 63)

        # Bends at broken ledges, then a short tributary joining the
        # deeper bed. Keep the two banks unequal through the bend.
        phase = down + 0.73 * head
        bend = 0.23 * width * np.sin(phase / 17) + 0.97 * np.sin(phase / 5.2)
        across = (u[area] - head) * y[area] / focal - run * t - bend
        across += 0.32 * np.sin(phase / 1.6) + 0.29 * (grain[area] - 0.5)
        span = width * (0.51 + 0.54 * t + 0.12 * np.sin(phase / 9))
        bank = np.abs(across) / span
        trough = np.maximum(0, 1 - bank + 0.19 * side * across / span) ** 1.6
        fork = across - side * (0.60 - t) * fall * 0.64
        arm = np.maximum(0, 1 - np.abs(fork) / (0.43 * width)) ** 1.5
        arm *= _fade((t - 0.13) / 0.23) * _fade((0.69 - t) / 0.19)
        scour = (
            np.maximum(trough, 0.52 * arm) * _fade(t / 0.36) * _fade((1.08 - t) / 0.33)
        )

        # Ridges of coarse debris diverge from the throat of each cut.
        spread = width * 0.41 + np.maximum(down - fall * 0.81, 0) * 0.51
        slope = across / spread
        fan = np.maximum(0, 1 - slope**2) ** 2
        fan *= _fade((t - 0.79) / 0.30) * _fade((1.58 - t) / 0.41)
        fan *= 0.88 - 0.12 * np.cos(13 * slope + bend / width)
        # Below the cliff, converge towards a shallower slope where
        # several stream beds join. A thin shelf caps the head of each fan.
        if name == "Ochre ridge":
            change[area] += depth * rim * (0.17 * scour - 0.43 * fan)
            cover[area] *= 1 - rim * np.clip(0.38 - fan + 0.62 * bank, 0, 0.49)
        else:
            change[area] += depth * rim * (0.34 * scour - 0.32 * fan)
        cover[area] += rim * (fan * (1 - cover[area]) - 0.67 * scour * cover[area])
        grain[area] += rim * (
            0.42 * fan - (0.18 if name == "Ochre ridge" else 0.49) * scour
        )

    coords *= (1 + change / y)[..., None]


def escarpment(name, coords, focal, horizon, survey=None):
    """Break the long saddle overhang and open wedges across the main buttress."""
    if name not in ("High saddle", "Ochre ridge", "Western spur"):
        return
    if __package__:
        from .erosion import planar
    else:
        from erosion import planar

    if name == "Western spur":
        x, y, z = coords.reshape(-1, 3).T
        u, v = 960 + focal * x / y, horizon - focal * z / y
        col = np.clip(np.rint(u).astype(int), 0, 1919)
        top = np.full(1920, np.inf)
        np.minimum.at(top, col, v)
        below = v - top[col]
        select = (below > 4) & (u < 700) & (u > -7) & (v < 1520)
        a, b, c = x[select], y[select], z[select]
        fade = _fade((below[select] - 4) / 33) * _fade((690 - u[select]) / 170)
        strike = a - 0.35 * c + 0.15 * b
        joint = planar(strike / 26, c / 59, 312)
        cut = planar((a + 0.11 * c) / 5, c / 7, 314)
        line = (
            c
            - 0.38 * a
            + 0.23 * (b - 4400)
            + 4 * joint
            + 2.5 * np.tanh(joint * 14)
            + 1.4 * cut
        )
        bands = planar((strike - 1.7 * joint) / 42, line / 11, 316)
        broken = _fade((planar(strike / 49, c / 24, 391) + 0.41) * 1.4)
        ledge = broken * (3.1 * np.tanh(bands * 6) + 2.9 * bands) - 5.5 * np.exp(
            -np.abs(joint) * 22
        )
        coords.reshape(-1, 3)[select] *= (1 - fade * (ledge + 1.3 * cut) / b)[:, None]
        return
    if name == "Ochre ridge":
        # The source transects double back at overhangs. A second
        # displacement of those folds would extrude each seam twice.
        # Relax the sampling grid below the shoulder before cutting it.
        x, y, z = np.moveaxis(coords, -1, 0)
        u, v = 960 + focal * x / y, horizon - focal * z / y
        margin = _fade((v - 807 - 0.21 * np.maximum(0, 980 - u)) / 104)
        margin *= _fade((u - 527) / 154) * _fade((1480 - u) / 143)
        margin *= _fade((v - v.min(axis=0) - 21) / 42)
        for field, target in ((u, x), (v, z)):
            plane = field
            for r in (1, 2, 4, 8, 16, 32, 16, 8):
                for axis in (0, 1):
                    idx = np.arange(plane.shape[axis])
                    plane = (
                        plane.take(idx - r, axis, mode="clip")
                        + 2 * plane
                        + plane.take(idx + r, axis, mode="clip")
                    ) * 0.25
            offset = margin * (plane - field) * y / focal
            target += offset if target is x else -offset
    x, y, z = coords.reshape(-1, 3).T
    u, v = 960 + focal * x / y, horizon - focal * z / y
    if name == "High saddle":
        active = (v > 1070) & (v < 1260) & (u > 1400) & (u < 1880)
        a, b, c = x[active], y[active], z[active]
        # The high saddle doubles back below a rock cap. A smooth,
        # continuous overhang stretches a whole row of the measured grid.
        # Fill behind the edge and open it along offset, inclined joints.
        shelf = _fade((c + 147) / 39) * _fade((-c - 69) / 19)
        shelf *= _fade((a - 241) / 32) * _fade((444 - a) / 74)
        crease = planar((a + 0.34 * c) / 8.3, (c - 0.27 * a) / 6.2, 607)
        wedge = planar((a - 0.29 * c) / 19, (c + 0.15 * a) / 24, 611)
        fold = 5 * wedge + 2.1 * crease + 1.7 * np.tanh(crease * 5)
        depth = shelf * (fold + 0.82 * (3641 - 0.29 * (a - 309) - b))
    else:
        active = (v > 790) & (v < 1740) & (u > 580) & (u < 1450)
        a, b, c = x[active], y[active], z[active]
        # Reconstruct the lower face as a folded limestone section.
        # The surveyed upper ridge anchors the edge of this new formation.
        # Measure in metres on an inclined section through the massif.
        base = 4890.0
        east = a * base / b
        z = c * base / b
        ramp = _fade((v[active] - 789 - 0.20 * np.maximum(0, 980 - u[active])) / 123)
        ramp *= _fade((u[active] - 580) / 207) * _fade((1450 - u[active]) / 153)
        # The wall faces into the valley. Bring in the actual drainage
        # of a north-facing survey slope in its own coordinate system.
        # Only remove the survey's mean slope. Large incisions and the
        # smaller flutes converging into them share the same fall line.
        flank = east - 0.13 * z
        rubble = planar(east / 1.6, z / 1.5, 820)
        steps = planar((east + z * 0.32) / 7, (z - 0.41 * east) / 4, 733)
        blocks = planar(flank / 23, (z + 0.24 * east) / 31, 702)
        relief = 5.3 * blocks + 1.35 * steps + 0.58 * rubble
        if survey is not None:
            if __package__:
                from .erosion import outcrops, survey_detail
            else:
                from erosion import outcrops, survey_detail
            small = survey_detail(survey)
            # Trace obliquely down the fall line, interpolating the
            # elevation independently of the perspective projection.
            row = 1135 + (0.81 * z - 0.59 * east) / 1.64
            col = 1786 - (0.59 * z + 0.81 * east) / 1.64
            row, col = (
                np.clip(row, 0, survey.shape[0] - 2),
                np.clip(col, 0, survey.shape[1] - 2),
            )
            i, j = row.astype(int), col.astype(int)
            t, q = row - i, col - j
            h = (1 - t) * ((1 - q) * survey[i, j] + q * survey[i, j + 1]) + t * (
                (1 - q) * survey[i + 1, j] + q * survey[i + 1, j + 1]
            )
            plane = np.stack((np.ones_like(z), east, z), axis=-1).astype(np.float64)
            mean = plane @ np.linalg.solve(plane.T @ plane, plane.T @ h)
            fines = outcrops(small, flank, -z, (808, 2488), 0.38, reflect=True)
            relief += 0.51 * (h - mean) + 0.68 * fines
        # Continuous face between the weathered ribs. An oblique
        # section of the survey supplies the ends of intersecting beds.
        if survey is not None:
            exposed = outcrops(
                small,
                east + 0.44 * z,
                -z + 0.13 * east,
                (959, 1847),
                0.77,
                reflect=True,
            )
            relief += 0.47 * exposed
        drainage = planar((east - 0.13 * z + 4.8 * blocks) / 71, z / 151, 7183)
        shape = base + z * 1.02 - 83 * np.abs(drainage) + 0.0017 * east**2
        depth = ramp * (shape - b - relief)
    coords.reshape(-1, 3)[active] *= (1 + depth / b)[:, None]


def resample(name, coords, cover, grain, focal, horizon, exposure=None):
    """Space vertices around the saddle bend by distance along its surface."""
    if name not in ("High saddle", "Ochre ridge"):
        return
    if __package__:
        from .erosion import planar
    else:
        from erosion import planar

    # The two lower corners of a survey cell can bridge a whole cliff
    # face. Move samples down from the cap and up from the apron.
    lo_v, hi_v = (1060, 1280) if name == "High saddle" else (790, 1340)
    lo_u, hi_u = (1270, 2050) if name == "High saddle" else (550, 1530)
    fields = (cover, grain) if exposure is None else (cover, grain, exposure)
    for j in range(coords.shape[1]):
        p = coords[:, j]
        x, y, z = p.T
        u = 960 + focal * x / y
        v = horizon - focal * z / y
        band = (v > lo_v) & (v < hi_v) & (u > lo_u) & (u < hi_u)
        if not band.any():
            continue
        indices = np.flatnonzero(band)
        lo, hi = indices[0], indices[-1] + 1
        sample = p[lo:hi]
        distance = np.linalg.norm(np.diff(sample, axis=0), axis=1)
        path = np.r_[0, distance.cumsum(dtype=float)]
        # Average the sampling rate over a local run of beds.
        rate = path
        for radius in (1, 2, 4, 8, 16, 16):
            left, right = (
                np.pad(rate, radius, mode="edge")[: -2 * radius],
                np.pad(rate, radius, mode="edge")[2 * radius :],
            )
            rate = (left + right + 2 * rate) / 4
        fade = _fade((v - lo_v) / 73) * _fade((hi_v - v) / 60)
        fade *= _fade((u - lo_u) / 101) * _fade((hi_u - u) / 80)
        fade *= _fade((v - v.min() - 12) / 26)
        sample_at = path + (rate - path) * fade[lo:hi]
        # A varying fade can reverse samples on a steep lip. Reserve a
        # fraction of each old edge, then clamp the original path between
        # monotone bounds. This leaves every zero-fade point in place.
        spacing = 0.01 * path
        target = sample_at - spacing
        if np.any(np.diff(target) < 0):
            lower = np.minimum.accumulate(target[::-1])[::-1]
            upper = np.maximum.accumulate(target)
            sample_at = spacing + np.clip(path - spacing, lower, upper)
        for channel in (*sample.T, *(field[lo:hi, j] for field in fields)):
            channel[:] = np.interp(sample_at, path, channel)
    # Small, independent joint offsets remove alignment to cell diagonals.
    x, y, z = np.moveaxis(coords, -1, 0)
    v = horizon - focal * z / y
    power = _fade((v - lo_v) / 84) * _fade((hi_v + 50 - v) / 115)
    power *= _fade((v - v.min(axis=0) - 10) / 32)
    area = power > 0
    a, c = x[area] + y[area] * 0.17, z[area]
    f = planar(a / 4.3, (c + 0.21 * a) / 3.2, 1726)
    small = planar(a / 1.3, c / 1.6, 1747)
    rng = np.random.default_rng(3791)
    x[area] += power[area] * rng.uniform(-0.18, 0.18, len(a))
    z[area] += power[area] * rng.uniform(-0.19, 0.19, len(a))
    y[area] += power[area] * (1.15 * f + 0.49 * small)


def valley(name, coords, focal, horizon):
    """Separate the spurs that project into the inversion from their headwalls."""
    if name not in ("Ochre ridge", "Western spur"):
        return
    if __package__:
        from .erosion import planar
    else:
        from erosion import planar
    x, y, z = coords.reshape(-1, 3).T
    u, v = 960 + focal * x / y, horizon - focal * z / y
    col = np.clip(np.rint(u).astype(int), 0, 1919)
    rim = np.full(1920, np.inf)
    np.minimum.at(rim, col, v)
    face = v - rim[col]
    if name == "Ochre ridge":
        zone = (u > 506) & (u < 1510) & (v > 772) & (v < 1620) & (face > 31)
        width = _fade((u[zone] - 506) / 131) * _fade((1510 - u[zone]) / 197)
        toe = _fade((v[zone] - 775 - 0.16 * np.maximum(0, 996 - u[zone])) / 206)
        weight = width * toe * _fade((face[zone] - 31) / 36)
        a, c = (u[zone] - 960) * 0.70, (v[zone] - 802) * 0.7
        lateral = planar(a / 30, c / 63, 736)
        a = a + 22 * lateral + 5.1 * planar(a / 12, c / 14, 738)
        depth = np.zeros_like(a)
        for root, pitch, span, reach, run in [
            (-241, -0.12, 54, 112, 194),
            (-154, 0.24, 51, 187, 321),
            (16, -0.48, 43, 123, 127),
            (39, 0.07, 34, 209, 392),
            (147, -0.25, 64, 144, 259),
            (186, 0.38, 76, 98, 319),
        ]:
            delta = a - root - c * pitch + 0.00047 * c * c
            buttress = _fade(
                1 - np.maximum(delta * 1.1, -delta * 0.86) / (span + c * 0.057)
            )
            depth += reach * 0.57 * buttress * _fade((run + 114 - c) / 121)
        # Narrow, connected runnels incise across the dip. Pairs of
        # tributaries cut through separate layers to meet at the same bed.
        for root, pitch, span, reach, run in [
            (-114, -0.51, 13, 35, 281),
            (13, -0.30, 19, 47, 327),
            (76, 0.14, 8, 13, 199),
            (109, 0.35, 15, 42, 255),
        ]:
            bend = 4 * planar(a / 31, c / 27, 131) + 1.5 * planar(a / 6, c / 7, 120)
            segment = (u[zone] - 960) * 0.7 - root - pitch * c + bend
            branch = segment - (0.68 * run - c) * (0.49 if pitch > 0 else -0.32)
            throat = _fade(1 - np.abs(segment) / (span + 0.02 * c))
            throat = np.maximum(
                throat,
                0.63
                * _fade(1 - np.abs(branch) / (span * 0.63))
                * _fade((0.72 * run - c) / 21),
            )
            depth -= reach * throat * _fade((run - c) / 58)
        # Dipping ledges expose their sides to the camera. Move in
        # world space so each front corner can occlude its neighbour.
        dip = c + 0.31 * a + 2.2 * planar(a / 19, c / 45, 919)
        weather = planar(a / 38, dip / 11, 918)
        depth += 6.4 * weather + 2.3 * np.tanh(weather * 5)
        displacement = depth * weight
        x[zone] += 0.21 * displacement
        y[zone] -= displacement
        z[zone] += 0.105 * displacement
        return
    else:
        zone = (u > 0) & (u < 680) & (face > 8) & (v < 1500)
        weight = _fade((face[zone] - 8) / 31) * _fade((680 - u[zone]) / 143)
        a, c = x[zone], -z[zone]
        r = a + 0.33 * c + 4.2 * planar(a / 12, c / 17, 218)
        wedge = planar(r / 24, c / 68, 221)
        depth = 31 * wedge + 4.3 * np.tanh(wedge * 11) + 1.7 * planar(r / 4, c / 9, 222)
        # Broken, tilted step in the interior of the western spur.
        bed = (u[zone] - 265) * 0.59 + 0.43 * (v[zone] - 864)
        lip = bed + 7.0 * planar(a / 19, c / 21, 236)
        ledge = _fade((lip + 94) / 73) * _fade((66 - lip) / 27)
        depth += 76 * ledge * _fade((357 - c) / 201)
        depth -= 24 * _fade(1 - abs(lip - 78) / 11)
    coords.reshape(-1, 3)[zone] *= (1 - depth * weight / y[zone])[:, None]


def headwall(name, coords, focal, horizon, survey):
    """Separate the lee slope and incise connected valleys below the lit rib."""
    if name != "Ochre ridge":
        return
    if __package__:
        from .erosion import outcrops, planar, survey_detail
    else:
        from erosion import outcrops, planar, survey_detail

    x, y, z = np.moveaxis(coords, -1, 0)
    u, v = 960 + focal * x / y, horizon - focal * z / y
    crest = v.argmin(axis=0)
    front = np.arange(len(v))[:, None] < crest
    station = np.median(u[1050:1180], axis=0)
    span = _fade((station - 458) / 167) * _fade((1550 - station) / 178)

    def shoulder(east):
        return np.interp(
            east,
            [455, 648, 756, 858, 939, 1030, 1130, 1350, 1550],
            [887, 851, 828, 806, 784, 756, 710, 748, 855],
        )

    # The survey runs uphill, over the crest, then back down its far
    # side. Keep that return behind the divide even at a deep incision.
    fall = v - shoulder(u)
    lee = (~front) & (fall > 0) & (span > 0)
    back = span * _fade(fall / 55)
    coords[lee] *= (1 + back[lee] * np.maximum(5360 - y[lee], 0) / y[lee])[:, None]

    # Redistribute the near-side samples before computing new relief.
    # Relax both coordinates on the inclined section, so several folded
    # transects do not project onto the same patch of rock.
    level = v
    for radius in (1, 2, 4, 8, 16, 32, 32):
        for axis in (0, 1):
            i = np.arange(level.shape[axis])
            level = (
                2 * level
                + level.take(i - radius, axis, mode="clip")
                + level.take(i + radius, axis, mode="clip")
            ) * 0.25
    weight = span * _fade(np.minimum(fall, level - shoulder(station)) / 55)
    mask = front & (weight > 0)
    w = weight[mask]
    east = (u + weight * (station - u))[mask]
    down = (v + weight * (level - v))[mask]
    a, b = (east - 1010) * 0.72, (down - 778) * 0.72

    # Long spurs separate the basins. Widen them downhill, letting the
    # banks turn around the same fractures as their tributaries.
    fold = planar((a + 0.13 * b) / 58, b / 105, 1915)
    joint = planar((a - 0.21 * b) / 18, b / 38, 1923)
    rock = survey_detail(survey)
    flutes = outcrops(rock, a + 0.18 * b, b, (783, 2561), 0.86, reflect=True)
    # On the western side that transect crosses a near-vertical scarp.
    # Follow the adjoining, gentler outcrop through the break instead.
    west = _fade((969 - east) / 125) * _fade((201 - b) / 64)
    alt = outcrops(rock, a + 0.29 * b, b, (1156, 2198), 0.72, reflect=True)
    flutes += west * (0.84 * alt - flutes)
    strike = a + 18 * fold + 3.7 * joint - 0.23 * flutes
    strike += (0.18 * b - 9) * np.tanh((b - 158) / 71) * np.sin(a / 54)
    relief = np.zeros_like(a)
    for root, pitch, width, height in [
        (-230, -0.23, 61, 47),
        (-123, -0.37, 48, 69),
        (-66, 0.12, 43, 49),
        (19, -0.11, 62, 79),
        (92, 0.31, 52, 64),
        (210, 0.19, 72, 47),
    ]:
        offset = strike - root - pitch * b
        flank = np.hypot(offset, 4) / (width + 0.076 * b)
        relief += height * np.maximum(1 - flank, 0) ** 1.38

    # Define each branch relative to its main bed and taper it into
    # the confluence. Taking the deeper cut avoids pits at the forks.
    scour = np.zeros_like(a)
    for root, pitch, width, depth, forks in [
        (-173, -0.34, 27, 32, [(164, 0.34), (226, -0.28)]),
        (-91, -0.18, 32, 40, [(120, -0.37), (201, 0.29), (259, -0.36)]),
        (-28, 0.06, 16, 24, [(107, 0.28), (181, -0.24)]),
        (55, 0.17, 37, 47, [(101, 0.44), (151, -0.34), (231, 0.47)]),
        (151, 0.27, 24, 35, [(116, -0.31), (192, 0.46)]),
    ]:
        gap = strike - root - pitch * b
        cut = np.maximum(1 - np.abs(gap) / (width + 0.055 * b), 0) ** 1.6
        for junction, side in forks:
            run = junction - b
            arm = np.maximum(1 - np.abs(gap - side * run) / (0.53 * width), 0) ** 1.5
            cut = np.maximum(
                cut, 0.53 * arm * _fade(run / 12) * _fade((143 - run) / 78)
            )
        scour = np.maximum(scour, depth * cut)

    # Keep the small-scale fluting of the measured face. Broken bedding
    # crosses the flutes and is buried beneath debris in the gullies.
    dip = b + 0.29 * a + 7 * fold + 2.3 * np.tanh(5 * joint) - 0.17 * flutes
    bed = planar(strike / 26, dip / 8.2, 1936)
    chip = planar((strike - 0.35 * dip) / 4.2, dip / 3.6, 1937)
    fracture = planar((strike - 0.37 * b) / 16, (dip + 0.11 * a) / 34, 1938)
    detail = (
        0.78 * flutes + 8.4 * joint + 3.8 * bed + 1.6 * np.tanh(5 * bed) + 1.1 * chip
    )
    detail += 13 * (np.abs(fracture) - 0.33) + 6 * fold

    # The shoulder retreats differently along strike. Match its depth
    # before adding the long incline so the join slopes into the valley
    # even on the short, steep return at the eastern end.
    setback = np.interp(
        east,
        [455, 720, 920, 1130, 1280, 1350, 1405, 1460, 1550],
        [30, 34, 42, 63, 66, 96, 148, 113, 62],
    )
    incline = 5210 - 1.39 * b + 0.00076 * a * a - setback * (1 - 0.58 * _fade(b / 323))
    face = incline - (relief - 0.82 * scour) * _fade((b + 56 + 24 * fold) / 152)
    face -= detail * (1 - 0.36 * _fade(scour / 36))
    y[mask] += w * (face - y[mask])
    x[mask] = (east - 960) * y[mask] / focal
    z[mask] = (horizon - down) * y[mask] / focal


def break_blocks(name, coords, focal, horizon):
    """Open joints through the two foreground crests and deposit their debris."""
    if name not in ("South col", "Near buttress"):
        return
    if __package__:
        from .erosion import planar
    else:
        from erosion import planar
    x, y, z = coords.reshape(-1, 3).T
    u, v = 960 + focal * x / y, horizon - focal * z / y
    col = np.clip(np.rint(u).astype(int), 0, 1919)
    top = np.full(1920, np.inf)
    np.minimum.at(top, col, v)
    inset = v - top[col]
    if name == "Near buttress":
        # The survey doubles back behind the crest. Relax the teeth on
        # the surface grid so the front and back stay separate in depth.
        zone = (inset > 5) & (v < 1540) & (u > -60) & (u < 1980)
        rows, cols = np.nonzero(zone.reshape(coords.shape[:2]))
        if not rows.size:
            return
        i = max(0, rows.min() - 24)
        j = max(0, cols.min() - 24)
        bank = coords[i : rows.max() + 25, j : cols.max() + 25]
        for radius in (1, 2, 4, 8, 8):
            for axis in (0, 1):
                index = np.arange(bank.shape[axis])
                bank = (
                    2 * bank
                    + bank.take(index - radius, axis, mode="clip")
                    + bank.take(index + radius, axis, mode="clip")
                ) * 0.25
        base = bank[rows - i, cols - j]
        rim = _fade((inset[zone] - 5) / 24)
        rim *= _fade((1540 - v[zone]) / 75) * _fade((1980 - u[zone]) / 56)
        face = coords.reshape(-1, 3)[zone]
        face += (base - face) * (0.87 * rim[:, None])

        # Trace the dip through the crown and into the wall. Offset
        # adjacent beds along joints and scour the fractured edges.
        east, north, height = base.T
        across = east + 0.16 * (north - 1830)
        fall = -height - 0.23 * (north - 1830)
        fold = planar(across / 16, fall / 22, 2167)
        strike = across - 0.39 * fall + 2.7 * fold
        joint = planar(strike / 6.7, (fall + 0.21 * across) / 15, 2168)
        dip = fall - 0.37 * across + 2.1 * fold + 0.91 * np.tanh(4 * joint)
        bed = planar((across + 0.28 * fall) / 9.3, dip / 3.7, 2169)
        chip = planar((strike - 0.23 * dip) / 2.2, (dip + 0.53 * bed) / 1.4, 2170)
        scour = _fade(1 - np.abs(joint + 0.12 * chip) / 0.31)
        lip = (1 - scour) * (1.35 * bed + 0.58 * np.tanh(4 * bed + chip))
        relief = 3.8 * fold + 1.9 * joint - 1.55 * scour + lip + 0.52 * chip
        face *= (1 - rim * relief / face[:, 1])[:, None]
        face[:, 0] += rim * (0.17 * joint - 0.23 * lip)
        face[:, 2] += rim * (0.27 * lip + 0.16 * chip - 0.23 * scour)
        coords.reshape(-1, 3)[zone] = face
    else:
        zone = (inset > 7) & (v < 1540) & (u > -60) & (u < 1980)
        weight = _fade((inset[zone] - 7) / 24) * _fade((1540 - v[zone]) / 71)
        a, b = u[zone] * 0.406, v[zone] * 0.406
        along = b + 0.29 * a
        joint = planar((a - 0.62 * b) / 19, along / 41, 2167)
        corner = np.tanh(5 * joint)
        seam = planar(a / 21, (along + 3 * corner) / 7.9, 2168)
        displacement = weight * (3.9 * corner + 8 * joint + 2.1 * np.tanh(4 * seam))
        x[zone] += displacement * 0.14
        y[zone] -= displacement
        z[zone] += 0.097 * displacement

    # Position the heads on weak points between teeth. Each notch opens
    # downslope through a resistant bed, then widens into a debris cone.
    # Heads, lengths and half-widths refer to the full overscan projection.
    west = name == "South col"
    cuts = (
        (
            (81, 1220, 92, -0.29, 13),
            (161, 1183, 138, -0.12, 19),
            (196, 1173, 182, 0.34, 12),
            (251, 1187, 125, 0.21, 16),
            (306, 1253, 133, -0.14, 20),
            (382, 1328, 67, 0.17, 12),
        )
        if west
        else (
            (1587, 1347, 64, 0.19, 13),
            (1642, 1308, 98, -0.37, 17),
            (1679, 1300, 81, 0.12, 12),
            (1745, 1301, 106, 0.42, 21),
            (1816, 1344, 69, 0.15, 13),
        )
    )
    zone = (v < 1540) & (u > -60) & (u < 1980)
    a, b = u[zone], v[zone]
    bend = planar((a - 0.16 * b) / 23, b / 35, 2174)
    bed = b + (0.32 if west else -0.28) * a + 7 * bend
    fracture = planar((a + 0.23 * b) / 11, bed / 6.5, 2175)
    chip = planar((a - 0.18 * b) / 4.2, bed / 3.7, 2176)
    cut = np.zeros_like(a)
    cone = np.zeros_like(a)
    for head, level, length, pitch, width in cuts:
        fall = b - level
        span = width + 0.059 * np.maximum(fall, 0)
        gap = a - head - pitch * fall + 6 * bend + 1.7 * fracture
        throat = np.maximum(0, 1 - np.abs(gap) / span)
        shoulder = _fade((length - fall + 6 * fracture) / (0.39 * length))
        cut = np.maximum(cut, width * throat**1.45 * shoulder)
        apron = fall - 0.63 * length
        fan = _fade(1 - np.abs(gap) / (0.45 * width + 0.47 * np.maximum(apron, 0)))
        fan *= _fade(apron / (0.29 * length)) * _fade(
            (length - apron) / (0.55 * length)
        )
        cone = np.maximum(cone, width * fan)

    # Outward-dipping lips break into short shelves on either bank.
    # Keep the cap at the summits and lower only the fractured clefts.
    rim = _fade((inset[zone] - 4) / 18)
    ledge = planar((a + 0.2 * b) / 37, (bed + 2 * fracture) / 12, 2177)
    lip = rim * np.tanh(4 * ledge + fracture) * _fade((12 - cut - cone) / 10)
    scale = _fade((1540 - b) / 64) * y[zone] / focal
    depth = scale * (6.7 * lip - 1.65 * cut + cone * (0.89 + 0.23 * chip))
    coords.reshape(-1, 3)[zone] *= (1 - depth / y[zone])[:, None]
    z[zone] += scale * (1.9 * lip - (0.62 - 0.38 * rim) * cut + 0.21 * cone * chip)
