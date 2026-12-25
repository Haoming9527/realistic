"""Export a static indirect diffuse lightmap from Cycles for a real-time mesh."""

import argparse
from contextlib import ExitStack
import json
import math
from pathlib import Path
import sys


def _check_uv(obj, name):
    mesh = obj.data
    layer = mesh.uv_layers.get(name)
    if not layer or not mesh.polygons:
        raise ValueError(f"{obj.name} needs a nonempty UV layer named {name!r}")
    for item in layer.data:
        if not all(0 <= x <= 1 for x in item.uv):
            raise ValueError("Unwrap all lightmap islands inside the unit square")
    # This catches collapsed islands and obvious stacking. Check for partial
    # overlaps in the UV editor before export, even when the area fits.
    area = 0
    for triangle in mesh.loop_triangles:
        a, b, c = (layer.data[i].uv for i in triangle.loops)
        size = abs((b - a).cross(c - a)) / 2
        if not size:
            raise ValueError("Collapsed lightmap UV triangle")
        area += size
    if area > 1.00001:
        raise ValueError("The lightmap UV islands overlap")
    return mesh.uv_layers.find(name)


def _restore_selection(context, selected, active):
    for obj in context.selected_objects:
        obj.select_set(False)
    for obj in selected:
        obj.select_set(True)
    context.view_layer.objects.active = active


def bake(receiver, destination, *, uv="Lightmap", resolution=512,
         samples=64, bounces=3, margin=8):
    """Bake one receiver with existing UVs and materials. Never save the scene."""
    import bpy

    path = Path(destination).expanduser().resolve()
    if path.suffix.lower() != ".exr":
        raise ValueError("Choose an .exr output for linear HDR values")
    if path.exists():
        raise FileExistsError(str(path))
    for name, value, lo, hi in (
        ("resolution", resolution, 4, 8192), ("samples", samples, 1, 65535),
        ("bounces", bounces, 1, 128), ("margin", margin, 0, 256)
    ):
        if type(value) is not int or not lo <= value <= hi:
            raise ValueError(f"{name} must be an integer from {lo} to {hi}")
    ctx = bpy.context
    scene = ctx.scene
    obj = ctx.view_layer.objects.get(receiver)
    if ctx.mode != "OBJECT" or not obj or obj.type != "MESH":
        raise ValueError("Choose a mesh in the active view layer in Object Mode")
    if obj.hide_render or obj.hide_select or not obj.visible_get():
        raise ValueError("The receiver must be visible, renderable and selectable")
    channel = _check_uv(obj, uv)
    mats = {slot.material for slot in obj.material_slots}
    if not mats or any(not mat or not mat.use_nodes or mat.library for mat in mats):
        raise ValueError("Assign a local node material to every receiver slot")

    path.parent.mkdir(parents=True, exist_ok=True)
    with ExitStack() as undo:
        def override(owner, key, value):
            undo.callback(setattr, owner, key, getattr(owner, key))
            setattr(owner, key, value)

        override(scene.render, "engine", "CYCLES")
        for key, value in (
            ("samples", samples), ("max_bounces", bounces),
            ("diffuse_bounces", bounces), ("use_denoising", False),
            ("use_adaptive_sampling", False),
        ):
            override(scene.cycles, key, value)
        undo.callback(_restore_selection, ctx, list(ctx.selected_objects),
                      ctx.view_layer.objects.active)
        for other in ctx.selected_objects:
            other.select_set(False)
        obj.select_set(True)
        ctx.view_layer.objects.active = obj

        image = bpy.data.images.new("Indirect diffuse", resolution, resolution,
                                    alpha=False, float_buffer=True, is_data=True)
        undo.callback(bpy.data.images.remove, image)
        for mat in mats:
            nodes = mat.node_tree.nodes
            undo.callback(setattr, nodes, "active", nodes.active)
            node = nodes.new("ShaderNodeTexImage")
            undo.callback(nodes.remove, node)
            node.image = image
            nodes.active = node
        result = bpy.ops.object.bake(
            type="DIFFUSE", pass_filter={"INDIRECT"}, uv_layer=uv,
            margin=margin, margin_type="EXTEND", use_clear=True,
            use_selected_to_active=False, target="IMAGE_TEXTURES",
            save_mode="INTERNAL",
        )
        if "FINISHED" not in result:
            raise RuntimeError(f"Cycles failed to bake {receiver!r}: {result}")
        image.file_format = "OPEN_EXR"
        image.filepath_raw = str(path)
        image.save()

    return dict(receiver=receiver, file=str(path), uv=uv, channel=channel,
                resolution=resolution, samples=samples, bounces=bounces,
                lightMapIntensity=math.pi)


def main(args):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receiver")
    parser.add_argument("destination")
    parser.add_argument("--uv", default="Lightmap")
    for name, value in (("resolution", 512), ("samples", 64),
                        ("bounces", 3), ("margin", 8)):
        parser.add_argument("--" + name, type=int, default=value)
    print(json.dumps(bake(**vars(parser.parse_args(args)))))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
