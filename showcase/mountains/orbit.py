"""Build a continuous terrain around the doorway crest, including the reverse slopes.

The high-resolution ridge is sampled on a graded grid. Distances are metres,
+Y faces the sunrise and +Z is up. The last kilometre fades into distant haze.
"""

import argparse
from pathlib import Path

import numpy as np
from orbit_relief import relief
from PIL import Image
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates


def smooth(a, b, value):
    t = np.clip((value - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def coordinates():
    # Match terrain.js. About 1.7 m between samples on the central face.
    t = np.linspace(-1, 1, 2049, dtype=np.float32)
    return t * (1770 + 11500 * t**6)


def ranges(x, y, dem):
    # Offset and turn the survey for each separate drainage basin. Clip to
    # the catchment before sampling, leaving no square map edges on the ridge.
    h = np.full_like(x, -2000)

    def summit(px, py, level, bearing, width, rise, source=(678, 2724)):
        rows = np.flatnonzero(abs(y[:, 0] - py) < 3900 * width)
        cols = np.flatnonzero(abs(x[0] - px) < 3900 * width)
        if not len(rows) or not len(cols):
            return
        area = np.s_[rows[0] : rows[-1] + 1, cols[0] : cols[-1] + 1]
        u, v = (x[area] - px) / width, (y[area] - py) / width
        distance = np.hypot(u, v)
        c, s = np.cos(bearing), np.sin(bearing)
        # Warp the divides gently so that repeated surveys do not produce
        # identical silhouettes. Break the symmetry where two spurs meet.
        u = u + 85 * np.sin(v / 360)
        v = v + 62 * np.sin(u / 246)
        i = source[0] + 0.5 * (c * v - s * u)
        j = source[1] + 0.5 * (s * v + c * u)
        sample = map_coordinates(dem, (i, j), order=1, mode="reflect")
        wall = (sample - dem[source]) * rise + level - 0.115 * distance
        wall -= smooth(520, 3900, distance) * 2650
        # Rounded union avoids a narrow seam at the valley floor.
        other = h[area]
        h[area] = (
            np.maximum(other, wall) + np.maximum(0, 46 - abs(wall - other)) ** 2 / 184
        )

    # The sky through the original door is framed by these two snowy cols.
    summit(-930, 3400, 289, 0.14, 1.22, 0.89)
    summit(699, 2690, 388, -0.9, 1.04, 0.88, (1745, 2417))
    # The closer peaks below the front camera and ridges on the flanks.
    summit(-510, -1010, 60, 1.48, 0.55, 0.41)
    summit(379, -1360, 0, 2.5, 0.54, 0.42, (1745, 2417))
    summit(-369, -2100, -99, 1.3, 0.45, 0.47)
    summit(111, -3460, -83, -1.8, 0.58, 0.51, (1745, 2417))
    for k, (distance, angle, elevation) in enumerate(
        [
            (3250, 1.06, 98),
            (3120, -1.23, 145),
            (3920, 2, -247),
            (3270, -2.19, -42),
            (7460, 1.56, 604),
            (8730, 1.19, 810),
            (9100, 0.79, 400),
            (8820, 0.36, 570),
            (10410, -0.33, 280),
            (7800, -0.75, 381),
            (9100, -1.22, 700),
            (7470, -1.64, 650),
            (9090, -1.95, 428),
            (7010, -2.37, 95),
            (8640, -2.9, 370),
            (9500, 3.05, 751),
            (7290, 2.56, 290),
            (7990, 2.03, 384),
        ]
    ):
        summit(
            distance * np.sin(angle),
            distance * np.cos(angle),
            elevation - (260 if distance > 5000 else 0),
            k * 2.39,
            1.8 if distance > 5000 else 1.1,
            1.02 if distance > 5000 else 0.76,
            (678, 2724) if k % 3 else (1745, 2417),
        )
    return h


def landscape(dem, glb):
    axis = coordinates()
    x, y = np.meshgrid(axis, axis)
    outer = ranges(x, y, dem)
    lim = np.flatnonzero(abs(axis) < 2200)
    region = np.s_[lim[0] : lim[-1] + 1, lim[0] : lim[-1] + 1]
    face = relief(x[region], y[region], dem, glb)
    r = np.hypot(x[region], y[region])
    # Preserve the measured front all the way to the foot of the wall.
    foothills = outer[region]
    join = (
        np.maximum(face, foothills)
        + np.maximum(0, 28 - abs(face - foothills)) ** 2 / 112
    )
    outer[region] = join + smooth(1560, 2130, r) * (foothills - join)
    # Cut through the smooth interpolation with a second set of oblique
    # bedding planes. Higher frequencies only affect the steepest rock.
    center = np.hypot(x, y)
    mask = smooth(235, 160, outer) + smooth(650, 1000, center)
    mask = np.minimum(mask, 1) * (1 - smooth(1800, 5500, center) * 0.72)
    mask *= 0.26 + 0.74 * smooth(670, 1350, center)
    for scale, width, amp in [(1.12, 42, 0.92), (0.55, 11, 0.82), (0.26, 6, 0.64)]:
        field = dem - gaussian_filter(dem, width)
        # Reflect a band of the high wall at the survey edges.
        folds = map_coordinates(
            field,
            (
                1054 + (0.44 * y - 0.09 * x) / scale,
                2200 + (0.18 * y + 0.48 * x) / scale,
            ),
            order=1,
            mode="reflect",
        )
        outer += mask * np.tanh(folds / (width * 0.51)) * (width * 0.46 * amp)
    # A cell far along one axis can be much wider than it is long.
    # Limit the relief frequency across the narrow axis to keep the snow
    # and cast shadows from stretching into stripes on far cliffs.
    step = np.gradient(axis)
    for dim in (0, 1):
        dz = outer.swapaxes(dim, 0)
        ratio = step[None, :] / step[:, None]
        for k in (1.5, 4, 10):
            weight = smooth(2 * k, 5 * k, ratio)
            dz += weight * (gaussian_filter1d(dz, k, axis=0) - dz)
    if not np.all(np.isfinite(outer)):
        raise ValueError("Non-finite terrain")
    return outer


def encode(z):
    # Sweep the solar horizon down each meridian at sunrise. The sky term
    # measures how far each recess sits below its surroundings at four scales.
    axis = coordinates()
    projected = z - axis[:, None] * 0.059
    shadow = np.maximum.accumulate(projected[::-1], axis=0)[::-1] - projected
    # Estimate the sun's penumbra from the separation to the occluder.
    origin = np.minimum.accumulate(
        np.where(shadow < 0.001, axis[:, None], 15000)[::-1], axis=0
    )[::-1]
    sun = 1 - smooth(0.05, 1.8 + 0.008 * (origin - axis[:, None]), shadow)
    spacing = np.gradient(axis)
    scale = np.sqrt(spacing[None, :] * spacing[:, None])
    ao = np.zeros_like(z)
    for radius in [1.4, 4, 13, 32]:
        ao += np.clip((gaussian_filter(z, radius) - z) / (radius * scale), -0.5, 0.5)
    sky = np.clip(0.56 - ao * 0.34, 0, 1)
    # Bake diffuse skylight and direct irradiance continuously. Interpolated
    # samples along a long cast shadow remain monotone.
    dy, dx = np.gradient(z, axis, axis)
    dot = np.maximum(0, (0.059 - dy) / np.sqrt(1 + dx * dx + dy * dy))
    light = np.rint(82 * sky + 173 * sun * np.sqrt(dot))
    packed = np.rint((z + 3000) * 10).clip(0, 65535).astype(np.uint16)
    return np.stack((packed >> 8, packed & 255, light), -1).astype(np.uint8)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("survey", type=Path, help="terrain.npy from terrain.py")
    parser.add_argument("model", type=Path, help="mountain.glb from export_model.py")
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    terrain = landscape(np.load(args.survey), args.model)
    packed = encode(terrain)
    Image.fromarray(packed).save(args.destination)
    Image.fromarray(packed[::2, ::2]).save(
        args.destination.with_stem(args.destination.stem + "-small")
    )
