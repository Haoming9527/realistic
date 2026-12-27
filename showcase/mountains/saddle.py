"""Re-section the two eastern folds and expose their fractured limestone."""

import numpy as np

if __package__:
    from . import rubble, spurs
    from .bedrock.fractures import (
        BREAKS,
        bed_ends,
        cleavage,
        daylight,
        exposed_ledges,
        limit,
        separate_folds,
        undercuts,
    )
    from .erosion import planar
    from .escarpment import fetch
else:
    import rubble
    import spurs
    from bedrock.fractures import (
        BREAKS,
        bed_ends,
        cleavage,
        daylight,
        exposed_ledges,
        limit,
        separate_folds,
        undercuts,
    )
    from erosion import planar
    from escarpment import fetch


def broken_wall(section, east, rise, wall, cut, lip=None):
    """Follow one continuous surveyed face over the steep central buttress."""
    # Re-section the 0.5 m north wall directly in its inclined plane.
    # A single rotation preserves the shape and spacing of its contacts.
    # Remove only the long slope already fitted to the saddle.
    q = rise + 240.0
    face = fetch(section, 1712 + 2.73 * q + 1.08 * east, 1514 + 2.73 * east - 1.08 * q)
    ribs = spurs.blur(face, (1, 2, 4, 8, 16, 24)) - face
    chips = spurs.blur(face, (1, 2)) - face
    # Let the adjacent inclined face cut into the exposed rock where a
    # long survey jump would otherwise stretch a whole side of a rib.
    across = fetch(
        section, 1480 - 1.95 * q + 2.13 * east, 1980 + 2.13 * q + 1.95 * east
    )
    side = spurs.blur(across, (1, 2, 4, 8, 16)) - across
    side = np.clip(side, -4.2, 4.2)
    bench = spurs.blur(wall, (1, 2, 4, 8, 16, 32, 48))
    cap = np.minimum(ribs, 2.4 + 0.8 * side)
    central = 0.81 * bench + 0.72 * ribs + 0.53 * cap + 0.26 * chips + 0.24 * side

    # The exposed eastern return faces west. Its broken contacts turn
    # around the fold where the central section passes behind it.
    flank = np.clip((east - 44.0) / 38.0, 0.0, 1.0)
    fold = spurs.blur(cut, (1, 2, 4, 8))
    x = east + 0.68 * bench - 1.44 * fold
    y = q + 0.91 * bench + 0.58 * fold
    face = fetch(
        section, 1440 + 1.65 * y - 2.36 * (x - 105), 1780 + 2.36 * y + 1.65 * (x - 105)
    )
    joint = spurs.blur(face, (1, 2, 4, 8, 16, 32, 52)) - face
    joint = 8.3 * np.tanh(joint / 8.3)
    seam = 0.29 * flank * joint + 0.41 * cut
    return central + flank * (
        0.85 * joint + 0.33 * cut + np.minimum(seam, 1.2 + 0.87 * side)
    )


def upper_wall(name, section, east, rise):
    """Follow measured rock across the crown and around its exposed cheek."""
    # Sample in two inclined planes. The broad transect carries the
    # uninterrupted buttress. The second supplies the sides of its
    # joints and the broken rock on a steep face between benches.
    q = rise + 68.0
    if name == "High saddle":
        bank = fetch(
            section, 1127 + 2.79 * q + 1.50 * east, 2461 + 2.79 * east - 1.50 * q
        )
        fold = fetch(
            section, 814 - 1.71 * q - 2.67 * east, 1031 - 1.71 * east + 2.67 * q
        )
    else:
        bank = fetch(
            section, 1508 + 2.14 * q + 2.34 * east, 1102 + 2.14 * east - 2.34 * q
        )
        fold = fetch(
            section, 730 + 2.91 * q + 1.26 * east, 1125 + 2.91 * east - 1.26 * q
        )
    bank = spurs.blur(bank, (1, 2, 4, 8, 16, 32, 40)) - bank
    cross = spurs.blur(fold, (1, 2, 4, 8, 16)) - fold
    returns = np.minimum(bank, 1.85 + 0.77 * cross)
    wall = 0.65 * bank + 0.45 * returns + 0.42 * cross
    # Across gaps in a transect, restore small fractures from the
    # other face after spreading the unresolved drop. This prevents
    # the limiting slope from becoming a single extruded strip.
    chips = spurs.blur(fold, (1, 2)) - fold
    return limit(wall, 0.55) + 0.28 * np.clip(chips, -0.67, 0.67)


def strata(name, survey, section, east, rise, exposure):
    """Follow surveyed beds across the slope and cut back their exposed ends."""
    # The broad ribs come from the half-metre DEM. Read the second set of
    # fractures across the north wall in its own steeply inclined plane.
    if name == "East shoulder":
        wall = spurs.section(survey, east, rise, 0.63, 0.76, 4090, 1570)
        row = 1760 + 2.32 * rise - 0.71 * east
        col = 2020 + 2.32 * east + 0.71 * rise
    else:
        wall = spurs.section(survey, east, rise, -0.48, 0.88, 2060, 1710)
        row = 1600 + 2.15 * rise + 0.64 * east
        col = 1540 + 2.15 * east - 0.64 * rise
    cut = fetch(section, row, col)
    cut = spurs.blur(cut, (1, 2, 4, 8, 16, 32, 64)) - cut
    cut = 9 * np.tanh(cut / 9)
    chip = cut - spurs.blur(cut, (1, 2, 4))
    if name == "High saddle":
        # Only observed relief may introduce a break in this face.
        patch = np.s_[:, east.searchsorted(-232.0) : east.searchsorted(238.0)]
        rock = broken_wall(
            section, east[patch[1]], rise[patch], wall[patch], cut[patch]
        )
        relief = wall + 0.76 * cut + 0.32 * chip
        relief[patch] += exposure[patch] * (rock - relief[patch])
        return limit(relief, step=0.68)

    # Below the East shoulder, stagger the contacts. Each resistant bed has a
    # short overhanging lip and an undercut on its lower side. Where a
    # joint truncates the bed, expose the return of the adjacent block.
    dip = 0.43
    fault = spurs.blur(wall, (1, 2, 4, 8, 12))
    level = rise - dip * east + 0.52 * fault + 1.8 * np.tanh(0.78 * fault)
    level += 0.23 * cut + 0.16 * chip
    rng = np.random.default_rng(int(1000 * abs(dip)))
    beds = np.cumsum(rng.uniform(4, 16, 185)).astype(np.float32) - 1200
    throw = rng.uniform(0.8, 3.8, len(beds)).astype(np.float32)
    j = np.searchsorted(beds, level).clip(1, len(beds) - 1)
    above, below = level - beds[j - 1], beds[j] - level
    step = np.clip(0.59 * above, 0.0, 1.0) * np.maximum(0.0, 1.0 - 0.14 * above)
    notch = np.clip(1.0 - 0.46 * below, 0.0, 1.0)
    ledge = throw[j - 1] * step - 0.37 * throw[j] * notch
    intact = np.clip(0.56 + 0.22 * (wall - fault) + 0.17 * cut, 0.0, 1.0)
    lip = intact * ledge
    relief = wall + 0.76 * cut + 0.32 * chip + lip
    return limit(relief)


def _crossings(p, mesh, mask=None):
    """Use Blender's actual quad diagonals, even when rebuilding in place."""
    from mathutils import Matrix
    from mathutils.bvhtree import BVHTree

    mesh.vertices.foreach_set("co", p.ravel())
    # A bulk coordinate write can retain old tessellation in Blender 4.0.
    # An identity transform invalidates that cache without moving the rock.
    mesh.transform(Matrix.Identity(4))
    mesh.update()
    mesh.calc_loop_triangles()
    triangles = np.empty((len(mesh.loop_triangles), 3), np.int32)
    mesh.loop_triangles.foreach_get("vertices", triangles.ravel())
    points = p.reshape(-1, 3)
    local = triangles
    if mask is not None:
        # The original grid stores two triangles per quad, in row order.
        i, j = np.nonzero(mask[:-1, :-1] | mask[:-1, 1:] | mask[1:, 1:] | mask[1:, :-1])
        cells = i * (p.shape[1] - 1) + j
        triangles = triangles.reshape(-1, 2, 3)[cells].reshape(-1, 3)
        ids, indices = np.unique(triangles.ravel(), return_inverse=True)
        points, local = points[ids], indices.reshape(-1, 3)
    tree = BVHTree.FromPolygons(points.tolist(), local.tolist(), all_triangles=True)
    pairs = [(a, b) for a, b in tree.overlap(tree) if a < b]
    return triangles[np.asarray(pairs, dtype=np.int32).reshape(-1, 2)]


def _expand(mask, radii):
    for n in radii:
        for axis in (0, 1):
            indices = np.arange(mask.shape[axis])
            mask = np.maximum(
                mask,
                np.maximum(
                    mask.take(indices - n, axis, mode="clip"),
                    mask.take(indices + n, axis, mode="clip"),
                ),
            )
    return mask


def _average(a, radii):
    for n in radii:
        for axis in (0, 1):
            indices = np.arange(a.shape[axis])
            a = 0.25 * (
                2 * a
                + a.take(indices - n, axis, mode="clip")
                + a.take(indices + n, axis, mode="clip")
            )
    return a


def untangle(p, mesh):
    """Separate true self-crossings while keeping the projecting bed ends."""
    faces = _crossings(p, mesh)
    if not len(faces):
        return
    h, w = p.shape[:2]
    u, v = p[..., 0] / p[..., 1], p[..., 2] / p[..., 1]
    for step in range(40):
        mark = np.zeros((h, w), bool)
        mark.ravel()[faces.ravel()] = True
        r, c = divmod(faces, w)
        top, left = max(0, r.min() - 50), max(0, c.min() - 50)
        window = np.s_[top : r.max() + 51, left : c.max() + 51]
        q = p[window]
        if step < 12:
            # Separate the sheets in the order of the original transects.
            # Most displacement follows the sightline to keep the outline.
            centres = np.stack((r.mean(2), c.mean(2)), axis=-1)
            di, dj = (centres[:, 1] - centres[:, 0]).T
            span = np.maximum(1e-5, np.hypot(di, dj))
            force = np.stack((0.57 * dj / span, di / span, 0.10 * di / span), axis=-1)
            force *= np.minimum(0.09 * span, 0.57)[:, None]
            push = np.zeros_like(q)
            count = np.zeros(q.shape[:2], np.float32)
            for side in (0, 1):
                idx = r[:, side] - top, c[:, side] - left
                np.add.at(push, idx, (2 * side - 1) * force[:, None, :])
                np.add.at(count, idx, 1)
            a, b = np.nonzero(_expand(mark[window], (1, 2)))
            i, j = a + top, b + left
            shift = _average(push, (1,))[a, b] / np.maximum(
                0.22, _average(count, (1,))[a, b, None]
            )
            shift[:, 0] += u[i, j] * shift[:, 1]
            shift[:, 2] += v[i, j] * shift[:, 1]
            q[a, b] += shift + 0.37 * (_average(q, (1,))[a, b] - q[a, b])
            margin = (1, 2, 4, 8, 8)
        else:
            # A fold can close beyond the immediate pair. Fair the remaining
            # pinch over progressively wider neighbourhoods until it clears.
            radii = (1, 2, 4, 8, 16)[: 2 + (step - 12) // 4]
            weight = _average(
                _expand(mark[window], (1, *radii)).astype(np.float32), radii
            )
            change = _average(q, radii) - q
            q += change * np.minimum(0.91, weight[..., None] * 1.25)
            margin = (1, 2, 4, 8, 16, 16)
        faces = _crossings(p, mesh, _expand(mark, margin))
        if not len(faces):
            break


def shoulder_beds(p, section, east, level, along, relief):
    """Expose the long beds of the intermediate spur below its intact rim."""
    run = slice(*east.searchsorted([-62.0, 230.0]))
    if run.start == run.stop:
        return
    rows = along[:, run].max(axis=1).searchsorted(-155.0)
    if rows == len(along):
        return
    patch = np.s_[rows:, run]
    x, h = east[run] - 80, level[patch] + 63
    depth = -along[patch]
    blend = np.clip(np.minimum(depth - 9, 107 - depth) / 16, 0, 1)
    blend *= np.clip(np.minimum(107 + x, 108 - x) / 24, 0, 1)
    blend *= blend * (3 - 2 * blend)
    # A dipping section through intact limestone and a second, steep
    # section across the open joints. Terminate each cap at its fracture.
    face = fetch(section, 1170 - 0.64 * x + 1.53 * h, 1620 + 1.53 * x + 0.64 * h)
    seam = fetch(section, 1185 + 0.33 * x + 1.83 * h, 1650 + 1.83 * x - 0.33 * h)
    radii = (1, 2, 4, 8, 16, 32, 48)
    bed = spurs.blur(face, (1, 2, 4, 8, 16, 32, 64, 64)) - spurs.blur(face, (1, 2))
    fault = spurs.blur(seam, radii) - spurs.blur(seam, (1,))
    stone = (
        1.14 * bed
        + 0.56 * np.minimum(bed, 1.5 + 1.34 * fault)
        + 0.82 * np.minimum(fault, 0)
    )
    stone = limit(stone, 0.64)
    # Rebuild over the broad underlying slope, leaving the toe, back
    # and skyline untouched. Sheltered recesses receive the loose rock.
    local = p[patch]
    axis = np.float32([-0.10, -0.94, 0.32])
    local += blend[..., None] * (
        _average(local, radii) - local + stone[..., None] * axis
    )
    relief[patch] += blend * (spurs.blur(relief[patch], radii) - relief[patch] + stone)


def rebuild(name, p, survey, section, focal, horizon, mesh=None, debris=None):
    """Sample a pitched rock face in metres, with the original projected rim."""
    x, y, z = np.moveaxis(p, -1, 0)
    h, w = y.shape
    u, v = 960 + focal * x / y, horizon - focal * z / y
    depth, grade = (4260, 0.61) if name == "East shoulder" else (3750, 0.73)
    pixel = depth / focal
    slope = np.float32(np.sqrt(1.0 - grade**2))
    # Place an actual column on the summit. Account for the renderer's
    # internal diagonal where a folded quad forms the crest.
    summit = u.ravel()[v.argmin()]
    left = summit - 0.5 * round(2 * (summit - 1080))
    columns = left + 0.5 * np.arange(w, dtype=np.float32)
    rim = spurs.crest(2 * (u - left), v, w, mesh)
    broad = spurs.blur(rim, (1, 2, 4, 8, 16, 32, 48))
    # Keep the changing depth of the ridge. A projecting toe can lie
    # hundreds of metres in front of the neighbouring crest.
    index = np.rint(2 * (u - left)).astype(np.int32).clip(0, w - 1)
    below = v - rim[index]

    def profile(offset):
        take = (below >= offset) & (below < offset + 21)
        edge = np.full(w, np.inf, np.float32)
        np.minimum.at(
            edge,
            index[take],
            y[take] + (below[take] - offset) * (grade * pixel / slope),
        )
        good = np.isfinite(edge)
        edge = np.interp(columns, columns[good], edge[good]).astype(np.float32)
        return spurs.blur(edge, (1, 2, 4, 8, 16, 32, 40))

    front, toe = profile(0), profile(160)

    # Allocate most samples to the steep upper walls. The spacing
    # increases gradually on the long slopes underneath the pass.
    rows = np.arange(h, dtype=np.float32)[:, None] / h
    if name == "High saddle":
        # Extend the close spacing to the lower row of broken shelves.
        rise = pixel * (675 * (rows - 0.9) - 7850 * np.minimum(0, rows - 0.212) ** 2)
    else:
        rise = pixel * (505 * (rows - 0.89) - 2770 * np.minimum(0, rows - 0.43) ** 2)
    east = (columns - 1610) * pixel
    offset = (broad - 950) * (pixel / slope)
    along = rise + 0.39 * offset
    exposure = np.clip((-along - 28.0) / 42.0, 0, 1)
    exposure *= np.clip((east + 230.0) / 40.0, 0, 1) * np.clip(
        (235.0 - east) / 56.0, 0, 1
    )
    level = rise - 0.61 * offset
    relief = strata(name, survey, section, east, level, exposure)
    # Displace normally to the inclined plane. A shelf may project
    # over its base without stretching a row of samples down the cliff.
    back = np.maximum(0.0, along)
    depth_delta = toe - front + 160 * (grade * pixel / slope)
    weight = np.clip(-along * (slope / (225 * pixel)), 0.0, 1.0)
    north = front + grade * along + depth_delta * weight * (2 - weight)
    # Tilt the relief axis toward the camera on steep crags so that
    # an overhang casts a shadow on the measured rock below.
    pitch = grade
    if name == "High saddle":
        pitch = grade - 0.22 * exposure * np.clip((86.0 - east) / 36.0, 0, 1)

    def register():
        elevation = slope * along - 1.32 * back + pitch * relief
        return spurs.register(broad - elevation / pixel, rim)

    # Registration extends the broadest folds far below the crest.
    # Keep the original lower surface fixed as the crown is resampled.
    lower = register()
    crown = np.clip((level + 142.0) / 32.0, 0, 1)
    crown *= np.clip((east + 151.0) / 50.0, 0, 1) * np.clip((191.0 - east) / 44.0, 0, 1)
    crown *= crown * (3.0 - 2.0 * crown)
    i = level.max(axis=1).searchsorted(-200.0)
    patch = np.s_[i:, east.searchsorted(-194.0) : east.searchsorted(212.0)]
    rock = upper_wall(name, section, east[patch[1]], level[patch])
    relief[patch] += crown[patch] * (rock - relief[patch])
    pitch = pitch + crown * (0.49 - pitch)
    north -= np.sqrt(1.0 - pitch**2) * relief
    ground = lower + crown * (register() - lower)
    p[..., 0] = ((columns - 960) / focal) * north
    if name == "High saddle":
        # Displace along the oblique shear plane so overhanging lips
        # cross their footings instead of projecting in camera columns.
        # Follow the turn of the buttress. Beyond the bend the exposed
        # face looks west and an eastward thrust runs along its surface.
        flank = np.clip((east - 24.0) / 28.0, 0.0, 1.0)
        p[..., 0] += (0.33 - 0.92 * flank) * relief * exposure * (1.0 - crown)
    # Side relief fades to zero inside the supporting outline.
    inset = np.clip((ground - rim - 5.0) / 14.0, 0, 1)
    shear = 0.28 if name == "High saddle" else -0.31
    p[..., 0] += shear * crown * inset * relief
    p[..., 1] = north
    p[..., 2] = (horizon - ground) * north / focal

    if name == "High saddle":
        support = np.clip((ground - rim - 13.0) / 23.0, 0, 1) * np.clip(
            (-along - 5.0) / 12.0, 0, 1
        )
        # Along the eastern return the face starts just beneath a thin
        # rim. Keep the skyline fixed, then allow the rock to overhang.
        turn = np.clip((40 - abs(east - 115.0)) / 9, 0, 1)
        turn = turn * np.clip((ground - rim - 3.5) / 6.0, 0, 1)
        support = np.maximum(support, turn * np.clip((-along - 1) / 5.0, 0, 1))
        fans = cleavage(p, east, level, relief, support, section)
        if mesh is not None:
            daylight(p)
            exposed_ledges(p, relief)
            untangle(p, mesh)
    elif name == "East shoulder":
        shoulder_beds(p, section, east, level, along, relief)
        # Ease the depth of the last six metres before the shoulder
        # turns away. Keep every point on the near side on its camera
        # ray, and phase out lateral shear on the reverse slope.
        turn = np.clip((along + 6) / 4, 0, 1) * np.clip((east + 62) / 8, 0, 1)
        turn *= turn * (3 - 2 * turn)
        shift = 0.8 * turn * np.sqrt(1 - pitch**2) * relief
        x += shift * (x / y)
        z += shift * (z / y)
        y += shift
        x += ((columns - 960) / focal * y - x) * (turn * np.clip(along + 1, 0, 1))
    across = np.roll(p, -2, 1) - np.roll(p, 2, 1)
    up = np.roll(p, -2, 0) - np.roll(p, 2, 0)
    n = np.cross(across, up)
    flat = n[..., 2] / np.maximum(0.001, np.linalg.norm(n, axis=-1))
    hollow = spurs.blur(relief, (1, 2, 4, 8, 16)) - relief
    loose = np.clip((flat - 0.53) / 0.36, 0, 1) * np.clip(0.45 + hollow / 2.7, 0, 1)
    loose *= np.clip((ground - rim - 2) / 8, 0, 1)
    grain = 0.49 - 0.26 * np.tanh(hollow / 1.8)
    if name == "High saddle":
        fans *= np.clip((flat - 0.44) / 0.27, 0.0, 1.0)
        loose += fans * (1.0 - loose)
        if debris is not None:
            debris[:] = fans
    return loose, grain


def apply(scene, survey, section, focal=7160, horizon=956):
    """Run after alpine.build and before placing the near spurs."""
    for name in ("East shoulder", "High saddle"):
        mesh = scene.objects[name].data
        width = mesh.loops[3].vertex_index
        p = np.empty((len(mesh.vertices) // width, width, 3), np.float32)
        mesh.vertices.foreach_get("co", p.ravel())
        fans = np.empty(p.shape[:2], np.float32) if name == "High saddle" else None
        loose, grain = rebuild(name, p, survey, section, focal, horizon, mesh, fans)
        mesh.vertices.foreach_set("co", p.ravel())
        for label, values in (("Scree", loose), ("Bed joints", grain)):
            mesh.attributes[label].data.foreach_set(
                "value", values.astype(np.float32, copy=False).ravel()
            )
        for label in ("Shelf", "Fresh snow"):
            if label in mesh.attributes:
                mesh.attributes.remove(mesh.attributes[label])
        mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
        mesh.update()
        if hasattr(mesh, "set_sharp_from_angle"):
            mesh.set_sharp_from_angle(angle=0.39)
        else:
            mesh.use_auto_smooth = True
            mesh.auto_smooth_angle = 0.39
        scene.view_layers[0].update()
        rubble.build(
            scene, name, p, mesh.materials[0], loose, grain, focal, horizon, fans
        )
