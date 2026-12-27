"""Weather the rock spurs on a grid tilted into the local slope, in metres."""

import numpy as np

# Other mountain builders import the survey and rock helpers through spurs.
if __package__:
    from .spur_geometry.bedrock import bedding, cleavage, joints, ledges, outcrops
    from .spur_geometry.beds import BEDS, broken_beds
    from .spur_geometry.contacts import chute_blocks, weather_foot
    from .spur_geometry.scree import deposits, fragments, western_ends
    from .spur_geometry.south import south_bands, southern_face
    from .spur_geometry.survey import FRONTS, blur, crest, fetch, register, section
    from .spur_geometry.west import western_bench, western_face, western_shelves
else:
    from spur_geometry.bedrock import bedding, cleavage, joints, ledges, outcrops
    from spur_geometry.beds import BEDS, broken_beds
    from spur_geometry.contacts import chute_blocks, weather_foot
    from spur_geometry.scree import deposits, fragments, western_ends
    from spur_geometry.south import south_bands, southern_face
    from spur_geometry.survey import FRONTS, blur, crest, fetch, register, section
    from spur_geometry.west import western_bench, western_face, western_shelves


def remodel(
    name,
    coords,
    focal=7160,
    horizon=956,
    survey=None,
    mesh=None,
    strata=None,
    sites=None,
):
    left, right, depth, datum, x0, y0, angle, scale = FRONTS[name]
    step = 0.55 if depth > 3200 else 0.42
    pixel = depth / focal
    cols = np.arange(left, right, step, dtype=np.float32)
    x, y, z = np.moveaxis(coords, -1, 0)
    u = (960 + focal * x / y - left) / step
    v = horizon - focal * z / y
    top = crest(u, v, len(cols), mesh)
    # Retain the mean depth of the rim and broad counter-slopes.
    pick = np.argmin(v, axis=0)
    index = np.arange(len(pick))
    stable = np.argsort(u[pick, index])
    rim = np.interp(
        np.arange(len(cols)), u[pick, index][stable], y[pick, index][stable]
    )
    broad = blur(top, (1, 2, 4, 8, 16, 32, 64))
    crest_north = blur(rim.astype(np.float32), (1, 2, 4, 8, 16, 32, 64, 64))
    # The stride follows the dip, so even a vertical face can resolve
    # many distinct strata. A section continues over to the far slope.
    east = pixel * (cols - (left + right) * 0.5)
    rise = (
        np.arange(-(1530 - datum) / 0.69, 145, 0.52, dtype=np.float32)[:, None] * pixel
    )
    along = rise + (broad - datum) * pixel * 1.08
    crag = section(survey, east, rise, angle, scale, x0, y0)
    # Where runoff has exposed the side of the beds, shorter oblique
    # joints cut the projecting rock. Their crossfall follows the same
    # survey with less weathering in the accumulated scree.
    cut = section(survey, east, rise, angle + 1.19, scale * 0.52, 3850, 1420)
    turn = section(survey, east, rise, angle - 0.72, scale * 0.74, 2890, 1820)
    furrows = blur(crag, (2, 4, 8, 12, 12)) - crag
    joint = np.minimum(0.0, cut + pixel * 0.46)
    joint -= blur(joint, (2, 4, 6, 9, 14))
    weather = np.clip(0.61 - furrows / (7 * pixel), 0.24, 1)
    crag, apron = ledges(name, east, rise, crag, joint * weather, turn)
    crag = outcrops(name, east, rise, crag, along, apron)
    crag, top = joints(name, east, along, crag, top, pixel)
    if name == "Western spur":
        western_shelves(east, rise, along, crag, apron, strata)
        western_face(east, rise, along, crag, apron, strata)
    else:
        crag = cleavage(name, east, rise, crag, apron, pixel, strata)
        # Hard veins intersect narrow bed ends at an angle to the fault.
        # Where rock is covered by a bed of loose fines these disappear.
        seam = cut - blur(cut, (1, 2, 4, 7))
        vein = turn - blur(turn, (1, 3, 5, 8))
        rough = 0.59 * np.tanh(seam / (1.37 * pixel)) + 0.41 * np.tanh(
            vein / (1.79 * pixel)
        )
        crag += (
            pixel
            * (1.0 - 0.86 * apron)
            * (0.57 * rough + 0.42 * np.clip((seam + 0.11 * vein) / pixel, -0.61, 0.66))
        )
        if name == "South col":
            crag = southern_face(east, rise, along, crag, apron, strata, survey)
    # Broad ridges face the camera with a natural retreat beyond the rim.
    # Normals can point up to form benches or down to form overhangs.
    t = np.minimum(0, along)
    back = np.maximum(0, along)
    # The crest bends into the buttress. With depth the neighbouring
    # gullies, rather than a repeated extrusion, determine its shape.
    base = blur(crest_north, (32, 64, 72, 100, 133))
    facing = base + (crest_north - base) * np.exp(t / (79 * pixel))
    grade = {"Western spur": 0.53, "South col": 0.74, "Near buttress": 0.41}[name]
    height = np.sqrt(np.float32(1 - grade**2))
    north = facing + grade * t + 0.82 * back - height * crag
    vertical = height * t - 1.44 * back + grade * crag
    rows = broad - vertical / pixel
    rows = register(rows, top)
    rays = (cols - 960) / focal
    p = np.empty((*rows.shape, 3), np.float32)
    p[..., 0] = rays * north
    p[..., 1] = north
    p[..., 2] = (horizon - rows) * north / focal
    # Slope and local curvature control the exposed joints and the
    # hollows in which powdered rock and small chips persist.
    across = np.roll(p, -2, 1) - np.roll(p, 2, 1)
    upslope = np.roll(p, -2, 0) - np.roll(p, 2, 0)
    n = np.cross(across, upslope)
    grade = n[..., 2] / np.maximum(0.001, np.linalg.norm(n, axis=2))
    hollows = blur(crag, (1, 2, 4, 8, 16)) - crag
    loose = np.clip((grade - 0.585) / 0.33, 0, 1) * np.clip(
        0.37 + hollows / (4 * pixel), 0, 1
    )
    loose = np.maximum(loose, apron * np.clip((grade - 0.22) / 0.6, 0.0, 1.0))
    if name in ("South col", "Near buttress"):
        # Shelter on the uphill side of a bench can hold small chips
        # even where the steeper slope beyond it remains bare.
        shelter = np.clip((hollows / pixel - 0.24) / 1.8, 0.0, 1.0)
        loose = np.maximum(loose, shelter * np.clip((grade - 0.49) / 0.36, 0.0, 1.0))
    loose *= np.clip((rows - top - 2) / 8, 0, 1)
    grain = 0.46 - 0.22 * np.tanh(hollows / (3.0 * pixel))
    if name == "Western spur":
        patch, shift, weight = western_bench(east, rise, crag, strata)
        if sites is not None:
            # Retain the same individual falls on the rest of the ridge.
            v = horizon - focal * p[..., 2] / p[..., 1]
            r, c = np.nonzero(
                (v < 1465) & (v <= np.minimum.accumulate(v, axis=0)) & (loose > 0.37)
            )
            moved = np.zeros_like(loose, dtype=bool)
            moved[patch] = weight > 0.0
            sites.update(
                points=p[r, c],
                cover=loose[r, c],
                tint=grain[r, c],
                moved=moved[r, c],
                patch=patch,
                weight=weight,
            )
        # Displace along the inclined face, keeping each column on the
        # original camera ray and retaining the full crest registration.
        rock = p[patch]
        depth = rock[..., 1].copy()
        rock[..., 1] -= height * shift
        rock[..., 0] *= rock[..., 1] / depth
        rock[..., 2] += 0.53 * shift
        # Loose chips collect on upward-facing returns below a gully.
        east_step = np.roll(rock, -2, 1) - np.roll(rock, 2, 1)
        up_step = np.roll(rock, -2, 0) - np.roll(rock, 2, 0)
        normal = np.cross(east_step, up_step)
        normal /= np.maximum(0.001, np.linalg.norm(normal, axis=2, keepdims=True))
        bench = crag[patch] + shift
        hollow = blur(bench, (1, 2, 4, 8, 16, 24)) - bench
        fill = np.clip((normal[..., 2] - 0.46) / 0.4, 0.0, 1.0) * np.clip(
            0.36 + 0.65 * hollow, 0.0, 1.0
        )
        loose[patch] += weight * (fill - loose[patch])
        grain[patch] += weight * (
            0.46 - 0.22 * np.tanh(hollow / (3.0 * pixel)) - grain[patch]
        )
    return p, loose, grain


def limestone(material):
    """Let a diffuse mineral film soften specular points on the raw facets."""
    tree = material.node_tree
    face = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    sand = next(
        n for n in tree.nodes if n.type == "ATTRIBUTE" and n.attribute_name == "Scree"
    )
    albedo = face.inputs["Base Color"].links[0].from_socket
    grade = tree.nodes.new("ShaderNodeMixRGB")
    tree.links.new(sand.outputs["Fac"], grade.inputs[0])
    grade.inputs[1].default_value = (0.049, 0.039, 0.033, 1)
    grade.inputs[2].default_value = (0.139, 0.121, 0.104, 1)
    grade.location = (face.location.x - 480, face.location.y - 1080)
    colour = tree.nodes.new("ShaderNodeMixRGB")
    colour.inputs[0].default_value = 0.19
    tree.links.new(albedo, colour.inputs[1])
    tree.links.new(grade.outputs[0], colour.inputs[2])
    colour.location = (face.location.x - 240, face.location.y - 1080)
    for node in tree.nodes:
        if node.type == "BSDF_PRINCIPLED":
            node.inputs["Specular IOR Level"].default_value = 0.13
            tree.links.new(colour.outputs[0], node.inputs["Base Color"])
        if node.type == "BSDF_DIFFUSE":
            tree.links.new(colour.outputs[0], node.inputs["Color"])


def apply(scene, survey, section, focal=7160, horizon=956):
    """Run once after alpine.build, before saving a new Blender file."""
    import bpy

    def attribute(data, label, array):
        attr = data.attributes.new(label, "FLOAT", "POINT")
        attr.data.foreach_set("value", np.asarray(array, dtype=np.float32).ravel())

    strata = bedding(section)
    for name in FRONTS:
        obj = scene.objects[name]
        source = obj.data
        width = source.loops[3].vertex_index
        coords = np.empty((len(source.vertices), 3), dtype=np.float32).reshape(
            -1, width, 3
        )
        source.vertices.foreach_get("co", coords.ravel())
        sites = {} if name == "Western spur" else None
        p, loose, grain = remodel(
            name,
            coords,
            focal,
            horizon,
            survey,
            mesh=source,
            strata=strata,
            sites=sites,
        )
        material = source.materials[0]
        limestone(material)
        data = bpy.data.meshes.new(name)
        data.vertices.add(loose.size)
        data.vertices.foreach_set("co", p.ravel())
        start = (
            np.arange(loose.size, dtype=np.int32).reshape(loose.shape)[:-1, :-1].ravel()
        )
        width = p.shape[1]
        quad = np.stack((start, start + 1, start + width + 1, start + width), axis=-1)
        data.loops.add(quad.size)
        data.polygons.add(len(start))
        data.loops.foreach_set("vertex_index", quad.ravel())
        data.polygons.foreach_set(
            "loop_start", np.arange(len(start), dtype=np.int32) * 4
        )
        data.polygons.foreach_set("use_smooth", np.ones(len(start), dtype=bool))
        data.update()
        # Preserve fracture edges. Shallow internal folds share shading
        # normals across multiple samples of a single limestone facet.
        if hasattr(data, "set_sharp_from_angle"):
            data.set_sharp_from_angle(angle=0.39)
        else:
            data.use_auto_smooth = True
            data.auto_smooth_angle = 0.39
        attribute(data, "Scree", loose)
        attribute(data, "Bed joints", grain)
        data.materials.append(material)
        obj.data = data
        if not source.users:
            bpy.data.meshes.remove(source)
        data.name = name

        vertices, faces, tone = fragments(name, p, loose, grain, focal, horizon, sites)
        fallen = len(vertices)
        if name == "Western spur":
            for block, sides, i, j in western_ends(p, focal):
                faces.extend((sides + len(vertices)).tolist())
                vertices.extend(block)
                tone.extend([grain[i, j]] * len(block))
        if vertices:
            gravel = bpy.data.meshes.new(name + " · Talus")
            gravel.from_pydata(vertices, [], faces)
            attribute(gravel, "Bed joints", tone)
            # The attached ends share the parent bed's mineral surface.
            scree = np.zeros(len(tone), np.float32)
            scree[:fallen] = 0.36
            attribute(gravel, "Scree", scree)
            gravel.materials.append(material)
            scene.collection.objects.link(bpy.data.objects.new(gravel.name, gravel))
    scene.view_layers[0].update()

    if __package__:
        from . import blocks
    else:
        import blocks
    for name in BEDS:
        obj = scene.objects[name]
        vertices, faces, tone, dust = [], [], [], []
        count = 0
        for block, sides, grain, scree in broken_beds(obj, focal, horizon):
            faces.append(sides + count)
            vertices.append(block)
            count += len(block)
            tone.append(np.full(len(block), grain, np.float32))
            dust.append(np.full(len(block), scree, np.float32))
        if vertices:
            ledges = bpy.data.meshes.new(name + " · Broken beds")
            blocks.populate(ledges, vertices, faces)
            attribute(ledges, "Bed joints", np.concatenate(tone))
            attribute(ledges, "Scree", np.concatenate(dust))
            attribute(ledges, "Fracture", np.ones(count, np.float32))
            ledges.materials.append(obj.data.materials[0])
            scene.collection.objects.link(bpy.data.objects.new(ledges.name, ledges))
    scene.view_layers[0].update()
