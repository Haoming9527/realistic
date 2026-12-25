"""Inspect Blender's Python and active scene without rendering or editing them."""

import argparse
import json
import sys
from importlib.util import find_spec


def _found(name):
    try:
        return find_spec(name) is not None
    except (ImportError, ValueError, OSError, AttributeError):
        return None


def _inputs(data):
    # Read a real shader. Creating even a temporary material can dirty a project.
    for material in data.materials:
        if not material.node_tree:
            continue
        for node in material.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                return {socket.name: socket.type for socket in node.inputs}
    return None


def inspect(bpy, sockets=False):
    scene = bpy.context.scene
    view = scene.view_settings
    build = getattr(bpy.app, "build_options", None)
    cycles = getattr(scene, "cycles", None)
    # Reading cycles.denoiser can enumerate GPU devices on some builds.
    oidn = getattr(sys.modules.get("_cycles"), "with_openimagedenoise", None)
    enabled = getattr(cycles, "use_denoising", None)
    modules = {name: _found(name) for name in ("numpy", "PIL")}
    steps = []
    result = {
        "blender": bpy.app.version_string,
        "python": sys.version.split()[0],
        "engine": scene.render.engine,
        "view_transform": view.view_transform,
        "look": getattr(view, "look", None),
        "modules_found": modules,
        "cycles": {
            "built": getattr(build, "cycles", None),
            "device_setting": getattr(cycles, "device", None),
            "device_tested": False,
            "denoising_enabled": enabled,
            "openimagedenoise_built": oidn if isinstance(oidn, bool) else None,
        },
    }
    if modules["numpy"] is False:
        steps.append("Use mathutils for vectors and matrices, or array for pixel data.")
    if enabled and oidn is False:
        if not bpy.data.filepath:
            steps.append(
                "For a new Cycles scene without another verified denoiser, "
                "set scene.cycles.use_denoising = False."
            )
        elif scene.render.engine == "CYCLES":
            steps.append("Verify the project's denoiser in a compatible Blender build.")
    if sockets:
        result["principled_inputs"] = _inputs(bpy.data)
        if not result["principled_inputs"]:
            steps.append(
                "No Principled shader found in materials. Try factory startup."
            )
    result["next_steps"] = steps
    return result


def main():
    cli = argparse.ArgumentParser(prog="preflight.py", description=__doc__)
    cli.add_argument(
        "--sockets",
        action="store_true",
        help="List Principled BSDF input names and types",
    )
    argv = [] if "bpy" in sys.modules else sys.argv[1:]
    if "--" in sys.argv:
        argv = sys.argv[sys.argv.index("--") + 1 :]
    args = cli.parse_args(argv)
    try:
        import bpy
    except ImportError:
        cli.error("Run blender -b --factory-startup -P scripts/preflight.py --")
    print(json.dumps(inspect(bpy, args.sockets), indent=2))


if __name__ == "__main__":
    main()
