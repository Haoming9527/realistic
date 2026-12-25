"""Add individual Cycles fixtures or a local panorama to a Blender 4+ scene."""

from math import isfinite, radians
from pathlib import Path

if __package__:
    from . import daylight
else:
    import daylight


def _file(path, *extensions):
    import bpy

    path = Path(bpy.path.abspath(str(path))).expanduser().resolve()
    if not path.is_file() or path.suffix.lower() not in extensions:
        raise ValueError(f"Supply a local {' or '.join(extensions)} file")
    return path


def hdri(scene, path, *, rotation_deg=0, strength=1, allow_existing=False):
    """Turn the panorama about world +Z. Preserve existing lights and exposure."""
    import bpy

    previous = scene.world
    if previous and allow_existing is not True:
        raise ValueError("Keep the active world or explicitly set allow_existing=True")
    angle = daylight._number(rotation_deg, "panorama rotation")
    strength = daylight._number(strength, "background strength", 0)
    path = _file(path, ".hdr", ".exr")
    try:
        image = bpy.data.images.load(str(path), check_existing=False)
    except RuntimeError as exc:
        raise ValueError(f"Could not read panorama {path.name}") from exc
    if not image.is_float or not all(image.size):
        bpy.data.images.remove(image)
        raise ValueError("Supply a readable floating-point equirectangular panorama")

    world = bpy.data.worlds.new(path.stem)
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    bg = next(n for n in nodes if n.type == "BACKGROUND")
    bg.inputs["Strength"].default_value = strength
    env = nodes.new("ShaderNodeTexEnvironment")
    env.image = image
    env.projection = "EQUIRECTANGULAR"
    mapping = nodes.new("ShaderNodeMapping")
    mapping.vector_type = "VECTOR"
    # Rotate lookup rays opposite to the desired motion of the environment.
    mapping.inputs["Rotation"].default_value.z = -radians(angle)
    coords = nodes.new("ShaderNodeTexCoord")
    for i, node in enumerate((env, mapping, coords), 1):
        node.location = (bg.location.x - i * 300, bg.location.y)
    links.new(coords.outputs["Generated"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], env.inputs["Vector"])
    links.new(env.outputs["Color"], bg.inputs["Color"])
    scene.world = world
    if previous and previous.library is None and previous.users == 0:
        previous.use_fake_user = True
    return world


def _light(
    scene, name, kind, origin, target, energy, rgb, roll_deg=0, ies=None, **props
):
    import bpy
    from mathutils import Euler, Vector

    origin = Vector(daylight._coords(origin, "light position"))
    direction = Vector((0, 0, -1))
    if kind != "POINT" or target is not None:
        direction = Vector(daylight._coords(target, "light target")) - origin
    if not isfinite(direction.length) or direction.length < 1e-8:
        raise ValueError("Aim the emitter at a separate point")
    rotation = Euler(daylight._aim(direction)).to_quaternion()
    roll = radians(daylight._number(roll_deg, "roll in degrees"))
    rotation = rotation @ Euler((0, 0, roll)).to_quaternion()
    rgb = daylight._coords(rgb, "linear RGB", low=0)
    power = daylight._number(energy, "light power or Sun strength", 0)
    if ies is not None:
        path = _file(ies, ".ies")
        profile = path.read_text(encoding="utf-8-sig")
        if "TILT=NONE" not in profile.splitlines():
            raise ValueError("Use an IES profile with TILT=NONE")

    data = bpy.data.lights.new(name, kind)
    data.energy, data.color = power, rgb
    for key, value in props.items():
        setattr(data, key, value)
    if ies is not None:
        data.use_nodes = True
        tree = data.node_tree
        emit = next(n for n in tree.nodes if n.type == "EMISSION")
        texture = tree.nodes.new("ShaderNodeTexIES")
        texture.location = (emit.location.x - 280, emit.location.y)
        texture.mode = "INTERNAL"
        texture.ies = bpy.data.texts.new(path.name)
        texture.ies.write(profile)
        tree.links.new(texture.outputs["Fac"], emit.inputs["Strength"])

    obj = bpy.data.objects.new(name, data)
    obj.location = origin
    obj.rotation_euler = rotation.to_euler()
    scene.collection.objects.link(obj)
    return obj


def point(
    scene,
    name,
    origin,
    *,
    watts,
    radius=0,
    rgb=(1, 1, 1),
    ies=None,
    target=None,
    roll_deg=0,
):
    """An omnidirectional source, or an aimed fixture with an embedded IES profile."""
    if ies is not None and target is None:
        raise ValueError("Supply a target for the IES profile")
    return _light(
        scene,
        name,
        "POINT",
        origin,
        target,
        watts,
        rgb,
        roll_deg,
        ies,
        shadow_soft_size=daylight._number(radius, "radius", 0),
    )


def spot(
    scene,
    name,
    origin,
    target,
    *,
    watts,
    beam_deg=45,
    blend=0.15,
    radius=0,
    rgb=(1, 1, 1),
    ies=None,
    roll_deg=0,
):
    """A cone with independent edge blend and source radius. It clips any IES."""
    return _light(
        scene,
        name,
        "SPOT",
        origin,
        target,
        watts,
        rgb,
        roll_deg,
        ies,
        spot_size=radians(daylight._number(beam_deg, "full cone", 1, 180)),
        spot_blend=daylight._number(blend, "edge blend", 0, 1),
        shadow_soft_size=daylight._number(radius, "radius", 0),
    )


def area(
    scene,
    name,
    origin,
    target,
    *,
    watts,
    size,
    shape="RECTANGLE",
    spread_deg=180,
    roll_deg=0,
    rgb=(1, 1, 1),
):
    """Give full width and height in Blender units, or one size for a square or disk."""
    if shape in ("RECTANGLE", "ELLIPSE"):
        width, height = daylight._coords(size, "width and height", n=2, low=0)
    elif shape in ("SQUARE", "DISK"):
        width = height = daylight._number(size, "side or diameter", 0)
    else:
        raise ValueError("Choose RECTANGLE, ELLIPSE, SQUARE or DISK")
    if not width or not height:
        raise ValueError("Give positive emitter dimensions")
    return _light(
        scene,
        name,
        "AREA",
        origin,
        target,
        watts,
        rgb,
        roll_deg,
        shape=shape,
        size=width,
        size_y=height,
        spread=radians(daylight._number(spread_deg, "full spread", 0, 180)),
    )


def sun(
    scene,
    name,
    origin,
    target,
    *,
    strength,
    diameter_deg=daylight.SUN_DEGREES,
    rgb=(1, 1, 1),
):
    """Add only a Sun. The line from origin to target sets the incoming direction."""
    return _light(
        scene,
        name,
        "SUN",
        origin,
        target,
        strength,
        rgb,
        angle=radians(daylight._number(diameter_deg, "angular diameter", 0, 180)),
    )
