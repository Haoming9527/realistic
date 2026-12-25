"""Optional camera, Sun and sky for new Blender 4+ Cycles shots.

Each call is independent. Skip the corresponding call for locked settings.
Set the output shape first and update the view layer before measuring the shot.
"""

from math import asin, atan2, cos, degrees, hypot, isfinite, radians
from struct import pack, unpack

# Apparent diameter at 1 AU, using the nominal solar radius in km.
SUN_DEGREES = degrees(2 * asin(695700 / 149597870.7))


def _number(value, label, low=-float("inf"), high=float("inf")):
    # Check what Blender's single-precision properties will actually store.
    try:
        if type(value) in (int, float) and low <= value <= high:
            stored = unpack("f", pack("f", float(value)))[0]
            if isfinite(stored) and (stored or not value):
                return stored
    except OverflowError:
        pass
    raise ValueError(f"Check {label} and its units. Expected a finite value in range")


def _coords(values, label, n=3, low=-float("inf"), high=float("inf")):
    try:
        values = tuple(values)
    except TypeError as exc:
        raise ValueError(f"Supply {n} values for {label}") from exc
    if len(values) != n:
        raise ValueError(f"Supply {n} values for {label}")
    return tuple(_number(v, label, low, high) for v in values)


def _aim(ray):
    """Point local -Z along ray, keeping local X horizontal even near the poles."""
    x, y, z = ray
    horizontal = hypot(x, y)
    return atan2(horizontal, -z), 0, atan2(-x, y) if horizontal else 0


def camera(
    scene,
    *,
    eye,
    subject,
    lens_mm=50,
    sensor_mm=36,
    uv=(0.5, 0.5),
    level=False,
    f_stop=None,
    clip=(0.01, 1000),
    allow_existing=False,
):
    """Activate a new perspective camera with subject at full-frame top-left UV.

    Eye, subject and near/far clip use world Blender units. Horizontal sensor
    width and focal length use mm. Level keeps verticals upright by shifting
    the lens. Otherwise aim at the subject before shifting. Supply an f-number
    to enable depth of field. An existing camera stays linked on opt-in.
    """
    import bpy
    from mathutils import Vector

    if scene.camera is not None and allow_existing is not True:
        raise ValueError("Keep the active camera or explicitly set allow_existing=True")
    if scene.render.use_border:
        raise ValueError("Choose an uncropped frame before placing a new camera")
    if level is not True and level is not False:
        raise ValueError("Choose level=True or level=False")
    eye = Vector(_coords(eye, "eye"))
    delta = Vector(_coords(subject, "subject")) - eye
    u, v = _coords(uv, "top-left UV", 2, 0, 1)
    near, far = _coords(clip, "clip distances", 2, 1e-6)
    lens = _number(lens_mm, "focal length in mm", 1)
    sensor = _number(sensor_mm, "sensor width in mm", 1)
    if f_stop is not None:
        f_stop = _number(f_stop, "positive f-number", 0)
        if not f_stop:
            raise ValueError("Supply a positive f-number or omit f_stop")

    forward = delta.copy()
    if level:
        forward.z = 0
    depth = forward.length
    if not near < depth < far:
        raise ValueError(
            "Place the subject between the clip planes along the view axis"
        )
    render = scene.render
    aspect = (render.resolution_y * render.pixel_aspect_y) / (
        render.resolution_x * render.pixel_aspect_x
    )
    # With horizontal fit BOTH shifts are in frame widths. Positive Y shift
    # raises the frame, moving the subject down in top-left coordinates.
    height = delta.z if level else 0
    shift_y = _number(height / depth * lens / sensor + (v - 0.5) * aspect, "shift")

    data = bpy.data.cameras.new("Perspective")
    data.sensor_fit = "HORIZONTAL"
    data.sensor_width, data.lens = sensor, lens
    data.clip_start, data.clip_end = near, far
    data.shift_x, data.shift_y = 0.5 - u, shift_y
    data.dof.focus_distance = depth
    data.dof.use_dof = f_stop is not None
    if f_stop is not None:
        data.dof.aperture_fstop = f_stop
    obj = bpy.data.objects.new(data.name, data)
    obj.location = eye
    obj.rotation_euler = _aim(forward)
    scene.collection.objects.link(obj)
    scene.camera = obj
    return obj


def _gradient(sun, sky_rgb, halo_rgb, halo_deg, strength):
    import bpy

    world = bpy.data.worlds.new("Daylight")
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    bg = next(node for node in nodes if node.type == "BACKGROUND")
    bg.inputs["Strength"].default_value = strength

    # In Cycles the world's Geometry Position is the outward unit ray.
    ray = nodes.new("ShaderNodeNewGeometry")
    ray.location = (-960, 440)
    axis = nodes.new("ShaderNodeVectorMath")
    axis.location = (-960, 40)
    axis.operation = "NORMALIZE"
    axis.label = "Sun direction"
    # Follow the Sun's local +Z in world space with data-only drivers.
    for i in range(3):
        driver = axis.inputs[0].driver_add("default_value", i).driver
        driver.type = "AVERAGE"
        target = driver.variables.new().targets[0]
        target.id = sun
        target.data_path = f"matrix_world[2][{i}]"

    dot = nodes.new("ShaderNodeVectorMath")
    dot.location = (-710, 340)
    dot.operation = "DOT_PRODUCT"
    links.new(ray.outputs["Position"], dot.inputs[0])
    links.new(axis.outputs[0], dot.inputs[1])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (-420, 340)
    ramp.color_ramp.interpolation = "EASE"
    base, peak = ramp.color_ramp.elements
    base.position = cos(radians(halo_deg))
    base.color, peak.color = (*sky_rgb, 1), (*halo_rgb, 1)
    links.new(dot.outputs["Value"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bg.inputs["Color"])
    return world


def sky(
    scene,
    *,
    toward_sun,
    sun_strength=3,
    sky_strength=0.4,
    sun_rgb=(1, 1, 1),
    sky_rgb=(1, 1, 1),
    halo_rgb=(2, 2, 2),
    diameter_deg=SUN_DEGREES,
    halo_deg=45,
    allow_existing=False,
):
    """Return a new Sun and active world. Rotate the Sun to move the halo.

    Give a world vector toward the source, direct strength in Blender Sun
    units, background strength as a multiplier, and nonnegative linear RGB.
    Diameter controls shadows. Halo radius controls the soft sky gradient.
    Both angles use degrees. Opting into an existing setup switches worlds
    and leaves all existing lights in place, so their contributions add.
    An otherwise unused local world gets a fake user to keep it on save.
    """
    import bpy
    from mathutils import Vector

    if allow_existing is not True and (
        scene.world is not None or any(o.type == "LIGHT" for o in scene.objects)
    ):
        raise ValueError("Keep existing lighting or explicitly set allow_existing=True")
    direction = Vector(_coords(toward_sun, "direction toward the Sun"))
    if not isfinite(direction.length) or direction.length < 1e-8:
        raise ValueError("Supply a finite, nonzero direction toward the Sun")
    direct = _number(sun_strength, "Sun strength", 0)
    ambient = _number(sky_strength, "sky strength", 0)
    sun_rgb = _coords(sun_rgb, "Sun RGB", low=0)
    sky_rgb = _coords(sky_rgb, "sky RGB", low=0)
    halo_rgb = _coords(halo_rgb, "halo RGB", low=0)
    diameter = _number(diameter_deg, "Sun diameter in degrees", 0, 180)
    halo = _number(halo_deg, "halo radius in degrees", 0.1, 90)

    data = bpy.data.lights.new("Sun", "SUN")
    data.angle = radians(diameter)
    data.energy, data.color = direct, sun_rgb
    sun = bpy.data.objects.new(data.name, data)
    sun.rotation_euler = _aim(-direction)
    world = _gradient(sun, sky_rgb, halo_rgb, halo, ambient)
    scene.collection.objects.link(sun)
    previous = scene.world
    scene.world = world
    if previous and previous.library is None and previous.users == 0:
        previous.use_fake_user = True
    return sun, world


def agx(scene, *, exposure=0):
    """Opt into AgX and set exposure in stops, independently of the rig."""
    exposure = _number(exposure, "exposure in stops", -32, 32)
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = exposure
