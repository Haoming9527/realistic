"""Resample the north face of the Eiger along oblique survey transects."""

import numpy as np


def north_face(u, path):
    # The grid runs north to south in 2 m cells. Look southeast from
    # above the valley, with the Eiger summit at row 678, column 2724.
    x = (u - 746) * 1.04
    along = np.linspace(-674, 172, 1460)[:, None]
    a = 0.52
    b = np.sqrt(1 - a * a)
    rows = 678 + a * x + b * along
    cols = 2724 - b * x + a * along
    dem = np.load(path, allow_pickle=False)
    color = np.mean(np.load(path.with_name("ortho.npy"), allow_pickle=False), axis=2)
    rows = np.clip(rows, 0, dem.shape[0] - 1.001)
    cols = np.clip(cols, 0, dem.shape[1] - 1.001)
    i, j = rows.astype(np.int32), cols.astype(np.int32)
    dy, dx = rows - i, cols - j

    def sample(data):
        def row(n):
            return data[n, j] * (1 - dx) + data[n, j + 1] * dx

        return row(i) * (1 - dy) + row(i + 1) * dy

    # Construct a reflectance variation from local contrast only.
    # The climate and lighting of the pass are supplied by the scene.
    if __package__:
        from .alpine import neighbor
    else:
        from alpine import neighbor

    average = color
    for step in (1, 2, 4, 8):
        for axis in (0, 1):
            average = (
                2 * average
                + neighbor(average, step, axis)
                + neighbor(average, -step, axis)
            ) * 0.25
    grain = sample(np.clip((color - average) / (average + 30), -0.42, 0.42))
    elevation = sample(dem)
    # Spread abrupt survey jumps so a vertical wall gets multiple
    # samples. Keep all other cells at their measured elevation.
    for step in (5, 3, 2, 1):
        mean = (neighbor(elevation, step, 0) + neighbor(elevation, -step, 0)) * 0.5
        error = mean - elevation
        elevation += 0.66 * np.sign(error) * np.maximum(np.abs(error) - step * 1.2, 0)
    # Temper contour shelves in the interpolated survey without
    # smoothing the aerial texture or the larger projecting buttresses.
    fine = elevation
    for n in (1, 2, 3, 4, 5):
        for axis in (0, 1):
            elevation = 0.25 * (
                neighbor(elevation, n, axis)
                + 2 * elevation
                + neighbor(elevation, -n, axis)
            )
    elevation = 0.24 * fine + 0.76 * elevation
    # Sample steep cliffs by distance over the rock. A single step in
    # the map can cross several storeys on an almost vertical wall.
    elevation = (dem[678, 2724] - elevation) * 0.34
    length = np.hypot(np.diff(elevation, axis=0), 0.34)
    for n in (1, 2, 4, 8, 4, 2):
        length = (length * 2 + neighbor(length, n, 1) + neighbor(length, -n, 1)) * 0.25
    arc = np.concatenate([np.zeros_like(u), np.cumsum(length, 0)])
    arc *= (len(along) - 1) / arc[-1]
    index = np.empty_like(arc)
    line = np.arange(len(along))
    for c in range(arc.shape[1]):
        index[:, c] = np.interp(line, arc[:, c], line)
    start = np.minimum(index.astype(np.int32), len(along) - 2)
    t = index - start

    def stretch(values):
        col = np.arange(u.size)
        return values[start, col] * (1 - t) + values[start + 1, col] * t

    return along[0] + index * (along[1] - along[0]), stretch(elevation), stretch(grain)


def planar(x, y, seed):
    """Piecewise planar joints on a triangular lattice, rotated by the caller."""
    i, j = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
    u, v = x - i, y - j
    grid = np.random.default_rng(seed).uniform(-1, 1, (256, 256))

    def corner(a, b):
        return grid[(i + a) % 256, (j + b) % 256]

    return (
        corner(0, 0) * np.maximum(1 - u - v, 0)
        + corner(1, 1) * np.maximum(u + v - 1, 0)
        + corner(1, 0) * np.minimum(u, 1 - v)
        + corner(0, 1) * np.minimum(v, 1 - u)
    )


def scarps(x, z, seed):
    """Cut a few generations of inclined ribs with finer cross fractures."""
    large = planar((x + 0.083 * z) / 91, (z - 0.17 * x) / 149, seed)
    across = x - 0.23 * z + 23 * large
    bed = z + 0.19 * x + 5.1 * large
    split = planar(across / 32, bed / 77, seed + 1)
    side = planar((bed + 0.41 * across) / 29, (across - 1.7 * split) / 21, seed + 2)
    lip = planar((across - 0.24 * bed) / 8, (bed + 2.6 * side) / 9, seed + 3)
    fine = planar((across - 1.8 * lip) / 2.44, (bed + 0.25 * across) / 4, seed + 4)
    # The gullies penetrate the bedding, exposing deeper beds at the edges.
    cut = np.maximum(0, 1 - np.abs(split + 0.04 * side) * 4.1)
    cap = np.minimum(1, np.abs(large) * 2.2 + 0.21) * (1 - 0.66 * cut)
    broken = cap * (4.1 * side + 2.44 * np.abs(lip) + 1.31 * fine)
    return 7.5 * large - cut * (3.7 + 2.08 * side) + broken, cap, fine


def channels(x, fall, seed):
    """Advect fine tributaries down the watershed defined by larger ridges."""
    cross = x + 0.14 * fall
    slope = np.zeros_like(cross)
    excursion = np.zeros_like(cross)
    for generation, (width, skew) in enumerate(
        [(116, -0.07), (57, 0.13), (27, -0.22), (12, 0.17), (6, -0.17), (2.8, 0.14)]
    ):
        # Each tributary tips into its parent channel and loses depth
        # as it approaches the outlet. Breaks alternate sides of a rib.
        along = fall + 0.16 * x + 0.41 * slope
        gully = planar(
            (cross + skew * along) / width, along / (width * 2.37), seed + generation
        )
        groove = 0.83 * np.abs(gully) - 0.14 * gully
        slope += width**0.84 * (groove - 0.29)
        excursion += width**0.84 * np.maximum(0, 0.31 - np.abs(gully))
        cross += width * (0.19 * gully - 0.23 * groove)
    return slope, excursion


def runoff(u, level, crest, distance):
    """Route water down successive elevation contours on the exposed wall."""
    if __package__:
        from .alpine import neighbor
    else:
        from alpine import neighbor

    def blur(a, steps):
        for step in steps:
            for axis in (0, 1):
                a = 0.25 * (2 * a + neighbor(a, step, axis) + neighbor(a, -step, axis))
        return a

    cols = u.shape[1]
    heights = np.arange(714, 1490, 1.35)
    wall = np.zeros((len(heights), cols), dtype=np.float32)
    for j in range(cols):
        high = np.argmin(level[:, j])
        down = level[high::-1, j]
        wall[:, j] = np.interp(
            heights, np.maximum.accumulate(down), distance[high::-1, j]
        )

    # At constant height a recess has a longer sight line. A parcel on
    # a sloping wall flows toward it. Preserve momentum over small chips.
    active = heights[:, None] >= crest
    flow = np.zeros_like(wall)
    rain = np.random.default_rng(420).uniform(0.42, 1.58, wall.shape).astype(np.float32)
    hill = blur(wall, (1, 2, 4, 8))
    for scale in (1.0, 0.48):
        surface = hill + 0.44 * (wall - hill)
        grade = np.gradient(surface, axis=1)
        water = np.zeros(cols)
        speed = np.zeros(cols)
        line = np.arange(cols)
        for i in range(len(heights)):
            water = (water + rain[i]) * active[i]
            flow[i] = water
            speed = 0.58 * speed + 0.42 * 1.7 * np.tanh(grade[i] * 0.86)
            dest = np.clip(line + speed, 0, cols - 1.01)
            left = dest.astype(np.int32)
            share = dest - left
            carry = water * speed

            def advect(fill, left=left, share=share):
                return np.bincount(
                    left, fill * (1 - share), minlength=cols
                ) + np.bincount(left + 1, fill * share, minlength=cols)

            water = advect(water) * 0.998
            speed = advect(carry) / np.maximum(water, 0.01)
        # Large catchments open wider below tributary junctions. Include
        # the rock between gullies in the coarser wall, retaining ribs.
        floor = np.sqrt(np.minimum(flow, 9000))
        incision = 0.92 * blur(floor, (1, 2, 3)) + 2.43 * blur(floor, (1, 2, 4, 8, 12))
        hill += scale * incision
    floor = np.log1p(flow) / 9
    wall_cut = hill - blur(wall, (1, 2, 4, 8))
    deposit = blur(floor, (1, 2, 3))
    t = np.clip((level - heights[0]) / 1.35, 0, len(heights) - 1.01)
    i = t.astype(np.int32)
    c = np.arange(cols)

    def sample(field):
        return field[i, c] + (t - i) * (field[i + 1, c] - field[i, c])

    return sample(wall_cut), sample(deposit)


def limestone(east, down, seed):
    """Projecting buttresses with bedding interrupted by two oblique faults.

    The edge of a hard bed forms a step over a weaker layer. Each fault
    offsets all the beds it passes through together. Work in metres.
    """
    sweep = planar(east / 151, down / 205, seed)
    warped = east + 42 * sweep - down * 0.17
    hinge = planar(warped / 61, (down + 0.23 * east) / 172, seed + 1)
    spur = planar((warped + 9 * hinge) / 32, (down - 0.19 * east) / 79, seed + 2)
    ribs = np.abs(hinge + spur * 0.28)
    heights = down + 0.105 * east + 12 * sweep + 2.9 * hinge
    heights += 6.1 * np.tanh(hinge * 11) + 2.8 * np.tanh(spur * 8)
    heights += 0.61 * planar(warped / 8, down / 12, seed + 3)
    # Offset joints run along strike. Hard beds narrow or pinch out.
    rng = np.random.default_rng(seed)
    breaks = np.cumsum(rng.gamma(2, 5.9, 1024)) - 4500
    hardness = rng.uniform(0.14, 1, len(breaks))
    k = np.clip(np.searchsorted(breaks, heights), 1, len(breaks) - 1)
    start, end = breaks[k - 1], breaks[k]
    fraction = (heights - start) / (end - start)
    face = np.clip((end - start) / 5, 0.24, 2.45) * hardness[k]
    bench = np.minimum(1, (heights - start) / 1.85) - fraction
    # Fractures across the exposed lower lip shed thin flakes.
    plates = planar(warped / 7.2, heights / 4.7, seed + 4)
    # A resistant bed is only exposed in patches. Fracture zones
    # detach whole lengths of the edge. Finer debris hides the rest.
    bedding = planar(warped / 29.4, heights / 17, seed + 5)
    exposure = np.clip(1.93 * bedding + 0.84 * plates - 0.05, 0, 1)
    intact = np.clip(3.28 * ribs - 0.23, 0, 1)
    cap = face * bench * exposure * intact * np.clip(1.6 * hardness[k] - 0.4, 0, 1)
    # Small local faults remain angular where the larger lip is lost.
    spur += 0.25 * planar((warped + down * 0.45) / 19, heights / 21, seed + 6)
    ribs = np.abs(hinge + 0.32 * spur + 0.04 * bedding + 0.015 * plates)
    return 49 * (np.minimum(0.75, ribs) - 0.29) + 28 * sweep, cap, hardness[k]


def survey_detail(dem):
    """Relief of a surveyed outcrop after removing its underlying slope.

    Each sample is in 2 m cells. Bend it around the host ridge in rock
    coordinates. Retain the local fluting without adding another summit.
    """

    def relief_grid():
        grid = dem.astype(np.float32, copy=False)
        # Removing the local trend also avoids copying the survey's
        # orientation with respect to the camera into this rock face.
        plane = grid
        for width in (1, 2, 4, 8, 16, 32, 16):
            for axis in (0, 1):
                plane = (
                    2 * plane
                    + np.roll(plane, width, axis)
                    + np.roll(plane, -width, axis)
                ) * 0.25
        return grid - plane

    return relief_grid()


def outcrops(data, x, fall, origin, scale, reflect=False):
    """Drape physical relief from two oblique survey transects."""

    def extend(value, length):
        # Continue a folded transect back into measured relief. Clamping
        # a long run at the last row extrudes it into perfectly straight ribs.
        span = length - 193
        return 96 + span - np.abs((value - 96) % (2 * span) - span)

    def lookup(r, c):
        if reflect:
            r, c = extend(r, data.shape[0]), extend(c, data.shape[1])
        row = np.clip(r, 96, data.shape[0] - 97)
        col = np.clip(c, 96, data.shape[1] - 97)
        i, j = row.astype(np.int32), col.astype(np.int32)
        f, g = row - i, col - j
        return (1 - g) * ((1 - f) * data[i, j] + f * data[i + 1, j]) + g * (
            (1 - f) * data[i, j + 1] + f * data[i + 1, j + 1]
        )

    i, j = origin
    r = (0.53 * x - 0.85 * fall) / scale
    c = (-0.85 * x - 0.53 * fall) / scale
    broad = lookup(i + r, j + c)
    fine = lookup(1214 + 1.88 * r - c, 1835 + 1.88 * c + r)
    return scale * (41 * np.tanh(broad / 63) + 16 * np.tanh(fine / 49))
