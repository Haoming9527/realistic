"""Build Blender 4.x materials from local maps or shader nodes. Distances are in metres.

Import inside Blender. The helper neither assigns a material to an object nor
changes a color space on an image already in use by another shader.
"""

from contextlib import ExitStack
from math import isfinite
from numbers import Real
from pathlib import Path


def positive(value, name):
    if (
        isinstance(value, bool)
        or not isinstance(value, Real)
        or not isfinite(value)
        or value <= 0
    ):
        raise ValueError(f"{name} needs a positive finite number")
    return float(value)


def unit(value, name):
    if isinstance(value, bool) or not isinstance(value, Real) or not 0 <= value <= 1:
        raise ValueError(f"{name} must be between 0 and 1")
    return float(value)


def _images(**paths):
    """Validate all maps before changing the caller's graph."""
    import bpy

    files = {
        k: Path(bpy.path.abspath(str(p))).expanduser().resolve(strict=True)
        for k, p in paths.items()
        if p is not None
    }
    if "color" not in files or any(not p.is_file() for p in files.values()):
        raise ValueError("Expected local image files including a base color")
    known = {
        (
            Path(bpy.path.abspath(i.filepath, library=i.library)).resolve(),
            i.colorspace_settings.name,
        ): i
        for i in bpy.data.images
        if i.source == "FILE" and i.filepath
    }
    result = {}
    with ExitStack() as cleanup:
        for key, path in files.items():
            space = "sRGB" if key == "color" else "Non-Color"
            image = known.get((path, space))
            if image is None:
                image = bpy.data.images.load(str(path), check_existing=False)
                cleanup.callback(bpy.data.images.remove, image)
                image.colorspace_settings.name = space
                known[path, space] = image
            # Blender can return an empty image for an unreadable file.
            if not all(image.size):
                raise ValueError(f"Cannot read {key} image {path}")
            result[key] = image
        cleanup.pop_all()
    return result


def _node(material, kind, label, x, y):
    n = material.node_tree.nodes.new("ShaderNode" + kind)
    n.label = label
    n.location = (x, y)
    return n


def _wire(material, value, socket):
    import bpy

    if isinstance(value, bpy.types.NodeSocket):
        material.node_tree.links.new(value, socket)
    else:
        socket.default_value = value


def _size(meters):
    try:
        meters = tuple(meters)
    except TypeError:
        meters = (meters,) * 3
    if len(meters) != 3:
        raise ValueError(
            "A box projection needs one repeat length or three axis lengths"
        )
    return tuple(positive(v, "Repeat length") for v in meters)


def _tree(material):
    import bpy

    if (
        not isinstance(material, bpy.types.Material)
        or not material.use_nodes
        or material.node_tree is None
    ):
        raise ValueError("Choose a material with nodes enabled")
    return material.node_tree


def channels(
    material,
    *,
    color,
    meters=None,
    uv=None,
    roughness=None,
    orm=None,
    height=None,
    normal=None,
    wet=None,
    blend=0.18,
):
    """Add mapped textures and return their output sockets by channel name.

    Set meters to one repeat length or three XYZ lengths for static world-space
    box mapping. Use uv for a named UV map. ORM splits into occlusion, roughness
    and metallic. A wet mask shares the same coordinates as the other maps.
    Normals must be OpenGL tangent-space data on a UV-mapped mesh.
    """
    import bpy

    if (meters is None) == (uv is None) or (
        uv is not None and (not isinstance(uv, str) or not uv.strip())
    ):
        raise ValueError("Set either meters or the name of a UV map")
    if roughness is not None and orm is not None:
        raise ValueError("Choose a roughness map or a packed ORM texture")
    if normal is not None and uv is None:
        raise ValueError("Tangent-space normals require a named UV map")
    _tree(material)
    blend = unit(blend, "Box blend")
    if uv is None:
        lengths = _size(meters)
        meters_per_unit = positive(
            bpy.context.scene.unit_settings.scale_length, "Scene unit scale"
        )
    images = _images(
        color=color, roughness=roughness, height=height, orm=orm, normal=normal, wet=wet
    )
    if uv:
        source = _node(material, "UVMap", "Authored UVs", -1180, 160)
        source.uv_map = uv
        vector = source.outputs["UV"]
    else:
        pos = _node(material, "NewGeometry", "Static world position", -1420, 160)
        mapping = _node(material, "VectorMath", "Metres per texture repeat", -1180, 160)
        mapping.operation = "MULTIPLY"
        _wire(material, pos.outputs["Position"], mapping.inputs[0])
        mapping.inputs[1].default_value = tuple(meters_per_unit / v for v in lengths)
        vector = mapping.outputs[0]
    out = {}
    for i, (key, image) in enumerate(images.items()):
        y = 805 if key == "wet" else 470 - i * 336
        label = {"orm": "ORM", "wet": "Wet coverage"}.get(key, key.title())
        t = _node(material, "TexImage", label, -916, y)
        t.image = image
        if not uv:
            t.projection = "BOX"
            t.projection_blend = blend
        _wire(material, vector, t.inputs["Vector"])
        sample = t.outputs["Color"]
        if key == "orm":
            split = _node(
                material, "SeparateColor", "Occlusion / roughness / metal", -595, y
            )
            split.mode = "RGB"
            _wire(material, sample, split.inputs[0])
            out.update(zip(("occlusion", "roughness", "metallic"), split.outputs[:3]))
        elif key == "normal":
            n = _node(material, "NormalMap", "Tangent +Y", -595, y)
            n.space = "TANGENT"
            n.uv_map = uv
            _wire(material, sample, n.inputs["Color"])
            out[key] = n.outputs["Normal"]
        else:
            out[key] = sample
    return out


def _principled(name):
    import bpy

    mat = bpy.data.materials.new(name)
    if not mat.use_nodes:
        mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.location = (285, 360)
    next(n for n in mat.node_tree.nodes if n.type == "OUTPUT_MATERIAL").location = (
        650,
        360,
    )
    return mat, bsdf


def relief(material, shader, height, *, depth, strength=0.65, normal=None):
    """Bump a shader from a height socket with depth in metres.

    An existing normal connection is preserved unless a normal socket is given.
    """
    import bpy

    tree = _tree(material)
    if (
        not isinstance(shader, bpy.types.Node)
        or shader.id_data != tree
        or "Normal" not in shader.inputs
    ):
        raise ValueError("Choose a shader with a Normal input in this material")
    target = shader.inputs["Normal"]
    if normal is None and target.is_linked:
        normal = target.links[0].from_socket
    sources = (height,) if normal is None else (height, normal)
    for source in sources:
        if (
            not isinstance(source, bpy.types.NodeSocket)
            or not source.is_output
            or source.id_data != tree
            or source.type not in {"VALUE", "RGBA", "VECTOR"}
        ):
            raise ValueError("Use texture or value outputs from this material")
    distance = positive(depth, "Height span") / positive(
        bpy.context.scene.unit_settings.scale_length, "Scene unit scale"
    )
    unit(strength, "Bump strength")
    b = _node(material, "Bump", "Relief in scene units", -95, -468)
    b.inputs["Distance"].default_value = distance
    b.inputs["Strength"].default_value = strength
    _wire(material, height, b.inputs["Height"])
    if normal is not None:
        _wire(material, normal, b.inputs["Normal"])
    _wire(material, b.outputs["Normal"], target)
    return b


def dry_layer(
    material, coverage, *, color, roughness, metallic=0.0, height=None, depth=None
):
    """Mix a dry surface into the existing shader. Return its new Principled node.

    Coverage and optional height are scalar outputs in this material. Zero
    coverage keeps the original surface. Give linear RGB and a height span
    in metres. The new surface has its own normal, independent of the base.
    """
    import bpy

    tree = _tree(material)
    output = tree.get_output_node("CYCLES")
    if material.library or output is None or output != tree.get_output_node("EEVEE"):
        raise ValueError("Choose a local material with one shared surface output")
    surface = output.inputs["Surface"]
    links = surface.links
    if (
        output.mute
        or not surface.enabled
        or surface.link_limit != 1
        or len(links) != 1
        or links[0].is_muted
        or not links[0].is_valid
    ):
        raise ValueError("Connect a shader to the active Material Output surface")
    base = links[0].from_socket

    if (height is None) != (depth is None):
        raise ValueError("Supply a height output and its depth together")
    sources = [(base, "SHADER"), (coverage, "VALUE")]
    if height is not None:
        depth = positive(depth, "Height span")
        sources.append((height, "VALUE"))
    # Blender can silently replace links at the socket limit. A single output
    # can supply both height and coverage, so count both uses in advance.
    for socket, kind in sources:
        if (
            not isinstance(socket, bpy.types.NodeSocket)
            or not socket.is_output
            or socket.id_data != tree
            or socket.type != kind
            or not socket.enabled
            or socket.is_unavailable
            or len(socket.links) + sources.count((socket, kind)) > socket.link_limit
        ):
            raise ValueError(f"Choose an available {kind} output in this material")
    try:
        rgb = tuple(unit(v, "Linear RGB") for v in color)
    except TypeError as exc:
        raise ValueError("Supply three linear RGB values") from exc
    if len(rgb) != 3:
        raise ValueError("Supply three linear RGB values")
    roughness = unit(roughness, "Roughness")
    metallic = unit(metallic, "Metallic")

    # Keep the original graph in place. Move only the output to make room.
    x, y = output.location
    parent = output.parent
    while parent:
        x, y = x + parent.location.x, y + parent.location.y
        parent = parent.parent
    mask = _node(material, "Clamp", "Dry coverage", x, y + 230)
    layer = _node(material, "BsdfPrincipled", "Dry surface", x, y - 180)
    mix = _node(material, "MixShader", "Base and dry surface", x + 300, y)
    layer.inputs["Base Color"].default_value = (*rgb, 1.0)
    layer.inputs["Roughness"].default_value = roughness
    layer.inputs["Metallic"].default_value = metallic
    if height is not None:
        bump = relief(material, layer, height, depth=depth)
        bump.location = x - 195, y - 660
    _wire(material, coverage, mask.inputs["Value"])
    _wire(material, mask.outputs[0], mix.inputs[0])
    _wire(material, base, mix.inputs[1])
    _wire(material, layer.outputs[0], mix.inputs[2])
    _wire(material, mix.outputs[0], surface)
    output.location.x += 520
    return layer


def wet_coat(
    material, shader, coverage, *, normal=None, roughness=0.085, darkening=0.28
):
    """Add a water film over a porous Principled surface. Return its clamped mask.

    Give the water its own normal. It can bridge small pits while following
    larger slopes. Leave normal unset for the mesh's smooth shading normal.
    """
    import bpy

    tree = _tree(material)
    if (
        not isinstance(shader, bpy.types.Node)
        or shader.id_data != tree
        or shader.type != "BSDF_PRINCIPLED"
    ):
        raise ValueError("Choose the material's Principled BSDF")
    sockets = shader.inputs
    if (
        any(
            sockets[k].is_linked
            for k in ("Coat Weight", "Coat Roughness", "Coat IOR", "Coat Normal")
        )
        or sockets["Coat Weight"].default_value
    ):
        raise ValueError("Choose a shader with an unused coat")
    sources = [(coverage, ("RGBA", "VALUE"))]
    if normal is not None:
        sources.append((normal, ("VECTOR",)))
    for output, allowed in sources:
        if (
            not isinstance(output, bpy.types.NodeSocket)
            or not output.is_output
            or output.id_data != tree
            or output.type not in allowed
        ):
            raise ValueError(
                "Use a scalar or color mask and an optional vector normal from this material"
            )
    unit(roughness, "Coat roughness")
    unit(darkening, "Darkening")
    amount = _node(material, "Clamp", "Water coverage", -590, 805)
    _wire(material, coverage, amount.inputs["Value"])
    factor = amount.outputs[0]
    base = sockets["Base Color"]
    if darkening:
        color = (
            base.links[0].from_socket if base.is_linked else tuple(base.default_value)
        )
        dye = _node(material, "MixRGB", "Absorption in damp pores", -90, 530)
        dye.blend_type = "MULTIPLY"
        _wire(material, factor, dye.inputs[0])
        _wire(material, color, dye.inputs[1])
        dye.inputs[2].default_value = (1 - darkening,) * 3 + (1.0,)
        _wire(material, dye.outputs[0], base)
    if normal is None:
        normal = _node(
            material, "NewGeometry", "Surface under water", -345, -734
        ).outputs["Normal"]
    _wire(material, normal, sockets["Coat Normal"])
    _wire(material, factor, sockets["Coat Weight"])
    sockets["Coat IOR"].default_value = 1.333
    sockets["Coat Roughness"].default_value = roughness
    return factor


def scan(name, *, depth=None, dry_roughness=0.58, wet=None, darkening=0.28, **maps):
    """Create an editable material. Wetness accepts a mask path with the same mapping."""
    import bpy

    if (maps.get("height") is None) != (depth is None):
        raise ValueError("Supply a height map and its peak-to-valley depth together")
    unit(dry_roughness, "Dry roughness")
    unit(darkening, "Wet darkening")
    if depth is not None:
        positive(depth, "Height span")
    mat, shader = _principled(name)
    try:
        data = channels(mat, wet=wet, **maps)
    except Exception:
        bpy.data.materials.remove(mat)
        raise
    _wire(mat, data["color"], shader.inputs["Base Color"])
    rough = data.get("roughness", dry_roughness)
    if wet is not None:
        wet_coat(mat, shader, data["wet"], darkening=darkening)
    _wire(mat, rough, shader.inputs["Roughness"])
    if "metallic" in data:
        _wire(mat, data["metallic"], shader.inputs["Metallic"])
    if depth is not None:
        relief(mat, shader, data["height"], depth=depth, normal=data.get("normal"))
    elif "normal" in data:
        _wire(mat, data["normal"], shader.inputs["Normal"])
    return mat


def water(name="Clear water", *, roughness=0.035, ior=1.333):
    """Material for a modeled water boundary. Place a separate bed below it."""
    if positive(ior, "IOR") <= 1:
        raise ValueError("Water IOR must exceed 1")
    unit(roughness, "Roughness")
    mat, shader = _principled(name)
    for socket, value in [
        ("Base Color", (1.0, 1.0, 1.0, 1.0)),
        ("Transmission Weight", 1.0),
        ("Metallic", 0.0),
        ("IOR", ior),
        ("Roughness", roughness),
    ]:
        shader.inputs[socket].default_value = value
    return mat


def shadow_caustics(light, caster, receiver):
    """Enable Cycles shadow caustics for an existing lamp, liquid mesh and bed.

    These are per-object and per-light-data flags, not exclusive light links.
    Leave shading, geometry, exposure and the scene's render engine untouched.
    """
    if getattr(light, "type", None) != "LIGHT":
        raise ValueError("Choose a light object")
    if caster == receiver or any(
        getattr(obj, "type", None) != "MESH" for obj in (caster, receiver)
    ):
        raise ValueError("Choose separate caster and receiver meshes")
    if light.data.users > 1 and not light.data.cycles.is_caustics_light:
        raise ValueError("Use single-user light data before enabling shadow caustics")
    if not any(face.use_smooth for face in caster.data.polygons):
        raise ValueError("Use smooth shading on the refracting surface")
    light.data.cycles.is_caustics_light = True
    caster.cycles.is_caustics_caster = True
    receiver.cycles.is_caustics_receiver = True


if __name__ == "__main__":
    print(__doc__)
