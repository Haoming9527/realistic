"""Cut valleys into the flanks of the pass and the main ridge headwall."""

import numpy as np

if "." in __package__:
    from ..erosion import outcrops, planar, survey_detail
else:
    from erosion import outcrops, planar, survey_detail


def _fade(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def valley(name, coords, focal, horizon):
    """Separate the spurs that project into the inversion from their headwalls."""
    if name not in ("Ochre ridge", "Western spur"):
        return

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
