"""Project survey patches onto the tilted sections and register their crests."""

import numpy as np

from . import IN_MOUNTAINS_PACKAGE

if IN_MOUNTAINS_PACKAGE:
    from ..escarpment import fetch
else:
    from escarpment import fetch

# In-frame margins, crest depth, baseline elevation in the camera,
# centre of the 2025 sample (column and row), its orientation and scale.
FRONTS = {
    "South col": (-80, 604, 3120, 1164, 2031, 1560, 0.43, 0.47),
    "Near buttress": (1352, 2048, 1830, 1284, 4360, 990, 0.49, 0.37),
    "Western spur": (-112, 1080, 4400, 854, 1527, 1772, 0.58, 0.93),
}


def blur(field, radii):
    for step in radii:
        for axis in range(field.ndim):
            i = np.arange(field.shape[axis])
            field = (
                2 * field
                + field.take(i - step, axis, mode="clip")
                + field.take(i + step, axis, mode="clip")
            ) * 0.25
    return field


def crest(u, v, count, mesh=None):
    """Upper hull in the projection, including spans between survey samples."""
    edge = np.full(count, np.inf, np.float32)
    edges = [(u, v), (u.T, v.T)]
    if mesh is not None:
        # Where a quad folds in projection, its diagonal can form part
        # of the visible crest. Use the same triangulation as Cycles.
        mesh.calc_loop_triangles()
        tris = np.empty((len(mesh.loop_triangles), 3), dtype=np.int32)
        mesh.loop_triangles.foreach_get("vertices", tris.ravel())
        # Each pair of triangles covers one survey quad. Only the first
        # triangle is needed to recover the common diagonal.
        faces = tris[::2]
        faces = faces[np.min(v.ravel()[faces], axis=1) < 1640]
        other = np.roll(faces, 1, axis=1)
        span = np.abs(faces - other)
        cross = (span != 1) & (span != u.shape[1])
        diagonal = np.stack((faces[cross], other[cross]))
        edges.append((u.ravel()[diagonal], v.ravel()[diagonal]))
    for a, b in edges:
        keep = (
            (np.maximum(a[:-1], a[1:]) >= 0)
            & (np.minimum(a[:-1], a[1:]) <= count - 1)
            & (np.minimum(b[:-1], b[1:]) < 1640)
        )
        x, y, dx, dy = (
            c[keep] for c in (a[:-1], b[:-1], np.diff(a, axis=0), np.diff(b, axis=0))
        )
        lo = np.ceil(np.minimum(x, x + dx)).astype(np.int32).clip(0, count)
        hi = np.floor(np.maximum(x, x + dx)).astype(np.int32).clip(-1, count - 1)
        span = hi - lo + 1
        j = np.repeat(np.arange(len(x)), span)
        q = np.arange(len(j)) + (lo + span - np.cumsum(span))[j]
        t = np.divide(
            q - x[j], dx[j], out=np.zeros(len(j), np.float32), where=dx[j] != 0
        )
        np.minimum.at(edge, q, y[j] + t * dy[j])
    return np.minimum(edge, 1640)


def register(ground, top):
    """Restore progressively finer contour features near the actual ridge.

    Each correction vanishes a few feature widths down the face. The
    transformation is monotone in height so it cannot fold a slope or
    turn a cliff into a horizontal cap.
    """
    for radii, reach in [
        ((1, 2, 4, 8, 16, 32), 128),
        ((1, 2, 4, 8), 48),
        ((1, 2, 2), 14),
        ((), 4),
    ]:
        tip = ground.min(axis=0)
        change = blur(top - tip, radii)
        width = reach + 1.65 * np.abs(change)
        distance = (ground - tip) / width
        # End the adjustment within three widths. Blend out the tail
        # so an angular peak does not leave a hard boundary lower down.
        taper = np.clip((3.0 - distance) / 1.5, 0, 1)
        ground += change * np.exp(-distance) * taper**2 * (3 - 2 * taper)
    return ground


def section(sample, east, rise, angle, scale, x, y):
    """Displace along the normal of a pitched section, never along camera columns."""
    a, b = np.float32(np.sin(angle) * 2 / scale), np.float32(np.cos(angle) * 2 / scale)
    c = x + b * east - a * rise
    r = y + a * east + b * rise
    # Fetch only this patch. Use measured facets at 0.5m, retaining
    # differences up to the scale of an entire broken buttress.
    lo = max(0, int(c.min()) - 168)
    up = max(0, int(r.min()) - 168)
    patch = sample[up : int(r.max()) + 169, lo : int(c.max()) + 169]
    # The upper surface of a discontinuity can be hundreds of metres
    # above the base. Replace only missing samples across those jumps.
    data = patch.copy()
    for step in (6, 3, 2, 1, 1):
        mid = blur(data, (step,))
        val = data - mid
        limit = step * 1.8
        data = mid + val / (1 + np.abs(val / limit) ** 3) ** (1 / 3)
    local = data - blur(data, (1, 2, 3))
    block = data - blur(data, (1, 2, 4, 8, 16, 32))
    # Compress only the longest jumps. Preserve the fine facets across
    # them and taper the shoulder over a few metres at the base.
    furrow = data - blur(data, (1, 2, 4, 7))
    crag = (
        13 * np.tanh(block / 16)
        + 0.33 * np.tanh(local / 0.98)
        + 0.84 * np.tanh(furrow / 3.3)
    )
    return fetch(crag, r - up, c - lo) * scale
