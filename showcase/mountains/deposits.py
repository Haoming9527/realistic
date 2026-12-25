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


def frost_line(name, coords, cover, focal, horizon):
    """Settle a thin first fall on connected slopes, in the lee of ridges."""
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
    if name in ("East arete", "Far divide"):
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
