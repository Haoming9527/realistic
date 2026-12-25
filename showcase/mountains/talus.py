"""Bedded outcrops and loose fragments on the near survey meshes."""

from itertools import combinations

import numpy as np

if __package__:
    from .erosion import planar
else:
    from erosion import planar


def below_rim(points, vertices, focal, horizon):
    """Keep the entire projected bounds of each rock inside its own slope."""
    x, y, z = points.T
    columns = np.rint(995 + focal * x / y).astype(int).clip(0, 1990)
    crest = np.full(1991, np.inf)
    np.minimum.at(crest, columns, horizon - focal * z / y)
    sampled = np.flatnonzero(np.isfinite(crest))
    if not len(sampled):
        return np.zeros(len(vertices), dtype=bool)
    crest = np.interp(np.arange(len(crest)), sampled, crest[sampled])
    x, y, z = vertices.transpose(2, 0, 1)
    u = 995 + focal * x / y
    first = np.floor(u.min(axis=1)).astype(int) - 2
    last = np.ceil(u.max(axis=1)).astype(int) + 2
    span = np.arange(1 + np.max(last - first, initial=0))
    cols = np.minimum(first[:, None] + span, last[:, None]).clip(0, 1990)
    return (horizon - focal * z / y).min(axis=1) > crest[cols].max(axis=1) + 4


def fragments(points, cover, grain, seed, focal=7160, horizon=956):
    """Return closed rocks and two per-rock material attributes, in survey units."""
    rng = np.random.default_rng(seed)

    def unit(v):
        return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-8)

    # Restrict detail to the overscan frame plus a margin for shadows.
    x, y, z = points[3:-3, 3:-3].transpose(2, 0, 1)
    r, c = np.nonzero(
        (np.abs(x) * focal < 995 * y)
        & (z * focal > (horizon - 1495) * y)
        & (z * focal < (horizon + 35) * y)
    )
    r, c = r + 3, c + 3
    p = points[r, c]
    # Survey spacing varies on cliffs. Sample per square metre of surface.
    left, right = points[r, c - 1], points[r, c + 1]
    front, back = points[r - 1, c], points[r + 1, c]
    cross = np.cross(right - left, back - front)
    area = 0.25 * np.linalg.norm(cross, axis=1)
    normal = unit(cross)
    grade = normal[:, 2]
    visible = (np.sum(p * normal, axis=1) < -0.07 * p[:, 1]) & (grade > -0.1)
    # Loose stone settles where the slope flattens or turns concave.
    # On steep, convex ground, cut projecting lips along the bedding.
    mean = (
        points[r, c - 3] + points[r, c + 3] + points[r - 3, c] + points[r + 3, c]
    ) / 4
    hollow = np.sum((mean - p) * normal, axis=1)
    sediment = cover[r, c]
    # Stone falls in groups. Concentrate fragments in short runs down
    # the face, with gaps where unbroken rock separates adjacent fans.
    east, north, height = p.T
    fall = north + 0.77 * height
    fan = planar((east + 0.28 * fall) / 8, fall / 19, seed + 15)
    patch = planar((east - 0.31 * fall) / 3.6, fall / 6.3, seed + 21)
    cluster = np.clip(0.38 + fan + 0.55 * patch, 0, 1)
    settled = np.clip((grade - 0.65) * 4.5, 0, 1)
    loose = settled * (0.17 + 0.65 * sediment + np.clip(0.14 + hollow, 0, 0.55))
    loose *= 0.06 + 1.03 * cluster**2
    lip = (
        np.clip((0.8 - grade) * 2.2, 0, 1)
        * (1 - sediment)
        * np.clip(0.72 - hollow, 0.12, 1)
    )
    # The high walls shed thin slabs. Only retain the exposed faces
    # of spurs near the pass to avoid filling buried ravines with gravel.
    density = loose + 0.024 * lip
    if seed in FOREGROUND.values() or seed in (4400, 3750, 4260, 5300):
        u = np.rint(995 + focal * east / north).astype(int).clip(0, 1990)
        v = np.rint(horizon - focal * height / north).astype(int).clip(0, 1495)
        nearest = np.full((1496, 1991), np.inf, dtype=np.float32)
        np.minimum.at(nearest, (v, u), north)
        visible &= north < nearest[v, u] + 1.5
        area = np.maximum(area, (seed / focal) ** 2)
        loose *= 5.4 * np.clip((grade - 0.73) * 5.2, 0, 1)
        density = loose + (0.3 + cluster) * lip * 0.083
        if seed >= 3750:
            visible &= v > (843 if seed == 5300 else 810)
            fade = np.clip((v - (852 if seed == 5300 else 896)) / 340, 0, 1)
            factor = (0.078 if seed == 5300 else 0.34) * (0.35 + 0.92 * fade)
            density *= factor
            loose *= factor
        else:
            # On the largest embedded slabs a break exposes bedrock.
            # Loose fragments fan out in depressions further downslope.
            rim = np.full(1991, np.inf)
            np.minimum.at(rim, u, v)
            fade = np.clip((v - rim[u] - 23) / 96, 0, 1)
            density *= 0.13 + 0.53 * fade
            loose *= 0.13 + 0.53 * fade
    pick = visible & (rng.random(len(r)) < np.minimum(area, 0.72) * density)
    size = np.count_nonzero(pick)
    rubble = rng.random(size) * density[pick] < loose[pick]

    # Randomize the attachment along a real edge. Both possible quad
    # triangulations contain this segment. The slab straddles the edge.
    delta = np.where(rng.random((size, 1)) < 0.5, right[pick], back[pick]) - p[pick]
    anchor = p[pick] + rng.random((size, 1)) * delta
    n = normal[pick]
    # Intersect the local tangent with the dipping beds in alpine.py.
    # Loose slivers rotate as they slide down the fall line.
    plane = np.where(rubble[:, None], (0, 0, 1), (0.25, 0.34, 1))
    strike = np.cross(n, plane)
    strike[np.linalg.norm(strike, axis=1) < 1e-5] = (1, 0, 0)
    angle = rng.normal(size=(size, 1)) * np.where(rubble, 1.23, 0.14)[:, None]
    along = unit(np.cos(angle) * strike + np.sin(angle) * np.cross(n, strike))
    down = np.cross(n, along)
    rand = rng.random(size)
    # Coarse blocks roll out onto the flatter shelf. A much larger
    # population of chips collects upslope, close to the fracture.
    runout = settled[pick] * (0.46 + 0.54 * cluster[pick])
    coarse = (0.58 + 0.75 * runout) * rand**4 + 5.1 * runout**1.4 * rand**31
    length = np.where(rubble, 0.24 + coarse, 0.59 + 3.57 * rand**4)
    if seed in FOREGROUND.values() or seed in (4400, 3750, 4260, 5300):
        length = np.where(rubble, 0.54 + 1.38 * coarse, 0.8 + 4.6 * rand**3)
        length *= (seed / 3120) ** 0.68
        if seed >= 3750:
            length *= 0.45 if seed == 5300 else 0.82
    width = length * rng.uniform(0.42, 0.89, size)
    height = width * rng.uniform(0.42, 0.93, size) * np.where(rubble, 1, 0.57)

    # Two broken corners, a sheared joint, and a chipped triangular facet
    # at the lip. Vary the cap tilt but keep the side walls planar.
    u = np.tile([-1.0, -1, 1, 1, 1, -1], (size, 1))
    v = np.tile([-1.0, -1, -1, 1, 1, 1], (size, 1))
    u[:, 1], v[:, 0] = rng.uniform(-0.8, 0.1, (2, size))
    u[:, 4], v[:, 3] = rng.uniform(-0.1, 0.8, (2, size))
    skew = rng.uniform(-0.34, 0.34, (size, 1))
    base = (
        anchor[:, None]
        + (0.5 * length[:, None] * (u + v * skew))[:, :, None] * along[:, None]
    )
    base += (0.5 * width[:, None] * v)[:, :, None] * down[:, None]
    axis = n + rng.uniform(-0.32, 0.32, (size, 1)) * down
    tilt = u * rng.uniform(-0.23, 0.23, (size, 1)) + v * rng.uniform(
        -0.35, 0.46, (size, 1)
    )
    chip = rng.uniform(0.16, 0.62, size)
    # Intersect each tapered side edge with the inclined crown plane.
    # Shortening one edge leaves a triangular chip and planar side faces.
    taper = rng.uniform(-0.58, 0.06, (size, 1))
    depth = 0.38 * width[:, None]
    rise = height[:, None] + depth
    slope = height[:, None] * tilt
    t = (rise + slope) / (rise - taper * slope)
    t[:, 2] *= chip + (1 - chip) * (depth / rise)[:, 0]
    bottom = base - (depth * axis)[:, None]
    edge = taper[:, :, None] * (base - anchor[:, None]) + (rise * axis)[:, None]
    top = bottom + t[:, :, None] * edge
    vertices = np.concatenate((bottom, top), axis=1).astype(np.float32)
    tone = np.clip(grain[r[pick], c[pick]] + rng.normal(0, 0.046, size), 0.06, 0.94)
    dust = np.where(rubble, 0.64 / (1 + 0.64 * length), 0.18) * sediment[pick]
    keep = below_rim(p, vertices, focal, horizon)
    if seed in (4400, 3750, 4260):
        # A few anchored lips emerge into the lower ravine. Limit their
        # reach to one stone at the foot of the slope, below all summits.
        foot = horizon - focal * anchor[:, 2] / anchor[:, 1]
        keep |= (foot > 1240) & ~rubble & (length < 2.7)
    return vertices[keep], dust[keep], tone[keep]


# The foreground masses stand in front of every other survey in their
# respective fields of view. A first hit on either is visible to the lens.
FOREGROUND = {"Near buttress": 1830, "South col": 3120}
DEBRIS = {**FOREGROUND, "Western spur": 4400, "High saddle": 3750}
TRIPLES = np.array(list(combinations(range(12), 3)))


def split_face(name, coords, focal, horizon):
    """Carve intersecting joint sets in the two nearest walls, in place."""
    if name not in FOREGROUND:
        return
    d = FOREGROUND[name]
    x, y, z = coords.reshape(-1, 3).T
    u = 960 + focal * x / y
    v = horizon - focal * z / y
    column = np.rint(u).astype(int).clip(0, 1919)
    rim = np.full(1920, np.inf)
    np.minimum.at(rim, column, v)
    # Keep the horizon of each individual outcrop, even where it meets
    # another wall. Taper into hidden rock at the edges of the view.
    reach = v - rim[column]
    area = np.where((reach > 3) & (u > -81) & (u < 2001) & (v < 1580))[0]
    power = np.clip((reach[area] - 3) / 18, 0, 1)
    power *= np.clip((1580 - v[area]) / 93, 0, 1)
    power *= np.clip(np.minimum(u[area] + 81, 2001 - u[area]) / 60, 0, 1)
    east = x[area]
    fall = -z[area] - 0.13 * (y[area] - d)
    # Average the backs of large in-place blocks independently of
    # their broken faces. Keep their protection distances from the rim.
    bank = coords
    for r in (1, 2, 4, 8, 5):
        for axis in (0, 1):
            idx = np.arange(bank.shape[axis])
            bank = (
                2 * bank
                + bank.take(idx - r, axis, mode="clip")
                + bank.take(idx + r, axis, mode="clip")
            ) * 0.25
    back = bank.reshape(-1, 3)[area, 1]
    # Bedding surfaces turn slightly between joint compartments. Long
    # cross fractures cut more steeply than the beds themselves.
    side = -1 if d == 3120 else 1
    pivot = side * east - 0.34 * fall
    cut = planar(pivot / 11, fall / 33, d)
    fault = np.clip(6 * cut, -1, 1)
    seam = fall - side * 0.28 * east + 1.48 * fault
    bed = planar((east + 0.21 * fall) / 29, seam / 6.4, d + 1)
    spall = planar(east / 2.6, seam / 1.4, d + 2)
    step = np.clip(5.6 * bed + 0.37 * spall, -1, 1)
    split = np.clip(1 - 6.8 * np.abs(cut + 0.035 * spall), 0, 1)
    # Larger slabs of parent rock run from crest to foot. Offset
    # their sides on cross joints and let weaker seams cut back into
    # the wall. Opposite banks have different strike and thickness.
    strike = (u[area] - (214 if d == 3120 else 1707)) * d / focal
    below = (v[area] - (1164 if d == 3120 else 1280)) * d / focal
    front = strike + (0.49 if d == 3120 else -0.64) * below + 1.9 * fault
    front += 0.13 * spall + 0.7 * planar(strike / 7, below / 14, d + 3)
    masses = (
        ((-39, 13, 11), (3, 20, 27), (23, 8, 8), (63, 17, 19))
        if d == 3120
        else ((-28, 11, 16), (0, 7, 6), (16, 16, 12), (52, 19, 17))
    )
    rock = np.zeros_like(strike)
    for pos, width, thickness in masses:
        offset = front - pos
        profile = np.clip(1 - np.maximum(0.79 * offset, -1.5 * offset) / width, 0, 0.85)
        rock += thickness * profile
    dip = below + (0.24 if d == 3120 else -0.52) * strike + 1.65 * cut + 0.32 * spall
    dip += fault * (2.45 if d == 1830 else 3.82)
    bounds = [-4, 11, 24, 29, 57, 71, 84, 91, 109, 128, 166]
    index = np.clip(np.searchsorted(bounds, dip), 1, len(bounds) - 1)
    lip = np.take(bounds, index) - dip
    support = np.clip((dip - np.take(bounds, index - 1)) / 7, 0, 1)
    bed_end = support * np.clip(lip / 0.91, 0, 1)
    intact = np.clip(0.54 + 1.85 * planar(east / 31, fall / 39, d + 9), 0, 1)
    chip = (1 - 0.81 * intact) * (1.55 * step + 0.49 * spall)
    smooth = (0.44 + 0.5 * intact) * (y[area] - back)
    depth = power * (
        rock
        + smooth
        + 3.2 * intact * bed_end
        + 0.49 * chip
        + 0.82 * fault
        - 2.6 * split
    )
    coords.reshape(-1, 3)[area] *= (1 - depth / y[area])[:, None]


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


def rockfall(scene, name, coords, material, focal, horizon):
    """Deposit groups of angular fragments on visible ledges of a near survey."""
    import bpy

    slope = scene.objects[name]
    rng = np.random.default_rng(DEBRIS[name])
    close = name in FOREGROUND
    x, y, z = coords.reshape(-1, 3).T
    crest = np.full(1920, np.inf)
    columns = np.rint(960 + focal * x / y).astype(int)
    inside = (columns >= 0) & (columns < len(crest))
    np.minimum.at(crest, columns[inside], horizon - focal * z[inside] / y[inside])
    columns = np.flatnonzero(crest < 1425)
    vertices, faces, joints, scree = [], [], [], []
    footprints = []
    fracture_color = []

    def deposit(u, v, diameter, parent=None, embedded=False):
        if not (
            0 <= u < 1920
            and v < 1460
            and 5 < v - crest[int(u)] < (282 if close else 494)
        ):
            return
        direction = ((u - 960) / focal, 1, (horizon - v) / focal)
        hit, point, normal, _ = slope.ray_cast((0, 0, 0), direction)
        minimum = 0.24 if embedded else (0.79 if parent is None else 0.69)
        if not hit or normal.z < minimum or normal.y > -0.16:
            return
        p, n = np.array(point), np.array(normal)
        # Discard hits across a gully and those on a separate projecting spur.
        if parent is not None and np.linalg.norm(p - parent[0]) > 3.1 * parent[1]:
            return
        if any(
            (u - a) ** 2 + (v - b) ** 2 < (0.41 * (d + diameter)) ** 2
            for a, b, d in footprints
        ):
            return

        length = diameter * p[1] / focal
        strike = np.array([-n[1], n[0], 0])
        strike /= np.linalg.norm(strike)
        angle = rng.normal(0, 0.78)
        along = np.cos(angle) * strike + np.sin(angle) * np.cross(n, strike)
        width = length * rng.uniform(0.52, 0.94)
        height = width * rng.uniform(0.61, 1.24)
        if embedded:
            # Thick, in-place slabs project out of the fractured wall.
            # Their bedding direction persists between adjacent blocks.
            angle = rng.normal(0.28 if DEBRIS[name] in (1830, 4400) else -0.17, 0.14)
            along = np.cos(angle) * strike + np.sin(angle) * np.cross(n, strike)
            width = length * rng.uniform(0.28, 0.66)
            height = width * rng.uniform(0.55, 0.98)
        block, polygons = fracture(rng)
        block, polygons = weather_block(
            block, polygons, rng, int(diameter > 5) + int(diameter > 12)
        )
        # Embed the basal portion. The exact ray hit is strictly inside
        # the convex hull even on steeply folded or heavily eroded ground.
        block[:, 2] += 0.38
        block = p + 0.5 * block @ (
            length * along,
            width * np.cross(n, along),
            height * n,
        )
        x, y, z = block.T
        extent = 960 + focal * x / y
        left = max(0, int(extent.min()) - 2)
        right = min(1920, int(extent.max()) + 4)
        if np.min(horizon - focal * z / y) < np.max(crest[left:right]) + 1.7:
            return
        fracture_color.extend([rng.uniform(0.12, 0.72)] * len(block))
        footprints.append((u, v, diameter))
        faces.extend((f + len(vertices)).tolist() for f in polygons)
        vertices.extend(block)
        joints.extend([rng.uniform(0.23, 0.94)] * len(block))
        scree.extend([rng.uniform(0.08, 0.57)] * len(block))
        return p, length, strike, np.cross(strike, n)

    # Each fan starts with a large lodged block. Distribute smaller pieces
    # in metres along and across its fall line, then find their own support.
    for _ in range(17 if close else 51):
        u = rng.choice(columns)
        v = crest[u] + rng.uniform(16, 175)
        deposit(u, v, rng.uniform(20, 56) * (1.35 if close else 0.44), embedded=True)

    groups = 0
    for u in rng.permutation(columns):
        v = crest[u] + rng.uniform(13, 152 if close else 382)
        core = deposit(u, v, rng.uniform(10, 19) * (1.24 if close else 0.47))
        if core is None:
            continue
        center, length, strike, down = core
        for diameter in sorted(
            rng.uniform(0, 1, rng.integers(45, 130)) ** 3, reverse=True
        ):
            x, y, z = center + length * (
                rng.normal(0, 0.92) * strike + rng.normal(0.57, 1.3) * down
            )
            deposit(
                960 + focal * x / y, horizon - focal * z / y, 1.5 + 12 * diameter, core
            )
        groups += 1
        if groups == (13 if close else 44):
            break

    label = name + " · Talus"
    data = bpy.data.meshes.new(label)
    data.from_pydata(vertices, [], faces)
    for key, values in (
        ("Scree", scree),
        ("Bed joints", joints),
        ("Fracture", fracture_color),
    ):
        attr = data.attributes.new(key, "FLOAT", "POINT")
        attr.data.foreach_set("value", np.asarray(values, dtype=np.float32))
    data.materials.append(material)
    obj = scene.objects.get(label)
    if obj is None:
        obj = bpy.data.objects.new(label, data)
        scene.collection.objects.link(obj)
    else:
        previous = obj.data
        obj.data = data
        if not previous.users:
            bpy.data.meshes.remove(previous)
        data.name = label
    return obj


def rebuild(scene, focal=7160, horizon=956):
    """Refresh the foreground debris meshes in a saved scene."""
    for name in DEBRIS:
        ground = scene.objects[name].data
        coords = np.empty((len(ground.vertices), 3), dtype=np.float32)
        ground.vertices.foreach_get("co", coords.ravel())
        rockfall(scene, name, coords, ground.materials[0], focal, horizon)


def build(scene, name, coords, material, cover, grain, focal=7160, horizon=956):
    """Add one flat-shaded mesh per near slope, reusing the bedrock material."""
    import bpy

    if name in DEBRIS:
        rockfall(scene, name, coords, material, focal, horizon)
    seeds = {
        **FOREGROUND,
        "Western spur": 4400,
        "Ochre ridge": 5300,
        "High saddle": 3750,
        "East shoulder": 4260,
    }
    if name not in seeds:
        return
    vertices, scree, joints = fragments(
        coords, cover, grain, seeds[name], focal, horizon
    )
    if not len(vertices):
        return
    faces = [[5, 4, 3, 2, 1, 0], [6, 7, 9, 10, 11], [7, 8, 9]]
    for i in range(6):
        j = (i + 1) % 6
        faces.append([i, j, j + 6, i + 6])
    indices = np.concatenate(faces).astype(np.int32)
    starts = np.cumsum([0] + [len(face) for face in faces[:-1]], dtype=np.int32)
    offsets = np.arange(len(vertices), dtype=np.int32)[:, None]
    data = bpy.data.meshes.new(name + " · Scree")
    data.vertices.add(vertices.size // 3)
    data.vertices.foreach_set("co", vertices.ravel())
    data.loops.add(len(vertices) * indices.size)
    data.polygons.add(len(vertices) * starts.size)
    data.loops.foreach_set(
        "vertex_index", (offsets * vertices.shape[1] + indices).ravel()
    )
    data.polygons.foreach_set("loop_start", (offsets * indices.size + starts).ravel())
    data.polygons.foreach_set("use_smooth", np.zeros(len(data.polygons), dtype=bool))
    data.update()
    for label, values in [("Scree", scree), ("Bed joints", joints)]:
        attr = data.attributes.new(label, "FLOAT", "POINT")
        attr.data.foreach_set(
            "value", np.repeat(values.astype(np.float32), vertices.shape[1])
        )
    data.materials.append(material)
    obj = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(obj)
    return obj
