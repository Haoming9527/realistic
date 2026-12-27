"""Close the firn mesh at the melt line and shade its weathered surface."""

import numpy as np

from .firn_beds import OUT, _chute, _drift_beds, _ramp, _smooth, _upper_shelf


def _clip(p, field, depth, mass, purity, rock, box, bank=None):
    """Clip the triangles at the melt line, sharing crossings on every edge."""
    wet = field > 0
    r, c = np.where(wet[:-1, :-1] | wet[:-1, 1:] | wet[1:, 1:] | wet[1:, :-1])
    width = wet.shape[1]
    if rock is None:
        a = (r * width + c).astype(np.int32)
        cells = a[:, None] + np.array((0, 1, width + 1, width), dtype=np.int32)
        triangles = cells[:, ((0, 1, 2), (0, 2, 3))].reshape(-1, 3)
    else:
        # The two possible diagonals of a warped survey quad may differ
        # by over half a metre. Anchor the thaw line to the actual split.
        row, col = box[0].start, box[1].start
        stride = rock.loops[3].vertex_index
        cells = (r + row) * (stride - 1) + c + col
        rock.calc_loop_triangles()
        table = rock.loop_triangles
        ids = (2 * cells[:, None] + np.arange(2)).ravel()
        corners = np.array([table[int(k)].vertices[:] for k in ids], dtype=np.int32)
        rr, cc = np.divmod(corners, stride)
        triangles = (rr - row) * width + cc - col
    source = p.reshape(-1, 3)
    # A doubled-back triangle cannot support a continuous drift. Dry its
    # three corners before clipping so even a small hole has a closed lip.
    a, b, c = source[triangles].transpose(1, 0, 2)
    projected = np.cross(b - a, c - a) @ OUT
    field = field.ravel()
    field[triangles[projected < 0.055]] = -0.31
    inside = field[triangles] > 0
    count = inside.sum(axis=1)
    full = triangles[count == 3]
    cut = (count == 1) | (count == 2)
    partial = triangles[cut]
    one = count[cut] == 1
    # Rotate cyclically to place the lone wet or dry corner first.
    pivot = np.argmax(inside[cut] == one[:, None], axis=1)
    order = (pivot[:, None] + np.arange(3)) % 3
    a, b, c = np.take_along_axis(partial, order, axis=1).T
    ends = np.concatenate((np.stack((a, b), axis=1), np.stack((a, c), axis=1)))
    edge, ids = np.unique(np.sort(ends, axis=1), axis=0, return_inverse=True)
    i, j = edge.T
    crossing = np.clip(field[i] / (field[i] - field[j]), 0.035, 0.965)

    keep = np.flatnonzero(field > 0)
    index = np.full(len(source), -1, dtype=np.int32)
    index[keep] = np.arange(len(keep))
    a, b, c = index[a], index[b], index[c]
    ab, ac = ids.reshape(2, -1).astype(np.int32) + len(keep)
    faces = np.concatenate(
        (
            index[full],
            np.stack((a, ab, ac), axis=1)[one],
            np.stack((ab, b, c), axis=1)[~one],
            np.stack((ab, c, ac), axis=1)[~one],
        )
    )
    # Directed edges follow the winding of the upper surface.
    rim = np.stack((np.where(one, ab, ac), np.where(one, ac, ab)), axis=1)
    if bank is None:
        bank = np.zeros_like(depth)
    attributes = np.column_stack(
        (source, depth.ravel(), mass.ravel(), purity.ravel(), bank.ravel())
    )
    lip = attributes[i] + (attributes[j] - attributes[i]) * crossing[:, None]
    # When two lips nearly meet around a stone, each must leave room for
    # the other. Confine each turn to its own side of the cut survey edge.
    span = np.linalg.norm(np.cross(source[i] - source[j], OUT), axis=1)
    clearance = 0.29 * np.minimum(crossing, 1 - crossing) * span
    return np.vstack((attributes[keep], lip)), faces, rim, len(keep), clearance


def _supported_patches(samples, faces, rim, first, clearance, field):
    """Melt isolated remnants without a low-angle seat at their foot."""
    # Follow the clipped triangles, including the actual diagonal of
    # each survey cell. Two close drifts cannot support one another
    # across an exposed rib.
    group = np.arange(len(samples), dtype=np.int32)
    while True:
        previous = group.copy()
        lowest = group[faces].min(axis=1)
        for vertex in faces.T:
            np.minimum.at(group, vertex, lowest)
        group = group[group]
        if np.array_equal(previous, group):
            break

    # Measure the stone underneath the ice. A flat triangle high on a
    # steep strip does not catch the snow sliding off its lower end.
    a, b, c = samples[faces, :3].transpose(1, 0, 2)
    normal = np.cross(b - a, c - a)
    area = 0.5 * np.linalg.norm(normal, axis=1)
    level = (a[:, 2] + b[:, 2] + c[:, 2]) / 3
    patch = group[faces[:, 0]]
    bottom = np.full(len(group), np.inf)
    top = np.full(len(group), -np.inf)
    np.minimum.at(bottom, patch, level)
    np.maximum.at(top, patch, level)
    foot = level - bottom[patch] < np.clip(0.25 * (top[patch] - bottom[patch]), 0.65, 2)
    seat = normal[:, 2] >= 2 * area * 0.88

    def surface(weight):
        return np.bincount(patch, area * weight, minlength=len(group))

    # For small isolated patches require at least a survey cell of
    # rock gentler than 28 degrees and support across part of the toe.
    # Extensive banks bridge local breaks in slope.
    total = surface(1)
    rests = surface(seat & foot) >= np.maximum(0.4, 0.10 * surface(foot))
    supported = (total >= 100) | (rests & (surface(seat) >= 0.10 * total))
    # On the high, windward terraces an isolated ledge needs a supply
    # from the bowl above to last through the thaw.
    x, _, z = samples[faces[:, 0], :3].T
    terrace = (x > 53) & (x < 236) & (z > 96)
    supply = surface(samples[faces, 4].mean(axis=1))
    exposed = surface(terrace) > 0.5 * total
    supported &= ~exposed | (total >= 100) | ((total > 35) & (supply > 0.57 * total))
    keep = supported[group]
    if not keep.any():
        return None
    if keep.all():
        return samples, faces, rim, first, clearance

    # Drop entire components so the original triangulation, winding
    # and rock attachments of every surviving bank remain unchanged.
    field.flat[np.flatnonzero(field > 0)[~keep[:first]]] = -0.31
    ids = np.cumsum(keep, dtype=np.int32) - 1
    return (
        samples[keep],
        ids[faces[keep[faces[:, 0]]]],
        ids[rim[keep[rim[:, 0]]]],
        np.count_nonzero(keep[:first]),
        clearance[keep[first:]],
    )


def _weathering(ground, field, normal, top, clean):
    """Estimate the exposed ice and dust from the horizon over the snow."""
    row, col = np.nonzero(field > 0)
    slope = normal[row, col]
    open_sky = np.zeros(len(top), np.float32)
    contact = np.zeros_like(open_sky)
    headwall = np.zeros_like(open_sky)
    # Sample the actual stone, including the breaks in the bench above
    # each drift. Distance is measured from the raised cap, so projecting
    # blocks can screen a hollow while leaving the exposed lip clear.
    for angle in np.arange(16) * (np.pi / 8):
        east, up = np.cos(angle), np.sin(angle)
        high = np.zeros_like(open_sky)
        near = np.zeros_like(open_sky)
        for radius in (1.1, 2.2, 3.7, 5.6, 8, 12, 18, 26, 39, 54):
            r = np.clip(row + round(up * radius / 0.88), 0, len(ground) - 1)
            c = np.clip(col + round(east * radius / 0.58), 0, ground.shape[1] - 1)
            delta = ground[r, c] - top
            distance = np.maximum(np.linalg.norm(delta, axis=1), 0.01)
            sine = np.sum(delta * slope, axis=1) / distance
            high = np.maximum(high, sine * _ramp(distance, 72, 35))
            near = np.maximum(near, sine * _ramp(distance, 8, 2))
        # The brightest part of the diffuse sky is above the eastern wall.
        open_sky += (1 - high) * (1 + 0.46 * east + 0.35 * up)
        contact += near
        # A narrow overhang screens light well before it fills the
        # hemisphere. Weight the uphill part of the local horizon.
        headwall += max(0, up) ** 2 * np.maximum(near, 0.56 * high)
    # Dirt from the nearest walls collects along their sheltered margins.
    # High ledges keep a lighter scattering crust above the thaw zone.
    exposure = _ramp(open_sky / 16, 0.50, 0.96)
    grit = _ramp(contact / 16, 0.003, 0.12)
    recess = _ramp(headwall / 4, 0.11, 0.42)
    frost = _ramp(top[:, 2], 40, 110)
    # Look through the actual snow bed towards the valley. A bare
    # downhill step exposes the crest of the drift to the sky. The
    # recess behind it gathers wash from the rock and stays dull.
    cover = _smooth((field > 0).astype(np.float32), (1, 2))
    rear = cover[np.minimum(row + 3, len(field) - 1), col]
    front = cover[np.maximum(row - 4, 0), col]
    lip = _ramp(rear - front, -0.02, 0.78) * _ramp(open_sky / 16, 0.40, 0.76)
    heel = _ramp(front - rear, 0.05, 0.81)
    crust = clean * (0.31 + (0.52 + 0.23 * frost) * exposure)
    crust *= (1 - 0.51 * grit) * (1 - 0.48 * recess) * (1 - 0.64 * heel)
    return crust + (1 - crust) * 0.79 * lip * (1 - 0.82 * grit)


def _shell(samples, faces, rim, first, clearance, terrain=None):
    """Roll over the top, expose the melt rim, then close below the rock."""
    bed, cap, mass, purity = samples[:, :3], samples[:, 3], samples[:, 4], samples[:, 5]
    n = len(bed)
    # Grow the drift inwards from the exposed perimeter. Snow banks up
    # quickly against an uphill wall but runs out gradually on a lip.
    # Include edges around every protruding island of bedrock.
    a, b = faces.ravel(), np.roll(faces, -1, axis=1).ravel()
    length = np.linalg.norm(bed[a] - bed[b], axis=1)
    rise = 0.28 * (bed[b, 2] - bed[a, 2]) + 0.32 * (bed[b, 1] - bed[a, 1])
    to_a, to_b = length + rise, length - rise
    distance = np.full(n, 8.0, dtype=np.float32)
    distance[first:] = 0
    for _ in range(12):
        np.minimum.at(distance, a, distance[b] + to_a)
        np.minimum.at(distance, b, distance[a] + to_b)
    # Turn the outer skin slightly over its support and back into the rock.
    # The small overhang shades its own foot in grazing sky light.
    a, b = rim.T
    edge = bed[b] - bed[a]
    outward = np.cross(edge, OUT)
    width = np.linalg.norm(outward, axis=1)
    outward /= np.maximum(width[:, None], 1e-5)
    side = np.zeros_like(bed)
    radius = np.full(n, 0.13, dtype=np.float32)
    radius[first:] = np.minimum(radius[first:], clearance)
    for ends in (a, b):
        np.add.at(side, ends, outward)
        np.minimum.at(radius, ends, 0.19 * width)
    side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-5)
    # Keep a thicker bank at the upper edge. Meltwater undercuts the
    # thin lower edge and exposes a darker face below.
    uphill = 0.8 * side[:, 1] + 0.6 * side[:, 2]
    shelf = _upper_shelf(bed)
    lip = np.minimum(cap, 0.15 + 0.15 * mass + 0.083 * purity + 0.13 * uphill)
    lip += shelf * (np.minimum(cap, 0.09 + 0.59 * _ramp(uphill, -0.74, 0.95)) - lip)
    # A broken face of compacted snow stands above the melt seam where
    # there is a bank behind it. Blend back into the ordinary upper skin.
    bank = samples[:, 6] * _ramp(uphill, 0.51, -0.21)
    cap = cap + 0.48 * bank
    lip += 0.72 * bank
    # The uphill skin dies into the wall. At the lower edge a short,
    # steep face casts a shadow on the underlying stone. Let the crest
    # of this face round into the bank within the first metre.
    drift = _drift_beds(bed)
    front = _ramp(uphill, 0.05, -0.74)
    rear = _ramp(uphill, 0.16, 0.82)
    load = _ramp(cap, 0.35, 1.45)
    lip += drift * (front * (0.13 + 0.36 * load) - 0.88 * rear * lip)
    lip += drift * _ramp(distance, 0, 0.94) * (0.22 + 0.18 * load)
    face = lip + distance * (0.26 + 0.37 * purity)
    height = (
        np.minimum(face, cap) - 0.07 * np.maximum(0, 1 - np.abs(face - cap) / 0.28) ** 2
    )
    top = bed + height[:, None] * OUT
    base = bed - 0.31 * OUT
    side *= radius[:, None]
    turn = (top + side - 0.42 * lip[:, None] * OUT)[first:]
    points = np.concatenate((top, base, turn))
    ra, rb = a + 2 * n - first, b + 2 * n - first
    pieces = np.concatenate(
        (
            faces,
            np.stack((b, a, ra), axis=1),
            np.stack((b, ra, rb), axis=1),
            np.stack((rb, ra, a + n), axis=1),
            np.stack((rb, a + n, b + n), axis=1),
            faces[:, ::-1] + n,
        )
    )
    # Melt concentrates debris on the thin toe. The dirt reaches farther
    # into the ice on a shallow bank than on a deep, sheltered drift.
    # The high shelf keeps a brittle crust up to the broken edge.
    # Confine the exposed dirty ice there to a narrow seam.
    frozen = _ramp(bed[:, 2], 109, 122)
    edge = _ramp(distance, -0.15, (2.35 - 0.72 * mass) * (1 - 0.69 * frozen))
    clean = (1 - (0.88 - 0.26 * frozen) * (1 - edge)) * purity
    clean[first:] += 0.22 * _ramp(-uphill[first:], 0.15, 0.82)
    if terrain is not None:
        clean[:first] = _weathering(*terrain, top[:first], clean[:first])
    # Dust washed down the headwall settles into the thin ice at the
    # contact. It continues over the exposed melt face below the crust.
    crust = _ramp(distance, 0, 1.18 + 0.93 * (1 - purity))
    crust *= _ramp(height, 0.12, 0.84)
    cleft = _ramp(bed[:, 0], 97, 92)
    clean *= 1 - shelf * (0.40 - (0.36 - 0.12 * cleft) * crust)
    # Washed grit reaches farther into narrow remnants and a thin crust.
    # Keep the high, clean crowns while breaking up the blue-white toe.
    thaw = _ramp(height, 0.94, 0.16)
    stain = _ramp(distance, 0.92 + 1.24 * thaw, 0)
    clean *= 1 - _chute(bed) * (1 - 0.83 * shelf) * (0.43 + 0.22 * thaw) * stain
    # Dust on windward shelves stays in the thin crust while the
    # deeper accumulation behind a rib still scatters diffuse light.
    high = _ramp(bed[:, 0], 158, 174) * _ramp(bed[:, 0], 241, 232)
    high *= _ramp(bed[:, 2], 91, 106)
    clean *= 1 - high * (0.76 - 0.57 * _ramp(height, 0.32, 1.76))
    # The lower western pocket takes more wash from the bare face.
    west = _ramp(bed[:, 0], 64, 68) * _ramp(bed[:, 0], 81, 77)
    west *= _ramp(bed[:, 2], 93, 103) * _ramp(bed[:, 2], 125, 118)
    clean *= 1 - west * (0.61 - 0.31 * _ramp(height, 0.5, 1.5))
    clean *= 1 - drift * (0.018 + 0.022 * shelf)
    tint = np.concatenate((clean, np.zeros(n, np.float32), 0.42 * clean[first:]))
    return points, pieces, tint, len(faces) + 2 * len(a)


def _material(rock):
    """Retain the same atmospheric path as the rock, replacing its surface."""
    mat = rock.copy()
    mat.name = "Firn · Ochre ridge"
    tree = mat.node_tree
    output = next(
        n for n in tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output
    )
    target = output.inputs["Surface"]
    final = target.links[0].from_node
    if (
        final.type == "MIX_SHADER"
        and final.inputs[2].links[0].from_node.type == "EMISSION"
    ):
        target = final.inputs[1]

    def add(kind, x, y):
        node = tree.nodes.new("ShaderNode" + kind)
        node.location = (target.node.location.x + x, y)
        return node

    # Steep, washed ice darkens and becomes less diffuse. Sheltered
    # upper faces retain a pale scattering layer over the older firn.
    purity = add("Attribute", -1980, 1380)
    purity.attribute_name = "Clean snow"
    normal = add("SeparateXYZ", -2230, 1050)
    geometry = next((n for n in tree.nodes if n.type == "NEW_GEOMETRY"), None)
    if geometry is None:
        geometry = add("NewGeometry", -2490, 1050)
    tree.links.new(geometry.outputs["Normal"], normal.inputs["Vector"])

    def remap(socket, x, y, limits):
        node = add("MapRange", x, y)
        for index, value in enumerate(limits, 1):
            node.inputs[index].default_value = value
        tree.links.new(socket, node.inputs["Value"])
        return node.outputs[0]

    def multiply(left, right, x, y):
        node = add("Math", x, y)
        node.operation = "MULTIPLY"
        node.use_clamp = True
        tree.links.new(left, node.inputs[0])
        tree.links.new(right, node.inputs[1])
        return node.outputs[0]

    grade = remap(normal.outputs["Z"], -1980, 1050, (0.32, 0.91, 0.46, 1.0))
    crust = multiply(purity.outputs["Fac"], grade, -1720, 1260)
    # The horizon sampling above sees the continuous wall. Test the
    # actual Cycles geometry as well for the loose blocks and undercuts
    # that interrupt the first few metres of light above a low shelf.
    occlusion = add("AmbientOcclusion", -1980, 1850)
    occlusion.inputs["Distance"].default_value = 6.2
    occlusion.samples = 12
    daylight = remap(occlusion.outputs["AO"], -1720, 1850, (0.48, 1, 0.15, 1))
    exposed = multiply(crust, daylight, -1470, 1370)
    # The last melt exposes oblique bands of dust in the snow. Sample
    # along the beds in metres so they continue across separate drifts.
    beds = add("Mapping", -1980, 700)
    beds.inputs["Rotation"].default_value = (0.05, 0.17, -0.16)
    beds.inputs["Scale"].default_value = (0.53, 0.94, 2.10)
    tree.links.new(geometry.outputs["Position"], beds.inputs["Vector"])
    grains = add("TexNoise", -1720, 890)
    tree.links.new(beds.outputs["Vector"], grains.inputs["Vector"])
    grains.inputs["Scale"].default_value = 0.21
    grains.inputs["Detail"].default_value = 2.7
    grains.inputs["Roughness"].default_value = 0.58
    flecks = remap(grains.outputs["Fac"], -1470, 890, (0.31, 0.66, 0.50, 1.42))
    mottled = multiply(exposed, flecks, -1220, 1240)
    fraction = add("Math", -960, 1180)
    fraction.operation = "POWER"
    fraction.inputs[1].default_value = 0.81
    tree.links.new(mottled, fraction.inputs[0])
    colour = add("MixRGB", -640, 1190)
    colour.inputs[1].default_value = (0.076, 0.065, 0.054, 1)
    colour.inputs[2].default_value = (0.862, 0.899, 0.921, 1)
    tree.links.new(fraction.outputs[0], colour.inputs[0])
    rough = add("MapRange", -640, 814)
    rough.inputs["To Min"].default_value = 0.42
    rough.inputs["To Max"].default_value = 0.84
    tree.links.new(fraction.outputs[0], rough.inputs["Value"])
    surface = add("BsdfPrincipled", -360, 1200)
    tree.links.new(colour.outputs[0], surface.inputs["Base Color"])
    tree.links.new(rough.outputs[0], surface.inputs["Roughness"])
    # Dark grains absorb more sunlight and melt a little below the crust.
    pits = add("Bump", -640, 455)
    pits.inputs["Strength"].default_value = 0.35
    pits.inputs["Distance"].default_value = 0.11
    tree.links.new(grains.outputs["Fac"], pits.inputs["Height"])
    tree.links.new(pits.outputs["Normal"], surface.inputs["Normal"])
    surface.inputs["IOR"].default_value = 1.31
    surface.inputs["Specular IOR Level"].default_value = 0.24
    surface.inputs["Subsurface Weight"].default_value = 0.075
    surface.inputs["Subsurface Radius"].default_value = (0.19, 0.27, 0.34)
    surface.inputs["Subsurface Scale"].default_value = 0.21
    tree.links.new(surface.outputs[0], target)
    # Leave only the snow shader and the scattering branch in the copy.
    keep, pending = set(), [output]
    while pending:
        node = pending.pop()
        if node not in keep:
            keep.add(node)
            pending.extend(
                link.from_node for socket in node.inputs for link in socket.links
            )
    for node in list(tree.nodes):
        if node not in keep:
            tree.nodes.remove(node)
    return mat
