"""Build an editable Principled material from local maps in Blender 4+."""

from os import PathLike

if __package__:
    from . import daylight, surfaces
else:
    import daylight
    import surfaces


def _extra_maps(mat, base, color, emission, masks):
    """Share the base texture's projection and coordinates across all maps."""
    if emission is None and not masks:
        return {}
    # The image loader reads its color argument as sRGB and all masks as data.
    images = surfaces._images(color=emission or color, **masks)
    rgb = images.pop("color")
    if emission is not None:
        images["emission"] = rgb
    textures = {n.image: n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE"}
    vector = base.inputs["Vector"].links[0].from_socket
    y = min(n.location.y for n in textures.values())
    result = {}
    for key, image in images.items():
        if image not in textures:
            y -= 336
            node = surfaces._node(mat, "TexImage", key.title(), base.location.x, y)
            node.image = image
            node.projection = base.projection
            node.projection_blend = base.projection_blend
            surfaces._wire(mat, vector, node.inputs["Vector"])
            textures[image] = node
        result[key] = textures[image].outputs["Color"]
    return result


def material(
    name,
    *,
    color,
    uv=None,
    meters=None,
    roughness=None,
    metallic=None,
    orm=None,
    normal=None,
    normal_strength=1,
    height=None,
    depth=None,
    bump_strength=1,
    displacement_midlevel=None,
    emission=None,
    emission_strength=1,
    opacity=None,
    use_color_alpha=False,
    alpha_cutoff=None,
    transmission=0,
    ior=1.5,
):
    """Return a new, unassigned material. Supply a UV name or static box size in metres.

    Color and emission are sRGB files. Roughness, metallic, opacity and transmission
    accept grayscale files or values in [0, 1]. ORM replaces roughness and metallic.
    Give tangent +Y normals a UV map. Pair height with depth in metres.
    Set displacement_midlevel for Cycles displacement on a subdivided mesh.
    Set alpha_cutoff for a binary cutout from a mask or base color alpha.
    """
    import bpy

    if not isinstance(name, str) or not name.strip():
        raise ValueError("Give the material a name")
    if orm is not None and (roughness is not None or metallic is not None):
        raise ValueError("Choose ORM or separate roughness and metallic inputs")
    if not isinstance(use_color_alpha, bool):
        raise TypeError("Set use_color_alpha to True or False")
    if use_color_alpha and opacity is not None:
        raise ValueError("Choose base color alpha or separate opacity")
    if alpha_cutoff is not None:
        alpha_cutoff = surfaces.unit(alpha_cutoff, "Alpha cutoff")
        if alpha_cutoff == 1 or not (
            use_color_alpha or isinstance(opacity, (str, PathLike))
        ):
            raise ValueError("Use a cutoff below 1 with a mask file or color alpha")
    if (height is None) != (depth is None):
        raise ValueError("Supply both height and its peak-to-valley depth in metres")
    if depth is not None:
        depth = surfaces.positive(depth, "Height span")
    bump_strength = surfaces.unit(bump_strength, "Bump strength")
    if displacement_midlevel is not None:
        displacement_midlevel = surfaces.unit(displacement_midlevel, "Neutral height")
        if height is None or bump_strength != 1:
            raise ValueError(
                "Displacement needs a height map and depth without bump controls"
            )
    normal_strength = daylight._number(normal_strength, "Normal strength", low=0)
    emission_strength = daylight._number(emission_strength, "Emission strength", low=0)
    ior = daylight._number(ior, "IOR", low=1)
    settings = {
        "roughness": 0.5 if roughness is None else roughness,
        "metallic": 0 if metallic is None else metallic,
        "opacity": 1 if opacity is None else opacity,
        "transmission": transmission,
    }
    masks = {}
    for key, value in settings.items():
        if isinstance(value, (str, PathLike)):
            masks[key] = value
        else:
            settings[key] = surfaces.unit(value, key.title())
    paths = {
        "color": color,
        "normal": normal,
        "orm": orm,
        "height": height,
        "emission": emission,
    }
    for key, path in {**paths, **masks}.items():
        if key != "color" and path is None:
            continue
        if not isinstance(path, (str, PathLike)) or not str(path).strip():
            raise ValueError(f"Supply a local image path for {key}")

    existing = set(bpy.data.images)
    mat, shader = surfaces._principled(name)
    try:
        channels = surfaces.channels(
            mat,
            color=color,
            uv=uv,
            meters=meters,
            roughness=masks.pop("roughness", None),
            orm=orm,
            normal=normal,
            height=height,
        )
        base = channels["color"].node
        channels.update(_extra_maps(mat, base, color, emission, masks))
        if use_color_alpha:
            channels["opacity"] = base.outputs["Alpha"]
        if alpha_cutoff is not None:
            cut = surfaces._node(mat, "Math", "Alpha cutoff", -95, -180)
            cut.operation = "GREATER_THAN"
            surfaces._wire(mat, channels["opacity"], cut.inputs[0])
            cut.inputs[1].default_value = alpha_cutoff
            channels["opacity"] = cut.outputs[0]
        inputs = shader.inputs
        surfaces._wire(mat, channels["color"], inputs["Base Color"])
        for key, socket in (
            ("roughness", "Roughness"),
            ("metallic", "Metallic"),
            ("opacity", "Alpha"),
            ("transmission", "Transmission Weight"),
        ):
            surfaces._wire(mat, channels.get(key, settings[key]), inputs[socket])
        inputs["IOR"].default_value = ior
        if emission is not None:
            surfaces._wire(mat, channels["emission"], inputs["Emission Color"])
            inputs["Emission Strength"].default_value = emission_strength
        if normal is not None:
            channels["normal"].node.inputs["Strength"].default_value = normal_strength
            surfaces._wire(mat, channels["normal"], inputs["Normal"])
        if displacement_midlevel is not None:
            # Blender 4.0 stores this setting on the Cycles material extension.
            method = mat if hasattr(mat, "displacement_method") else mat.cycles
            method.displacement_method = "DISPLACEMENT"
            node = surfaces._node(mat, "Displacement", "World relief", 290, -650)
            node.space = "WORLD"
            node.inputs["Midlevel"].default_value = displacement_midlevel
            node.inputs["Scale"].default_value = depth / surfaces.positive(
                bpy.context.scene.unit_settings.scale_length, "Scene unit scale"
            )
            surfaces._wire(mat, channels["height"], node.inputs["Height"])
            output = mat.node_tree.get_output_node("ALL")
            surfaces._wire(
                mat, node.outputs["Displacement"], output.inputs["Displacement"]
            )
        elif height is not None:
            surfaces.relief(
                mat, shader, channels["height"], depth=depth, strength=bump_strength
            )
        if use_color_alpha or opacity is not None:
            if hasattr(mat, "surface_render_method"):
                mat.surface_render_method = "DITHERED"
            else:
                mat.blend_method = mat.shadow_method = "HASHED"
        return mat
    except Exception:
        # A later mask can fail after the first set of files has loaded.
        bpy.data.materials.remove(mat)
        for image in set(bpy.data.images) - existing:
            if not image.users:
                bpy.data.images.remove(image)
        raise


if __name__ == "__main__":
    print(__doc__)
