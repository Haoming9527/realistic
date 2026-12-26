"""Extract an oblique, continuous rock face from a half-metre elevation survey."""

import numpy as np


def fetch(a, row, col):
    i = np.clip(row, 0, a.shape[0] - 1.001)
    j = np.clip(col, 0, a.shape[1] - 1.001)
    y = i.astype(np.int32)
    x = j.astype(np.int32)
    b = i - y
    c = j - x
    return (
        (1 - b) * ((1 - c) * a[y, x] + c * a[y, x + 1])
        + b * ((1 - c) * a[y + 1, x] + c * a[y + 1, x + 1])
    ).astype(np.float32)


def smooth(field, steps):
    for s in steps:
        for axis in (0, 1):
            j = np.arange(field.shape[axis])
            field = 0.5 * field + 0.25 * (
                field.take(j - s, axis, mode="clip")
                + field.take(j + s, axis, mode="clip")
            )
    return field


def transects(survey):
    # Use the 2025 north wall. The ridgeline runs from NE to SW.
    strike = np.float32(0.49)
    cs, sn = np.cos(strike), np.sin(strike)
    x = np.arange(-800, 800, 0.5, dtype=np.float32)[None, :]
    y = np.arange(-320, 650, 0.4, dtype=np.float32)[:, None]
    row = 999.5 + 2 * (sn * x + cs * y)
    col = 2999.5 + 2 * (sn * y - cs * x)
    h = fetch(survey, row, col) - 2800
    # Change basis into a plane pitching up the face. Re-sample
    # vertical jumps over their actual height instead of a single cell.
    s, c = np.sin(1.028), np.cos(1.028)
    level = c * (y - 160) + s * h
    inward = s * (y - 160) - c * h
    line = np.arange(-600, 600, 0.5, dtype=np.float32)
    surface = np.empty((len(line), level.shape[1]), np.float32)
    gap = np.empty_like(surface)
    for j in range(level.shape[1]):
        a = level[:, j]
        # Keep the first face seen at each altitude, including overhangs.
        near = np.nonzero(np.diff(a, prepend=-1e6) > 0)[0]
        ind = near[np.diff(np.maximum.accumulate(a[near]), prepend=-1e6) > 0]
        surface[:, j] = np.interp(line, a[ind], inward[ind, j])
        stops = a[ind]
        i = np.searchsorted(stops, line).clip(1, len(stops) - 1)
        gap[:, j] = np.minimum(line - stops[i - 1], stops[i] - line)
    # Long interpolated survey jumps have no crossfall data inside
    # the gap. Extend the broad shape and borrow the narrow bedding
    # from a fully resolved strip directly below the missing area.
    # The most oblique strips are effectively holes, even where
    # interpolation leaves an isolated valid post between two gaps.
    # Propagate support across neighbouring profiles, then restore
    # a matching scale of breakage from the well-resolved wall below.
    holes = smooth(np.clip((gap - 0.38) / 1.35, 0, 1), (1, 2, 3))
    holes = smooth(np.clip((holes - 0.064) / 0.285, 0, 1), (1, 2, 3, 4))
    field = smooth(surface, (1, 2, 4, 7, 12))
    local = field + np.clip(surface - field, -9, 9)
    width = np.arange(surface.shape[1], dtype=np.float32)[None, :]
    height = np.arange(len(line), dtype=np.float32)[:, None]
    # Oblique, left-dipping bedding to avoid carrying across the
    # north-south sampling direction of the source data.
    # The high horizontal beds on the neighbouring wall are fully
    # surveyed. Tilt the source once, in the plane of the strike.
    rows = 643 + 0.73 * height + 0.24 * width
    cols = 1370 + 0.72 * width - 0.33 * height
    slab = survey[444:3351, 340:4000]
    prep = smooth(slab, (1, 2, 3))
    slab = prep + 2.7 * np.tanh((slab - prep) / 2.7)
    bedding = slab - smooth(slab, (1, 2, 4, 8, 16))
    facets = fetch(6 * np.tanh(bedding / 6), rows - 444, cols - 340)
    replace = np.minimum(1.0, 1.51 * smooth(holes, (1, 3, 4, 7)))
    # Break sub-metre striations as well as the longest interpolations.
    offset = smooth(local, (1, 2))
    return (
        offset
        + (local - offset) * 0.78
        + replace * (field - offset - 0.78 * (local - offset) + 0.84 * facets)
    )
