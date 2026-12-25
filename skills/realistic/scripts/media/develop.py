"""Build an editable still compositor in a fresh Blender scene. No render or save."""

import sys
import warnings


def _tree(scene):
    import bpy

    if hasattr(scene, "compositing_node_group"):
        tree = bpy.data.node_groups.new("Still", "CompositorNodeTree")
        scene.compositing_node_group = tree
        tree.interface.new_socket(
            name="Image", in_out="OUTPUT", socket_type="NodeSocketColor"
        )
        return (
            tree,
            tree.nodes.new("CompositorNodeRLayers"),
            tree.nodes.new("NodeGroupOutput"),
        )

    # Only enabling a previously absent tree creates Blender 4's default pair.
    scene.use_nodes = True
    tree = scene.node_tree
    nodes = {node.bl_idname: node for node in tree.nodes}
    return tree, nodes["CompositorNodeRLayers"], nodes["CompositorNodeComposite"]


def _guided(tree, source, layer):
    import bpy

    oidn = getattr(sys.modules.get("_cycles"), "with_openimagedenoise", None)
    passes = getattr(layer, "cycles", None)
    if (
        oidn is not True
        or not hasattr(passes, "denoising_store_passes")
        or not hasattr(bpy.types, "CompositorNodeDenoise")
    ):
        return None

    previous = passes.denoising_store_passes
    passes.denoising_store_passes = True
    # Refresh pass sockets even when this isn't the UI's active scene.
    source.layer = layer.name
    guides = ("Denoising Normal", "Denoising Albedo")
    if not all(source.outputs.get(k) and source.outputs[k].enabled for k in guides):
        passes.denoising_store_passes = previous
        return None
    node = tree.nodes.new("CompositorNodeDenoise")
    if "HDR" in node.inputs:
        node.inputs["HDR"].default_value = True
    elif hasattr(node, "use_hdr"):
        node.use_hdr = True
    for name in ("Image", "Normal", "Albedo"):
        key = name if name == "Image" else "Denoising " + name
        tree.links.new(source.outputs[key], node.inputs[name])
    return node


def _bloom(tree, source, threshold, strength):
    glare = tree.nodes.new("CompositorNodeGlare")
    glare.location = (source.location.x + 270, 0)
    tree.links.new(source.outputs["Image"], glare.inputs["Image"])
    if "Type" in glare.inputs:
        glare.inputs["Type"].default_value = "Fog Glow"
    else:
        glare.glare_type = "FOG_GLOW"
    if "Strength" in glare.inputs:
        glare.inputs["Threshold"].default_value = threshold
        glare.inputs["Strength"].default_value = strength
        return glare

    # Older Glare has no independent intensity. Add only its isolated glow,
    # keeping the original image at full weight, including values above one.
    glare.threshold = threshold
    glare.mix = 1
    glare.location.y = -260
    add = tree.nodes.new("CompositorNodeMixRGB")
    add.location = (glare.location.x + 270, 0)
    add.blend_type = "ADD"
    add.use_clamp = False
    add.inputs[0].default_value = strength
    tree.links.new(source.outputs["Image"], add.inputs[1])
    tree.links.new(glare.outputs["Image"], add.inputs[2])
    return add


def setup(
    scene, *, threshold=1.0, strength=0.0, distortion=0.0, dispersion=0.0, denoise=False
):
    """Use once on a new, unlocked, single-layer AgX scene.

    Try setup(scene, threshold=1.5, strength=0.04, denoise=True).
    Strength adds fog glow above a scene-linear threshold. Distortion and
    dispersion use Blender's Lens Distortion units. Start near zero and
    check framing and color fringes at the corners. Zero strength omits
    bloom. Zero distortion and dispersion omit the lens stage.

    This takes over final Cycles denoising. Returns "oidn" for a guided
    compositor pass or "raw" for unfiltered input. AgX stays at display.
    Camera, exposure, look, samples and output settings are unchanged.
    """
    for name, value, low, high in (
        ("threshold", threshold, 0, 1000),
        ("strength", strength, 0, 1),
        ("distortion", distortion, -1, 1),
        ("dispersion", dispersion, 0, 1),
    ):
        if type(value) not in (int, float) or not low <= value <= high:
            raise ValueError(f"{name} must be in [{low}, {high}]")
    if type(denoise) is not bool:
        raise ValueError("denoise must be True or False")
    if (
        scene.library
        or scene.override_library
        or not getattr(scene, "is_editable", True)
    ):
        raise ValueError("Use a new editable local scene")
    if not scene.render.use_compositing:
        raise ValueError("Compositing is disabled")
    if not hasattr(scene, "compositing_node_group") and not hasattr(scene, "node_tree"):
        raise ValueError("No supported Blender compositor found")
    if any(
        getattr(scene, key, None) is not None
        for key in ("node_tree", "compositing_node_group")
    ):
        raise ValueError("Preserving existing compositor. Edit it directly")
    if (
        scene.view_settings.view_transform != "AgX"
        or scene.render.image_settings.color_management != "FOLLOW_SCENE"
    ):
        raise ValueError(
            "Use an AgX scene with output color management following the scene"
        )
    if len(scene.view_layers) != 1:
        raise ValueError("Supply one view layer")
    layer = scene.view_layers[0]
    if not layer.use or not layer.use_pass_combined:
        raise ValueError("Use an enabled layer with the Combined pass")
    cycles = scene.render.engine == "CYCLES"
    if cycles:
        scene.cycles.use_denoising = False
    tree, source, output = _tree(scene)
    # Blender can initialize Render Layers to the current context's scene.
    source.scene = scene
    source.layer = layer.name
    source.location = (0, 0)
    clean = _guided(tree, source, layer) if cycles and denoise else None
    if clean:
        clean.location = (270, 0)
        source = clean
    if strength:
        source = _bloom(tree, source, threshold, strength)
    if distortion or dispersion:
        lens = tree.nodes.new("CompositorNodeLensdist")
        lens.location = (source.location.x + 270, 0)
        lens.inputs["Distortion"].default_value = distortion
        lens.inputs["Dispersion"].default_value = dispersion
        if "Fit" in lens.inputs:
            lens.inputs["Fit"].default_value = True
        else:
            lens.use_fit = True
        tree.links.new(source.outputs["Image"], lens.inputs["Image"])
        source = lens
    output.location = (source.location.x + 270, 0)
    tree.links.new(source.outputs["Image"], output.inputs["Image"])
    if denoise and not clean:
        warnings.warn(
            "Guided Cycles OIDN unavailable. Keeping raw detail and noise. "
            "Increase samples if the budget allows.",
            stacklevel=2,
        )
    return "oidn" if clean else "raw"
