"""Drape a closed layer of old snow over the ledges of the Ochre ridge."""

import numpy as np

if __package__:
    from .snow.firn_beds import (
        OUT,
        _banks,
        _bed_sections,
        _bridge,
        _chute,
        _drift_beds,
        _gully,
        _joint_pockets,
        _pool_behind_lips,
        _ramp,
        _runoff,
        _scour_basin,
        _seepage,
        _shelf_banks,
        _smooth,
        _tongue,
        _upper_shelf,
    )
    from .snow.firn_mesh import (
        _clip,
        _material,
        _shell,
        _supported_patches,
        _weathering,
    )
else:
    from snow.firn_beds import (
        OUT,
        _banks,
        _bed_sections,
        _bridge,
        _chute,
        _drift_beds,
        _gully,
        _joint_pockets,
        _pool_behind_lips,
        _ramp,
        _runoff,
        _scour_basin,
        _seepage,
        _shelf_banks,
        _smooth,
        _tongue,
        _upper_shelf,
    )
    from snow.firn_mesh import (
        _clip,
        _material,
        _shell,
        _supported_patches,
        _weathering,
    )


def drape(p, snow, rock=None, outcrops=None, contact=None, ledges=None):
    """Return vertices, triangles, snow purity and the smooth face count."""
    x, y, z = np.moveaxis(p, -1, 0)
    u, v = 960 + 7160 * x / y, 956 - 7160 * z / y
    # Match face.wall's registered exposed diagonal, with clearance for
    # the physical height of the snow. The entire upper divide stays dry.
    rib = 490 + 1.33 * (
        np.interp(
            623 + (u - 960) / 1.33,
            (200, 360, 405, 505, 605, 665, 710, 725, 750, 815, 960),
            (920, 871, 855, 840, 812, 790, 765, 752, 720, 730, 792),
        ).astype(np.float32)
        - 608
    )
    zone = _ramp(u, 385, 541) * _ramp(u, 1590, 1450) * _ramp(z, -80, -29)
    zone *= _ramp(v - np.maximum(rib, v.min(axis=0)), 26, 39)
    seed = snow * zone
    r, c = np.nonzero(seed > 0.13)
    if not len(r):
        return None
    box = np.s_[
        max(0, r.min() - 18) : r.max() + 19, max(0, c.min() - 25) : c.max() + 26
    ]
    p, seed = p[box], seed[box]
    # Fit a local tangent to the broad bench. Sample that plane above
    # the actual surface, allowing the snow to bridge smaller hollows.
    bench = _smooth(p, (1, 2, 2))
    normal = np.cross(np.gradient(bench, axis=1), np.gradient(bench, axis=0))
    normal /= np.maximum(np.linalg.norm(normal, axis=2, keepdims=True), 1e-5)
    outward = normal @ OUT
    correction = np.sum((bench - p) * normal, axis=2) / np.maximum(outward, 0.43)
    shelter = np.sum((_smooth(bench, (3, 5)) - bench) * normal, axis=2)
    supported = _ramp(normal[..., 2], 0.44, 0.73) * _ramp(outward, 0.47, 0.82)
    local = _smooth(seed, (1, 1))
    broad = _smooth(local, (2, 3))
    facets = _smooth(p, (1,))
    fine = np.cross(np.gradient(facets, axis=1), np.gradient(facets, axis=0))
    fine /= np.maximum(np.linalg.norm(fine, axis=2, keepdims=True), 1e-5)
    flow = _runoff(facets, local, broad)
    edge = np.linalg.norm(fine - normal, axis=2)
    aspect = fine[..., 2]
    reach = _smooth(flow, (1,))
    # Local slope breaks retain the polygonal outline of the measured
    # stone. Proud corners emerge through the firn first. Concentrated
    # runoff separates tongues on either side of a rock rib.
    runoff = 0.45 * flow + 0.55 * reach
    wash = _ramp(runoff, 2.03, 3.31)
    plate = _ramp(aspect, 0.67, 0.98)
    fracture = _ramp(edge, 0.06, 0.37)
    exposure = (
        -0.67 * correction
        - 0.33 * shelter
        + 0.39 * edge
        + 0.74 * np.maximum(0, 0.81 - aspect)
    )
    fan = _ramp(reach, 1.29, 2.54) * plate
    # A pocket of old snow can feed the bench below through a narrow
    # gully. Trace the supply uphill for about 18 metres. Exclude snow
    # behind a rise and stop the runout where the banks open out.
    banks = _banks(bench)
    notch = _ramp(banks, -1.53, 2.84)
    row = np.arange(len(bench))
    donor = _smooth(broad * notch, (1, 2, 3))
    altitude = bench[..., 2]
    incoming = np.zeros_like(donor)
    trough = 0.53 * notch
    for steps, weight in ((5, 0.26), (13, 0.14), (22, 0.07)):
        above = np.minimum(row + steps, len(bench) - 1)
        fall = altitude[above] - altitude
        incoming += weight * donor[above] * _ramp(fall, 0, 0.24 * steps)
        trough += weight * notch[above]
    runout = np.maximum(0, incoming - 0.47 * donor) * trough

    # Settle against steep uphill faces. A shallow bench exposed on
    # either side melts through first, even under a large local supply.
    lee = _ramp(shelter, -0.6, 1.12)
    pocket = 0.68 * trough + 0.32 * lee
    store = _smooth(broad, (3, 5, 7))
    stock = 0.48 * broad + 0.25 * local + 0.27 * store + runout
    mass = np.clip(0.78 * stock + 0.17 * pocket + 0.12 * fan - 0.16 * wash, 0, 1)
    cold = _ramp(p[..., 2], -42, 86)
    fill = 2.16 * stock + 1.32 * pocket + 0.45 * fan + 0.58 * cold
    thaw = 2.56 + 0.63 * (1 - supported) + 0.28 * wash
    head = fill - thaw
    # Fit an upper surface first, then let the rock pierce it. Conserve
    # the full relief of each point relative to the smooth local plane.
    field = _smooth(head, (1, 2)) + 0.68 * correction + 0.26 * shelter
    field = np.minimum(field, 2.4 * (stock - 0.16))
    field = np.minimum(field, 1.3 * (supported - 0.22))
    depth = 0.65 + 0.86 * _smooth(head, (2, 3)) + 0.29 * shelter + correction
    # Meltwater gathers grit in the lower branches. Keep the deposits
    # on the old stream beds darker than clean ice on the raised banks.
    grit = wash * (0.36 + 0.12 * (1 - cold)) + 0.24 * runout
    purity = np.clip(
        0.56
        + 0.2 * mass
        + 0.17 * plate
        + 0.09 * pocket
        - grit
        - 0.18 * fracture
        - 0.15 * _ramp(exposure, -0.19, 0.34),
        0.19,
        0.95,
    )
    source = _tongue(
        bench, field, depth, mass, purity, supported, correction, fracture, banks
    )
    # Resolve the metre-scale stone steps inside a broad, snow-bearing
    # bench. Even a full basin loses snow on projecting ribs and the
    # steep faces below them. A deep pocket can bury a small break.
    incline = _ramp(0.63 * aspect + 0.37 * normal[..., 2], 0.86, 0.56)
    proud = _ramp(-correction - 0.26 * shelter, 0.03, 0.48)
    scour = 0.72 * incline + 0.40 * proud + 0.14 * fracture
    field = np.minimum(field, 0.48 + 0.29 * mass - scour)
    field -= 0.18 * scour
    depth -= _smooth(0.52 * scour + 0.19 * wash, (1,))
    purity *= 1 - 0.52 * incline
    if source is not None:
        _scour_basin(
            source, bench, facets, normal, aspect, stock, wash, correction, field, depth
        )
        # On the west step the rock pitches into the cleft below the
        # shelf. Keep the drift on its wider floor, just above the break.
        site = np.nonzero(_upper_shelf(p) > 0)
        shelf = _upper_shelf(p[site])
        east, _, level = p[site].T
        west = _ramp(east, 97, 92)
        drop = _ramp(level, 122, 117)
        floor = _ramp(aspect[site], 0.76, 0.91)
        field[site] += shelf * west * (0.14 * floor - 0.94 * drop)
        # Rebuild the drift from its bed, banking up into the sheltered
        # step. The convex lip at the front keeps only the last thin ice.
        cover = _smooth((field > 0).astype(np.float32), (1, 2))
        downhill = cover[np.maximum(site[0] - 4, 0), site[1]]
        lee = _ramp(shelter[site], -0.14, 0.76)
        bank = (0.47 + 0.59 * lee + 0.22 * west) * _ramp(downhill, 0.04, 0.73)
        depth[site] += shelf * (bank - 0.21 * (1 - downhill))
        purity[site] *= 1 - 0.32 * shelf * lee * downhill
    field = np.minimum(field, depth - 0.13)
    field = np.minimum(field, zone[box] - 0.52)
    # Isolated flecks thaw faster than the interior of a drift.
    coverage = _smooth((field > 0).astype(np.float32), (1, 2))
    field = np.minimum(field, 1.4 * (coverage - 0.27))
    field[:2] = field[-2:] = -1
    field[:, :2] = field[:, -2:] = -1
    _bridge(field, depth)
    if source is not None:
        _joint_pockets(p, normal, wash, field, depth)
        _shelf_banks(p, bench, normal, correction, wash, field, depth, mass, purity)
        field = np.minimum(field, zone[box] - 0.52)
    if not np.any(field > 0):
        return None
    # On the three steps above the chute, trace cover a few metres uphill
    # from each break. Thin the ice where a rib projects through the bed.
    east, _, level = np.moveaxis(p, -1, 0)
    floor = 113 + 8 * _ramp(east, 85, 97)
    steps = _ramp(east, 77, 80) * _ramp(east, 119, 116)
    steps *= _ramp(level - floor, 0, 2.2)
    coverage = _smooth((field > 0).astype(np.float32), (1, 2))
    _pool_behind_lips(p, normal, correction, field, depth, coverage)
    bank = np.zeros_like(field)
    r, c = site = np.nonzero(steps > 0)
    rear = coverage[np.minimum(r + 3, len(field) - 1), c]
    front = coverage[np.maximum(r - 3, 0), c]
    hold = _ramp(rear - 0.62 * front, 0.10, 0.69)
    seat = _ramp(correction[site] + 0.26 * shelter[site], -0.39, 0.13)
    bank[site] = steps[site] * hold * seat
    clipped = _clip(p, field, np.clip(depth, 0.18, 4.87), mass, purity, rock, box, bank)
    clipped = _supported_patches(*clipped, field)
    if clipped is None:
        return None
    if ledges is not None:
        inside = clipped[0][: clipped[3], :3]
        ledges.extend(inside[_drift_beds(inside) > 0.25])
    if contact is not None:
        contact[box] = _seepage(p, field, correction, wash)
    if outcrops is not None and source is not None:
        # The cut vertices lie on the actual bedrock triangles. Use
        # them as attachment points on the shoulders of the upper bowl.
        rim = clipped[0][clipped[3] :, :3]
        x, y, z = (rim - source).T
        shoulder = (x > -30) & (x < 15) & (y > 12) & (y < 55) & (z > 9)
        shoulder |= (_upper_shelf(rim) > 0.95) & (z > 7.5)
        east, _, level = rim.T
        shoulder |= (east > 62) & (east < 79) & (level > 99) & (level < 121)
        shoulder |= (east > 193) & (east < 211) & (level > 104) & (level < 126)
        outcrops.extend(rim[shoulder])
    return _shell(*clipped, terrain=(p, field, normal))


def _rim_stone(scene, rock, anchors, ledges):
    """Embed jointed ends of the limestone bed through the frozen rim."""
    import bpy
    from mathutils.bvhtree import BVHTree

    if __package__:
        from . import blocks
    else:
        import blocks

    rng = np.random.default_rng(418)
    vertices, faces, joints, placed = [], [], [], []
    occupied = []

    def fits(stone, triangles):
        # A narrow exposed rib can now carry ice on both flanks.
        # Retain a single outcrop where two joint ends would collide.
        tree = BVHTree.FromPolygons(
            stone.tolist(), triangles.tolist(), all_triangles=True
        )
        if tree.overlap(tree) or any(tree.overlap(other) for other in occupied):
            return False
        occupied.append(tree)
        return True

    count = 0
    # At the drop expose the long ends of the supporting limestone bed.
    # Follow the lowest ice in each joint interval. The slab extends
    # out of the wall below the snow, with its inner end buried in stone.
    ledge = np.asarray(anchors).reshape(-1, 3)
    ledge = ledge[_upper_shelf(ledge) > 0.95]
    for start, end in ((84, 87), (87, 91), (91, 95), (97, 102), (104, 108), (114, 119)):
        toe = ledge[(ledge[:, 0] >= start) & (ledge[:, 0] < end)]
        if not len(toe):
            continue
        anchor = toe[toe[:, 2].argmin()]
        radius = 0.76 * (end - start)
        along = np.array((radius, 0.21 * radius, 0.08 * radius))
        across = np.array((-0.45, 2.45, 0.64))
        rise = np.array((0, -0.34, rng.uniform(0.87, 1.24)))
        slab, triangles = blocks.weather(rng, 5.5 * radius)
        stone = anchor + (0, -0.78, -0.56) + slab @ (along, across, rise)
        if not fits(stone, triangles):
            continue
        vertices.append(stone)
        faces.append(triangles + count)
        joints.extend([rng.uniform(0.24, 0.68)] * len(stone))
        count += len(stone)
        placed.append((anchor, 0.75 * radius))
    # The long axes follow the local dip of the limestone. Leave runs
    # of intact crust between the groups of exposed ends.
    for p in rng.permutation(anchors):
        if rng.random() > 0.26:
            continue
        radius = 0.44 + 1.42 * rng.random() ** 2
        if any(np.linalg.norm(p - q) < radius + r for q, r in placed):
            continue
        angle = rng.normal(0.25, 0.24)
        along = np.array((np.cos(angle), 0.8 * np.sin(angle), 0.6 * np.sin(angle)))
        width = radius * rng.uniform(0.45, 0.83)
        height = radius * rng.uniform(0.62, 0.97)
        slab, triangles = blocks.weather(rng, 5.5 * radius)
        slab[:, 2] += 0.28
        stone = p + slab @ (along * radius, np.cross(OUT, along) * width, OUT * height)
        if not fits(stone, triangles):
            continue
        vertices.append(stone)
        faces.append(triangles + count)
        count += len(stone)
        joints.extend([rng.uniform(0.17, 0.78)] * len(stone))
        placed.append((p, radius))
    # Ends of the inclined beds cross the runout. Snap each to an
    # actual vertex beneath the ice, keeping its root inside the rock.
    ledges = np.asarray(ledges).reshape(-1, 3)
    for x, y, z, run, dip, width, height in (
        (111.8, 5159, 118, 3.2, -0.31, 1.12, 1.54),
        (110.9, 5136, 107, 1.7, 0.26, 0.88, 1.25),
        (222.3, 5102, 74, 2.5, -0.20, 1.18, 1.65),
        (275.2, 5141, 79, 3.6, 0.31, 1.28, 1.92),
        (283.4, 5132, 77, 2.0, 0.18, 1.02, 1.47),
        (313.0, 5121, 76, 2.2, -0.34, 1.17, 1.44),
    ):
        distance = np.linalg.norm(ledges - (x, y, z), axis=1)
        if not len(distance) or distance.min() > 3:
            continue
        base = ledges[distance.argmin()]
        along = np.array((1, 0.24, dip))
        slab, triangles = blocks.weather(rng, 5.5 * run)
        slab[:, 2] += 0.19
        stone = base + slab @ (along * run, np.cross(OUT, along) * width, OUT * height)
        if not fits(stone, triangles):
            continue
        vertices.append(stone)
        faces.append(triangles + count)
        count += len(stone)
        joints.extend([rng.uniform(0.22, 0.53)] * len(stone))
        anchors.append(base)
    if not vertices:
        return
    name = rock.name + " · Frost-shattered limestone"
    mesh = bpy.data.meshes.new(name)
    blocks.populate(mesh, vertices, faces)
    grain = mesh.attributes.new("Bed joints", "FLOAT", "POINT")
    grain.data.foreach_set("value", np.asarray(joints, np.float32))
    # The embedded slabs touch the same wet seam. Keep their outer,
    # projecting ends dry, with the stain trailing below the contact.
    rim = np.asarray(anchors)
    moisture = []
    for stone in vertices:
        near = (rim[:, 0] > stone[:, 0].min() - 2.4) & (
            rim[:, 0] < stone[:, 0].max() + 2.4
        )
        delta = stone[:, None] - rim[near]
        delta[..., 2] *= np.where(delta[..., 2] > 0, 2.8, 0.62)
        closest = np.argmin(np.sum(delta * delta, axis=2), axis=1)
        offset = delta[np.arange(len(stone)), closest]
        distance = np.linalg.norm(offset, axis=1)
        below = _ramp(offset[:, 2], 0.0, -0.5)
        moisture.append(_ramp(distance, 1.36, 0.21) * below)
    seep = mesh.attributes.new("contact", "FLOAT", "POINT")
    seep.data.foreach_set("value", np.concatenate(moisture).astype(np.float32))
    mesh.materials.append(rock.data.materials[0])
    obj = scene.objects.get(name)
    if obj is None:
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
    else:
        old = obj.data
        obj.data = mesh
        if not old.users:
            bpy.data.meshes.remove(old)
        mesh.name = name
    obj.matrix_world = rock.matrix_world.copy()


def apply(scene, keep_paint=False):
    """Call after face.apply(scene, survey, section). Keep the original snow mask editable."""
    import bpy

    rock = scene.objects["Ochre ridge"]
    data = rock.data
    cols = data.loops[3].vertex_index
    coords = np.empty((len(data.vertices) // cols, cols, 3), dtype=np.float32)
    data.vertices.foreach_get("co", coords.ravel())
    snow = np.empty(coords.shape[:2], dtype=np.float32)
    data.attributes["Fresh snow"].data.foreach_get("value", snow.ravel())
    outcrops = []
    contact = np.zeros_like(snow)
    ledges = []
    shell = drape(
        coords, snow, rock=data, outcrops=outcrops, contact=contact, ledges=ledges
    )
    if shell is None:
        return
    seep = data.attributes.get("contact") or data.attributes.new(
        "contact", "FLOAT", "POINT"
    )
    seep.data.foreach_set("value", contact.ravel())
    points, faces, tint, smooth = shell
    name = "Ochre ridge · Firn"
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(points))
    mesh.vertices.foreach_set("co", points.ravel())
    mesh.loops.add(faces.size)
    mesh.loops.foreach_set("vertex_index", faces.ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set("loop_start", np.arange(len(faces), dtype=np.int32) * 3)
    mesh.polygons.foreach_set("use_smooth", np.arange(len(faces)) < smooth)
    mesh.update()
    purity = mesh.attributes.new("Clean snow", "FLOAT", "POINT")
    purity.data.foreach_set("value", tint)
    source = data.materials[0]
    mesh.materials.append(_material(source))
    obj = scene.objects.get(name)
    if obj is None:
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
    else:
        previous = obj.data
        obj.data = mesh
        if not previous.users:
            bpy.data.meshes.remove(previous)
        mesh.name = name
    obj.matrix_world = rock.matrix_world.copy()
    _rim_stone(scene, rock, outcrops, ledges)
    if not keep_paint:
        # The geometry now supplies the visible snow. Mute only the
        # central rock's previous tint, leaving the survey field intact.
        tree = source.node_tree
        for node in tree.nodes:
            if node.type == "ATTRIBUTE" and node.attribute_name == "Fresh snow":
                for link in list(node.outputs["Fac"].links):
                    socket = link.to_socket
                    tree.links.remove(link)
                    socket.default_value = 0.0
    scene.view_layers[0].update()
    return obj
