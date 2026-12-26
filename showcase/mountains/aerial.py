"""Estimate how much of each camera ray lies in the light of the low sun.

The camera can see a skyline and a shaded cliff in almost the same direction.
For points below the crest only part of the intervening air sees the bright
solar disc. Integrate that fraction along the fixed lens rays, before shading
the solid rock itself with Cycles.
"""

import numpy as np

SPACING = 80
SLICES = 200
ACROSS = 1601
CELL = 3
RADIUS = 0.00465


def horizon(positions, sun):
    """Maximum terrain elevation along parallel light rays and its range."""
    sx, sy, sz = sun
    height = np.full((SLICES, ACROSS), -5000.0, np.float32)
    for points in positions:
        # Horizontal and vertical ordinates are constant on every solar ray.
        x, y, z = points.T
        col = np.rint((x - y * (sx / sy)) / CELL).astype(np.int32) + ACROSS // 2
        row = np.clip((y / SPACING).astype(np.int32), 0, SLICES - 1)
        ok = (col >= 0) & (col < ACROSS)
        np.maximum.at(height, (row[ok], col[ok]), (z - y * (sz / sy))[ok])
    # A mountain behind the sample can block the sun. One nearer to the
    # viewer cannot. Keep the distance to the occluder for the penumbra.
    k = np.arange(SLICES, dtype=np.int32)[:, None]
    top = np.maximum.accumulate(height[::-1], axis=0)[::-1]
    obstacle = np.minimum.accumulate(np.where(top == height, k, SLICES)[::-1], axis=0)[
        ::-1
    ]
    return top, obstacle


def integrate(profile, sun, cols=417, rows=209, extent=0.156):
    """Accumulate the lit fraction of an aerosol column through each depth."""
    slope_x = np.linspace(-extent, extent, cols, dtype=np.float32)
    slope_z = np.linspace(-extent * 0.5, extent * 0.5, rows, dtype=np.float32)[:, None]
    sx, sy, sz = sun
    table = np.empty((SLICES + 1, rows, cols), np.float32)
    table[0] = 1.0
    total = np.zeros_like(slope_z)
    direct = np.zeros_like(table[0])
    top, obstacle = profile
    for k in range(SLICES):
        y = (k + 0.5) * SPACING
        u = (slope_x - sx / sy) * y / CELL + ACROSS // 2
        x = np.clip(u.astype(np.int32), 0, ACROSS - 2)
        t = np.clip(u - x, 0.0, 1.0)
        h = top[k, x] * (1 - t) + top[k, x + 1] * t
        distance = SPACING * (obstacle[k, x] * (1 - t) + obstacle[k, x + 1] * t - k)
        radius = np.maximum(1.5, distance * RADIUS)
        q = np.clip(0.5 + 0.5 * ((slope_z - sz / sy) * y - h) / radius, 0.0, 1.0)
        # An integral across the finite disc gives a smooth penumbra.
        lit = q * q * (3.0 - 2.0 * q)
        density = (0.22 + y / 5300) * np.exp(-slope_z * y / 540.0)
        direct += density * lit
        total += density
        table[k + 1] = direct / total
    return table


def sample(table, points, extent=0.156):
    """Trilinear interpolation at the visible points of the terrain."""

    def axis(x, n):
        coord = np.clip(x, 0.0, n - 1.0001)
        i = coord.astype(np.int32)
        return i, (coord - i).astype(np.float32)

    n, h, w = table.shape
    east, north, up = points.T
    depth, a = axis(north / SPACING, n)
    x, b = axis((0.5 + east / north / (2 * extent)) * (w - 1), w)
    z, c = axis((0.5 + up / north / extent) * (h - 1), h)

    def plane(k):
        low = table[k, z, x] * (1.0 - b) + table[k, z, x + 1] * b
        high = table[k, z + 1, x] * (1.0 - b) + table[k, z + 1, x + 1] * b
        return low * (1.0 - c) + high * c

    return plane(depth) * (1.0 - a) + plane(depth + 1) * a


def sky_view(vertices):
    """Estimate diffuse sky exposure from the irregular survey surface.

    Each of the eight transects records the steepest obstruction above
    horizontal. Its squared sine is the fraction of diffuse irradiance
    lost by a horizontal shelf to that sector of a uniform sky.
    """
    # Two-metre patches are sufficient for water retention. Cycles still
    # traces direct light and shadows at the full mesh resolution.
    grid = vertices[::4, ::4]
    h, w = grid.shape[:2]
    obscured = np.zeros((h, w), dtype=np.float32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if not dx and not dy:
                continue
            high = np.zeros_like(obscured)
            for reach in (1, 2, 4, 8, 16, 32):
                x, y = dx * reach, dy * reach
                if abs(y) >= h or abs(x) >= w:
                    continue
                here = np.s_[max(0, -y) : min(h, h - y), max(0, -x) : min(w, w - x)]
                there = np.s_[max(0, y) : min(h, h + y), max(0, x) : min(w, w + x)]
                diff = grid[there] - grid[here]
                d2 = np.einsum("ijk,ijk->ij", diff, diff)
                sine2 = np.maximum(diff[..., 2], 0.0) ** 2 / np.maximum(d2, 0.04)
                np.maximum(high[here], sine2, out=high[here])
            obscured += high

    # Interpolate over the original mesh grid without blending across
    # either edge of the survey.
    def expand(field, count, axis):
        sample = np.arange(count, dtype=np.int32)
        i = sample // 4
        t = (sample % 4).astype(np.float32) / 4
        if not axis:
            t = t[:, None]
        return (
            field.take(i, axis=axis) * (1.0 - t)
            + field.take(i + 1, axis=axis, mode="clip") * t
        )

    return expand(expand(1.0 - obscured / 8, len(vertices), 0), vertices.shape[1], 1)


def windward(rock, positions, direction):
    """Estimate abrasion by dry wind funneled through the western pass.

    Only the raised limestone weathers to a pale surface. Test three
    nearby directions so a single narrow obstruction does not protect
    a whole edge. The rest of the wall retains its iron-rich skin.
    """
    from mathutils import Vector

    mesh = rock.data
    calcite = np.empty(len(positions), np.float32)
    mesh.attributes["Exposed rock"].data.foreach_get("value", calcite)
    norms = np.empty_like(positions)
    mesh.vertices.foreach_get("normal", norms.ravel())
    rays = [
        (Vector(direction) + Vector(delta)).normalized()
        for delta in [(0, -0.052, 0.028), (0, 0, 0), (0, 0.043, -0.033)]
    ]
    wear = np.zeros_like(calcite)
    for ray in rays:
        cosine = norms @ np.asarray(ray, np.float32)
        active = np.flatnonzero((calcite > 0.04) & (cosine > 0))
        # Keep the origins just clear of the incident triangles. Distant
        # mountains do not shelter these joints from the local current.
        starts = positions[active] + 0.036 * norms[active]
        clear = np.fromiter(
            (not rock.ray_cast(Vector(p), ray, distance=12.0)[0] for p in starts),
            dtype=bool,
            count=len(active),
        )
        wear[active] += cosine[active] * clear / len(rays)
    return wear


def bake(scene, sun, pass_direction):
    """Store the fractional sunlit path on the editable terrain meshes."""
    meshes = [
        o.data
        for o in scene.objects
        if o.type == "MESH" and not o.hide_render and o.name != "Valley cloud"
    ]

    def points(mesh):
        p = np.empty((len(mesh.vertices), 3), np.float32)
        mesh.vertices.foreach_get("co", p.ravel())
        return p

    # The last corner of the first quad identifies the next row of
    # each survey. Sheltered gullies stay damp on bare rock and retain
    # windblown grit and older ice at the edges of snowfields.
    for name in ("Ochre ridge", "East arete", "Far divide"):
        cliff = scene.objects[name].data
        columns = cliff.loops[3].vertex_index
        view = sky_view(points(cliff).reshape(-1, columns, 3))
        attr = cliff.attributes.new("Sky exposure", "FLOAT", "POINT")
        attr.data.foreach_set("value", view.ravel())
        if name == "Ochre ridge":
            exposure = windward(scene.objects[name], points(cliff), pass_direction)
            attr = cliff.attributes.new("Wind scour", "FLOAT", "POINT")
            attr.data.foreach_set("value", exposure)

    profile = horizon((points(mesh) for mesh in meshes), sun)
    table = integrate(profile, sun)
    for mesh in meshes:
        xyz = points(mesh)
        values = np.empty(len(xyz), np.float32)
        for i in range(0, len(xyz), 131072):
            segment = slice(i, i + 131072)
            values[segment] = sample(table, xyz[segment])
        field = mesh.attributes.new("Sunlit path", "FLOAT", "POINT")
        field.data.foreach_set("value", values)
