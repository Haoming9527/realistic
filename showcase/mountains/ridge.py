"""Reconstruct the diagonal rib of the original arch as a freestanding 3D landform."""

from pathlib import Path

import bpy

from erosion import (
    survey_detail,
    outcrops,
    channels,
    limestone,
    north_face,
    planar,
    runoff,
    scarps,
)
import numpy as np


def survey():
    """Measure the outline and trace windward grooves in the artwork."""
    source = Path(__file__).resolve().parents[2] / "web/media/arch.png"
    image = bpy.data.images.load(str(source), check_existing=False)
    try:
        image.colorspace_settings.name = "Non-Color"
        pixels = np.empty(1254 * 1254 * 4, np.float32)
        image.pixels.foreach_get(pixels)
        face = pixels.reshape(1254, 1254, 4)[::-1][700:948, 360:887, :3] * 255
        top = np.argmax(face[:, :, 1] < 155, axis=0)
        rows, cols = np.ogrid[: face.shape[0], : face.shape[1]]
        # Use the luminance contrast within the dry ridge. A common
        # baseline separates exposed veins from the dusty shaded slope.
        signal = face @ np.array([0.299, 0.587, 0.114])
        inside = rows > top + 1
        baseline = np.interp(
            rows, [0, 40, 100, 155, 190, 247], [112, 113, 117, 119, 121, 123]
        )
        strength = np.where(inside, np.clip((signal - baseline - 2.7) / 42, 0, 1), 0)
        ridge = np.interp(
            rows + 700,
            [720, 744, 763, 789, 812, 835, 870, 904],
            [748, 729, 711, 670, 611, 534, 388, 260],
        )
        band = np.clip((174 - np.abs(cols + 360 - ridge)) / 65, 0, 1)
        return top + 700, strength * band
    finally:
        bpy.data.images.remove(image)


def faulted_beds(east, down):
    """Depth of resistant ledges and shear gullies in the lower limestone, in metres."""
    # One fault offsets the entire succession. A change of dip across
    # the break tilts adjacent blocks independently of the displacement.
    joints = planar((east + 0.24 * down) / 15, down / 35, 1734)
    fracture = 1.9 * joints + 0.52 * planar(east / 4, down / 7, 1735)
    section = down + 0.32 * east
    gouge = np.zeros_like(section)
    for foot, lean, throw, tilt, width in (
        (-114, -0.39, 19, -0.20, 6),
        (-36, 0.27, -11, 0.29, 4),
        (67, -0.22, 24, -0.38, 9),
        (145, -0.48, 9, 0.17, 5),
        (224, 0.32, -31, 0.14, 8),
        (285, -0.07, 14, -0.23, 4),
    ):
        gap = east - foot - lean * down + fracture
        section += throw * np.clip(0.5 + gap / 2.7, 0, 1) + tilt * np.maximum(gap, 0)
        # Leave a steep scarp above a longer apron on the dropped side.
        distance = (
            np.maximum(gap, -0.48 * gap) if throw > 0 else np.maximum(-gap, 0.48 * gap)
        )
        gouge = np.maximum(gouge, (width + 7) * np.maximum(0, 1 - distance / width))

    # A hard layer can end in the middle of a block. Pinch it out
    # against an oblique joint, keeping the remaining ledge planar.
    rng = np.random.default_rng(1621)
    contacts = np.cumsum(rng.uniform(6, 34, 96)) - 630
    section += 1.3 * joints + 0.54 * planar(east / 5, section / 3, 1736)
    k = np.clip(np.searchsorted(contacts, section), 1, len(contacts) - 1)
    thickness = contacts[k] - contacts[k - 1]
    top = section - contacts[k - 1]
    joint = east + rng.uniform(-0.6, 0.6, len(contacts))[k] * top
    extent = planar(joint / 78, k * 1.39, 1737)
    exposure = np.clip(0.67 + 1.51 * extent + 0.24 * joints, 0, 1)
    strength = rng.uniform(0.24, 1.13, len(contacts))[k]
    # Broad inclined tops, a battered front and an abrupt undercut.
    # Shear zones remove both the cap and its supporting rock.
    lip = np.minimum(top / (0.30 * thickness), (thickness - top) / 1.8)
    front = 1.0 + rng.uniform(-0.44, 0.23, len(contacts))[k] * top / thickness
    reach = np.minimum(0.86 * thickness, 19) * strength * np.minimum(lip, front)
    return reach * exposure * np.maximum(0, 1 - gouge / 9) - gouge


def build(mesh, material, noise, focal, horizon, path):
    outline, light = survey()
    # A horizontal metre on this mountain is about one pixel in the art.
    depth = 5300
    unit = depth * 1.33 / focal
    u = np.linspace(-168, 1415, 2510)[None, :]
    along, level, grain = north_face(u, path)
    outline = np.convolve(
        np.pad(outline, 2, mode="edge"), np.array([1, 3, 4, 3, 1]) / 12, mode="valid"
    )
    crest = np.interp(
        u,
        [-168, 14, 112, 217, 311, *range(360, 887), 962, 1096, 1250, 1415],
        [975, 931, 922, 874, 850, *outline, 792, 877, 886, 932],
    )
    outside = np.clip(np.maximum(360 - u, u - 886) / 55, 0, 1)
    crest += outside * (
        18 * noise(u / 60, 0, 119)
        + 6 * noise(u / 14, 0, 677)
        + 2 * noise(u / 3, 0, 321)
    )
    crest += 0.53 * noise(u / 1.92, 0, 93)
    # Lift or lower each transect to recover the view through the arch.
    # Fade this correction into the surrounding range below the high wall.
    drop = level - np.min(level, axis=0)
    source_top = 721 + np.min(level, axis=0)
    arc = np.clip((u - 32) / 325, 0, 1) * np.clip((1300 - u) / 410, 0, 1)
    crest = source_top + (crest - source_top) * arc
    # Keep the fine contour adjustment at the skyline. Extending each
    # small shift all the way down would score vertical lines in the wall.
    delta = crest - source_top
    for k in (2, 4, 8, 16, 32):
        smooth = np.pad(delta, ((0, 0), (k, k)), mode="edge")
        delta = 0.25 * (smooth[:, : -2 * k] + smooth[:, 2 * k :] + 2 * delta)
    level = 721 + level + delta + (crest - source_top - delta) * np.exp(-drop / 38)
    # Erode the nearer western return where the saddle meets the far
    # divide, well below the skyline seen through the opening.
    west = np.clip((146 - u) / 96, 0, 1)
    fold = noise((u + 0.16 * level) / 51, level / 78, 747)
    tooth = noise(u / 10, level / 27, 788)
    cleft = west * (18 * fold + 7 * tooth + noise(u / 2.8, level / 7.4, 74) * 2.8)
    crest = crest + np.take_along_axis(
        cleft, np.argmin(level, axis=0, keepdims=True), axis=0
    )
    level += cleft
    drop = level - crest
    # Local rock joints follow two intersecting families of fractures.
    dip = level - 0.145 * u - 0.26 * along
    strike = u + 0.31 * level + 0.36 * along
    fold = noise(strike / 23, dip / 49, 791)
    cracks = noise((strike + 3.2 * fold) / 4.2, dip / 13, 731)
    edge = noise(strike / 2.2, (dip + 2.6 * fold) / 2.6, 739)
    sediment = np.clip((drop - 275 + 68 * fold) / 242, 0, 1)
    bedding = noise(strike / 41, (dip + 3.1 * fold) / 7.9, 940)
    crestline = u - 0.11 * along + 0.024 * level
    rock, cap, chip = scarps(crestline, level - 0.23 * along, 724)
    ledge = cap * 1.11 * np.tanh((bedding + 0.11 * cracks) * 7)
    broken = (1 - 0.74 * sediment) * (
        ledge + 0.27 * cracks + 0.18 * edge + 0.65 * grain - 0.63 * rock
    )
    anchor = np.clip((drop + 2) / 92, 0, 1)
    level = np.maximum(crest, level + anchor * (0.58 * fold + 0.25 * broken))

    # Estimate relief from the width and illumination of the cross section.
    # The slope changes with the measured exposure of the rock. Integrate
    # toward the divide, then let the shaded side recede more gradually.
    # Round the junctions of the original cross sections along strike.
    # Weathering erodes weak ribs, with the deepest gaps on the west.
    def profile(value, samples, measurements):
        return (
            sum(
                np.interp(value + offset, samples, measurements)
                for offset in (-7, -4, -2, 0, 2, 4, 7)
            )
            / 7
        )

    side = profile(
        level,
        [719, 733, 751, 774, 797, 816, 839, 856, 879, 930, 1000, 1180, 1500],
        [749, 742, 729, 711, 680, 627, 531, 457, 341, 160, -4, -312, -650],
    )
    width = profile(
        level,
        [720, 745, 784, 810, 840, 875, 936, 1080, 1500],
        [8, 32, 58, 66, 62, 50, 78, 145, 211],
    )
    ramp = np.clip((736 - u) / 327, 0, 1)
    spur = noise((u + 0.33 * level) / 53, (level - 0.12 * u) / 34, 241)
    flank_cut = (6.3 + 24 * ramp) * (spur + 0.76 * fold + 0.18 * cracks)
    cross = (u - side + flank_cut) / width
    slope = 0.98 - 0.44 * np.tanh(cross * 3.6)
    flank = np.exp(-np.hypot(cross, 0.18 + 0.13 * ramp) * slope)
    # Bilinear sampling keeps the survey in its own coordinates. This is a
    # scalar rock property. No color image or camera projection in the shader.
    c = np.clip(u - 360, 0, light.shape[1] - 1.001)
    r = np.clip(level - 700, 0, light.shape[0] - 1.001)
    i, j = r.astype(np.int32), c.astype(np.int32)

    def sample(data):
        def row(n):
            return data[n, j] * (1 - (c - j)) + data[n, j + 1] * (c - j)

        return row(i) * (1 - (r - i)) + row(i + 1) * (r - i)

    windward = sample(light) * (1 - outside)
    # Integrate at a constant elevation before resampling. Integrating
    # along the jagged silhouette would repeat its steps down the face.
    plane = np.cumsum(light, axis=1)
    for radius in (1, 2, 4, 2):
        padded = np.pad(plane, ((radius, radius), (0, 0)), mode="edge")
        plane = 0.5 * plane + 0.25 * (padded[: -2 * radius] + padded[2 * radius :])
    relief = sample(plane) * np.exp(-np.maximum(cross, 0) * 0.38) * (1 - outside)
    # Depth varies along the surveyed face. Retain its recesses and
    # reinforce the lit rock rib where it projects above them.
    # Let the original crest and its narrow bright spur remain intact.
    ridge_level = np.interp(
        u, [300, 445, 565, 645, 712, 750, 852], [900, 856, 822, 800, 772, 720, 760]
    )
    valley = np.clip((level - ridge_level - 13) / 145, 0, 1)
    valley = valley * valley * (3 - 2 * valley)
    drainage, basin = channels(u - 0.14 * along, level - 0.21 * along, 367)
    incision = -drainage * valley
    # More of each cut is hidden from the sky as its walls steepen.
    y = depth + unit * (
        0.82 * incision
        + 0.58 * along
        - 0.46 * (level - 720)
        - 0.276 * width * flank
        - 0.42 * relief
        - 0.22 * windward
        + anchor * (0.89 * broken + 3.86 * spur + 3.18 * fold)
    )
    cut, deposit = runoff(u, level, crest, y)
    banks = np.clip((level - ridge_level + 8 + 14 * fold) / 96, 0, 1)
    # Cross the drainage network with oblique rock masses. Ramp out
    # the new relief near both the lit spine and the measured outline.
    ribs, steps, mineral = limestone(u + 0.21 * along, level - 0.15 * along, 628)
    envelope = banks**2 * (3 - 2 * banks) * anchor
    y += unit * (cut * banks * 0.46 + 0.76 * (cap - 0.5) * anchor)
    projecting = outcrops(
        survey_detail(np.load(path, allow_pickle=False)),
        u - 645 - 0.13 * along,
        level - 793 - 0.12 * along,
        (1196, 2402),
        0.92,
    )
    # Weathering follows the near-vertical channel bed while softer
    # strata open into side ravines. Leave the shoulder's lip intact.
    plane = u + 0.27 * (level - 730) + 13.2 * fold + 1.6 * cracks
    tributary, hollow = channels(plane + 0.15 * along, level, 1583)
    cross = np.clip((level - ridge_level + 22) / 111, 0, 1)
    base = np.clip(0.056 * (hollow - 9), 0, 1)
    weathered = cross * anchor * (0.39 * tributary - 9.24 * base)
    y -= unit * weathered
    bench = 0.62 * rock + 1.96 * ledge
    y -= (
        unit
        * envelope
        * (0.56 * ribs + 2.47 * steps + 0.42 * projecting + 0.38 * bench)
    )
    # Discontinuous, dipping formations on the lower wall. Measure
    # overburden in world space to carry each step around the ribs.
    rock_line = level + 0.18 * u - 0.13 * along + 4.3 * fold + 1.8 * cracks
    shelf_depth = np.zeros_like(level)
    for layer, start, end, height, lean in [
        (991, 352, 603, 14, -0.31),
        (1033, 431, 772, 21, -0.11),
        (967, 742, 949, 16, 0.26),
        (1111, 560, 953, 27, 0.019),
        (1147, 443, 712, 11, 0.08),
    ]:
        loc = (u - start) / (end - start)
        span = np.clip(4.8 * np.minimum(loc, 1 - loc), 0, 1)
        across = rock_line - layer + lean * (u - start) + 0.16 * projecting
        upper = np.clip(across / (height * 0.89), 0, 1)
        wall = np.clip((height * 1.8 - across) / 3.7, 0, 1)
        shear = np.clip(0.78 + fold + 0.13 * cracks - 0.46 * base, 0, 1.1)
        shelf_depth += height * span * upper * wall * shear
    shelf_depth *= envelope * np.clip((level - ridge_level - 11) / 61, 0, 1)
    y -= unit * shelf_depth
    # Step the rock shoulder in depth while keeping its projected crest.
    shelf = np.tanh(cracks * 3 + bedding) * windward * anchor
    y += unit * (4.05 * shelf + 1.7 * windward * chip)
    x = 1.33 * (u - 623) * y / focal + 0.08 * unit * anchor * broken
    z = (horizon - 490 - 1.33 * (level - 608)) * y / focal
    envelope *= np.clip((drop - 14) / 27, 0, 1)
    x += unit * envelope * (0.15 * ribs + 0.26 * steps - 0.18 * projecting)
    envelope *= np.clip((drop - 36) / 47, 0, 1)
    z += (
        unit
        * envelope
        * (0.19 * ribs + 0.33 * steps + 0.22 * projecting + 0.31 * bench)
    )
    # Two converging chutes cut diagonally through the bedding. Loose
    # pale limestone spreads out at their mouths at a shallower angle.
    debris = np.zeros_like(level)
    for head, start, slope, fan_width in [
        (693, 795, -0.38, 55),
        (645, 817, -0.14, 26),
        (768, 768, 0.49, 42),
        (794, 795, 0.32, 56),
        (850, 812, 0.23, 31),
        (556, 833, -0.28, 49),
    ]:
        fall = level - start
        gap = (u - head) - slope * fall + 6 * fold + 1.2 * chip + 1.45 * spur
        loosen = np.clip((fall - 61) / 180, 0, 1)
        widened = 3.4 + 3.4 * np.abs(fold) + loosen * fan_width
        face = np.maximum(0, 1 - np.abs(gap) / widened)
        trough = face * np.clip(fall / 61, 0, 1)
        bite = (12 - 7 * loosen) * trough
        y += unit * bite
        x -= unit * slope * 0.57 * bite
        z -= unit * 0.42 * bite
        debris = np.maximum(debris, trough * np.clip((fall - 39) / 93, 0, 1))
    grain += envelope * 0.18 * (mineral - 0.57)
    x -= unit * (0.19 * weathered + 0.24 * shelf_depth)
    z += unit * (0.22 * weathered + 0.24 * shelf_depth)
    # Stay below both the measured shoulder and the silhouette. Work
    # in a dipping section of the actual mesh. Moving a point along
    # this dip leaves its section coordinates fixed, even under a lip.
    wall = np.clip((np.minimum(level - ridge_level, drop) - 44) / 48, 0, 1)
    wall *= np.clip(np.minimum(u - 364, 1044 - u) / 88, 0, 1)
    wall *= np.clip((1210 - level) / 103, 0, 1)
    active = wall > 0
    weight = wall[active]
    dip = 0.14
    down = dip * (y[active] - depth) - z[active]
    ledges = faulted_beds(x[active], down) * weight**2 * (3 - 2 * weight)
    y[active] -= ledges
    z[active] -= dip * ledges
    bed = np.clip(basin / 28 + deposit + 0.55 * base, 0, 1)
    sediment = np.maximum(sediment, bed * np.clip((drop - 165) / 106, 0, 1))
    grain = (
        0.5
        + 1.12 * grain
        + 0.046 * cracks
        + 0.17 * edge
        + 0.067 * bedding
        + 0.142 * chip
        - 0.13 * bed
    )
    grain += 0.44 * debris
    sediment = np.maximum(sediment, 0.97 * debris)
    mesh("Ochre ridge", x, y, z, material(depth), windward, sediment, grain)
