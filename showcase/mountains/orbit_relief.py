"""Complete the reverse of Ochre ridge with swissALTI3D terrain ©swisstopo."""

from json import loads
from struct import unpack_from

import numpy as np
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates


def _blend(t, a, b):
    t = np.clip((t - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _face(glb):
    """Rasterize the upper surface of the folded triangles from export_model.py."""
    raw = glb.read_bytes()
    length = unpack_from("<I", raw, 12)[0]
    doc = loads(raw[20 : 20 + length])

    def read(index, dtype):
        view = doc["bufferViews"][doc["accessors"][index]["bufferView"]]
        start = 28 + length + view["byteOffset"]
        count = view["byteLength"] // np.dtype(dtype).itemsize
        return np.frombuffer(raw, dtype, count, start)

    mesh = next(m for m in doc["meshes"] if m["name"] == "Ochre ridge")
    prim = mesh["primitives"][0]
    x, z, depth = read(prim["attributes"]["POSITION"], "<f4").reshape(-1, 3).T
    tri = read(prim["indices"], "<u2").reshape(-1, 3)

    # A two-metre grid in the horizontal plane centred on (90, -5300).
    i = (x - 90 + 900) / 2
    j = (-depth - 5300 + 900) / 2
    a, b, c = tri.T
    ab, ac = i[b] - i[a], i[c] - i[a]
    bb, bc = j[b] - j[a], j[c] - j[a]
    det = ab * bc - ac * bb
    # Test only the grid points in each triangle's bounding box.
    u0 = np.ceil(i[tri].min(axis=1)).astype(np.int32)
    v0 = np.ceil(j[tri].min(axis=1)).astype(np.int32)
    width = np.floor(i[tri].max(axis=1)).astype(np.int32) + 1 - u0
    size = width * (np.floor(j[tri].max(axis=1)).astype(np.int32) + 1 - v0)
    size[np.abs(det) < 1e-7] = 0
    k = np.repeat(np.arange(len(a), dtype=np.int32), size)
    offset = np.arange(len(k), dtype=np.int32) - (size.cumsum(dtype=np.int32) - size)[k]
    col = u0[k] + offset % width[k]
    row = v0[k] + offset // width[k]
    dx = col.astype(np.float32) - i[a[k]]
    dy = row.astype(np.float32) - j[a[k]]
    u = (dx * bc[k] - dy * ac[k]) / det[k]
    v = (dy * ab[k] - dx * bb[k]) / det[k]
    inside = (u >= -1e-5) & (v >= -1e-5) & (u + v <= 1.00001)
    h = z[a[k]] + u * (z[b] - z[a])[k] + v * (z[c] - z[a])[k]
    face = np.full((500, 801), -np.inf, np.float32)
    np.maximum.at(face, (row[inside], col[inside]), h[inside])
    return face


def _sample(grid, row, col):
    return map_coordinates(grid, (row, col), order=1, mode="nearest")


def _survey(x, y, dem):
    """Use the Eiger north face for the cliffs and Mönch for the outlying spurs."""
    r = np.hypot(x, y)
    # Shear the eastern divide onto the long axis of the ochre crest.
    east = 0.5 * (x + np.hypot(x, 120))
    i = 2724 + 0.35 * x
    j = 663 - 0.178 * east - 0.33 * y
    boundary = np.maximum(0, 130 - j) / 130
    j = np.maximum(130, j) - 130 * np.tanh(boundary)
    back = 234 + 0.65 * (_sample(dem, j, i) - dem[678, 2724])
    # Drop the two ends into the surrounding valleys before the survey ends.
    back -= 245 * _blend(-x, 740, 1430)
    back -= 425 * _blend(x, 435, 1220) + 81 * _blend(x, 390, 590)

    angle = 0.445 * np.arctan2(x, -y) - 1.05
    i = 2417 + 0.46 * r * np.sin(angle)
    j = 1745 - 0.46 * r * np.cos(angle)
    lower = 234 + 0.69 * (_sample(dem, j, i) - dem[1745, 2417])
    lower -= 130 * _blend(x, 620, 1350) + 124 * _blend(-x, 300, 1130)
    lower -= 48 * _blend(-y, 660, 1190)
    return back + (lower - back) * _blend(y, -45, -520)


def _fractures(x, y, z, fold, grain, weather):
    """Split the limestone along dipping beds and two intersecting joint sets."""
    rng = np.random.default_rng(1721)

    def joints(q, spacing):
        # Each fracture runs across many beds. The cuts have unequal spacing,
        # widths and depths, with a pair of steep angular walls on either side.
        cuts = np.cumsum(rng.uniform(0.48, 1.52, 240)).astype(np.float32) * spacing
        cuts -= cuts[120]
        i = np.searchsorted(cuts, q)
        i -= (q - cuts[i - 1]) < (cuts[i] - q)
        width = rng.uniform(0.09, 0.27, len(cuts)).astype(np.float32)[i] * spacing
        depth = rng.uniform(0.36, 1, len(cuts)).astype(np.float32)[i]
        gap = np.abs(q - cuts[i]) / width
        return depth * np.maximum(0, 1 - gap), gap

    strike = x + 0.04 * y + 0.43 * z + 0.63 * fold + 0.26 * grain
    split, gap = joints(strike + 12, 61)
    split *= 0.12 + 0.88 * _blend(weather + 0.48 * fold, -9, 4)
    cross, _ = joints(x - 0.39 * z + 0.28 * y + 0.54 * fold - 0.18 * weather, 35)
    cross *= 0.16 + 0.84 * _blend(fold - weather, -4, 9)
    # The beds share the dip used to project the mineral texture. Thick
    # layers resist erosion, leaving a shelf above a steep contact.
    dip = z + 0.16 * y - 0.19 * x + 0.25 * fold - 7 * split + 3 * cross
    layers = np.cumsum(rng.uniform(8, 33, 160)).astype(np.float32)
    layers -= layers[80]
    i = np.searchsorted(layers, dip)
    thickness = layers[i] - layers[i - 1]
    resistance = rng.uniform(0.32, 1, len(layers)).astype(np.float32)[i]
    height = dip - layers[i - 1]
    lip = _blend(height, 0, 3) - height / thickness
    shelf = resistance * (lip - 0.32) * np.minimum(12, thickness * 0.65)
    shelf *= 0.28 + 0.86 * _blend(0.72 * fold - weather, -12, 2)
    incision = (0.56 + 0.70 * resistance) * (20 * split + 8 * cross)
    # Fragments accumulate below the lip. Let the fan widen downslope and
    # fill part of the cut where a cross joint has supplied broken rock.
    below = thickness - height
    apron = _blend(below, 1, 6) * _blend(below, 21, 8)
    fan = _blend(gap, 0.7 + below / 7, 0)
    scree = apron * (0.36 * incision + fan * (1.5 + 0.63 * np.abs(grain)))
    # On the weather-facing wall a slanted fault offsets whole slabs, so
    # the fracture stays readable where a near-horizontal bed crosses it.
    strike = 0.84 * x - 0.53 * y + 0.14 * fold + 1.6 * grain
    breaks = np.cumsum(rng.uniform(19, 64, 180)).astype(np.float32)
    breaks -= breaks[90]
    fault = np.searchsorted(breaks, strike)
    run = breaks[fault] - breaks[fault - 1]
    offset = strike - breaks[fault - 1]
    ramp = _blend(offset, 0, 3) - offset / run
    ledge = rng.uniform(8, 21, len(breaks)).astype(np.float32)[fault]
    lift = (ramp - 0.38) * ledge + 0.32 * fold
    chips, _ = joints(0.88 * x + 0.66 * y + 0.18 * fold - 0.36 * grain, 23)
    exposed = _blend(-y, 10, 83) * _blend(weather + 0.5 * fold, -24, 10)
    return shelf - incision + scree + exposed * (lift - 12 * chips)


def relief(x, y, dem, glb):
    """Return heights in metres. Local +y points away from the opening camera."""
    face = _face(glb)
    crest = face.argmax(axis=0)
    valid = np.isfinite(face)
    # The original back ends shortly after the summit. Replace it from the
    # highest point of each cross section, retaining the full camera-facing wall.
    ridge = face.max(axis=0)
    ridge[~np.isfinite(ridge)] = 0
    edge = valid.argmax(axis=0)
    face[~valid] = 0
    face = np.where(np.arange(len(face))[:, None] > crest, ridge, face)
    face = gaussian_filter(face, 0.7)

    outcrop = gaussian_filter(dem, 2.0)
    base = _survey(x, y, outcrop)
    ribs = outcrop - gaussian_filter(outcrop, 20)
    folds = _sample(ribs, 1240 - 0.32 * y - 0.07 * x, 1790 + 0.48 * x - 0.13 * y)
    folds = 22 * np.tanh(folds / 19)
    base += folds

    use = (x > -815) & (x < 623) & (y > -875) & (y < 420)
    u, v = x[use], y[use]
    col, row = (u + 900) / 2, (v + 900) / 2

    def profile(line, blur):
        smooth = gaussian_filter1d(line.astype(np.float32), blur)
        return map_coordinates(smooth, (col,), order=1)

    d = 2 * (row - profile(crest, 2))
    distance = 2 * (row - profile(crest, 12))
    front = _sample(face, row, col)
    # Broaden the ridge's fine notches as the buttresses descend.
    shoulder = profile(ridge, 1.5)
    shoulder += (profile(ridge, 15) - shoulder) * _blend(d, 0, 35)
    fall = np.maximum(0, distance)
    reverse = shoulder - fall * (0.94 - 0.26 * np.tanh(u / 270))
    reverse += _blend(d, 0, 70) * folds[use]
    local = front + (reverse - front) * _blend(d, -2, 4)
    w = _blend(u, -815, -624) * _blend(u, 623, 465)
    w *= _blend(row - profile(edge, 10), 19, 98) * _blend(distance, 268, 4)
    base[use] += (local - base[use]) * w

    # Borrow smaller folded beds from the west, where the survey resolves
    # metre-scale rock while some cliffs of the Eiger use broad facets.
    beds = gaussian_filter(dem, 0.65) - gaussian_filter(dem, 6)
    texture = _sample(beds, 1050 - 0.48 * x + 0.03 * y, 1860 - 0.41 * y - 0.02 * x)
    grain = 4.6 * np.tanh(texture / 3.8)
    base += grain * _blend(base, 232, 198)

    # Protect the measured crest and spare the lower valley floors.
    near = (np.abs(x) < 1080) & (np.abs(y) < 1150) & (base > -550)
    u, v = x[near], y[near]
    line = gaussian_filter1d(crest.astype(np.float32), 2)
    depth = map_coordinates(line, ((u + 900) / 2,), order=1, mode="nearest")
    wall = _blend(np.abs(v + 900 - 2 * depth), 4, 25)
    wall *= _blend(np.abs(u), 1080, 820) * _blend(np.abs(v), 1150, 800)
    wall *= _blend(base[near], -550, -230)
    weather = _sample(ribs, 1130 + 0.32 * u - 0.42 * v, 1440 + 0.35 * u + 0.32 * v)
    base[near] += wall * _fractures(u, v, base[near], folds[near], grain[near], weather)
    # Carry connected drainage across the weather face. Transfer the relief
    # between adjacent survey contours, leaving the measured rim intact.
    swath = (v < 0) & (np.abs(u) < 560)
    sx, sy = u[swath], v[swath]
    gullies = dem - gaussian_filter(dem, 32)
    flutes = _sample(
        gullies, 614 + 0.53 * sy + 0.063 * sx, 2745 + 0.48 * sx - 0.13 * sy
    )
    existing = base[near]
    amount = wall[swath] * _blend(-sy, 20, 100) * _blend(-sy, 600, 265)
    amount *= _blend(np.abs(sx), 560, 325)
    plane = gaussian_filter(base, 13)[near][swath]
    detail = existing[swath] - gaussian_filter(base, 2.6)[near][swath]
    cut = plane + 31 * np.tanh(flutes / 50) + detail
    existing[swath] += 0.84 * amount * (cut - existing[swath])
    base[near] = existing
    return base
