"""Preserve the arch's measured crest and follow the surveyed fall line beneath it."""

import numpy as np

if __package__:
    from . import escarpment, spurs
    from .bedrock.bedding import (
        _broken_returns,
        _joint_fall,
        _rib_beds,
        crossbeds,
        limestone,
        shoulder,
    )
    from .bedrock.drainage import _drainage, ramp, ravines
    from .bedrock.rockfall import _broken_slab, _chute, _headwall, _rockfall
else:
    import escarpment
    import spurs
    from bedrock.bedding import (
        _broken_returns,
        _joint_fall,
        _rib_beds,
        crossbeds,
        limestone,
        shoulder,
    )
    from bedrock.drainage import _drainage, ramp, ravines
    from bedrock.rockfall import _broken_slab, _chute, _headwall, _rockfall


def wall(p, scree, bed, snow, survey, strata):
    """Use a single 0.5 m survey to tie the crags, joints, scree and drainage together."""
    x, y, z = p.transpose(2, 0, 1)
    k = np.arange(len(y), dtype=np.float32)[:, None]
    v = 956 - 7160 * z / y
    a = v.argmin(axis=0)
    top = v.min(axis=0)
    cols = np.linspace(-168, 1415, len(a), dtype=np.float32)
    rib = 490 + 1.33 * (
        np.interp(
            cols,
            [200, 360, 405, 505, 605, 665, 710, 725, 750, 815, 960],
            [920, 871, 855, 840, 812, 790, 765, 752, 720, 730, 792],
        ).astype(np.float32)
        - 608
    )
    guard = np.maximum(top + 15, rib + 24)
    # Allocate a regular, continuous plane in strike and dip coordinates.
    # Blend only at the margins where the old arch needs to stay fixed.
    low = escarpment.smooth(p, (1, 2, 4, 8, 16, 32, 48))
    _, north, height = low.transpose(2, 0, 1)
    q = 0.8 * (north - 4990) + 0.6 * height
    inward = 0.6 * (north - 4990) - 0.8 * height
    # Keep straight transects on the open face and allow them to
    # converge gently towards the sloping wings of the pass.
    stripe = 1.33 * (cols - 623) / 7160
    left = 960 + stripe * 7160
    x0 = stripe * north
    q0 = q * 0.43 + (0.835 * (k - 814)) * 0.57
    dist = inward * 0.81 + (0.00046 * (x0 - 66) ** 2 - 8) * 0.19
    grade = 956 - 7160 * height / north
    weight = ramp(grade - guard, 0, 73) * ramp(a - k, 18, 134)
    weight *= ramp(left, 260, 530) * ramp(left, 1690, 1430)
    weight *= ramp(v - guard, -4, 43)
    broad = escarpment.smooth(strata, (1, 2, 4, 8, 16, 32, 64, 107, 173))
    contrast = strata - broad
    # Recess the upper ledges. Strata meet the light obliquely, with
    # asymmetric shoulders that turn towards the bottom of the valley.
    # Keep only the broad sweep of the high spur above the ice.
    # On steeper faces oblique rays leave long gaps in the survey.
    # The lower east ramp has continuous measurements of the same
    # joint system from the upper ribs down to the aprons below.
    old = escarpment.fetch(
        contrast, 1390 + 1.75 * q0 - 0.246 * x0, 1400 + 2.27 * x0 + 0.38 * q0
    )
    old = escarpment.smooth(old, (4, 7, 14, 28, 45))
    m = 898 + 2.12 * q0 + 0.19 * x0
    n = 2200 + 2.14 * x0 - 0.19 * q0
    # Preserve the old outline where the transects run off the survey.
    valid = (
        ramp(n, 1550, 1920)
        * ramp(n, 3188, 2950)
        * ramp(m, 5, 355)
        * ramp(m, 1750, 1460)
    )
    authentic = escarpment.fetch(contrast, m, n)
    reach = 0.92 * valid
    depths = (1.0 - reach) * old + reach * authentic
    seams = strata - escarpment.smooth(strata, (1, 2, 4, 8))
    fine = escarpment.fetch(seams, m, n) * valid
    # A second set of joints breaks across the bedding on the steepest
    # walls. Read them in a different direction in the survey plane.
    cross = escarpment.fetch(
        seams, 1200 + 1.8 * (q0 * 0.68 + x0 * 0.8), 1600 + 1.9 * (x0 * 0.65 - q0 * 0.77)
    )
    # Keep one measured wall continuous all the way to its foot. Fit
    # only the large-scale curvature of the pass to the old shoulder.
    supply = ramp(grade - guard, -28, 9) * ramp(a - k, 12, 57)
    sweep = escarpment.smooth(dist, (8, 16, 33, 52, 70, 88))
    reach = ramp(grade - guard, -12.0, 87.0)
    dist += reach * 0.91 * (sweep - dist)
    # The finer survey also captures fractures on a steep, oblique
    # rock terrace. A cut through that terrace gives the side of
    # each step a different inclination from its upper surface.
    terrace = spurs.section(
        survey,
        np.clip(x0 - 99, -510, 510),
        np.clip(q0 - 40, -416, 410),
        0.91,
        0.88,
        2700,
        1670,
    )
    # Protect intact horizontal ledges where the rock is compressed.
    # Near a joint, expose the second plane instead of continuing the
    # entire shelf through the fault.
    scar = escarpment.smooth(terrace, (1, 3, 6, 11))
    fresh = ramp(np.abs(scar) + 0.36 * np.abs(terrace - scar), 0.42, 4.9)
    twist = ramp(q0, 200.0, 24.0) * ramp(x0, -304.0, -60.0)
    fracture = (0.18 + 0.78 * twist) * (0.56 + 0.44 * fresh)
    # Water cuts the channels of this wall. The deposits below each
    # fall line partly bury its finest steps and broken strata.
    carving, fan, flow = ravines(x0, q0, depths, dist, supply, fine)
    cut = escarpment.smooth(carving, (1, 2))
    # The measured cross joints also continue across the recessed rock
    # on each side of a stream. Make room for the narrow fork above the
    # channel before increasing the grade below it.
    soft = escarpment.smooth(depths, (1, 3, 6, 12, 24, 36))
    steps = depths - soft
    high = escarpment.smooth(fine, (1, 2, 4))
    joints = cross - escarpment.smooth(cross, (1, 2, 4, 8))
    wash = escarpment.smooth(flow, (1, 2, 4, 8, 14))
    dist += reach * (0.226 * cut + 3.65 * flow - 3.19 * wash + 0.40 * old)
    dist += (1.16 - 0.24 * fan) * soft
    dist += reach * (
        (1.06 - 0.98 * fracture) * steps + (0.26 - 0.21 * fracture) * fine + 0.12 * high
    )
    dist += reach * (0.3 + 1.52 * fracture) * terrace
    # Preserve the wall's angular overhangs and exposed broken stone
    # inside the branching tributaries.
    step, ledge = limestone(x0, q0, dist, fine, cross, flow, fan)
    dist += reach * (
        (0.28 + 0.50 * ramp(np.abs(steps), 1.5, 6.0)) * joints
        + 0.23 * step
        + 0.30 * steps * (1.0 - fan) * (1.0 - fracture)
    )
    # The rock breaks obliquely across the fold. Project the fault
    # planes in the local strike section. The exposed lip and recess
    # occupy opposite sides of each fissure. Talus hides the bases.
    tilt = escarpment.smooth(dist, (4, 7, 11, 17, 23))
    crushed = 0.0
    for plane, breaks in (
        (
            x0 + 0.37 * q0 - 0.46 * tilt + 0.41 * terrace,
            [
                -179.0,
                -62.0,
                -48.0,
                12.0,
                54.0,
                114.0,
                151.0,
                159.0,
                202.0,
                291.0,
                311.0,
            ],
        ),
        (
            x0 - 0.63 * q0 + 0.29 * tilt + 0.32 * high,
            [-252.0, -79.0, -22.0, 41.0, 113.0, 126.0, 205.0, 238.0, 374.0],
        ),
    ):
        gaps = np.asarray(breaks, dtype=np.float32)
        j = np.searchsorted((gaps[1:] + gaps[:-1]) / 2.0, plane)
        d = plane - gaps[j]
        length = escarpment.smooth(tilt, (11, 18, 35)) - tilt
        g = ramp(length + 0.78 * terrace, -9.0, 5.0) * reach
        taper = ramp(d, -1.9, 1.2) * ramp(d, 12.1, 1.2)
        flank = ramp(d, 1.2, -1.7) * ramp(d, -19.0, -1.7)
        dist += g * (5.6 * taper - 4.45 * flank)
        crushed += g * taper
    ledge += ramp(-fine, 0.35, 2.35) * 0.15
    ledge *= 1.0 - np.minimum(0.91, crushed)
    flow = np.maximum(flow, np.clip(0.68 * crushed, 0.0, 1.0))
    apron = ramp(steps, 0.45, 4.2) * ramp(q0, 155.0, -95.0)
    washed = ramp(wash, 0.09, 0.31) * (1.0 - flow) * ramp(q0, 99.0, -69.0)
    fan = np.maximum(fan, np.minimum(1.0, 0.94 * apron + 0.8 * washed))
    # Large jumps between adjacent survey transects can span ten metres
    # in a single column. Distribute only those scarps over nearby rock.
    for _ in range(2):
        dr, dc = np.gradient(dist)
        seam = escarpment.smooth(ramp(np.hypot(dr, dc), 2.45, 4.65), (1,))
        dist += np.minimum(1.0, 1.65 * seam) * (escarpment.smooth(dist, (1, 2)) - dist)
    y1 = 4990 + 0.8 * q0 + 0.6 * dist
    z1 = 0.6 * q0 - 0.8 * dist
    # Don't let the elevated lip of a new bank cover a protected ridge.
    z1 = np.minimum(z1, (956 - guard) * y1 / 7160)
    x += (x0 - x) * weight
    y += (y1 - y) * weight
    z += (z1 - z) * weight
    pocket = ramp(fine, -0.2, 2.6) * ramp(depths, -6, 19)
    # Snow remains in the shadow of the last wall, and disappears
    # before reaching the lower scree. Keep the exposed crest dry.
    across = np.roll(p, -3, 1) - np.roll(p, 3, 1)
    up = np.roll(p, -3, 0) - np.roll(p, 3, 0)
    normal = np.cross(across, up)
    nz = normal[:, :, 2] / np.maximum(0.001, np.linalg.norm(normal, axis=2))
    wedge = ramp(nz, 0.64, 0.91) * ramp(depths, -1, 16)
    pack = np.clip(0.93 * wedge + 0.42 * pocket, 0, 1) * ramp(z, -170, 24)
    pack *= ramp(nz, 0.38, 0.74)
    # Melt and accumulation at the scale of a whole bench. Bridge
    # hollows with snow and let steep faces emerge from the drift.
    filling = np.maximum(escarpment.smooth(z, (1, 2, 3)) - z, 0)
    z += weight * pack * np.clip(0.31 + filling * 1.23, 0.2, 1.17)
    snow += weight * (np.clip(pack * 1.55, 0, 1) - snow)
    scree += weight * (ramp(fine, -1.8, 1.3) * ramp(nz, 0.25, 0.84) - scree)
    scree += weight * fan * 0.97 * (1.0 - scree)
    bed += weight * (np.clip(0.44 - 0.23 * fine, 0, 1) - bed)
    flow *= weight
    ledge *= weight
    shoulder(p, survey, flow, bed, ledge)
    crossbeds(p, survey, snow, flow, bed, ledge, scree, fan)
    _chute(p, survey, scree, bed, flow, fan, ledge)
    _headwall(p, survey, scree, bed, snow, flow, fan, ledge)
    _rockfall(p, survey, scree, bed, flow, fan, ledge)
    return flow, weight * fan, ledge


def _rim_stones(scene, rock, p):
    """Seat the broken ends of the headwall and shoulder beds on the divide."""
    import bpy

    if __package__:
        from . import blocks
    else:
        import blocks

    x, y, z = p[:, 1130:1660].transpose(2, 0, 1)
    rim = (z / y).argmax(axis=0), np.arange(x.shape[1])
    east, north, height = x[rim], y[rim], z[rim]
    bearing, pitch = east / north, height / north
    rng = np.random.default_rng(731)
    vertices, faces, joints = [], [], []
    count = 0
    # The three steep headwall joints reach the divide at different
    # angles. The broken ends of the first and last beds are staggered
    # in depth, so one cheek of the eastern joint hides the other.
    # Width, reach, thickness, free height, lateral and uphill offsets
    # are in metres. Rake leans the stone across the joint, and the
    # last two numbers give the length and gradient of the bevel.
    for head, lean, plates in (
        (
            133.0,
            0.18,
            (
                (-3.8, 5.8, 3.3, 1.28, -0.46, 5.7, -0.50, 0.62, 1.20),
                (12.2, 5.2, 5.6, 2.04, 0.48, -3.25, 0.57, 1.71, 1.16),
            ),
        ),
        (
            163.8,
            0.13,
            (
                (-11.1, 9.6, 5.6, 2.18, 0.52, 0, 0, 3.1, 0.94),
                (4.9, 7.2, 4.2, 1.12, 0.62, 0, 0.12, 1.73, 0.83),
            ),
        ),
        (
            183.7,
            -0.05,
            (
                (-5.8, 7.7, 4.3, 1.58, -1.71, 8.8, -0.16, 1.7, 0.64),
                (10.2, 7.4, 4.9, 2.21, -1.57, -3.6, 0.23, 1.9, 0.75),
            ),
        ),
        # The shoulder joints at 16, 73 and 103 m turn east towards
        # the viewer. Only one low, sloping lip remains on each bed.
        (-24.6, -0.53, ((-8.7, 4.3, 3.4, 1.24, -0.5, 1.6, -0.42, 1.6, 0.69),)),
        (52.9, -0.88, ((11.6, 5.6, 3.8, 1.52, -0.75, 1.1, 0.38, 2.8, 0.55),)),
        (98.1, -0.56, ((7.8, 3.5, 2.7, 1.27, -0.3, 1.15, 0.21, 1.7, 0.72),)),
    ):
        j = np.argmin(abs(east - head))
        for width, run, thick, free, offset, drift, rake, bevel, slope in plates:
            point, tri = blocks.weather(rng, 2.75 * abs(width))
            along, across, up = point.T
            side = np.sign(width)
            near = side * along
            t = (near - near.min()) / np.ptp(near)
            advance = run * (across - 0.59)
            rise = 0.17 * advance + thick * (up - 0.61 * t)
            rise -= slope * np.maximum(0, bevel - abs(width) * t)
            dy = advance + drift
            dx = side * offset + width * t + lean * dy + rake * rise
            k = np.argmin(abs(east - head - width))
            dip = (height[k] - height[j]) / (east[k] - east[j])
            dz = dip * dx + rise
            stone = np.stack((east[j] + dx, north[j] + dy, height[j] + dz), axis=1)
            # Follow the local skyline. The lower bed remains buried
            # without displacing any of the underlying headwall.
            base = stone[:, 1] * np.interp(stone[:, 0] / stone[:, 1], bearing, pitch)
            stone[:, 2] += free - np.max(stone[:, 2] - base)
            vertices.append(stone)
            faces.append(tri + count)
            joints.extend([rng.uniform(0.31, 0.68)] * len(stone))
            count += len(stone)
    name = rock.name + " · Summit beds"
    mesh = bpy.data.meshes.new(name)
    blocks.populate(mesh, vertices, faces)
    grain = mesh.attributes.new("Bed joints", "FLOAT", "POINT")
    grain.data.foreach_set("value", np.asarray(joints, np.float32))
    sky = mesh.attributes.new("Sky exposure", "FLOAT", "POINT")
    sky.data.foreach_set("value", np.full(count, 0.92, np.float32))
    mesh.materials.append(rock.data.materials[0])
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.matrix_world = rock.matrix_world.copy()


def apply(scene, survey, strata):
    if __package__:
        from . import ledge as ledges
        from . import talus
    else:
        import ledge as ledges
        import talus
    name = "Ochre ridge"
    obj = scene.objects[name]
    data = obj.data
    cols = data.loops[3].vertex_index
    p = np.empty((len(data.vertices) // cols, cols, 3), np.float32)
    data.vertices.foreach_get("co", p.ravel())
    arrays = {}
    for key in ("Scree", "Bed joints", "Fresh snow"):
        arr = arrays[key] = np.empty(p.shape[:2], np.float32)
        data.attributes[key].data.foreach_get("value", arr.ravel())
    runoff, spread, ledge = wall(p, *arrays.values(), survey, strata)
    _rib_beds(
        p,
        survey,
        strata,
        arrays["Bed joints"],
        runoff,
        ledge,
        arrays["Scree"],
        spread,
        arrays["Fresh snow"],
    )
    ledges.apply(p, survey, strata, arrays["Bed joints"], ledge)
    data.attributes.new("Runoff", "FLOAT", "POINT")
    arrays["Runoff"] = runoff
    data.attributes.new("Deposited stone", "FLOAT", "POINT")
    arrays["Deposited stone"] = spread
    data.attributes.new("Limestone bed", "FLOAT", "POINT")
    arrays["Limestone bed"] = ledge
    data.vertices.foreach_set("co", p.ravel())
    for label, v in arrays.items():
        data.attributes[label].data.foreach_set("value", v.ravel())
    data.update()
    scene.view_layers[0].update()
    talus.build(
        scene, name, p, data.materials[0], arrays["Scree"], arrays["Bed joints"]
    )
    _rim_stones(scene, obj, p)
