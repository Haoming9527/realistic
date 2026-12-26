"""Expose the broken end of the Ochre ridge beneath the eastern snowfield."""

import numpy as np

if __package__:
    from . import escarpment, saddle, spurs
else:
    import escarpment
    import saddle
    import spurs


def _ramp(x, lo, hi):
    u = np.clip((x - lo) / (hi - lo), 0, 1)
    return u * u * (3 - 2 * u)


def _returns(east, down, stone, side):
    """Short ends of dipping beds, including joints through the divide."""
    depth = np.zeros_like(stone)
    # Easting and distance down the exposed wall in metres. The breaks
    # continue onto the far slope where their upper ends cross the lip.
    for x, start, width, run, dip, plunge, throw in (
        (422, -8, 5, 34, 0.49, 0.31, -3.7),
        (439, 12, 11, 28, -0.36, -0.44, 4.8),
        (456, -9, 8, 32, 0.62, -0.22, 4.4),
        (477, -6, 4, 30, 0.28, 0.44, -4.1),
        (489, 17, 12, 37, 0.53, -0.26, -4.8),
        (509, -11, 7, 25, -0.28, 0.27, 3.9),
        (531, -4, 6, 46, 0.44, -0.37, -4.5),
        (540, 34, 11, 25, -0.46, 0.36, 5.2),
        (560, -7, 10, 37, 0.21, -0.43, 4.1),
        (578, 19, 9, 39, -0.37, 0.21, -4.5),
        (596, -9, 5, 22, 0.63, 0.31, -3.7),
        (618, 7, 13, 27, -0.41, -0.27, 4.6),
        (636, -7, 8, 33, 0.63, -0.34, 4.3),
        (651, -9, 5, 28, 0.52, 0.36, -4.5),
        (669, 13, 11, 23, 0.38, -0.49, 4.1),
        (688, -6, 6, 34, -0.32, 0.25, -3.4),
    ):
        cut = slice(*east.searchsorted([x - width - run, x + width + run]))
        a, b = east[cut] - x, down[:, cut] - start
        across = a - plunge * b + 0.67 * side[:, cut]
        along = b - dip * a + 0.58 * stone[:, cut]
        edge = np.minimum(width + across, width - across - 0.17 * along)
        end = np.minimum(along, run - along + 0.38 * across)
        margin = np.minimum(edge, end)
        cap = abs(throw) + 0.35 * stone[:, cut] - 0.04 * along
        shelf = np.maximum(0, np.minimum(1.24 * margin, cap))
        slit = np.maximum(0, 1.36 - abs(margin + 0.83))
        delta = np.sign(throw) * (shelf - slit)
        local = depth[:, cut]
        np.copyto(local, delta, where=abs(delta) > abs(local))
    return depth


def apply(p, survey, section, joints, ledge):
    """Re-cut the exposed shoulder after the wall and before attaching talus."""
    # A transect normal to the ridge reaches its crest at a different
    # row in each column. Smooth the large fold before measuring the dip.
    patch = np.s_[850:, 1860:2460]
    x, y, z = p[patch].transpose(2, 0, 1)
    smooth = escarpment.smooth
    row = np.arange(len(x), dtype=np.float32)[:, None]
    crest = (z / y).argmax(axis=0)
    col = np.arange(x.shape[1])
    bearing = (x / y)[crest, col]
    east = 5300 * bearing
    down = 0.46 * (spurs.blur(crest.astype(np.float32), (2, 4, 8, 16)) - row)
    strike = east - 546
    # Keep continuous measured structure through the beds. A second
    # section inclined across the wall supplies the exposed return faces.
    q = 0.46 * (row - 465)
    face = escarpment.fetch(
        section, 1480 + 2.28 * q - 1.39 * strike, 1645 + 1.39 * q + 2.28 * strike
    )
    rock = smooth(face, (1, 2, 4, 8, 16, 32)) - face
    fold = spurs.section(survey, strike, q, 0.73, -0.91, 2690, 1580)
    side = fold - smooth(fold, (1, 2, 4, 8, 16))
    stone = np.clip(rock, -3.9, 3.9)
    side = np.clip(side, -2.9, 2.9)
    slab = _returns(east, down, stone, side)
    step = slab + 0.98 * stone + 0.54 * side
    # Bound unresolved survey jumps without softening the corners.
    step *= 0.61 + 0.39 * _ramp(down, 4.0, 20.0)
    step = saddle.limit(step, 0.91)
    # Preserve the sweep of the ridge while replacing the long grooves
    # in depth. Let the faults break through the rim in short notches.
    top = (z / y).max(axis=0)
    depth = smooth(y, (1, 2, 4, 8, 14))
    height = smooth(z, (1, 2, 4, 8))
    height += (top - (height / depth).max(axis=0)) * depth
    weight = _ramp(1920 + 14320 * bearing, 3008, 3055) * _ramp(east, 736, 711)
    weight = weight * _ramp(row, 0, 100) * _ramp(down, -26, -10)
    weight *= _ramp(1912 - 14320 * height / depth, 2020, 1880)
    north = depth - 0.77 * step
    elevation = height + 0.63 * step
    y += weight * (north - y)
    z += weight * (elevation - z)
    x += weight * (bearing * north + 0.14 * step - x)
    grain = np.clip(0.46 - 0.09 * rock + 0.045 * side, 0.06, 0.94)
    joints[patch] += weight * (grain - joints[patch])
    ledge[patch] += weight * (0.29 * _ramp(step, 0.85, 3.6) - ledge[patch])
