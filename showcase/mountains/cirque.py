"""Re-survey the east arête on a continuous section pitched up the cirque."""

import numpy as np

if __package__:
    from . import escarpment, spurs
    from .snow.avalanches import (
        avalanche_tracks,
        lower_shelf,
        settle_banks,
        slab_releases,
        spring_thaw,
    )
    from .snow.cirque_beds import (
        ease,
        fork_bounds,
        headwalls,
        plucked_beds,
        split_chute,
        upper_shelf,
    )
else:
    import escarpment
    import spurs
    from snow.avalanches import (
        avalanche_tracks,
        lower_shelf,
        settle_banks,
        slab_releases,
        spring_thaw,
    )
    from snow.cirque_beds import (
        ease,
        fork_bounds,
        headwalls,
        plucked_beds,
        split_chute,
        upper_shelf,
    )


def grid(lo, hi, pitch, lower, upper):
    """Keep the whole return slope, spending most samples on the front."""
    core = np.arange(lo, hi, pitch, dtype=np.float32)

    def ends(count, reach):
        i = np.arange(1, count + 1, dtype=np.float32)
        return pitch * i + (reach - pitch * count) * (i / count) ** 2

    return np.r_[lo - ends(*lower)[::-1], core, core[-1] + ends(*upper)]


def foundation(u, height, depth, catch, cols, rise):
    """Recover the old spurs and drainage basins in a pitched coordinate frame.

    Survey rows cross the view obliquely. Intersect each row with the
    same set of vertical planes before measuring the uphill distance.
    Keep the nearest wall at a jump and discard detail below about 7 m.
    """
    rays = np.arange(cols[0] - 1, cols[-1] + 2, 2, dtype=np.float32)
    y, z, old = np.empty((3, len(u), len(rays)), np.float32)
    for i, line in enumerate(u):
        y[i] = np.interp(rays, line, depth[i])
        z[i] = np.interp(rays, line, height[i])
        old[i] = np.interp(rays, line, catch[i])
    along = 0.80 * y + 0.60 * z
    out = -0.60 * y + 0.80 * z
    levels = np.arange(rise[0] - 1, rise[-1] + 2, 1, dtype=np.float32)
    wall, firn = np.empty((2, len(levels), len(rays)), np.float32)
    for j, line in enumerate(along.T):
        ind = np.flatnonzero(np.diff(np.maximum.accumulate(line), prepend=-1e6) > 0)
        wall[:, j] = np.interp(levels, line[ind], out[ind, j])
        firn[:, j] = np.interp(levels, line[ind], old[ind, j])
        # Beyond a truncated transect continue down the return slope.
        wall[:, j] -= 1.18 * np.maximum(0, levels - line[ind[-1]])
        wall[:, j] += 0.55 * np.minimum(0, levels - line[ind[0]])
    r = rise[:, None] - levels[0]
    c = (cols - rays[0]) * 0.5
    wall = escarpment.fetch(spurs.blur(wall, (1, 2, 4, 6, 7)), r, c)
    firn = escarpment.fetch(spurs.blur(firn, (1, 2, 3)), r, c)
    return wall, firn


def fracture(survey, section, east, rise):
    """Intersect surveyed benches with a second set of dipping bed ends."""
    x = east.clip(-276, 273)
    h = (rise[:, None] + 165).clip(-424, 420)
    # The half-metre section stores distance *into* the limestone.
    # Its broad folds follow the old watershed, its beds retain the
    # original relative heights and step back along the second strike.
    bedding = spurs.bedding(section)
    slab = escarpment.fetch(
        bedding, 1200 + 2.32 * h + 0.56 * x, 1550 + 2.32 * x - 0.56 * h
    )
    joint = spurs.section(survey, x, h, -0.61, 0.59, 3660, 1650)
    # In a raw height survey, a vertical wall can appear as a jump
    # of many metres at a single post. Spread these steps over the
    # slope, retaining individual flakes where the bed is resolved.
    ramp = spurs.blur(joint, (1, 2, 4))
    shoulder = spurs.blur(ramp, (6, 10))
    flakes = joint - ramp
    joint = shoulder + 1.32 * np.tanh((ramp - shoulder) / 1.32)
    joint += 0.39 * np.tanh(flakes / 0.39)
    contact = spurs.blur(slab - joint, (1, 2, 4, 7))
    relief = 0.84 * slab - 0.44 * np.maximum(slab - joint - 0.82, 0)
    relief -= 1.30 * ease((contact - 0.95) / 1.25)
    # Fine broken lips remain exposed on both sides of the contact.
    splinter = joint - spurs.blur(joint, (1, 2, 4))
    relief += 0.44 * splinter
    relief -= spurs.blur(relief, (1, 2, 4, 8, 16, 32, 48))
    return relief, splinter


def drift(wall, firn, rock, chips, east, rise, section=None, exposed=None):
    """Fill sheltered ground to a smoother surface. High ribs pierce the pack."""
    bed = wall + rock
    seat = spurs.blur(bed, (1, 2, 4, 8, 12))

    def support(field):
        dx = np.gradient(field, axis=1) / np.gradient(east)
        dr = np.gradient(field, axis=0) / np.gradient(rise)[:, None]
        return (0.80 - 0.60 * dr) / np.sqrt(1 + dx * dx + dr * dr)

    # A bench must support the snow across several metres. The measured
    # snowfields determine where enough material reaches it to accumulate.
    hollow = np.tanh((spurs.blur(seat, (8, 16, 32)) - seat) / 2.6)
    grade = support(seat)
    stock = firn + 0.19 * hollow + 0.64 * (grade - 0.74)
    stock = np.minimum(stock, 0.48 + 1.64 * (grade - 0.59))
    # The exposed ends of competent beds survive above the eroded
    # shelf. Follow their surveyed strike over a few metres, cutting
    # the ends back along individual cross joints.
    swell = spurs.blur(rock, (1, 2, 4))
    ledge = swell - spurs.blur(swell, (8, 12, 18))
    rib = ease((ledge + 0.16 * (rock - swell) - 0.38) / 0.99)
    tip = ease((rock - swell + 0.25 * chips + 0.35) / 0.80)
    bed += rib * (2.35 + 0.64 * tip + 0.27 * chips)
    if section is not None:
        patch, reach, bedding, loose = upper_shelf(
            bed, rock, chips, section, east, rise
        )

    # A westerly wind crosses the dipping beds, dropping snow in
    # the lee of each spur. Measure shelter above the local bench
    # along the wind's path. The far edge of each wind shadow falls
    # by about 18 cm for every metre downwind.
    obstacle = spurs.blur(bed - seat, (1, 2, 3))
    shelter = np.zeros_like(bed)
    for span in (4, 8, 14, 23, 36, 50):
        drop = (span + 3) // 4
        upwind = obstacle[drop:, :-span]
        lee_side = shelter[:-drop, span:]
        np.maximum(lee_side, upwind - 0.048 * span, out=lee_side)
    lee = spurs.blur(np.maximum(0, shelter - 0.26 * obstacle), (1, 2, 4, 6))
    charge = ease((stock - 0.34) / 0.39)
    ice = seat + 5.1 * (stock - 0.47) + 0.19 * swell
    ice += charge * (0.41 + 0.65 * hollow + 1.74 * np.tanh(lee / 1.85))
    ice -= 0.40 * rib
    ice += 0.105 * chips + 0.073 * (rock - swell)
    # The exposed upper shelf retains a thinner mantle. Snow lodges
    # behind individual projecting beds, leaving the windward ends
    # and loose fragments protruding through the narrow drifts.
    if section is not None:
        shadow = spurs.blur(shelter[patch] - obstacle[patch], (1, 2, 4))
        tucked = ease((shadow - 0.14) / 1.86)
        ice[patch] += reach * (1.07 * tucked - 1.64 - 0.16 * bedding - 0.23 * loose)
        headwalls(bed, ice, rock, chips, stock, east, rise, section)
        split_chute(bed, ice, stock, rock, east, rise, section)
        # At the lower benches the ice retreats from projecting noses
        # of stone. Measure both convexity and support on the finished
        # bed so that a steep runnel can still trap a continuous bank.
        lip = spurs.blur(bed, (1, 2, 4))
        nose = lip - spurs.blur(lip, (3, 6, 10))
        lower = ease((-rise[:, None] - 61 - 84 * ease((east + 28) / 65)) / 43)
        lower *= ease((rise[:, None] + 412) / 65) * ease((east + 158) / 53)
        scour = lower * ease((nose - 0.07) / 0.94) * ease((0.74 - support(lip)) / 0.43)
        ice -= 1.54 * scour
        plucked_beds(bed, ice, rock, chips, east, rise, section)

    # The chalky ice edge rounds over to a steep toe above the rock.
    # Preserve the heel of a bank where it meets an uphill obstacle.
    depth = np.maximum(ice - bed, 0) * ease((stock - 0.26) / 0.22)
    pack = depth + 0.51 * ease(depth / 0.63)
    if section is not None:
        pack -= 0.38 * scour * ease(depth / 0.63)
        pack[patch] -= reach * (0.47 - 0.29 * tucked) * ease(depth[patch] / 0.63)
        # A remnant needs a continuous supporting shelf. Slough away
        # isolated pockets and taper the broken lips into the wall.
        area, weight = fork_bounds(east, rise)
        slope = support(spurs.blur(bed + pack, (1, 2, 4)))[area]
        stable = ease((slope - 0.49) / 0.2) * ease((pack[area] - 0.14) / 1.05)
        bearing = spurs.blur(stable, (1, 2, 4, 6))
        pack[area] *= 1 - weight * (1 - ease((bearing - 0.10) / 0.34))
        if exposed is not None:
            avalanche_tracks(bed, pack, rock, chips, east, rise, exposed)
            slab_releases(bed, pack, rock, chips, east, rise, section, exposed)
            spring_thaw(bed, pack, rock, chips, east, rise, section, exposed)
            settled = settle_banks(bed, pack, east, rise, exposed)
    terrain = bed + pack
    snow = ease(pack / 0.34) * (0.74 + 0.26 * ease(pack / 2.4))
    retention = ease((support(terrain) - 0.20) / 0.32)
    if exposed is not None:
        # Compacted ice survives the steep cut against the outer bank
        # when the old layer continues for metres beneath the channel.
        wall = spurs.blur(exposed, (1, 2, 4))
        retention = np.maximum(retention, ease(wall / 0.16) * ease(pack / 1.8))
        if section is not None:
            retention = np.maximum(retention, settled * ease(pack / 1.71))
    snow *= retention

    # Meltwater wets the exposed stone below a drift. Sample the ice
    # uphill of this point so only its foot carries a strong contact.
    bank = spurs.blur(ease(pack / 1.48), (1, 2, 3))
    above = bank.take(np.arange(len(bank)) + 5, axis=0, mode="clip")
    contact = ease((0.64 * above + 0.36 * bank) / 0.71)
    contact *= 1.0 - ease(pack / 1.05)
    scree = ease((grade - 0.62) * 3.4) * ease(0.43 + 0.57 * hollow)
    if section is not None:
        contact[patch] *= 1.0 - reach * (1.0 - 0.64 * tucked)
        scree[patch] = np.maximum(scree[patch], reach * np.minimum(1, loose))
    grain = 0.47 + 0.26 * np.tanh(0.51 * rock + chips)
    return terrain, snow, scree, grain, contact


def fit_rim(rows, top):
    """Carry the long folds of the watershed into the face.

    Match each wavelength of the rim to a ridge of the same scale.
    Using the unsmoothed rim to measure the distance to a broad fold
    would emboss every tooth of that rim on the snow below it. A short
    bed end instead dies out over its own width. A Gaussian falloff has
    zero slope at the join and the width bound keeps levels in order.
    """
    for radii, reach in (
        ((1, 2, 4, 8, 16, 24, 32, 48, 54, 58, 47), 108),
        ((1, 2, 4, 8, 16, 24, 32, 36), 34),
        ((1, 2, 4, 8, 12, 15), 11),
        ((1, 2, 4, 6), 5),
        ((), 1.6),
    ):
        tip = rows.min(axis=0)
        correction = spurs.blur(top - tip, radii)
        line = spurs.blur(tip, radii)
        extent = reach + 1.42 * np.abs(correction)
        distance = np.maximum(0, rows - line) / extent
        rows += correction * np.exp(-distance * distance)
    return rows


def retain_on_shelf(p, snow, east, rise):
    """Check the final direction of gravity on both arms of the chute."""
    # Use the actual adjacent faces after fitting the rim. A steep
    # projecting edge cannot retain powder from an upward-facing
    # neighbour through interpolation across their shared vertices.
    area, weight = fork_bounds(east, rise)
    q = p[area]
    across = np.diff(q, axis=1)
    uphill = np.diff(q, axis=0)
    # Test both diagonals of a non-planar quad. An average normal
    # can miss a downward-facing triangular lip.
    up = np.ones((len(q) - 1, q.shape[1] - 1), np.float32)
    for a in (across[:-1], across[1:]):
        for b in (uphill[:, :-1], uphill[:, 1:]):
            n = np.cross(a, b)
            z = n[..., 2] / np.maximum(np.linalg.norm(n, axis=2), 1e-6)
            np.minimum(up, z, out=up)
    corners = np.ones_like(weight)
    for i, j in ((0, 0), (1, 0), (0, 1), (1, 1)):
        adjacent = corners[i : i + len(up), j : j + up.shape[1]]
        np.minimum(adjacent, up, out=adjacent)
    seat = ease((corners - 0.45) / 0.10) * snow[area]
    # The shelf needs support over several metres. A scatter of
    # individual upward facets in a wall cannot anchor a drift.
    extent = spurs.blur(seat, (1, 2, 4, 6, 8))
    snow[area] += weight * (seat * ease((extent - 0.44) / 0.24) - snow[area])


def melt_margin(p, snow, rock, east, rise, section):
    """Open a melt channel along the actual foot of the exposed beds."""
    patch = np.s_[
        slice(*rise.searchsorted([-450, 48])),
        slice(*east.searchsorted([-143, 199])),
    ]
    x, h = east[patch[1]], rise[patch[0], None]
    q = p[patch]
    field = snow[patch]
    fold = spurs.blur(rock[patch], (1, 2, 4, 8))
    # Keep the winter deposits above the heated rock intact. Distance
    # along the pitched section is measured in metres on either side
    # of the continuous snow, ignoring individual exposed grains.
    extent = ease((x + 132) / 26) * ease((196 - x) / 17)
    extent = extent * ease((h + 438) / 45)
    extent *= ease((-h - 4 - 83 * ease((x + 41) / 75)) / 46)
    bank = spurs.blur(field, (1, 2, 3))
    cover = bank > 0.43
    edge = np.abs(np.gradient(bank, axis=0)) + np.abs(np.gradient(bank, axis=1))
    distance = np.minimum(8, np.abs(bank - 0.43) * 0.33 / (edge + 0.001))
    # Propagate the shortest crossfall to the rim. The two directions
    # have different post spacings. Stop beyond the width of a drift.
    for _ in range(22):
        next_d = distance.copy()
        for r, c, ds in ((1, 0, 0.34), (0, 1, 0.262), (1, 1, 0.43), (1, -1, 0.43)):
            here = np.s_[r:, max(0, c) : distance.shape[1] + min(0, c)]
            there = np.s_[
                : len(distance) - r, max(0, -c) : distance.shape[1] - max(0, c)
            ]
            np.minimum(next_d[here], distance[there] + ds, out=next_d[here])
            np.minimum(next_d[there], distance[here] + ds, out=next_d[there])
        distance = next_d
    d = np.where(cover, distance, -distance)
    # The darker rock sheds heat into the ice. A sharp bank stands
    # behind the channel and rounds off gradually towards the interior.
    # Follow the strike of the individual beds as they turn downhill.
    bedding = escarpment.fetch(
        section, 1570 + 0.92 * h + 0.61 * x, 1350 + 3.75 * x - 0.94 * h + fold
    )
    groove = spurs.blur(bedding, (1, 2, 4, 7, 11)) - bedding
    seam = np.tanh(groove / 1.3)
    weather = np.tanh(0.5 * fold - 0.33 * seam)
    wall = np.clip(np.minimum((d + 7) / 4.8, (-d + 0.28) / 1.66), 0, 1)
    moat = np.clip(1 - np.abs(d - 0.79) / 1.19, 0, 1)
    ridge = d - 0.38 * weather - 0.24 * seam
    lip = np.clip(np.minimum((ridge - 1.18) / 1.26, (7.7 - ridge) / 5.26), 0, 1)
    runnel = np.clip((-seam - 0.12) / 0.8, 0, 1) * ease((d - 0.9) / 3.5)
    lift = wall * (2.1 + 0.87 * weather) - moat * (0.60 + 0.21 * weather)
    lift += lip * (1.02 + 0.45 * weather) - 0.66 * runnel
    # Only snow loaded behind an upwind obstruction forms a cornice.
    # Leave exposed noses and the thin downhill runout entirely bare.
    across = np.arange(bank.shape[1])
    wind = spurs.blur(bank, (1, 2, 4, 8))
    change = wind.take(across + 15, axis=1, mode="clip")
    change -= wind.take(across - 15, axis=1, mode="clip")
    lee = ease((change + 0.12 * weather - 0.13) / 0.47)
    lee *= ease((h + 332 + 11 * fold) / 67)
    shelf = ease((wind - 0.12) / 0.56)
    crest = wall * ease((change - 0.22) / 0.52)
    shoulder = ease((np.abs(x - 12) - 34) / 22)
    old = lift * lee * 1.32 - 0.26 * runnel
    settled = lift * lee * 1.24 + 0.91 * crest - 0.08 * runnel * (1 - shelf)
    lift = extent * spurs.blur(old + shoulder * (settled - old), (1,))
    # Move the contact along the normal of the same inclined section.
    # The cut exposes the side of a coherent bank, not a fresh fall.
    ratio = q[..., 1] / 7500
    q[..., 1] -= 0.60 * lift
    q[..., 0] *= q[..., 1] / (7500 * ratio)
    q[..., 2] = (q[..., 2] / ratio + 0.80 * lift) * (q[..., 1] / 7500)
    return patch, extent


def local_shelter(p, patch, extent):
    """Estimate near-field occlusion above the snow's tangent plane."""
    q = p[patch]
    n = np.cross(np.gradient(q, axis=1), np.gradient(q, axis=0))
    n /= np.maximum(1e-6, np.linalg.norm(n, axis=2, keepdims=True))
    shade = np.zeros_like(extent)
    rows, cols = extent.shape
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
        forward, back = np.zeros_like(extent), np.zeros_like(extent)
        for step in (2, 4, 7, 12, 19):
            y, x = dy * step, dx * step
            i = np.s_[y:, max(0, x) : cols + min(0, x)]
            j = np.s_[: rows - y, max(0, -x) : cols - max(0, x)]
            delta = q[i] - q[j]
            delta /= np.maximum(1e-6, np.linalg.norm(delta, axis=2, keepdims=True))
            np.maximum(
                forward[j], np.einsum("ijk,ijk->ij", n[j], delta), out=forward[j]
            )
            np.maximum(back[i], -np.einsum("ijk,ijk->ij", n[i], delta), out=back[i])
        shade += forward**2 + back**2
    result = np.zeros(p.shape[:2], np.float32)
    result[patch] = extent * np.minimum(1, spurs.blur(shade / 3.2, (1, 2)))
    return result


def remodel(source, coords, catch, survey, section, focal, horizon):
    # Coordinates use the original lens and twice the original sampling.
    # The inclined plane has an orthogonal companion pointing up and
    # towards the pass. Moving along that normal permits overhangs.
    pixel = 7500 / (2 * focal)
    cols = grid(3010, 3890, 0.50, (125, 1290), (48, 174))
    rise = grid(-576, 234, 0.34, (78, 442), (54, 330))
    east = (cols - 3466) * pixel
    x, y, z = np.moveaxis(coords, -1, 0)
    u = 1920 + 2 * focal * x / y
    v = 2 * horizon - 2 * focal * z / y
    # Include triangle diagonals where the old surface folds in projection.
    edge = spurs.crest(2 * (u - 1700), v - 1400, 4801, source)
    top = 1400 + np.interp(2 * (cols - 1700), np.arange(len(edge)), edge)
    height = (2 * horizon - v) * pixel - 260
    wall, firn = foundation(u, height, y - 7500, catch, cols, rise)
    crag, chips = fracture(survey, section, east, rise)
    exposed = np.zeros_like(wall)
    face, snow, scree, grain, contact = drift(
        wall, firn, crag, chips, east, rise, section, exposed
    )
    # Register the crest in elevation, with successively shorter ranges
    # of influence. Invert the same basis at fixed uphill distance to
    # retain a regular surface through every projecting ledge.
    line = rise[:, None]
    rows = 2 * horizon - (260 + 0.60 * line + 0.80 * face) / pixel
    rows = fit_rim(rows, top.astype(np.float32))
    height = (2 * horizon - rows) * pixel
    north = 7500 + (line - 0.60 * (height - 260)) / 0.80
    p = np.empty((*face.shape, 3), np.float32)
    p[..., 0] = north * ((cols - 1920) / (2 * focal))
    p[..., 1] = north
    p[..., 2] = north * ((2 * horizon - rows) / (2 * focal))
    retain_on_shelf(p, snow, east, rise)
    patch, extent = melt_margin(p, snow, crag, east, rise, section)
    shelter = local_shelter(p, patch, extent)
    return p, snow, scree, grain, contact, shelter, exposed * ease(snow / 0.66)


def apply(scene, survey, section, focal=7160, horizon=956):
    """Replace the eastern survey, preserving the object and its material."""
    import bpy

    obj = scene.objects["East arete"]
    source = obj.data
    width = source.loops[3].vertex_index
    coords = np.empty((len(source.vertices), 3), np.float32).reshape(-1, width, 3)
    source.vertices.foreach_get("co", coords.ravel())
    catch = np.empty(coords.shape[:2], np.float32)
    source.attributes["Scree"].data.foreach_get("value", catch.ravel())
    # Use the old extent as a catchment estimate. The new bed
    # determines the actual depth and position of every snow margin.
    old = np.empty_like(catch)
    source.attributes["Fresh snow"].data.foreach_get("value", old.ravel())
    catch = 0.48 * catch + 0.52 * old
    p, snow, scree, grain, contact, shelter, exposed = remodel(
        source, coords, catch, survey, section, focal, horizon
    )
    mesh = bpy.data.meshes.new(obj.name)
    mesh.vertices.add(snow.size)
    mesh.vertices.foreach_set("co", p.ravel())
    w = p.shape[1]
    starts = np.arange(snow.size, dtype=np.int32).reshape(snow.shape)[:-1, :-1].ravel()
    indices = np.stack((starts, starts + 1, starts + w + 1, starts + w), axis=-1)
    mesh.loops.add(indices.size)
    mesh.polygons.add(starts.size)
    mesh.loops.foreach_set("vertex_index", indices.ravel())
    mesh.polygons.foreach_set("loop_start", np.arange(starts.size, dtype=np.int32) * 4)
    mesh.polygons.foreach_set("use_smooth", np.ones(starts.size, dtype=bool))
    mesh.update()
    if hasattr(mesh, "set_sharp_from_angle"):
        mesh.set_sharp_from_angle(angle=0.36)
    else:
        mesh.use_auto_smooth = True
        mesh.auto_smooth_angle = 0.36
    for name, values in (
        ("Fresh snow", snow),
        ("Scree", scree),
        ("Bed joints", grain),
        ("contact", contact),
        ("Snow shelter", shelter),
        ("Scoured ice", exposed),
    ):
        attr = mesh.attributes.new(name, "FLOAT", "POINT")
        attr.data.foreach_set("value", values.ravel())
    mesh.materials.append(source.materials[0])
    obj.data = mesh
    if not source.users:
        bpy.data.meshes.remove(source)
    mesh.name = obj.name
