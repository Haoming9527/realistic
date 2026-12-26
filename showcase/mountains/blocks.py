"""Exposed slabs and their debris. Dimensions in metres, with axes in the bedding plane."""

from functools import lru_cache
from itertools import combinations

import numpy as np


@lru_cache(maxsize=6)
def directions(level):
    """Subdivide the eight octants with common edge vertices."""
    point = np.vstack((np.eye(3), -np.eye(3)))
    tri = np.array(
        [
            [0, 1, 2],
            [1, 3, 2],
            [3, 4, 2],
            [4, 0, 2],
            [1, 0, 5],
            [3, 1, 5],
            [4, 3, 5],
            [0, 4, 5],
        ],
        np.int32,
    )
    for _ in range(level):
        pairs = np.stack((tri, np.roll(tri, -1, 1)), axis=2).reshape(-1, 2)
        unique, inverse = np.unique(np.sort(pairs, axis=1), axis=0, return_inverse=True)
        i, j, k = tri.T
        a, b, c = inverse.reshape(-1, 3).T + len(point)
        mid = point[unique].sum(axis=1)
        point = np.concatenate((point, mid / np.linalg.norm(mid, axis=1)[:, None]))
        tri = (
            np.array([(i, a, c), (j, b, a), (k, c, b), (a, b, c)], np.int32)
            .transpose(0, 2, 1)
            .reshape(-1, 3)
        )
    return point, tri


@lru_cache(maxsize=16)
def _triples(count):
    return np.array(list(combinations(range(count), 3)), np.int32)


def _intersections(planes):
    """Intersect planes with equations n.p = 1 and keep only the convex hull."""
    triples = _triples(len(planes))
    a, b, c = planes[triples].transpose(1, 0, 2)
    bc = np.cross(b, c)
    det = (a * bc).sum(axis=1)
    # Compare in homogeneous coordinates so parallel cuts need no division.
    numerator = bc + np.cross(c, a) + np.cross(a, b)
    keep = (abs(det) > 1e-10) & (
        (numerator @ planes.T * np.sign(det[:, None])).max(axis=1)
        <= abs(det) * (1 + 1e-10)
    )
    return numerator[keep] / det[keep, None], triples[keep]


def _faces(points, incidence, planes, detailed):
    """Order each fracture polygon about its centre, sharing the exact corners."""
    face = incidence.ravel()
    corner = np.repeat(np.arange(len(points)), 3)
    centre = np.zeros_like(planes)
    np.add.at(centre, face, points[corner])
    centre /= np.maximum(1, np.bincount(face, minlength=len(planes)))[:, None]
    # Project along the dominant component of the normal. Reverse the order
    # on the far side, where the plane is facing away from the projection.
    axis = abs(planes).argmax(axis=1)[face]
    delta = points[corner] - centre[face]
    row = np.arange(len(face))
    angle = np.arctan2(delta[row, (axis + 2) % 3], delta[row, (axis + 1) % 3])
    order = np.lexsort((angle * np.sign(planes[face, axis]), face))
    face, corner = face[order], corner[order]
    first = np.maximum.accumulate(np.where(face != np.roll(face, 1), row, 0))
    if detailed:
        # A fan about the centre keeps long, thin diagonals off broad beds.
        # Some planes miss the fragment, so use only the surviving centres.
        active, index = np.unique(face, return_inverse=True)
        after = np.where(face == np.roll(face, -1), row + 1, first)
        tri = np.column_stack((corner, corner[after], len(points) + index))
        return np.concatenate((points, centre[active])), tri.astype(np.int32)
    end = row[row >= first + 2]
    tri = np.column_stack((corner[first[end]], corner[end - 1], corner[end]))
    return points, tri.astype(np.int32)


def _refine(points, tri, span):
    """Split long edges on both sides without rounding the fracture lines."""
    limit = (4.15 / min(span, 100)) ** 2
    while True:
        edges = np.stack((tri, np.roll(tri, -1, axis=1)), axis=2)
        d = points[edges[:, :, 1]] - points[tri]
        split = (d * d).sum(axis=2) > limit
        if not split.any():
            return points, tri
        i, j = np.sort(edges[split], axis=1).astype(np.int64).T
        key, inverse = np.unique(i * len(points) + j, return_inverse=True)
        mid = np.full_like(tri, -1)
        mid[split] = len(points) + inverse
        i, j = np.divmod(key, len(points))
        points = np.concatenate((points, (points[i] + points[j]) * 0.5))
        # Rotate a lone split (or a lone unsplit edge) into the first slot.
        count = split.sum(axis=1)
        parts = [tri[count == 0]]
        for n in (1, 2, 3):
            mask = count == n
            if not mask.any():
                continue
            start = (split[mask] == (n != 2)).argmax(axis=1)
            order = (start[:, None] + np.arange(3)) % 3
            a, b, c = np.take_along_axis(tri[mask], order, axis=1).T
            x, y, z = np.take_along_axis(mid[mask], order, axis=1).T
            if n == 1:
                faces = ((a, x, c), (x, b, c))
            elif n == 2:
                faces = ((a, b, y), (a, y, z), (z, y, c))
            else:
                faces = ((a, x, z), (x, b, y), (z, y, c), (x, y, z))
            parts.extend(np.column_stack(f) for f in faces)
        tri = np.concatenate(parts)


def _spall(points, planes, span):
    """Undercut exposed edges and open a network of intersecting joints."""
    # Derive the grain from this stone, keeping downstream scatter unchanged.
    rng = np.random.default_rng(int(abs(planes[0, 1]) * 2**32))
    x, y, z = points.T
    exposure = np.clip((z + 0.48) * 2.0, 0, 1) * min(1, (span - 10) / 16)

    def vein(s, spacing):
        # Short, straight runs with independent lengths and changes of dip.
        knots = np.arange(-4, 4 + spacing, spacing)
        knots += rng.uniform(-0.3, 0.3, len(knots)) * spacing
        return np.interp(s, knots, rng.uniform(-1, 1, len(knots)))

    # The two nearest OTHER planes identify true arrises and corners.
    # Vary the length and depth of each missing flake along the joint,
    # leaving some straight segments between the broken sections.
    gap = np.partition(1.0 - points @ planes.T, 2, axis=1)
    edge, corner = gap[:, 1], gap[:, 2]
    strike = x + rng.uniform(-0.85, 0.85) * y + 0.56 * z
    cross = y + 0.78 * z - 0.43 * x
    coarse = vein(strike, 0.39) + 0.65 * vein(cross, 0.29)
    fine = vein(cross + 0.72 * strike, 0.12) + vein(strike - 0.41 * cross, 0.073)
    bite = np.clip(0.086 + 0.072 * coarse + 0.028 * fine, 0, 0.175)
    lost = np.maximum(0, bite - 0.46 * edge)
    lost = np.maximum(lost, 0.113 + 0.032 * fine - 0.425 * corner)

    # A transverse fracture runs down the cap and turns over its edge.
    # A less continuous joint meets it from the side. Smaller splits end
    # against the first open seam, stepping one lip below the other.
    main = x + rng.uniform(-0.53, 0.53) * y + rng.uniform(-0.33, 0.33) * z
    main += rng.uniform(-0.24, 0.24) + 0.073 * vein(cross, 0.3) + 0.019 * fine
    branch = y + rng.uniform(-0.42, 0.42) * x + rng.uniform(-0.45, 0.45) * z
    branch += rng.uniform(-0.3, 0.3) + 0.08 * vein(strike, 0.3) - 0.018 * fine
    fork = main - np.copysign(0.52, rng.uniform(-1.0, 1.0)) * branch
    fork += 0.05 * vein(cross, 0.18) + 0.034 * coarse

    def fissure(distance, width):
        lip = np.maximum(0, 1 - abs(distance) / width)
        return lip + 0.29 * np.clip(0.45 - distance / width, 0, 1)

    crack = fissure(main, 0.096) * np.clip(0.092 + 0.04 * coarse, 0.04, 0.13)
    crack += fissure(branch, 0.068) * np.clip(0.046 - 0.085 * main, 0, 0.075)
    crack += fissure(fork, 0.051) * np.clip(0.36 * branch, 0, 0.046)
    # Inward displacement along each original ray preserves the closed
    # surface and its winding. The basal bed stays seated on its support.
    cut = lost + crack + 0.011 * coarse + 0.004 * fine
    points *= (1 - exposure * np.clip(cut, 0, 0.225))[:, None]


def weather(rng, span):
    """Break a bed between two sets of joints, then spall its exposed ends.

    Span is the length in pixels at the largest delivery size. The caller
    sets the final aspect ratio and embeds the origin in the supporting shelf.
    """
    # Two oblique end joints, steep flank joints and the two beds. A
    # common shear gives related, slightly divergent fractures on either side.
    planes = np.vstack((np.eye(3), -np.eye(3)))
    planes[0, 1] = rng.uniform(-0.51, 0.51)
    planes[1, 0] = rng.uniform(-0.29, 0.29)
    planes[3:5] = -planes[:2]
    planes[3, 1] += rng.uniform(-0.49, 0.49)
    planes[4, 0] += rng.uniform(-0.42, 0.42)
    planes[[0, 1, 3, 4], 2] = rng.uniform(-0.38, 0.38, 4)
    planes[2, :2] = rng.uniform(-0.36, 0.36, 2)
    planes[5, :2] = rng.uniform(-0.13, 0.13, 2)
    planes /= rng.uniform(0.76, 1.04, (6, 1))

    # Cross fractures cleave one or both ends diagonally. Add a broken
    # upper lip, thinning the bed toward just one edge of the fragment.
    side = rng.choice([-1, 1])
    cuts = np.array([[1.0, side, 0.0], [-1.0, -side, 0.0], [0.0, side, 1.0]])
    cuts += rng.uniform(-0.39, 0.39, cuts.shape)
    cuts /= rng.uniform(0.85, 1.37, (3, 1))
    planes = np.vstack((planes, cuts))
    points, incidence = _intersections(planes)
    if span > 10:
        # A cut through a real corner leaves a small new planar facet.
        # Bias frost damage to the exposed bed and preserve the broad faces.
        ids = np.flatnonzero(points[:, 2] > 0)
        ids = rng.choice(ids, min(len(ids), 1 + int(span / 13)), replace=False)
        weights = rng.uniform(0.18, 1.0, (len(ids), 3, 1))
        chips = (planes[incidence[ids]] * weights).sum(axis=1)
        chips /= weights.sum(axis=1) * rng.uniform(0.89, 0.973, (len(ids), 1))
        planes = np.vstack((planes, chips))
        points, incidence = _intersections(planes)
    # A new cut can graze an old corner. Millimetre-wide slivers would
    # collapse when Blender rounds a distant world position to float32.
    # Move only the grazing plane outwards and intersect the block again.
    for _ in range(3):
        gaps = 1.0 - points @ planes.T
        gaps[np.arange(len(points))[:, None], incidence] = 1
        if gaps.min() >= 0.002:
            break
        planes[gaps.argmin() % len(planes)] *= 0.995
        points, incidence = _intersections(planes)
    # Preserve the intended length and a little asymmetry about the hit.
    extent = rng.uniform((1.87, 1.60, 1.26), (2.13, 2.04, 1.84))
    scale = extent / np.ptp(points, axis=0)
    detailed = span > 2.75
    points, tri = _faces(points, incidence, planes, detailed)
    points *= scale
    if detailed:
        points, tri = _refine(points, tri, span)
    if span > 10:
        _spall(points, planes / scale, span)
    return points, tri


def bedded(form, span):
    """Split the projecting ends of the High saddle beds before placement.

    Use the same local coordinates as weather(). The heel and the basal
    contact stay intact. Cuts continue around the lip onto the exposed
    underside where fragments have broken away between two joints.
    """
    if span < 12:
        return
    # A separate stream for each stone leaves the survey scatter unchanged.
    rng = np.random.default_rng(int(abs(form[0, 0]) * 2**32))
    x, y, z = form.T

    def intervals(t, step):
        # Unequal spacing between breaks. The two adjacent plates use
        # the same trace at their shared edge, even where it turns.
        knots = np.cumsum(rng.uniform(0.57, 1.52, int(18 / step)) * step) - 7
        i = np.searchsorted(knots, t).clip(1, len(knots) - 1)
        return i, t - knots[i - 1], knots[i] - t

    # The local z axis is perpendicular to the parent layer. Trace its
    # thin partings across the front, allowing shorter cracks to offset
    # the bedding at a cross joint. Keep the old ridge of each ledge.
    unit = 2 / min(span, 100)
    joint = x + rng.uniform(-0.38, 0.36) * y + rng.uniform(-0.52, 0.53) * z
    bed = z + rng.uniform(0.28, 0.74) * y + rng.uniform(-0.31, 0.34) * x
    fault = joint + 0.18 * bed
    k, lo, hi = intervals(fault, min(0.56, 8 * unit))
    jumps = rng.uniform(-1, 1, k.max() + 1)
    bed += min(0.076, 1.64 * unit) * jumps[k]
    bed += 0.32 * np.minimum(lo, hi)
    b, up, down = intervals(bed, min(0.69, 10 * unit))
    # Frost opens one lip more deeply than its neighbour. Several beds
    # can remain fused across a joint while the next one sheds a flake.
    depth = rng.uniform(0.23, 1, b.max() + 2)
    width = min(0.13, 2.1 * unit)
    parting = np.maximum(0, 1 - up / width) * depth[b]
    parting += np.maximum(0, 1 - down / (0.6 * width)) * depth[b + 1]
    fork = rng.uniform(0.24, 0.77, k.max() + 1)[k]
    branch = np.maximum(0, 1 - abs(lo - fork * (lo + hi)) / width)
    branch *= np.clip(0.18 + 1.3 * jumps[k] + 2.5 * (down - up), 0, 1)
    # Wedge-shaped notches follow the diagonal cross joints all the
    # way to the edge. The shorter splits die at the next bedding plane.
    opening = np.maximum(0, 1 - np.minimum(lo, hi) / (0.86 * width))
    edge = np.clip((abs(x) + abs(y) + 0.72 * abs(z) - 0.82) * 1.5, 0, 1)
    notch = opening * np.clip(0.64 + 0.43 * edge + 0.61 * (up - down), 0, 1.5)
    cut = 0.73 * parting + 0.57 * branch + notch
    # Preferential loss below an overhang leaves thin projecting tongues,
    # interrupted by the deeper bites. Keep the protected sole unchanged.
    front = np.clip((0.24 - y) * 2.45, 0, 1)
    front *= np.clip((abs(x) + 0.75 * abs(y) - 0.17) * 3, 0, 1)
    toe = front * np.clip(-z * 2.6, 0, 1)
    exposed = np.maximum(front, np.clip((z + 0.21) * 2.1, 0, 1))
    amplitude = min(0.116, 2.72 * unit) * min(1, (span - 12) / 20)
    retreat = cut * (0.36 + 0.64 * edge) + toe * (0.57 + 0.38 * branch)
    # Positive scaling about the interior cannot invert a triangle.
    form *= (1 - amplitude * exposed * np.minimum(retreat, 2.1))[:, None]


def populate(mesh, vertices, indices):
    """Write closed triangular surfaces while retaining sharp cleavage angles."""
    vertices = np.concatenate(vertices).astype(np.float32)
    indices = np.concatenate(indices).astype(np.int32)
    mesh.vertices.add(len(vertices))
    mesh.vertices.foreach_set("co", vertices.ravel())
    mesh.loops.add(indices.size)
    mesh.loops.foreach_set("vertex_index", indices.ravel())
    mesh.polygons.add(len(indices))
    mesh.polygons.foreach_set("loop_start", 3 * np.arange(len(indices), dtype=np.int32))
    mesh.polygons.foreach_set("use_smooth", np.ones(len(indices), dtype=bool))
    mesh.update()
    if hasattr(mesh, "set_sharp_from_angle"):
        mesh.set_sharp_from_angle(angle=0.43)
    else:
        mesh.use_auto_smooth = True
        mesh.auto_smooth_angle = 0.43
