"""Shape the shelves, exposed face and bench of the western spur."""

import numpy as np

from . import IN_MOUNTAINS_PACKAGE
from .survey import blur, fetch


def western_shelves(east, rise, along, crag, apron, strata):
    """Split the projecting ribs of the western spur along short cross joints."""
    # Work only on the exposed cheek, in metres along its inclined section.
    patch = (
        slice(*rise[:, 0].searchsorted([-270.0, 0.0])),
        slice(*east.searchsorted([-260.0, 95.0])),
    )
    x, fall = east[patch[1]], -rise[patch[0]]
    rock = crag[patch]
    # Use the short returns of the surveyed wall to break the lip of
    # each joint. The two faces share the same trace along the contact.
    layer = fetch(strata, 1770 - 4.4 * fall - 1.62 * x, 2110 + 4.8 * x - 1.5 * fall)
    fracture = blur(layer, (1, 2, 4, 8))
    flake = layer - fracture
    wall = blur(rock, (1, 2, 4, 8, 16, 32))
    across = np.gradient(wall, x, axis=1)
    down = np.gradient(wall, fall[:, 0], axis=0)
    high = np.zeros_like(rock)
    low = np.zeros_like(rock)
    # East and fall at each contact, dip of the joint, plunge of the rib,
    # half span, length and throw. Adjacent ribs share a break but the
    # lip is offset across the intervening fault.
    for u, v, dip, plunge, width, length, throw in (
        (-198, 82, -0.38, 0.71, 17, 34, 5.2),
        (-166, 49, 0.24, 0.53, 12, 23, 4.3),
        (-143, 30, -0.52, 0.76, 16, 30, 5.8),
        (-115, 39, -0.17, 0.35, 12, 19, 3.7),
        (-96, 76, 0.31, 0.54, 18, 48, 7.2),
        (-126, 99, -0.46, 0.78, 24, 39, 7.1),
        (-97, 133, -0.41, 0.51, 17, 27, 4.8),
        (-69, 108, -0.34, 0.39, 12, 31, 5.4),
        (-43, 67, -0.45, 0.71, 15, 26, 5.9),
        (-30, 102, 0.14, 0.53, 19, 35, 7.0),
        (-1, 121, -0.52, 0.65, 12, 24, 4.7),
        (10, 165, -0.48, 0.34, 18, 21, 5.6),
    ):
        i, j = np.argmin(abs(fall[:, 0] - v)), np.argmin(abs(x - u))
        dx, dy = x - u, fall - v
        a = dx - plunge * dy + 0.22 * fracture
        b = dy - dip * dx + 0.29 * fracture + 0.16 * flake
        sides = np.minimum(1.6 * (width + a), 1.1 * (width - a - 0.17 * b))
        # A steeper conjugate fracture bevels one projecting corner.
        sides = np.minimum(sides, 0.86 * width - 0.64 * a + 0.71 * b + 0.6 * fracture)
        # Continue the local bedding plane out to the free edge. Bound
        # it by a steeper cross joint and the sheared side of the rib.
        plane = wall[i, j] + across[i, j] * dx + down[i, j] * dy
        cap = throw * (1.0 - b / length) - 0.14 * a
        cap += np.clip(plane - rock, -0.39 * throw, 0.29 * throw)
        lip = np.minimum(np.minimum(3.68 * b, sides), np.minimum(cap, length - b))
        high = np.maximum(high, lip)
        # Recess the return behind the lip so a sliver of the upper bed
        # disappears in projection, even in the shade of the peak.
        slot = np.minimum(-2.8 * b, 0.49 * throw + 0.43 * b + 0.073 * a)
        low = np.maximum(low, np.minimum(slot, sides))
    exposure = np.clip((-along[patch] - 1.0) / 9.0, 0.0, 1.0) * (1.0 - apron[patch])
    crag[patch] += exposure * (high - low + 0.35 * flake * np.clip(high, 0.0, 1.0))


def western_face(east, rise, along, crag, apron, strata):
    """Trace two sets of surveyed joints down the long diagonal of the spur."""
    if IN_MOUNTAINS_PACKAGE:
        from ..saddle import limit
    else:
        from saddle import limit

    patch = (
        slice(*rise[:, 0].searchsorted([-471.0, 0.0])),
        slice(*east.searchsorted([-347.0, 132.0])),
    )
    x, y = east[patch[1]], rise[patch[0]]
    spur = crag[patch]
    # Both inclined sections span the whole face, including the lower
    # outcrops in the inversion. Keep the long folds of the parent ridge.
    q, h = x + 185.0, y + 133.0
    bed = fetch(strata, 1500 + 2.35 * h + 1.68 * q, 1880 + 2.35 * q - 1.68 * h)
    fault = fetch(strata, 1550 + 1.43 * h - 2.57 * q, 1230 + 2.57 * h + 1.43 * q)
    bed -= blur(bed, (1, 2, 4, 8, 16, 32, 40))
    fault -= blur(fault, (1, 2, 4, 8, 16, 24))
    chip = bed - blur(bed, (1, 2, 3))
    bend = blur(fault, (1, 2, 4))
    splinter = fault - bend

    # Cross joints truncate the east-dipping beds. Along each contact a
    # recess opens where the transverse face bulges out past the lip.
    contact = blur(bed - 0.83 * fault, (1, 2, 3, 4))
    lip = np.minimum(bed, 0.82 * fault + 0.92)
    slot = np.clip(1.0 - abs(contact - 0.98), 0.0, 1.0) * np.clip(
        0.28 + 0.33 * bend, 0.0, 0.95
    )
    relief = (
        0.49 * bed + 0.57 * lip + 0.27 * fault + 0.58 * chip + 0.30 * splinter - slot
    )
    fold = 0.73 * blur(spur, (1, 2, 4, 8, 16, 24)) + 0.27 * blur(spur, (1, 2, 4, 7))
    wall = limit(fold + (0.90 - 0.18 * apron[patch]) * relief, step=0.69)
    # Retain measured chips on the steepest returns after spreading any
    # unresolved drop over adjacent posts. Keep the crest and anchors fixed.
    wall += 0.09 * np.tanh(2.56 * (chip + 0.45 * splinter))

    def ramp(t):
        t = np.clip(t, 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t)

    weight = ramp((-along[patch] - 10.0) / 24.0) * ramp((y + 470.0) / 72.0)
    weight *= ramp((x + 342.0) / 42.0) * ramp((131.0 - x) / 62.0)
    spur += weight * (wall - spur)


def western_bench(east, rise, crag, strata):
    """Expose the larger beds on the middle cheek of the west spur."""
    patch = (
        slice(*rise[:, 0].searchsorted([-194.0, -35.0])),
        slice(*east.searchsorted([-158.0, -27.0])),
    )
    x, y = east[patch[1]], rise[patch[0]]
    spur = crag[patch]
    q, h = x + 98.0, y + 123.0
    # Follow two longer returns in the north wall. Bed and joint are
    # measured in its inclined section, before projection on the spur.
    bed = fetch(strata, 1890 + 1.12 * h + 0.63 * q, 2470 + 1.12 * q - 0.63 * h)
    joint = fetch(strata, 1550 + 0.47 * h - 1.36 * q, 740 + 0.47 * q + 1.36 * h)
    bed = blur(bed, (1, 2))
    joint = blur(joint, (1, 2, 3))
    bed -= blur(bed, (2, 4, 8, 16, 32, 48))
    joint -= blur(joint, (2, 4, 8, 16, 32, 40))
    # Leave broad intact planes alongside the open cross joint. Its
    # two walls have different grades below the projecting bed.
    distance = bed - 0.87 * joint - 0.95
    lip = np.minimum(bed, 0.87 * joint + 0.95)
    gap = np.maximum(0.0, 3.25 - np.maximum(2.9 * distance, -1.26 * distance))
    relief = 0.66 * bed + 1.22 * lip + 0.48 * joint - gap
    # Redistribute abrupt survey jumps only where the relief would
    # otherwise be stretched across a single post.
    for radius in (5, 3, 2, 1, 1):
        spread = np.zeros_like(relief)
        for a, b in ((relief, spread), (relief.T, spread.T)):
            drop = a[radius:] - a[:-radius]
            slip = 0.23 * (drop - np.clip(drop, -0.55 * radius, 0.55 * radius))
            b[:-radius] += slip
            b[radius:] -= slip
        relief += spread

    def ramp(t):
        t = np.clip(t, 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t)

    weight = ramp((x + 139.0) / 15.0) * ramp((-x - 42.0) / 22.0)
    weight = weight * ramp((y + 171.0) / 23.0) * ramp((-y - 49.0) / 29.0)
    fold = blur(spur, (1, 2, 4, 8, 14))
    return patch, weight * (0.79 * (fold - spur) + relief), weight
