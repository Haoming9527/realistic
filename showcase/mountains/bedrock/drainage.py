"""Route runoff and debris through the ravines below the crest."""

import numpy as np

from . import escarpment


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
