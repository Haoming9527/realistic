"""A metric window, a warm sun and a cool sky in Blender's scene-linear space."""

from math import cos, pi, radians, sin

import bpy
from mathutils import Vector

from . import ceramic, sprig


def collection(scene, name):
    result = bpy.data.collections.new(name)
    scene.collection.children.link(result)
    return result


def aim(obj, target):
    obj.rotation_euler = (
        (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    )


def turn_light(rig, elevation):
    """Change the angle of the sun while keeping the aperture fixed."""
    pitch = radians(elevation)
    yaw = radians(39.0)
    direction = Vector((sin(yaw) * cos(pitch), cos(yaw) * cos(pitch), -sin(pitch)))
    sun = bpy.data.lights.new("Afternoon sun", type="SUN")
    sun.energy = 6.1
    sun.color = (1.0, 0.658, 0.37)
    sun.angle = radians(0.72)
    ob = bpy.data.objects.new(sun.name, sun)
    rig.objects.link(ob)
    ob.location = -direction * 2.8
    aim(ob, (0, 0, 0))


def lens(scene, rig):
    data = bpy.data.cameras.new("Window light")
    data.lens = 71
    data.sensor_width = 36
    data.clip_start = 0.025
    camera = bpy.data.objects.new(data.name, data)
    rig.objects.link(camera)
    camera.location = (0.27, -1.435, 0.477)
    target = Vector((-0.032, 0, 0.201))
    aim(camera, target)
    data.dof.use_dof = True
    data.dof.aperture_fstop = 6.3
    data.dof.aperture_blades = 9
    axis = (target - camera.location).normalized()
    data.dof.focus_distance = axis.dot(Vector((-0.083, -0.043, 0.21)) - camera.location)
    scene.camera = camera


def solid(group, name, verts, faces, material, bevel=0.0):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(material)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    group.objects.link(ob)
    if bevel:
        if hasattr(mesh, "use_auto_smooth"):
            mesh.use_auto_smooth = True
        edge = ob.modifiers.new("Softened corners", "BEVEL")
        edge.width = bevel
        edge.segments = 4
        edge.harden_normals = True
        ob.modifiers.new("Face normals", "WEIGHTED_NORMAL")
    return ob


def block(group, name, low, high, material, edge=0.0):
    a, b, c = low
    x, y, z = high
    vertices = [(i, j, k) for k in (c, z) for i, j in [(a, b), (x, b), (x, y), (a, y)]]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7)] + [
        (n, (n + 1) % 4, (n + 1) % 4 + 4, n + 4) for n in range(4)
    ]
    return solid(group, name, vertices, faces, material, edge)


def opening(group, mat, center=-0.556, radius=0.298, spring=0.443):
    """Build the jambs and curved head of a real 96 mm deep opening."""
    start, end = -0.675, -0.579
    for y0, y1 in [(-2, center - radius), (center + radius, 1)]:
        block(group, "Jamb", (start, y0, -1), (end, y1, 2), mat, 0.0015)
    block(
        group,
        "Sill",
        (start, center - radius, -1),
        (end, center + radius, 0.015),
        mat,
        0.001,
    )
    arch, faces = [], []
    for i in range(97):
        t = i * pi / 96
        y, h = center - radius * cos(t), spring + radius * sin(t)
        arch.extend([(start, y, h), (end, y, h), (end, y, 2), (start, y, 2)])
        if i:
            for j in range(4):
                a, b = 4 * (i - 1) + j, 4 * (i - 1) + (j + 1) % 4
                faces.append((a, a + 4, b + 4, b))
    faces.extend([(0, 1, 2, 3), tuple(range(len(arch) - 1, len(arch) - 5, -1))])
    solid(group, "Arched head", arch, faces, mat)


def build(scene, elevation, include_subject):
    """Use the asset collection separately from the lighting and architecture."""
    scene.name = "Window light"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1
    rig = collection(scene, "01  |  Camera and sun")
    shell = collection(scene, "02  |  Plaster and stone")
    things = collection(scene, "03  |  Subject")
    lens(scene, rig)
    turn_light(rig, elevation)
    wall = ceramic.mineral("Lime wash")
    slab = ceramic.mineral("Travertine", stone=True)
    opening(shell, wall)
    block(shell, "Back wall", (-1, 0.236, -1), (1.3, 0.36, 2.1), wall)
    block(shell, "Return wall", (0.936, -2.3, -1), (1.1, 0.24, 2), wall)
    block(shell, "Ceiling", (-0.8, -2, 1.15), (1, 0.318, 1.23), wall)
    block(
        shell, "Stone ledge", (-0.577, -0.395, -0.053), (0.932, 0.235, 0), slab, 0.0028
    )
    block(shell, "Lower return", (-0.577, -0.365, -0.86), (0.932, 0.235, -0.053), wall)
    block(shell, "Floor", (-1, -2.3, -0.91), (1, 0.3, -0.86), slab)
    if include_subject:
        center = ceramic.vase(things, (-0.083, 0.0, 0.0))
        sprig.plant(things, center)
    scene.world = bpy.data.worlds.new("North sky")
    scene.world.use_nodes = True
    background = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
    background.inputs["Color"].default_value = (0.391, 0.636, 1, 1)
    background.inputs["Strength"].default_value = 0.58
    scene.render.engine = "CYCLES"
    cycles = scene.cycles
    cycles.samples = 192
    cycles.seed = 14
    cycles.max_bounces = 8
    cycles.diffuse_bounces = 5
    cycles.use_denoising = False
    cycles.adaptive_min_samples = 36
    cycles.adaptive_threshold = 0.012
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = 1800
    scene.render.resolution_y = 1200
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = "//window-light-"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.05
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
