"""Editable volume and surface scattering in Blender 4+ Cycles, in world units."""

from math import log

if __package__:
    from . import daylight
else:
    import daylight


def haze(name, *, distance, transmittance, anisotropy=0):
    """Create a neutral volume material for a bounded region of air.

    Transmittance is the fraction of direct light left after crossing the given
    distance. Light redirected toward the camera contributes separately.
    """
    import bpy

    length = daylight._number(distance, "path length", 0)
    fraction = daylight._number(transmittance, "direct transmittance", 0, 1)
    g = daylight._number(anisotropy, "anisotropy", -1, 1)
    if not length or not 0 < fraction < 1 or abs(g) == 1:
        raise ValueError(
            "Use distance > 0, 0 < transmittance < 1 and -1 < anisotropy < 1"
        )
    density = daylight._number(-log(fraction) / length, "scattering density", 0)

    material = bpy.data.materials.new(name)
    if not material.use_nodes:
        material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    output = tree.nodes.new("ShaderNodeOutputMaterial")
    scatter = tree.nodes.new("ShaderNodeVolumeScatter")
    scatter.location = (-300, -30)
    scatter.inputs["Color"].default_value = (1, 1, 1, 1)
    scatter.inputs["Density"].default_value = density
    scatter.inputs["Anisotropy"].default_value = g
    tree.links.new(scatter.outputs["Volume"], output.inputs["Volume"])
    return material


def subsurface(shader, *, radii, weight=1):
    """Set RGB scattering distances on a chosen Principled BSDF, preserving maps."""
    if getattr(shader, "type", None) != "BSDF_PRINCIPLED":
        raise ValueError("Choose a Principled BSDF node")
    weight = daylight._number(weight, "subsurface weight", 0, 1)
    distances = daylight._coords(radii, "RGB scattering distances", low=0)
    if not min(distances):
        raise ValueError("Supply three positive scattering distances")
    scale = max(distances)
    settings = {
        "Subsurface Weight": weight,
        "Subsurface Scale": scale,
        "Subsurface Radius": tuple(d / scale for d in distances),
    }
    for name in settings:
        socket = shader.inputs.get(name)
        if socket is None or socket.is_linked:
            raise ValueError(
                f"Expected an unlinked {name} input on the selected shader"
            )
    for name, value in settings.items():
        shader.inputs[name].default_value = value
