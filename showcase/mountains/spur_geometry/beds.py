"""Locate the exposed beds and fit adjoining slabs along their joints."""

import numpy as np

from . import IN_MOUNTAINS_PACKAGE
from .contacts import chute_blocks, weather_foot

# Cross joints on the exposed slopes. Each entry gives the position of
# an exposed bed in the registered survey view, span in metres and dip.
BEDS = {
    "Western spur": (
        (147, 993, 8, -0.62),
        (171, 1016, 10, -0.48),
        (192, 1021, 7, -0.81),
        (215, 1008, 9, -0.33),
        (233, 1049, 13, -0.68),
        (224, 1078, 7, -0.86),
        (254, 1081, 10, -0.58),
        (286, 1103, 7, -0.32),
        (309, 1156, 11, -0.74),
        (351, 1173, 8, -0.52),
        (373, 1220, 12, -0.62),
        (402, 1242, 9, -0.83),
        (414, 1263, 8, -0.41),
        (456, 1249, 12, -0.67),
        (470, 1280, 7, -0.58),
        (494, 1305, 11, -0.85),
    ),
    "High saddle": (
        (1555, 1097, 13, 0.66),
        (1520, 1127, 10, 0.51),
        (1545, 1132, 16, 0.95),
        (1515, 1167, 14, 0.76),
        (1475, 1162, 9, 0.88),
        (1460, 1187, 17, 1.03),
        (1500, 1192, 12, 0.61),
        (1465, 1217, 10, 0.48),
        (1420, 1287, 17, 0.84),
        (1395, 1257, 10, 0.53),
        (1450, 1242, 14, 0.62),
        (1502, 1322, 15, 0.79),
        (1563, 1265, 18, 0.83),
        (1588, 1193, 12, 0.44),
        (1643, 1226, 17, 0.60),
        (1671, 1175, 10, 0.70),
        (1690, 1287, 11, 0.56),
        (1715, 1252, 16, 0.95),
        (1740, 1272, 12, 0.47),
        (1760, 1252, 17, 0.64),
        (1795, 1217, 10, 0.92),
        (1835, 1192, 14, 0.74),
        (1805, 1172, 11, 0.52),
        (1780, 1152, 9, 0.69),
        (1875, 1242, 13, 0.77),
        (1870, 1297, 17, 0.56),
        (1814, 1279, 14, 0.85),
    ),
    "South col": (
        (77, 1264, 12, -0.49),
        (122, 1245, 9, -0.68),
        (194, 1225, 10, -0.39),
        (217, 1251, 11, -0.56),
        (245, 1260, 14, -0.77),
        (270, 1280, 10, -0.86),
        (300, 1335, 15, -0.66),
        (327, 1311, 9, -0.82),
        (350, 1366, 13, -0.49),
        (325, 1405, 10, -0.69),
        (255, 1315, 13, -0.42),
        (286, 1371, 9, -0.79),
        (260, 1410, 15, -0.58),
        (208, 1354, 13, -0.89),
        (182, 1311, 9, -0.45),
        (100, 1330, 13, -0.31),
        (68, 1395, 10, -0.64),
        (112, 1433, 14, -0.45),
        (211, 1430, 11, -0.61),
        (317, 1440, 16, -0.52),
    ),
    "Near buttress": (
        (1569, 1391, 6, 0.69),
        (1597, 1425, 9, 0.81),
        (1610, 1380, 6, 0.46),
        (1645, 1354, 8, 0.73),
        (1650, 1390, 5, 0.93),
        (1670, 1430, 8, 0.66),
        (1697, 1365, 8, 0.87),
        (1705, 1323, 7, 0.49),
        (1731, 1352, 5, 0.76),
        (1745, 1420, 10, 0.64),
        (1789, 1385, 7, 0.38),
        (1817, 1426, 8, 0.62),
        (1846, 1398, 6, 0.77),
        (1883, 1436, 6, 0.65),
    ),
}


def broken_beds(obj, focal, horizon):
    """Fit groups of adjoining, weathered slabs to the exposed bedrock."""
    if IN_MOUNTAINS_PACKAGE:
        from .. import blocks
    else:
        import blocks

    mesh = obj.data
    points = np.empty((len(mesh.vertices), 3), np.float32)
    mesh.vertices.foreach_get("co", points.ravel())
    x, y, z = points.T
    crest = np.full(1991, np.inf)
    column = np.rint(995 + focal * x / y).astype(int).clip(0, 1990)
    np.minimum.at(crest, column, horizon - focal * z / y)
    support = np.flatnonzero(np.isfinite(crest))
    crest = np.interp(np.arange(len(crest)), support, crest[support])
    joints = mesh.attributes["Bed joints"].data
    seed = {
        "High saddle": 634,
        "South col": 627,
        "Near buttress": 609,
        "Western spur": 751,
    }
    rng = np.random.default_rng(seed[obj.name])
    foreground = obj.name in ("South col", "Near buttress")
    if foreground:
        import bpy
        from mathutils.bvhtree import BVHTree

        ground = BVHTree.FromObject(obj, bpy.context.evaluated_depsgraph_get())
        foot_rng = np.random.default_rng(124 + seed[obj.name])

    def unit(v):
        return v / np.linalg.norm(v)

    def contact(x, y, span=0.0):
        ray = ((x + 0.5 - 960) / focal, 1.0, (horizon - y - 0.5) / focal)
        hit, point, normal, index = obj.ray_cast((0, 0, 0), ray)
        if not hit:
            return None
        p, n = np.array(point), np.array(normal)
        if n @ p > 0:
            n = -n
        vertex = mesh.polygons[index].vertices[0]
        if obj.name == "South col" and span > 3.0:
            # Measure bedding across the slab's embedded end. A single
            # narrow splinter at the contact cannot tip a whole slab.
            width = mesh.loops[3].vertex_index
            radius = round(0.10 * span * focal / (0.46 * p[1]))
            i, j = divmod(vertex, width)
            if (
                radius <= i < len(points) // width - radius
                and radius <= j < width - radius
            ):
                patch = points.reshape(-1, width, 3)[
                    i - radius : i + radius + 1, j - radius : j + radius + 1
                ]
                across = np.mean(patch[:, -1] - patch[:, 0], axis=0)
                up = np.mean(patch[-1] - patch[0], axis=0)
                n = unit(np.cross(across, up).astype(float))
                if n @ p > 0:
                    n = -n
        return p, n, joints[vertex].value

    for u, v, span, dip in BEDS[obj.name]:
        # Start the eastern outcrop on its own two survey streams. Its
        # slabs and chips must stay fixed as the west bank erodes.
        if obj.name == "South col" and (u, v) == (245, 1260):
            rng = np.random.default_rng(seed[obj.name])
            rng.bit_generator.advance(2235)
            rng.integers(0, 2**32, dtype=np.uint32)
            rng.random(27)  # Keep the half-word used by the next weathering cut.
            foot_rng = np.random.default_rng(124 + seed[obj.name])
            foot_rng.bit_generator.advance(2750)
        base = contact(u, v, span)
        if base is None:
            continue
        # Include the broken shoulders either side of the intact bed.
        span *= rng.uniform(0.79, 1.21)
        scale = span * focal / base[0][1]
        # A long slab, shorter neighbours on a common strike and a splinter
        # of the underlying bed. Find each centre on the actual rock face.
        along = unit(np.array([1.0, -dip]))
        down = np.array([-along[1], along[0]])
        for side, drop, size in (
            (0, 0, 1.0),
            (-0.63, 0.14, 0.49),
            (0.58, -0.08, 0.44),
            (0.12, 0.39, 0.63),
        ):
            root = base
            if side:
                size *= rng.uniform(0.65, 1.28)
                offset = along * side * rng.uniform(0.77, 1.17)
                offset += down * (drop + rng.uniform(-0.13, 0.13))
                root = contact(*(np.array([u, v]) + offset * scale), span=span * size)
                if root is None or np.linalg.norm(root[0] - base[0]) > span * 1.55:
                    continue
            point, normal, grain = root
            if side and size < 0.5 and rng.random() < 0.42:
                continue
            # Orient the cap to the measured face. A cross joint turns
            # the fracture away from the surface, leaving a projecting lip.
            axis = unit(
                np.array(
                    [1.0, rng.uniform(-0.28, 0.28), dip + rng.uniform(-0.17, 0.17)]
                )
            )
            # Follow the local bedding plane, keeping the back inside the
            # parent rock. The cap can tilt away from that plane at a joint.
            axis -= normal * (normal @ axis)
            if np.linalg.norm(axis) < 0.06:
                continue
            width = unit(np.cross(normal, axis))
            tilt = rng.uniform(-0.24, 0.27)
            axis = unit(unit(axis) + tilt * normal)
            axes = np.stack((axis, width, np.cross(axis, width)))
            length = span * size
            block, sides = blocks.weather(rng, 2 * length * focal / point[1])
            block *= (0.5 * length) * np.array(
                [1.0, rng.uniform(0.39, 0.86), rng.uniform(0.24, 0.54)]
            )
            block = point + block @ axes + rng.uniform(-0.039, 0.012) * length * normal
            # Limit the entire projected bounds, including the high
            # corners, to the inside of this particular ridge.
            x, y, z = block.T
            col = 995 + focal * x / y
            lo, hi = max(0, int(col.min()) - 2), min(len(crest), int(col.max()) + 4)
            if lo < hi and (horizon - focal * z / y).min() > crest[lo:hi].max() + 2:
                toe = []
                if foreground and 2 * length * focal / point[1] > 34.0:
                    block, toe = weather_foot(
                        ground,
                        block,
                        sides,
                        point,
                        normal,
                        axes,
                        length,
                        foot_rng,
                        focal,
                        horizon,
                        crest,
                    )
                yield block, sides, grain, 0.10
                for fragment, triangles in toe:
                    yield fragment, triangles, grain, 0.48
                # Small, denser splinters slide from the lip into pockets
                # below. Find a real supporting face for every fragment.
                if size < 0.55:
                    continue
                front = np.array(
                    [
                        960 + focal * point[0] / point[1],
                        horizon - focal * point[2] / point[1],
                    ]
                )
                for _ in range(rng.integers(7, 20)):
                    off = along * rng.uniform(-0.51, 0.56) + down * rng.uniform(
                        0.14, 0.68
                    )
                    support = contact(*(front + off * size * scale))
                    if support is None:
                        continue
                    foot, n, tint = support
                    if (
                        n[2] < 0.34
                        or np.linalg.norm(foot - point) > length * 1.16
                        or foot[2] > point[2]
                    ):
                        continue
                    dim = length * rng.uniform(0.048, 0.236)
                    axis = unit(np.cross(n, rng.normal(size=3)))
                    form, tri = blocks.weather(rng, 2 * dim * focal / foot[1])
                    form *= (
                        0.5
                        * dim
                        * np.array(
                            [1.0, rng.uniform(0.39, 0.83), rng.uniform(0.34, 0.77)]
                        )
                    )
                    small = foot + form @ np.stack((axis, np.cross(n, axis), n))
                    x, y, z = small.T
                    col = (995 + focal * x / y).astype(int).clip(0, len(crest) - 1)
                    if (horizon - focal * z / y - crest[col]).min() > 3:
                        yield small, tri, tint, 0.68

    if obj.name == "South col":
        yield from chute_blocks(ground, contact, focal, horizon, crest)
