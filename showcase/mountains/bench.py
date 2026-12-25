"""Rebuild the folded bench below the east pass."""

import numpy as np

if __package__:
    from .chutes import _fade
    from .erosion import planar
else:
    from chutes import _fade
    from erosion import planar


def adjust(name, coords, focal, horizon):
    """Fair the stretched survey cells and expose jointed rock under the lip."""
    if name != "High saddle":
        return

    x, y, z = np.moveaxis(coords, -1, 0)
    u, v = 960 + focal * x / y, horizon - focal * z / y
    col = np.clip(np.rint(u).astype(np.int32), 0, 1919)
    crest = np.full(1920, np.inf, dtype=v.dtype)
    np.minimum.at(crest, col.ravel(), v.ravel())
    weight = _fade((u - 1390) / 85) * _fade((1850 - u) / 87)
    weight *= _fade((v - 1068) / 43) * _fade((1244 - v) / 58)
    weight *= _fade((v - crest[col] - 15) / 29)
    rows, cols = np.nonzero(weight)
    if not rows.size:
        return

    # Work in survey space. Smoothing in elevation or projected height
    # would collapse the two sides of the overhang onto the same plane.
    top, left = max(0, rows.min() - 52), max(0, cols.min() - 52)
    bank = coords[top : rows.max() + 53, left : cols.max() + 53]
    for radius in (1, 2, 4, 8, 16, 12, 6):
        for axis in (0, 1):
            index = np.arange(bank.shape[axis])
            bank = (
                2 * bank
                + bank.take(index - radius, axis, mode="clip")
                + bank.take(index + radius, axis, mode="clip")
            ) * 0.25
    rock = bank[rows - top, cols - left]
    east, depth, height = rock.T

    # A section oblique to the fold continues over the cap, down the
    # steep face and across its toe. Cross joints offset the ends of beds.
    strike = east + 0.21 * height + 0.13 * (depth - 3640)
    dip = height + 0.36 * (depth - 3640) - 0.23 * east
    fault = planar(strike / 19, dip / 33, 481)
    split = np.clip(6 * fault, -1, 1)
    bed = planar((strike + 0.42 * dip) / 13, (dip + 3 * split) / 7, 483)
    chip = planar((strike - 0.33 * dip) / 3.1, (dip + bed) / 2.3, 487)
    relief = 7.5 * fault + 1.7 * split + 3.7 * bed + 1.1 * chip
    east += 0.17 * relief
    depth -= relief
    height += 0.38 * relief + 0.64 * chip
    source = coords[rows, cols]
    coords[rows, cols] = source + weight[rows, cols, None] * (rock - source)


def ledges(name, coords, focal, horizon):
    """Expose the ends of oblique limestone beds on the eastern spur."""
    if name not in ("High saddle", "East shoulder"):
        return
    x, y, z = coords.reshape(-1, 3).T
    u, v = 960 + focal * x / y, horizon - focal * z / y
    # Keep the overscan columns distinct as slabs can shift into frame.
    col = np.clip(np.rint(u).astype(np.int32), 0, 2011)
    rim = np.full(2012, np.inf)
    np.minimum.at(rim, col, v)
    inset = v - rim[col]
    region = (u > 1080) & (u < 2010) & (v < 1537) & (inset > 7)
    weight = _fade((inset[region] - 7) / 37) * _fade((u[region] - 1080) / 127)
    weight *= _fade((1537 - v[region]) / 80) * _fade((2010 - u[region]) / 86)
    a = 0.54 * (u[region] - 1550)
    b = 0.54 * (v[region] - 1140)
    # Cross joints split the long ribs into blocks. Follow the actual
    # elevation here so a break wraps around folded faces of the survey.
    rib = a + 0.48 * b + 4.6 * planar(a / 23, b / 34, 741)
    fall = -z[region] + 0.24 * a
    block = planar((rib - 0.31 * b) / 15, fall / 9.4, 743)
    flake = planar((rib + block) / 5.7, (fall + 0.42 * a) / 3.6, 747)
    joint = planar(rib / 39, b / 103, 92) + 0.092 * block + 0.034 * flake
    throw = np.tanh(10 * joint)
    dip = b + 0.21 * a + 5.1 * throw + 1.1 * planar(rib / 11, b / 16, 94)
    dip += 1.7 * np.tanh(4 * block) + 0.64 * flake
    bank = planar((a - 0.37 * b) / 56, dip / 12.8, 311)
    # Where a block has spalled away the ledge recedes. Leave a narrow
    # notch at its root to catch the shadow of the surviving cap.
    intact = _fade(0.57 + 1.6 * block + 0.45 * flake)
    lip = intact * np.tanh(7 * bank)
    notch = (1 - intact) * np.exp(-8 * np.abs(bank + 0.11))
    crack = np.exp(-23 * np.abs(joint))
    chips = planar(rib / 4.5, dip / 2, 181)
    relief = 19 * joint + (4.2 + 5.4 * intact) * throw - 5.5 * crack
    relief += 7 * bank + 4.1 * lip - 3.8 * notch + 1.5 * flake + 0.86 * chips
    depth = weight * relief
    # Move the nearer slabs across their neighbours so the gaps are
    # genuinely shadowed under side light. Keep a clear rim above.
    x[region] -= depth * 0.14
    y[region] -= depth
    z[region] += depth * 0.095
