"""Place loose fragments and the projecting ends of the western beds."""

import numpy as np

from . import IN_MOUNTAINS_PACKAGE
from .survey import FRONTS, blur


def deposits(p, loose, grain, visible, rng, pixel, gritty=False):
    """Settle angular chips along the actual edges of the inclined mesh."""
    mask = visible & (loose > 0.26)
    mask[:3] = mask[-3:] = False
    mask[:, :3] = mask[:, -3:] = False
    r, c = np.nonzero(mask)
    # Rockfall sorts into pockets. Keep bedrock between them exposed.
    pocket = blur(loose, (2, 4, 8, 16))[r, c]
    # A narrow pocket on a cliff catches a denser scatter than an open fan.
    cover = loose[r, c]
    probability = (
        0.023 + 0.048 * pocket + 0.096 * np.maximum(0.0, cover - pocket)
    ) * cover
    east = p[r, c + 3] - p[r, c - 3]
    rise = p[r + 3, c] - p[r - 3, c]
    normal = np.cross(east, rise)
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-8)
    if gritty:
        # A steep change of gradient just uphill of a shelf supplies
        # splinters. Measure the wall's height above the shelf tangent.
        back = p[np.minimum(r + 8, len(p) - 1), c] - p[r, c]
        toe = np.clip((np.sum(back * normal, axis=1) - 0.12) / 0.63, 0.0, 1.0)
        probability *= 0.46 + 1.64 * pocket**1.6 + 3.08 * toe
    keep = rng.random(len(r)) < probability
    r, c, normal = r[keep], c[keep], normal[keep]
    here = p[r, c]
    # The centre of a closed fragment lies on a real edge, independent
    # of which diagonal the renderer selects for either adjacent quad.
    delta = np.where(
        rng.random((len(r), 1)) < 0.5, p[r, c + 1] - here, p[r + 1, c] - here
    )
    origin = here + rng.random((len(r), 1)) * delta
    stable = (normal[:, 2] > 0.62) & (normal[:, 1] < -0.1)
    roll = rng.uniform(-np.pi, np.pi, (len(r), 1))
    along = np.cross(normal, (0.0, 0.0, 1.0))
    along /= np.maximum(np.linalg.norm(along, axis=1, keepdims=True), 1e-8)
    along = np.cos(roll) * along + np.sin(roll) * np.cross(normal, along)
    axes = np.stack((along, np.cross(normal, along), normal), axis=1)
    width = (
        pixel * (0.90 + 3.84 * rng.random(len(r)) ** 5) * (0.72 + 0.39 * cover[keep])
    )
    if gritty:
        # Larger clasts travel farther down the slope. Retain the fines
        # caught in the open seams, even at the distal end of the fan.
        runout = np.clip((-origin[:, 2] - 132.0) / 76.0, 0.0, 1.0)
        width *= 0.51 + 0.24 * runout + (0.39 + 0.37 * runout) * (width / 2.1) ** 1.5
        width *= 1.0 - 0.36 * toe[keep] * np.minimum(1.0, width)
    # Work from the largest fallen blocks down to their small neighbours.
    order = np.argsort(-width[stable])
    return tuple(field[stable][order] for field in (origin, width, grain[r, c], axes))


def fragments(name, p, loose, grain, focal, horizon, sites=None):
    """Anchor larger pieces in thick deposits and leave intact limestone bare."""
    if IN_MOUNTAINS_PACKAGE:
        from ..talus import fracture, weather_block
    else:
        from talus import fracture, weather_block

    rng = np.random.default_rng(FRONTS[name][2])
    x, y, z = np.moveaxis(p, -1, 0)
    v = horizon - focal * z / y
    top = v.min(axis=0)
    visible = (v < 1465) & (v <= np.minimum.accumulate(v, axis=0))
    if name in ("Near buttress", "South col"):
        origin, widths, tints, axes = deposits(
            p,
            loose,
            grain,
            visible,
            rng,
            FRONTS[name][2] / focal,
            gritty=name == "South col",
        )
    elif sites:
        cover = sites["cover"]
        size = (0.48 + 3.47 * rng.random(len(cover)) ** 5) * (0.7 + 0.5 * cover)
        keep = rng.random(len(cover)) < 0.032 * cover
        origin, widths = sites["points"][keep], size[keep]
        tints, replaced = sites["tint"][keep], sites["moved"][keep]
        axes = None
    else:
        r, c = np.nonzero(visible & (loose > 0.37))
        size = (0.48 + 3.47 * rng.random(len(r)) ** 5) * (0.7 + 0.5 * loose[r, c])
        keep = rng.random(len(r)) < 0.032 * loose[r, c]
        origin = p[r[keep], c[keep]]
        widths = size[keep]
        tints = grain[r[keep], c[keep]]
        axes = None
    if name == "South col":
        if IN_MOUNTAINS_PACKAGE:
            from .. import blocks
        else:
            import blocks
    unit = x[0] * focal / y[0]
    pieces, indices, tone = [], [], []
    placed = np.empty((len(origin), 4))
    count = 0
    for slot, (point, length, tint) in enumerate(
        zip(origin, widths, tints, strict=True)
    ):
        distance = np.linalg.norm(placed[:count, :3] - point, axis=1)
        if np.any(distance < (placed[:count, 3] + length) * 0.42):
            continue
        if name == "South col":
            block, faces = blocks.weather(rng, 2 * length * focal / point[1])
            # The origin is a real point on a mesh edge. Intersect the
            # local vertical with the convex underside, then leave only
            # the bottom of the fragment embedded at this contact.
            a, b, c = block[faces].transpose(1, 0, 2)
            normals = np.cross(b - a, c - a)
            lower = normals[:, 2] < -1e-10
            depth = np.sum(a[lower] * normals[lower], axis=1) / normals[lower, 2]
            block[:, 2] -= rng.uniform(0.49, 0.81) * depth.max()
        else:
            block, faces = fracture(rng)
            if length > 1.53:
                block, faces = weather_block(block, faces, rng, 1)
        if axes is None:
            angle = rng.uniform(0, 2 * np.pi)
            a, b = np.sin(angle), np.cos(angle)
            rotation = ((a, b, 0), (-b, a, 0), (0, 0, 1))
        else:
            rotation = axes[slot]
        block *= (1.0, rng.uniform(0.41, 0.78), rng.uniform(0.26, 0.61))
        if name == "South col":
            block *= (1.18, 0.92, 1.14)
        block = point + 0.5 * length * (block @ rotation)
        u = focal * block[:, 0] / block[:, 1]
        lo = max(0, unit.searchsorted(u.min()) - 2)
        hi = min(len(unit), unit.searchsorted(u.max()) + 3)
        if (horizon - focal * block[:, 2] / block[:, 1]).min() < top[lo:hi].max() + 2:
            continue
        placed[count] = (*point, length)
        count += 1
        if sites and replaced[slot]:
            continue
        indices.extend((f + len(pieces)).tolist() for f in faces)
        pieces.extend(block)
        tone.extend([tint] * len(block))
    if sites:
        if IN_MOUNTAINS_PACKAGE:
            from .. import blocks
        else:
            import blocks
        patch = sites["patch"]
        rng = np.random.default_rng(4723)
        falls = deposits(
            p[patch],
            loose[patch] * sites["weight"],
            grain[patch],
            visible[patch],
            rng,
            FRONTS[name][2] / focal,
        )
        contacts = np.empty((len(falls[0]), 4))
        count = 0
        for point, length, tint, frame in zip(*falls, strict=True):
            distance = np.linalg.norm(contacts[:count, :3] - point, axis=1)
            if np.any(distance < (contacts[:count, 3] + length) * 0.44):
                continue
            fragment, faces = blocks.weather(rng, 2 * length * focal / point[1])
            fragment *= (0.5 * length) * np.array(
                [1.0, rng.uniform(0.55, 0.87), rng.uniform(0.42, 0.72)]
            )
            indices.extend((faces + len(pieces)).tolist())
            pieces.extend(point + fragment @ frame)
            tone.extend([tint] * len(fragment))
            contacts[count] = (*point, length)
            count += 1
    return pieces, indices, tone


def western_ends(p, focal):
    """Continue the outer beds past the weathered edge of the spur."""
    if IN_MOUNTAINS_PACKAGE:
        from ..talus import fracture, weather_block
    else:
        from talus import fracture, weather_block

    # Use the same eastings as western_shelves. The ridge runs obliquely
    # across the section, so find the crest separately on each transect.
    left, right, depth = FRONTS["Western spur"][:3]
    origin = (0.5 * (left + right) - 960) / focal
    east = depth * (p[0, :, 0] / p[0, :, 1] - origin)
    rng = np.random.default_rng(755)
    # Easting, survey rows below the lip, three spans in metres, dip
    # and crossfall. The origin of each closed slab is a vertex of the
    # parent rock, leaving the back of the slab buried in the face.
    for x, offset, spans, dip, crossfall in (
        (-16, 16, (9, 7, 8), 0.15, 0.44),
        (-3, 19, (17, 9, 8), 0.14, 0.81),
        (14, 17, (9, 7, 7), 0.12, 0.55),
        (34, 19, (11, 8, 10), -0.38, 0.60),
        (44, 22, (6.5, 6, 7), 0.28, 0.84),
    ):
        j = np.argmin(abs(east - x))
        i = np.argmax(p[:, j, 2] / p[:, j, 1]) - offset
        block, faces = fracture(rng)
        block, faces = weather_block(block, faces, rng, 2)
        block *= 0.5 * np.asarray(spans)
        block[:, 2] -= dip * block[:, 0]
        block[:, 1] -= crossfall * block[:, 0]
        yield p[i, j] + block, faces, i, j
