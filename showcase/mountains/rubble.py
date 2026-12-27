"""Small rockfalls collecting on shelves of the eastern limestone folds."""

from itertools import combinations

import numpy as np

if __package__:
    from . import blocks
    from .erosion import planar
    from .landforms.ledges import _LIPS, _PARTINGS, projecting_beds, rim_beds, split_face
else:
    import blocks
    from erosion import planar
    from landforms.ledges import _LIPS, _PARTINGS, projecting_beds, rim_beds, split_face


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
