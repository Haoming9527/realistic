"""Late-season rockfalls and broken limestone beds on the eastern snowbanks."""

import numpy as np

if __package__:
    from . import blocks
else:
    import blocks


# Areas where the last continuous snow crosses exposed beds. The survey
# uses the double-resolution lens. Length is in metres and dip is rise/run.
_BANKS = (
    (3381, 1498, 5, 0.78),
    (3406, 1472, 11, 0.54),
    (3318, 1587, 9, 0.83),
    (3388, 1654, 6, 0.46),
    (3405, 1657, 13, 0.46),
    (3438, 1630, 8, 0.71),
    (3468, 1659, 14, -0.31),
    (3516, 1640, 8, 0.67),
    (3544, 1659, 15, 0.53),
    (3540, 1616, 9, 0.42),
    (3572, 1665, 6, 0.86),
    (3550, 1558, 7, -0.6),
    (3590, 1541, 14, 0.32),
    (3614, 1546, 7, 0.49),
    (3648, 1572, 11, -0.68),
    (3647, 1510, 8, 0.77),
    (3688, 1615, 14, -0.48),
    (3702, 1522, 6, 0.81),
    (3719, 1622, 8, -0.26),
    (3739, 1530, 10, -0.53),
    (3772, 1597, 7, 0.71),
    (3784, 1637, 12, -0.34),
    (3756, 1662, 5, -0.56),
    (3338, 1636, 6, 0.62),
    (3598, 1647, 11, 0.87),
    (3742, 1616, 8, -0.35),
)


def _banks(wall, snow, focal, horizon):
    """Find the exposed toe of each bank, then follow the fall line below it."""
    mesh = wall.data

    def contact(u, v):
        ray = ((u - 1920) / (2 * focal), 1.0, (2 * horizon - v) / (2 * focal))
        hit, p, n, index = wall.ray_cast((0, 0, 0), ray)
        if hit and n.y < -0.08:
            ids = mesh.polygons[index].vertices
            return np.array(p), np.array(n), ids[0], sum(snow[i].value for i in ids) / 4

    for col, row, span, dip in _BANKS:
        rng = np.random.default_rng(741 * col + row)
        options = []
        # A change from snow to a rocky step in the same bed. Reject
        # apparent margins whose two sides are many metres apart in depth.
        for du, dv in rng.normal(size=(56, 2)) * (9.0, 7.0):
            u, v = col + du, row + dv - 0.27 * dip * du
            foot = contact(u, v)
            if foot is None or foot[1][2] < -0.15:
                continue
            upper, lower = contact(u + 1, v - 4), contact(u - 1, v + 4)
            if upper is None or lower is None or upper[3] < 0.44:
                continue
            if max(abs(other[0][1] - foot[0][1]) for other in (upper, lower)) > span:
                continue
            change = upper[3] - lower[3]
            if change < 0.47 or foot[3] > 0.62:
                continue
            score = change + 0.23 * foot[3] - 0.025 * np.hypot(du, dv)
            options.append((score, u, v, foot))
        if not options:
            continue
        _, u, v, foot = max(options, key=lambda entry: entry[0])
        p = foot[0]
        length = span * rng.uniform(0.85, 1.2)
        scale = 2 * focal * length / p[1]
        yield foot, length, dip
        # Adjoining short plates follow the strike of this bed. The
        # offset from the long slab varies as the exposed layer splits.
        for side in rng.permutation([-0.65, 0.64, -0.34, 0.28]):
            dx = side + rng.uniform(-0.1, 0.1)
            dy = rng.uniform(0.04, 0.37) - dx * dip
            tip = contact(u + dx * scale, v + dy * scale)
            if tip and tip[3] < 0.58 and np.linalg.norm(tip[0] - p) < 1.34 * length:
                yield (
                    tip,
                    length * rng.uniform(0.24, 0.57),
                    dip + rng.uniform(-0.17, 0.17),
                )
        # Large pieces lodge against steps. A burst of smaller chips
        # runs out over the ice. Avoid scattering across the next rib.
        for _ in range(rng.integers(6, 15)):
            run = rng.uniform(0.08, 0.83)
            x = rng.normal(-0.24 * run, 0.29 + 0.24 * run)
            site = contact(u + x * scale, v + run * scale)
            if site is None or site[1][2] < 0.60 or site[3] > 0.54:
                continue
            delta = site[0] - p
            if delta[2] > 0 or np.linalg.norm(delta) > (run + 1.1) * length:
                continue
            size = 0.79 + min(4.2, 0.42 * length) * rng.random() ** 2.4
            yield site, size, None


def apply(scene, focal=7160, horizon=956):
    """Anchor scattered plates to the final snow surface and shelter their lee."""
    import bpy
    from mathutils.bvhtree import BVHTree

    scene.view_layers[0].update()
    wall = scene.objects["East arete"]
    if not np.allclose(wall.matrix_world, np.eye(4)):
        raise ValueError("The eastern survey must be in world coordinates")
    mesh = wall.data
    snow = mesh.attributes["Fresh snow"].data
    columns = mesh.loops[3].vertex_index
    rng = np.random.default_rng(38017)
    sites, vertices, faces, colour, wet = [], [], [], [], []
    solids = []

    def add(item, tri, p, length, index, tone, water):
        # Keep fragments close at broken ends, but don't let one slab
        # pass through another. Only test intersecting bounding spheres.
        solid = BVHTree.FromPolygons(item.tolist(), tri.tolist(), all_triangles=True)
        radius = np.linalg.norm(item - p, axis=1).max()
        for q, r, other in solids:
            if (p - q) @ (p - q) < (radius + r) ** 2 and solid.overlap(other):
                return
        solids.append((p, radius, solid))
        sites.append((p, length, index))
        vertices.append(item)
        faces.append(tri + len(colour))
        colour.extend([rng.uniform(*tone)] * len(item))
        wet.extend(np.clip(water, 0, 1))

    # The gully bends west at the bottom. Aim at pockets in the chute,
    # then fan chips out over the ice rather than tracing a continuous line.
    pockets = [
        (3394, 1598, 6),
        (3378, 1617, 21),
        (3362, 1626, 8),
        (3351, 1641, 25),
        (3334, 1652, 13),
        (3327, 1679, 7),
        (3388, 1616, 9),
        (3369, 1624, 12),
    ]
    for u, v, count in pockets:
        size = rng.uniform(2.35, 4.1)
        for j in range(min(count, 7)):
            reach = rng.uniform(1.1, 4.3) if j < 5 else rng.uniform(4, 11)
            run, drift = rng.normal(size=2) * reach
            ray = (
                (u - 1920 - 0.66 * run + drift) / (2 * focal),
                1.0,
                (2 * horizon - v - run - 0.47 * drift) / (2 * focal),
            )
            hit, point, normal, face = wall.ray_cast((0, 0, 0), ray)
            if not hit or normal.z < 0.62 or normal.y > -0.13:
                continue
            ids = mesh.polygons[face].vertices
            if sum(snow[i].value for i in ids) < 2.4:
                continue
            # The falling fragments stop at the snow contact. Probe
            # two metres across the bank before seating a loose chip.
            if all(
                snow[ids[0] + offset].value > 0.48
                for offset in (8, -8, 6 * columns, -6 * columns)
            ):
                continue
            p, n = np.array(point), np.array(normal)
            # The intact end of the bed lodges first. Smaller pieces
            # tumble farther and settle in the gaps.
            plate = j < 5 and j < count // 2 and size > 1.1
            length = size if plate else 0.78 + 1.89 * rng.random() ** 2.7
            if any(np.linalg.norm(p - q) < 0.59 * (length + w) for q, w, _ in sites):
                continue
            along = np.cross(n, [0, 0, 1])
            along /= np.linalg.norm(along)
            angle = rng.normal(0.42, 0.36) if plate else rng.uniform(-1.56, 1.56)
            along = np.cos(angle) * along + np.sin(angle) * np.cross(n, along)
            shape, tri = blocks.weather(rng, 2 * focal * length / p[1])
            # Keep the exact ray hit inside the chip. Some thin ends
            # just break through the surface of the wind-packed crust.
            thick = rng.uniform(0.25, 0.46) if plate else rng.uniform(0.36, 0.71)
            shape[:, 2] += (
                rng.uniform(-0.24, 0.12) + rng.uniform(-0.21, 0.21) * shape[:, 0]
            )
            shape *= 0.5 * length * np.array([1.0, rng.uniform(0.46, 0.88), thick])
            item = p + shape @ np.stack((along, np.cross(n, along), n))
            add(
                item,
                tri,
                p,
                length,
                ids[0],
                (0.32, 0.75),
                0.57 - 1.7 * shape[:, 2] / length,
            )
            if plate:
                size = 0.56 * size

    # The jutting bed ends are set into the underlying rock. Orient the
    # fractured cap across the joint, then lower the heel into the wall.
    # Loose stones instead sit face up, with their long axes free to turn.
    for (p, n, index, cover), length, dip in _banks(wall, snow, focal, horizon):
        if any(np.linalg.norm(p - q) < 0.26 * (length + d) for q, d, _ in sites):
            continue
        if dip is None:
            axis = np.cross(n, rng.normal(size=3))
            width, thickness = rng.uniform(0.45, 0.82), rng.uniform(0.32, 0.76)
            lift = rng.uniform(0.08, 0.37)
        else:
            axis = np.array([1.0, rng.uniform(-0.27, 0.31), dip])
            axis -= n * (axis @ n)
            width, thickness = rng.uniform(0.41, 0.76), rng.uniform(0.48, 0.94)
            lift = rng.uniform(-0.17, 0.23)
        axis /= np.linalg.norm(axis)
        across = np.cross(n, axis)
        axis += rng.uniform(-0.25, 0.31) * n
        axis /= np.linalg.norm(axis)
        # Resolve a second scale of spalling on exposed lips. Small loose
        # chips need only the principal set of joint planes.
        detail = 1.45 if dip is not None else 1.0
        shape, tri = blocks.weather(rng, detail * 2 * focal * length / p[1])
        shape[:, 2] += lift
        shape *= 0.5 * length * np.array([1.0, width, thickness])
        item = p + shape @ np.stack((axis, across, np.cross(axis, across)))
        add(
            item,
            tri,
            p,
            length,
            index,
            (0.21, 0.64),
            0.54 + 0.25 * cover - 1.4 * shape[:, 2] / length,
        )

    if not sites:
        return
    # Short wind shadows follow the actual snow bench behind larger
    # stones. Keep the wake off distant ice across a step or crevasse.
    shelter = mesh.attributes["Snow shelter"].data
    height = len(mesh.vertices) // columns
    for p, length, index in sites:
        if length < 1.8:
            continue
        # Sheltered ice extends a few metres past a projecting corner.
        # On long beds the broken lip, not the full span, limits the wake.
        reach = min(length, 3.4)
        row, col = divmod(index, columns)
        for i in range(max(0, row - 12), min(height, row + 12)):
            for j in range(max(0, col - 3), min(columns, col + 34)):
                k = i * columns + j
                dx, dy, dz = np.array(mesh.vertices[k].co) - p
                if 0 < dx < 2.2 * reach:
                    radius = (dy + 0.22 * dx) ** 2 + (dz + 0.08 * dx) ** 2
                    fade = np.exp(-dx / reach - radius / (0.36 * reach) ** 2)
                    fade *= 1 - (dx / (2.2 * reach)) ** 2
                    shelter[k].value = max(
                        shelter[k].value, 0.47 * fade * snow[k].value
                    )
    stones = bpy.data.meshes.new("East arete · Moraine")
    blocks.populate(stones, vertices, faces)
    for name, data in (("Bed joints", colour), ("contact", wet)):
        attr = stones.attributes.new(name, "FLOAT", "POINT")
        attr.data.foreach_set("value", np.asarray(data, np.float32))
    stones.materials.append(mesh.materials[0])
    scene.collection.objects.link(bpy.data.objects.new(stones.name, stones))
    return stones
