"""Small rockfalls collecting on shelves of the eastern limestone folds."""

from itertools import combinations

import numpy as np

if __package__:
    from . import blocks
    from .erosion import planar
else:
    import blocks
    from erosion import planar


def rockfall(obj, focal, horizon, contact, rng):
    """Trace fallen ends of the exposed beds to lower, supporting shelves."""
    if __package__:
        from .spurs import BEDS
    else:
        from spurs import BEDS

    for u, v, span, dip in BEDS.get(obj.name, ()):
        ray = ((u + 0.5 - 960) / focal, 1, (horizon - v - 0.5) / focal)
        hit, point, _, _ = obj.ray_cast((0, 0, 0), ray)
        if not hit:
            continue
        origin = np.array(point)
        # The cap splits along its strike. Allow each end a different
        # runout and lateral deflection as it rolls off the same face.
        for side in rng.permutation([-0.47, 0.04, 0.44]):
            candidates = []
            for _ in range(15):
                across = side + rng.normal(0, 0.17)
                drop = rng.uniform(0.47, 1.54)
                target = origin + span * np.array([across, 0, dip * across - drop])
                site = contact(target / target[1], 0.66)
                if site is None:
                    continue
                p, n, loose, _ = site
                delta = p - origin
                if delta[2] > -0.25 * span or np.linalg.norm(delta) > 2.1 * span:
                    continue
                # A broad shelf is more likely to catch an intact block.
                candidates.append((loose + n[2] + rng.uniform(0, 0.38), site))
            if candidates:
                site = max(candidates, key=lambda item: item[0])[1]
                yield span * rng.uniform(0.26, 0.57), site


# Probe the bottom corners and the lowest part of the sole. The same
# bearing can select a shared vertex on more than one adjoining face.
_ANGLE = np.arange(12) * (np.pi / 6)
_BEARINGS = np.stack((np.cos(_ANGLE), np.sin(_ANGLE), np.full(12, -1.35)))
_TRIPLES = {
    k: np.array(list(combinations(range(k), 3)), dtype=int).T
    for k in range(3, _BEARINGS.shape[1] + 2)
}


def settle(obj, p, stone, faces, feet, length):
    """Seat a block on a supporting triangle of the actual sloping shelf."""
    # Use signed volumes of the tetrahedra between the fracture faces and
    # the local origin. The many cut vertices along one end would bias a
    # simple average of the vertices away from the centre of gravity.
    a, b, c = stone[faces].transpose(1, 0, 2)
    mass = np.einsum("ij,ij->i", a, np.cross(b, c))
    stone -= mass @ (a + b + c) / (4 * mass.sum())
    feet = np.unique(np.append(feet, stone[:, 2].argmin()))
    samples = []
    # Trace vertically through the actual corners. Ignore the far side
    # of cracks and hanging lips. Each probe bounds the drop at that foot.
    reach = 0.81 * length
    for u, v, h in stone[feet]:
        start = (p[0] + u, p[1] + v, p[2] + h + reach)
        hit, foot, normal, _ = obj.ray_cast(start, (0, 0, -1), distance=2 * reach)
        if hit and normal.z > 0.14:
            samples.append((u, v, foot.z - p[2] - h))
    if len(samples) < 3:
        return None
    # A stable support surrounds the centre of mass in plan. Of all
    # possible tripods the highest interpolated contact at the centre
    # defines the supporting plane, with the other toes above the shelf.
    samples = np.array(samples)
    x, y, z = samples.T
    i, j, k = _TRIPLES[len(x)]
    a = x[j] * y[k] - x[k] * y[j]
    b = x[k] * y[i] - x[i] * y[k]
    c = x[i] * y[j] - x[j] * y[i]
    area = a + b + c
    valid = (a * b >= 0) & (b * c >= 0) & (a * c >= 0) & (abs(area) > length**2 * 0.002)
    if not valid.any():
        return None
    tops = (a * z[i] + b * z[j] + c * z[k]) / np.where(valid, area, 1)
    t = np.where(valid, tops, -np.inf).argmax()
    base = samples[[i[t], j[t], k[t]]]
    normal = np.cross(base[1] - base[0], base[2] - base[0])
    slope = -normal[:2] / normal[2]
    if slope @ slope > 0.72**2 or tops[t] < 0.035 * length:
        return None
    # A slight bedding allowance pushes the three corners into the
    # fines. Sidewalls remain free to cast shadows into the cavities.
    stone[:, 2] += tops[t] - 0.026 * length + stone[:, :2] @ slope
    return p + stone


# Traces of split beds intersecting the upper saddle. Survey column and
# row, exposed length in metres, local rise along strike and run of slabs.
_LIPS = (
    (1509, 1090, 12, 0.67, 4),
    (1545, 1073, 19, 0.29, 7),
    (1578, 1081, 10, -0.41, 3),
    (1607, 1091, 16, 0.38, 5),
    (1640, 1049, 14, -0.54, 3),
    (1668, 1056, 18, 0.21, 6),
    (1644, 1096, 11, -0.34, 3),
    (1681, 1121, 16, 0.55, 5),
    (1627, 1134, 17, -0.23, 7),
    (1564, 1141, 12, 0.28, 3),
    (1531, 1166, 17, 0.61, 5),
    (1612, 1157, 10, 0.53, 3),
    (1703, 1179, 18, -0.32, 5),
    (1735, 1174, 12, 0.29, 4),
)


_PARTINGS = np.cumsum(np.random.default_rng(3510).uniform(1.6, 4.5, 240)) - 110


def split_face(form, rng, length, position):
    """Trace tapered cross joints over the front and underside of a slab."""
    x, y, z = form.T
    # The lower face is protected from frost on fallen stone. Here it is
    # exposed to the air. Open the joint through both faces and the lip.
    joint = x + rng.uniform(-0.5, 0.5) * z + rng.uniform(-0.38, 0.38) * y
    bed = z + 0.53 * y + rng.uniform(-0.28, 0.28) * x
    seed = rng.integers(1_000_000)
    chips = planar(4.3 * joint + bed, 3.8 * bed - y, seed)
    joint += 0.039 * chips
    step = joint - rng.uniform(-0.4, 0.4)
    cross = bed - 0.47 * y + 0.36 * step + 0.045 * chips
    # A wide fracture divides the slab at the joint. The adjoining sheets
    # step down to the break in unequal lengths, leaving a thin bridge.
    cut = np.maximum(0, 1 - abs(step) / 0.14) * np.clip(0.17 - 0.1 * bed, 0.04, 0.26)
    cut += np.maximum(0, 1 - abs(cross) / 0.106) * np.clip(0.10 + 0.32 * step, 0, 0.18)
    seam = step + np.where(step < 0, 0.44, -0.58) - 0.21 * bed
    cut += np.maximum(0, 1 - abs(seam) / 0.09) * np.clip(0.064 - 0.11 * cross, 0, 0.095)
    # Taper the buried end into the slope. Displacement along the rays
    # through the interior keeps a closed surface even at the deep cuts.
    taper = np.clip(rng.choice((-1, 1)) * x + 0.27 * z, 0, 1)
    cut += 0.24 * taper**2 + 0.01 * chips + 0.038 * np.clip(-step * 9, 0, 1)
    # One parting follows the same tilted bed across the different
    # fragments. Work in metres so a large face carries several traces,
    # while a small plate usually lies between two of them.
    east, north, up = position.T
    height = up - 0.29 * east + 0.15 * north
    height += 0.37 * planar(east / 8, (north + 0.31 * up) / 6, 273)
    k = _PARTINGS.searchsorted(height).clip(1, len(_PARTINGS) - 1)
    seam = np.minimum(abs(height - _PARTINGS[k - 1]), abs(_PARTINGS[k] - height))
    parting = np.maximum(0, 1 - seam / 0.36)
    cut += parting * np.clip(0.066 + 0.09 * chips, 0.0, 0.10) * min(length / 12, 1)
    exposed = np.clip(0.55 - 0.87 * y - 0.55 * z, 0, 1)
    form *= (1 - exposed * np.clip(cut, 0, 0.35) * min(0.86, length / 8))[:, None]


def projecting_beds(contact, top, focal, horizon):
    """Trace short, overlapping runs of slabs into the parent face."""
    rng = np.random.default_rng(7284)

    def site(col, row, grade=-0.58):
        ray = ((col - 960) / focal, 1, (horizon - row) / focal)
        return contact(ray, grade)

    def slab(foot, length, dip, rise, depth, thickness, projection):
        p, n, _, grain = foot
        axis = np.array([1.0, rng.uniform(-0.19, 0.19), dip + rng.uniform(-0.12, 0.12)])
        axis /= np.linalg.norm(axis)
        rear = np.array([-0.34 * n[0], 1.0, -rise])
        rear -= axis * (rear @ axis)
        rear /= np.linalg.norm(rear)
        axes = np.stack((axis, rear, np.cross(axis, rear)))
        form, faces = blocks.weather(rng, 2 * length * focal / p[1])
        # Choose an interior point on the segment to a real corner.
        # The main rib runs back into the slope. Only its shorter ends
        # reach forward, by different amounts on either side of a break.
        x, y, z = form.T
        heel = np.argmax(np.sign(projection) * y - 0.66 * abs(z) - 0.54 * abs(x))
        offset = form - abs(projection) * form[heel]
        transform = (0.5 * length) * np.array([1.0, depth, thickness])[:, None] * axes
        split_face(form, rng, length, p + offset @ transform)
        rock = p + (form - abs(projection) * form[heel]) @ transform
        east, north, level = rock.T
        columns = np.rint(960 + focal * east / north).astype(int)
        if (horizon - focal * level / north - top[columns]).min() < 3.5:
            return
        dust = np.clip(0.19 + 0.11 * z, 0.07, 0.34)
        yield length, rock, faces, dust, grain

    for u, v, span, dip, count in _LIPS:
        # Sample across the actual edge. Look for a shoulder with a steep
        # return below and a flatter bearing just uphill. A deep gap at a
        # silhouette is not a footing on the same bed.
        options = []
        scale = span * focal / 3750
        for dx, dy in rng.uniform(-0.41, 0.41, (40, 2)) * scale:
            col, row = u + dx, v + dy - dip * dx
            base = site(col, row)
            if base is None or base[1][1] > -0.32:
                continue
            head = site(col, row - 0.16 * scale)
            toe = site(col, row + 0.21 * scale)
            if head is None or toe is None:
                continue
            back, front = head[0][1] - base[0][1], toe[0][1] - base[0][1]
            if max(abs(back), abs(front)) > 0.65 * span:
                continue
            score = (front + 0.36 * back) / span
            score += 0.24 * (head[1][2] - toe[1][2]) - 0.14 * base[1][0]
            options.append((score, col, row, base, front))
        if not options:
            continue
        _, col, row, base, front = max(options, key=lambda item: item[0])
        scale = span * focal / base[0][1]
        # The beds rise out of the face. Where the toe advances into
        # the underside, retain a longer projecting end to clear it.
        # The heel still penetrates the measured shoulder at the lip.
        advance = np.clip(-front / (0.43 * span), 0, 1)
        side = rng.choice((-1, 1))
        yield from slab(
            base,
            span * rng.uniform(0.85, 1.12),
            dip,
            rng.uniform(0.26, 0.53) + 0.16 * advance,
            0.72 + 0.29 * advance,
            rng.uniform(0.34, 0.52),
            0.12 + 0.22 * advance,
        )
        split = rng.uniform(0.32, 0.66)
        parts = [
            (side * (split - 1) * 0.48, -0.06, split, 0.51),
            (side * split * 0.48, 0.0, 1 - split, 0.29),
        ]
        # A short return under one end leaves a narrow, interrupted
        # opening. Side plates thin away from the centre of the fall.
        parts.append(
            (side * 0.11, rng.uniform(0.12, 0.29), rng.uniform(0.41, 0.64), 0.09)
        )
        for i in range(count):
            dx = side * (-1) ** i * rng.uniform(0.19, 0.68)
            dy = rng.uniform(-0.19, 0.39)
            size = rng.uniform(0.22, 0.45) if i < 2 else rng.uniform(0.13, 0.30)
            parts.append((dx, dy, size, rng.uniform(-0.08, 0.38)))
        for dx, dy, frac, reach in parts:
            foot = site(col + dx * scale, row + (dy - dip * dx) * scale)
            if foot is None or np.linalg.norm(foot[0] - base[0]) > 0.96 * span:
                continue
            yield from slab(
                foot,
                frac * span,
                dip,
                reach + rng.uniform(-0.17, 0.14),
                rng.uniform(0.59, 0.94),
                rng.uniform(0.31, 0.61),
                reach,
            )

    # Search along the lower margins of the deep seams for hanging
    # remnants. A buttress survives where the roof meets a cross joint.
    # Sample each opening at its actual depth before dividing it.
    for u, v, dip, span in (
        (1546, 1052, -0.28, 8),
        (1589, 1066, 0.23, 11),
        (1682, 1101, -0.34, 9),
        (1533, 1128, 0.39, 8),
        (1587, 1127, -0.14, 12),
        (1698, 1133, 0.29, 7),
        (1623, 1171, 0.34, 10),
    ):
        scale = span * focal / 3750
        # The longest recesses have more surviving ribs. Stagger the
        # supports so neighbouring beds leave different lengths of gap.
        if span >= 12:
            ribs = (-0.53, 0.09, 0.66)
        elif span > 8:
            ribs = (0.39, -0.17)
        else:
            ribs = (-0.34,)
        for dx in ribs:
            col = u + dx * scale
            row = v - dip * dx * scale
            wall = []
            for shift in np.arange(-6.0, 6.1, 0.5):
                hit = site(col, row + shift, -1.0)
                if hit is not None and hit[1][2] < -0.47:
                    wall.append((shift, hit))
            if not wall:
                continue
            shift, foot = wall[len(wall) // 3]
            size = span * rng.uniform(0.38, 0.66)
            yield from slab(foot, size, dip, -0.13, 1.17, rng.uniform(0.88, 1.26), 0.21)
            for i in range(3):
                offset = rng.uniform(-0.49, 0.49) * scale
                ledge = site(
                    col + offset,
                    row + shift - dip * offset - rng.uniform(1.0, 6.5),
                    -1.0,
                )
                if ledge is None or np.linalg.norm(ledge[0] - foot[0]) > span:
                    continue
                yield from slab(
                    ledge,
                    size * rng.uniform(0.44, 1.13),
                    dip,
                    rng.uniform(-0.23, 0.16),
                    0.88,
                    0.63,
                    0.14,
                )


def rim_beds(contact, top, focal, horizon):
    """Fit broken bed ends to the steep western return of High saddle."""
    rng = np.random.default_rng(3602)
    # Work along and across the diagonal in the full survey projection.
    # Find the edge of the actual triangles, including fresh notches.
    tangent = np.array([0.56, -0.83])
    tangent /= np.linalg.norm(tangent)
    inward = np.array([-tangent[1], tangent[0]])
    section = np.stack((tangent, inward))
    columns = np.arange(1270, 1515)
    trace = np.stack((2 * columns, 2 * top[columns]), axis=1) @ section.T
    valid = np.isfinite(trace[:, 1])
    trace = trace[valid]
    if len(trace) < 2:
        return
    trace = trace[trace[:, 0].argsort()]

    def site(s, depth):
        u, v = s * tangent + depth * inward
        ray = ((u - 1920) / (2 * focal), 1, (2 * horizon - v) / (2 * focal))
        return contact(ray, None)

    along = np.arange(np.floor(trace[0, 0]), np.ceil(trace[-1, 0]) + 1)
    edge = np.interp(along, *trace.T)
    for k, s in enumerate(along):
        lo, hi = edge[k] - 11, edge[k] + 11
        for _ in range(7):
            mid = (hi + lo) * 0.5
            if site(s, mid) is None:
                lo = mid
            else:
                hi = mid
        edge[k] = hi

    # The largest steps correspond to the four faults running through
    # the rim. Shorter shelves terminate in the steep returns between.
    for col, length, dip, side in (
        (1307, 5.1, 0.32, -1),
        (1325, 9.6, 0.61, 1),
        (1353, 6.3, 0.28, -1),
        (1380, 11.3, 0.44, -1),
        (1398, 4.6, 0.71, 1),
        (1415, 10.4, 0.53, 1),
        (1438, 6.4, 0.15, -1),
        (1460, 9.8, 0.73, 1),
        (1479, 5.1, 0.26, -1),
    ):
        if not np.isfinite(top[col]):
            continue
        joint = np.dot((2 * col, 2 * top[col]), tangent)
        scale = length * 2 * focal / 3750
        # The heel is attached to the face. Seek the triangle on which
        # the projecting end just clears the shoulder of the fracture.
        root = joint + side * scale * 0.37
        for i in range(7 if length > 8 else 4):
            if i == 0:
                s, span, margin = root, length, rng.uniform(-2.0, -1.1)
            elif i == 1:
                s = root - 0.21 * scale
                span, margin = length * 0.67, rng.uniform(2, 6)
            elif i == 2:
                s = joint - side * 0.32 * scale
                span, margin = length * 0.44, rng.uniform(-1.2, 0.83)
            else:
                s = root + rng.uniform(-0.65, 0.48) * scale
                span = length * rng.uniform(0.16, 0.43)
                margin = rng.uniform(0.7, 13)
            rim = np.interp(s, along, edge)
            axis = np.array(
                [1, rng.uniform(-0.48, 0.13), dip + rng.uniform(-0.25, 0.23)]
            )
            axis /= np.linalg.norm(axis)
            rise = rng.uniform(0.28, 0.54) if i == 0 else rng.uniform(-0.13, 0.32)
            rear = np.array([0.42, 1, -rise])
            rear -= axis * (axis @ rear)
            rear /= np.linalg.norm(rear)
            axes = np.stack((axis, rear, np.cross(axis, rear)))
            axes *= (
                0.5
                * span
                * np.array([1, rng.uniform(0.58, 1.06), rng.uniform(0.34, 0.68)])[
                    :, None
                ]
            )
            form, faces = blocks.weather(rng, 2 * focal * span / 3750)
            heel = np.argmax(form @ np.array([1.0, 0.76, -0.28]))
            reach = rng.uniform(0.26, 0.53)
            depth = rim + span * 2.2
            for attempt in range(4):
                foot = site(s, depth)
                if foot is None:
                    break
                p, normal, _, grain = foot
                if attempt == 0:
                    split_face(form, rng, span, p + (form - reach * form[heel]) @ axes)
                stone = p + (form - reach * form[heel]) @ axes
                x, y, z = stone.T
                pos = np.stack(
                    (1920 + 2 * focal * x / y, 2 * horizon - 2 * focal * z / y), axis=1
                )
                cross, inside = (pos @ section.T).T
                gap = inside - np.interp(cross, along, edge)
                # Recede into the original fault at its throat. A single
                # undulating block must not bridge the notch in profile.
                limit = np.maximum(margin, 1.1 - 0.43 * abs(cross - joint))
                shift = np.max(limit - gap)
                if abs(shift) < 0.30:
                    if normal[0] < 0.25 and normal[1] < 0.1:
                        dust = np.clip(0.18 + 0.10 * form[:, 2], 0.06, 0.32)
                        yield span, stone, faces, dust, grain
                    break
                depth += shift


def deposits(obj, coords, cover, grain, focal, horizon, fans=None):
    """Find individual contacts on the finished surface, in survey metres."""
    seed = {"East shoulder": 4260, "High saddle": 3750}[obj.name]
    rng = np.random.default_rng(seed)
    x, y, z = coords.reshape(-1, 3).T
    u = 960 + focal * x / y
    top = np.full(1991, np.inf, np.float32)
    columns = np.rint(u).astype(np.int32).clip(0, len(top) - 1)
    np.minimum.at(top, columns, horizon - focal * z / y)
    cover, grain = cover.ravel(), grain.ravel()
    occupied = {}
    # Track supporting planes around each piece. Interlocking stones can
    # overlap in the camera view while preserving space behind their lips.
    directions, _ = blocks.directions(2)
    directions = directions[directions @ np.array([1.0, 0.3, 0.07]) > 0].T

    def contact(ray, grade):
        hit, p, n, index = obj.ray_cast((0, 0, 0), ray)
        if not hit or (grade is not None and (n.z < grade or n.y > -0.06)):
            return None
        vertex = obj.data.polygons[index].vertices[0]
        return np.array(p), np.array(n), cover[vertex], grain[vertex]

    ledges = []
    if obj.name == "High saddle":
        ledges = list(projecting_beds(contact, top, focal, horizon))
        ledges.extend(rim_beds(contact, top, focal, horizon))
        yield from ledges

    # Area sampled from the front of the fold. Use the measured hollow
    # and local grade to retain concave shelves below the broken beds.
    count = 18000
    left, right = max(0, u.min()), min(1980, u.max())
    a = rng.uniform(left, right, count)
    b = rng.uniform(top.min(), 1490, count)
    starts = []
    for col, row in zip(a, b):
        if row <= top[int(col)] + 8:
            continue
        site = contact(((col - 960) / focal, 1, (horizon - row) / focal), 0.67)
        if site is not None:
            starts.append(site)
    # Catch larger shards directly under freshly exposed joints. The
    # projected proposal still has to hit the same physical shelf.
    scattered = len(starts)
    if fans is not None:
        source = np.flatnonzero(fans.ravel() > 0.22)
        if len(source):
            hits = rng.choice(source, min(510, len(source)), replace=False)
            for point in coords.reshape(-1, 3)[hits]:
                site = contact(point / point[1], 0.58)
                if site is not None and np.linalg.norm(point - site[0]) < 1.25:
                    starts.append(site)
    if not starts:
        return
    x, y, z = np.array([site[0] for site in starts]).T
    fall = y + 0.72 * z
    fan = planar((x + 0.26 * fall) / 12, fall / 24, seed + 15)
    patch = planar((x - 0.32 * fall) / 4, fall / 8, seed + 21)
    chance = np.clip(0.51 + fan + 0.58 * patch, 0.06, 1)

    chance[scattered:] = 1.0

    # Landing stones spread fragments around the toe and down the fall
    # line. Project each proposed position back onto a real triangle.
    # Reject jumps to the opposite wall of a gully or the next rib.
    pieces = []
    if obj.name == "High saddle":
        pieces.extend(rockfall(obj, focal, horizon, contact, rng))
    for site, weight in zip(starts, chance):
        loose = site[2]
        if rng.random() > weight * (0.055 + 1.02 * loose):
            continue
        pieces.append((0.82 + (3.8 + 2.4 * loose) * rng.random() ** 3.25, site))

    # Each detached slab stalls a small wedge of debris. Pack the heavy
    # ends side by side across the shelf and let narrow splinters collect
    # against their margins.
    for length, site in pieces.copy():
        p, n, loose, _ = site
        strike = np.array([-n[1], n[0], 0.0])
        strike /= np.linalg.norm(strike)
        down = np.cross(strike, n)
        turn = rng.uniform(-1.0, 1.0)
        for k in range(rng.integers(9, 20)):
            if k < 5:
                size = length * rng.uniform(0.32, 0.79)
                radius = rng.uniform(0.36, 0.55) * (length + size)
                angle = turn + k * 1.3 + rng.normal(0, 0.23)
            else:
                size = 0.12 + min(1.63, 0.46 * length) * rng.random() ** 2.45
                radius = rng.uniform(0.27, 1.08) * (length + size)
                angle = rng.uniform(-2.3, 2.3)
            target = p + radius * (np.cos(angle) * down + np.sin(angle) * strike)
            chip = contact(target / target[1], 0.58)
            if chip is None or np.linalg.norm(chip[0] - target) > 0.76 * radius:
                continue
            if chip[1] @ n < 0.44 or (chip[1][2] < 0.68 and chip[2] < 0.10):
                continue
            pieces.append((size, chip))

    # At the larger overhangs a broken end comes to rest below one
    # corner. Let its mantle of smaller pieces follow the same fall line.
    falls = np.random.default_rng(2718)
    for span, ledge, *_ in ledges:
        if span < 14:
            continue
        heel = ledge[ledge[:, 2].argmin()]
        for _ in range(17):
            drop = falls.uniform(0.12, 0.55)
            target = heel + span * np.array([falls.normal(0, 0.18), 0.0, -drop])
            chip = contact(target / target[1], 0.62)
            if chip is None or np.linalg.norm(chip[0] - heel) > 1.2 * span:
                continue
            size = span * (0.071 + 0.33 * falls.random() ** 2.3)
            pieces.append((size, chip))

    # Largest first so the fines collect in the gaps. Search as far
    # as the combined reach of this piece and the largest neighbour.
    cell = max((length for length, _ in pieces), default=1.0)
    largest = cell
    for length, ledge, *_ in ledges:
        largest = max(largest, length)
        centre = ledge.mean(axis=0)
        bounds = ledge @ directions
        key = tuple(np.floor(centre[[0, 2]] / cell).astype(int))
        occupied.setdefault(key, []).append(
            (centre, length, bounds.min(axis=0), bounds.max(axis=0))
        )
    for length, (p, n, loose, tone) in sorted(pieces, key=lambda item: -item[0]):
        i, j = np.floor(p[[0, 2]] / cell).astype(int)
        nearby = []
        reach = int(np.ceil(0.74 * (length + largest) / cell))
        for a in range(i - reach, i + reach + 1):
            for b in range(j - reach, j + reach + 1):
                for q, size, lower, upper in occupied.get((a, b), ()):
                    delta = p - q
                    gap = delta @ delta / (length + size) ** 2
                    if gap < 0.74**2:
                        nearby.append((gap, lower, upper))
        if any(gap < 0.265**2 for gap, _, _ in nearby):
            continue

        span = 2 * focal * length / p[1]
        form, faces = blocks.weather(rng, span)
        # Most blocks stop broadside to the fall line. Pieces wedged
        # between them can be pitched farther into the gully.
        strike = np.array([-n[1], n[0], 0.0])
        strike /= np.linalg.norm(strike)
        turn = rng.normal(0, 0.73)
        axis = np.cos(turn) * strike + np.sin(turn) * np.cross(n, strike)
        width = rng.uniform(0.45, 0.86)
        height = width * rng.uniform(0.55, 0.96)
        local = form * (0.5 * length * np.array([1.0, width, height]))
        feet = np.argmax(local @ _BEARINGS, axis=0)
        oriented = local @ np.stack((axis, np.cross(n, axis), n))
        stone = settle(obj, p, oriented, faces, feet, length)
        if stone is None:
            continue
        x, y, z = stone.T
        cols = 960 + focal * x / y
        lo, hi = max(0, int(cols.min()) - 2), min(len(top), int(cols.max()) + 4)
        if lo >= hi or (horizon - focal * z / y).min() < top[lo:hi].max() + 3:
            continue
        bounds = stone @ directions
        lower, upper = bounds.min(axis=0), bounds.max(axis=0)
        margin = 0.055 * length
        if any(
            np.all(upper - low > margin) and np.all(high - lower > margin)
            for _, low, high in nearby
        ):
            continue
        occupied.setdefault((i, j), []).append((p, length, lower, upper))
        # Powder from the same bed coats the foot and the small shards.
        # The exposed crowns show more of the parent limestone.
        dust = 0.33 + 0.21 * loose + 0.32 / (1 + length)
        scree = np.clip(dust - 0.12 * form[:, 2], 0.34, 0.84)
        joint = np.clip(tone + rng.normal(0.13, 0.07), 0.29, 0.87)
        yield length, stone, faces, scree, joint


def build(
    scene, name, coords, material, cover, grain, focal=7160, horizon=956, fans=None
):
    """Attach editable weathered fragments, preserving the survey material."""
    import bpy

    groups = {"Scree": [], "Talus": []}
    for length, *piece in deposits(
        scene.objects[name], coords, cover, grain, focal, horizon, fans
    ):
        layer = "Talus" if name == "High saddle" and length > 1.5 else "Scree"
        groups[layer].append(piece)
    for layer, pieces in groups.items():
        if not pieces:
            continue
        label = name + " · " + layer
        mesh = bpy.data.meshes.new(label)
        vertices, faces, dust, joints = zip(*pieces)
        sizes = [len(v) for v in vertices]
        offsets = np.cumsum([0] + sizes[:-1], dtype=np.int32)
        indices = [f + start for f, start in zip(faces, offsets)]
        blocks.populate(mesh, vertices, indices)
        for attr, field in (
            ("Scree", np.concatenate(dust)),
            ("Bed joints", np.repeat(joints, sizes)),
            ("Fracture", np.repeat(joints, sizes) * 0.65),
        ):
            values = mesh.attributes.new(attr, "FLOAT", "POINT")
            values.data.foreach_set("value", field.astype(np.float32))
        mesh.materials.append(material)
        obj = scene.objects.get(label)
        if obj is None:
            scene.collection.objects.link(bpy.data.objects.new(label, mesh))
        else:
            old = obj.data
            obj.data = mesh
            if not old.users:
                bpy.data.meshes.remove(old)
            mesh.name = label
    return scene.objects.get(name + " · Scree")
