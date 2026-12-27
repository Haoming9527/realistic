"""Construct and weather individual rock fragments along their joints."""

from itertools import combinations

import numpy as np

TRIPLES = np.array(list(combinations(range(12), 3)))


def fracture(rng):
    """Intersect twelve tilted joint planes to form a closed, irregular block."""
    # Five radial cracks and two bedding planes enclose the origin.
    # Additional shears truncate the crown and the lower corners.
    angle = (np.arange(5) + rng.uniform(-0.28, 0.28, 5)) * (2 * np.pi / 5)
    walls = np.column_stack((np.cos(angle), np.sin(angle), rng.uniform(-0.33, 0.33, 5)))
    beds = np.column_stack((rng.uniform(-0.45, 0.45, (2, 2)), [1, -1]))
    cuts = np.column_stack(
        (np.cos(angle + 0.53), np.sin(angle + 0.53), [1, -1, 1, 1, -1])
    )
    planes = np.vstack((walls, beds, cuts))
    planes /= np.linalg.norm(planes, axis=1)[:, None] * rng.uniform(0.68, 1.04, (12, 1))
    # Each surviving intersection belongs to exactly three faces.
    a, b, c = planes[TRIPLES].transpose(1, 0, 2)
    bc = np.cross(b, c)
    corners = (bc + np.cross(c, a) + np.cross(a, b)) / (a * bc).sum(axis=1)[:, None]
    keep = np.max(corners @ planes.T, axis=1) <= 1 + 1e-8
    vertices, incidence = corners[keep], TRIPLES[keep]
    faces = []
    for i, normal in enumerate(planes):
        ids = np.where(incidence == i)[0]
        if len(ids) < 3:
            continue
        offsets = vertices[ids] - vertices[ids].mean(axis=0)
        tangent = offsets[0] / np.linalg.norm(offsets[0])
        bitangent = np.cross(normal / np.linalg.norm(normal), tangent)
        theta = np.arctan2(offsets @ bitangent, offsets @ tangent)
        faces.append(ids[np.argsort(theta)])
    return vertices, faces


def weather_block(block, polygons, rng, passes):
    """Split exposed facets into flakes, sharing the incision at each joint."""
    for _ in range(passes):
        points = list(block)
        splits = {}
        pieces = []
        for face in polygons:
            center = block[face].mean(axis=0)
            ix = len(points)
            points.append(center * rng.uniform(0.96, 1.07))
            for a, b in zip(face, np.roll(face, -1), strict=True):
                key = min(a, b), max(a, b)
                if key not in splits:
                    splits[key] = len(points)
                    edge = block[b] - block[a]
                    mid = block[a] + rng.uniform(0.31, 0.69) * edge
                    recess = min(1, np.linalg.norm(edge)) * rng.uniform(-0.04, 0.19)
                    points.append(mid * (1 - recess))
                k = splits[key]
                pieces.extend(((a, k, ix), (k, b, ix)))
        polygons = np.asarray(pieces)
        block = np.asarray(points)
    return block, polygons
