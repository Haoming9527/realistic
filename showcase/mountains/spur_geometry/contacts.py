"""Fit broken plates and supporting fragments to the underlying slope."""

import numpy as np

from . import IN_MOUNTAINS_PACKAGE


def chute_blocks(ground, contact, focal, horizon, crest):
    """Seat broken cross-joints and stack loose plates beneath their free ends."""
    from mathutils.bvhtree import BVHTree

    if IN_MOUNTAINS_PACKAGE:
        from .. import blocks
    else:
        import blocks

    rng = np.random.default_rng(7315)

    def unit(a):
        return a / np.linalg.norm(a)

    def make_tree(vertices, faces):
        return BVHTree.FromPolygons(
            vertices.tolist(), faces.tolist(), all_triangles=True
        )

    def inside(vertices):
        x, y, z = vertices.T
        u = 995 + focal * x / y
        return (horizon - focal * z / y).min() > crest[
            int(u.min()) - 2 : int(u.max()) + 4
        ].max() + 3.0

    def rest(p, n, length, angle, thickness):
        # Tilt each plate across the strike of its supporting face. Settle
        # along the local normal, so one corner can catch on the bank
        # while the opposite end projects over a real air gap.
        strike = unit(np.cross(n, [0.0, 0.0, 1.0]))
        tangent = np.cos(angle) * strike + np.sin(angle) * np.cross(n, strike)
        width = np.cross(n, tangent)
        spine = unit(tangent + rng.uniform(-0.34, 0.38) * n)
        axes = np.stack((spine, width, np.cross(spine, width)))
        form, faces = blocks.weather(rng, 2 * length * focal / p[1])
        form *= 0.5 * length * np.array((1.0, rng.uniform(0.42, 0.79), thickness))
        shape = form @ axes
        # Sample the underside at real corners and in the middle. The
        # highest supporting point sets the resting plane.
        projected = shape @ n
        order = np.argsort(projected)
        indices = order[: max(1, len(order) // 2) : max(1, len(order) // 36)]
        lift = 0.0
        for j in indices:
            corner = p + shape[j]
            q, _, _, dist = ground.ray_cast(corner + length * n, -n, 1.7 * length)
            if q is not None:
                lift = max(lift, length - dist)
        lift = np.clip(lift - 0.047 * length, 0.04 * length, 0.37 * length)
        for k in (1.0, 0.81, 0.54, 0.27, 0.0):
            stone = p + shape + k * lift * n
            tree = make_tree(stone, faces)
            if tree.overlap(ground) and inside(stone):
                return stone, faces, tree, p + k * lift * n, tangent, width
        return None

    def prop(center, n, tangent, width, tree, length):
        # Span the measured space beneath the slab with a second stone.
        # Both interfaces require contact. Leave the outer ends free.
        previous = []
        for offset in (0.24, -0.23, 0.09, -0.31, 0.34, -0.08):
            offset += rng.uniform(-0.065, 0.065)
            if any(abs(slot - offset) < 0.26 for slot in previous):
                continue
            origin = center + length * (
                offset * tangent + rng.uniform(-0.09, 0.09) * width
            )
            q, _, _, _ = tree.ray_cast(origin - length * n, n, length * 1.35)
            if q is None:
                continue
            bottom = np.array(q)
            q, _, _, gap = ground.ray_cast(bottom, -n, length * 0.36)
            if q is None or gap < length * 0.046:
                continue
            midpoint = 0.5 * (bottom + np.array(q))
            size = max(1.47 * gap, 0.17 * length)
            shape, tri = blocks.weather(rng, 2 * size * focal / midpoint[1])
            shape *= 0.5 * np.array([size, 0.78 * size, 1.42 * gap])
            block = shape @ np.stack((width, -tangent, n))
            for factor in (1.0, 1.23, 1.48):
                support = midpoint + factor * block
                bvh = make_tree(support, tri)
                if bvh.overlap(ground) and bvh.overlap(tree) and inside(support):
                    previous.append(offset)
                    yield support, tri
                    break

    # Heads of the falls and pockets in the lee of exposed joints.
    # Coordinates use the registered overscan frame, lengths are metres.
    for u, v, span, dip in (
        (184, 1235, 4.9, 0.32),
        (169, 1251, 3.4, -0.86),
        (188, 1265, 6.2, 0.61),
        (156, 1282, 4.7, -0.43),
        (181, 1289, 3.1, -0.68),
        (163, 1299, 2.8, 0.07),
        (140, 1309, 5.5, 0.57),
        (191, 1318, 5.3, -0.47),
        (151, 1329, 3.6, 0.22),
        (125, 1335, 6.5, -0.32),
        (177, 1344, 6.8, 0.58),
        (167, 1359, 3.7, -0.27),
        (131, 1367, 2.8, 0.61),
        (166, 1378, 5.7, -0.56),
        (180, 1384, 4.2, 0.42),
        (141, 1391, 4.3, -0.15),
        (169, 1403, 6.3, 0.71),
        (119, 1411, 3.2, -0.58),
        (149, 1418, 3.4, 0.32),
        (157, 1434, 6.0, -0.51),
        (136, 1445, 3.7, -0.27),
        (150, 1277, 3.8, 0.36),
        (161, 1321, 4.7, -0.62),
        (143, 1352, 3.6, -0.54),
        (151, 1376, 3.7, 0.43),
        (122, 1398, 4.2, -0.69),
        (145, 1429, 4.6, -0.22),
        (185, 1405, 6.3, -0.63),
        # Two falls beneath the west bank spread into the runout.
        (109, 1406, 7.6, -0.58),
        (101, 1418, 5.5, 0.22),
        (115, 1422, 4.3, -0.42),
        (128, 1426, 8.1, 0.68),
        (121, 1438, 6.7, -0.17),
        (107, 1445, 4.9, 0.42),
    ):
        root = contact(u, v)
        if root is None:
            continue
        scale = span * focal / root[0][1]
        placed = []
        for j in range(rng.integers(17, 35)):
            if j:
                length = span * (0.105 + 0.51 * rng.random() ** 2.2)
                point = contact(
                    u + scale * rng.normal(0.0, 0.44),
                    v + scale * rng.uniform(-0.15, 0.93),
                )
                if point is None:
                    continue
            else:
                point, length = root, span
            p, n, grain = point
            if j and (n[2] < 0.38 or np.linalg.norm(p - root[0]) > 1.55 * span):
                continue
            if any(
                np.linalg.norm(p - q) < 0.35 * (length + size) for q, size in placed
            ):
                continue
            angle = dip + (rng.uniform(-1.3, 1.3) if j else 0.0)
            item = rest(p, n, length, angle, rng.uniform(0.34, 0.62))
            if item is None:
                continue
            stone, faces, tree, center, tangent, width = item
            placed.append((p, length))
            yield stone, faces, grain, 0.39 if j else 0.16
            if length > 1.42:
                for block, tri in prop(center, n, tangent, width, tree, length):
                    yield block, tri, grain, 0.53


def weather_foot(
    ground, block, faces, point, normal, axes, length, rng, focal, horizon, crest
):
    """Set the lower end of a bed into the slope and pack the exposed foot."""
    from mathutils.bvhtree import BVHTree

    if IN_MOUNTAINS_PACKAGE:
        from .. import blocks
    else:
        import blocks

    def tree(v, f):
        return BVHTree.FromPolygons(v.tolist(), f.tolist(), all_triangles=True)

    def unit(vec):
        return vec / max(np.linalg.norm(vec), 1e-9)

    def inside(pts):
        x, y, z = pts.T
        u = 995 + focal * x / y
        return (horizon - focal * z / y).min() > crest[
            int(u.min()) - 2 : int(u.max()) + 4
        ].max() + 2.0

    # A long cap can bridge a concavity on a steep slope. Probe the real
    # surface across both ends, then settle the more exposed end farther.
    local = block - point
    arm = local @ axes[0]
    probe = np.linspace(0, len(block) - 1, min(96, len(block))).astype(int)
    free = []
    for p in block[probe]:
        q, n, _, _ = ground.find_nearest(p)
        free.append(np.dot(p - q, n) > 0.0)
    free = np.asarray(free)
    exposed = free.mean()
    left, right = arm[probe] < 0.0, arm[probe] >= 0.0
    lean = rng.uniform(-0.075, 0.075)
    if left.any() and right.any():
        lean += 0.15 * (free[right].mean() - free[left].mean())
    reach = np.clip(0.056 + 0.28 * (exposed - 0.35), 0.024, 0.15)
    tilt = lean * arm + rng.uniform(-0.11, 0.11) * (local @ axes[1])
    settled = local - (tilt + reach * length)[:, None] * normal

    # A shallow isolated plate needs less settlement than an exposed
    # boulder. Keep a substantial portion of each upper bed uncovered.
    def exposure(pts):
        above = 0
        for corner in pts[probe]:
            distance = np.linalg.norm(corner)
            hit = ground.ray_cast((0.0, 0.0, 0.0), corner / distance)[3]
            above += hit is not None and hit > distance
        return above

    remaining = 0.63 * exposure(block)
    for amount in (1.0, 0.74, 0.52, 0.36, 0.21, 0.0):
        rock = point + local + amount * (settled - local)
        if amount and exposure(rock) < remaining:
            continue
        slab = tree(rock, faces)
        joint = slab.overlap(ground)
        if joint and inside(rock):
            break
    else:
        return block, []
    # Find separate contacts on the actual intersection line. A cracked
    # chip leans into both the slab and the supporting rock at its foot.
    debris, placed = [], []
    ids = np.unique(np.array(joint)[:, 0])
    rng.shuffle(ids)
    for i in ids[:96]:
        tri = rock[faces[i]]
        centre = tri.mean(axis=0)
        foot, n, _, _ = ground.find_nearest(centre)
        base, n = np.array(foot), np.array(n)
        if n @ base > 0:
            n = -n
        flank = unit(np.cross(tri[1] - tri[0], tri[2] - tri[0]))
        if flank @ centre > 0.13 * centre[1] or n[2] < -0.18:
            continue
        size = length * rng.uniform(0.071, 0.245)
        if any(np.linalg.norm(base - p) < 0.51 * (size + r) for p, r in placed):
            continue
        away = unit(flank - n * (flank @ n))
        if np.linalg.norm(away) < 0.99:
            continue
        tangent = unit(np.cross(n, away))
        axis = unit(
            tangent + rng.uniform(-0.74, 0.74) * away + rng.uniform(-0.25, 0.24) * n
        )
        tilt = unit(n + rng.uniform(0.13, 0.57) * away)
        side = unit(np.cross(tilt, axis))
        frame = np.stack((axis, side, np.cross(axis, side)))
        shape, chips = blocks.weather(rng, 2 * size * focal / base[1])
        shape *= (
            0.5
            * size
            * np.array([1.0, rng.uniform(0.57, 0.92), rng.uniform(0.49, 0.85)])
        )
        for gap in (0.24, 0.13, 0.04):
            piece = base + size * (gap * away + 0.09 * n) + shape @ frame
            bvh = tree(piece, chips)
            if bvh.overlap(ground) and bvh.overlap(slab) and inside(piece):
                debris.append((piece, chips))
                placed.append((base, size))
                break
        if len(placed) >= 11:
            break
    return rock, debris
