"""Optional external guided denoising for one Blender 4.x Cycles still.

Capture the three aligned EXRs during the existing render. The separate finish
command only reads saved passes. It never starts a render or saves a .blend.
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from array import array
from pathlib import Path

NAMES = ("beauty", "albedo", "normal")


def capture(scene, folder):
    """Add a File Output to a fresh, unwarped develop.setup() graph."""
    import bpy

    folder = Path(folder).expanduser().resolve()
    if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
        raise ValueError("Choose a fresh pass directory")
    if not (4, 0) <= bpy.app.version[:2] < (5, 0):
        raise ValueError("This pass exporter supports Blender 4.x")
    if (
        scene.render.engine != "CYCLES"
        or len(scene.view_layers) != 1
        or not scene.use_nodes
        or not scene.render.use_compositing
        or scene.cycles.use_denoising
        or scene.render.film_transparent
    ):
        raise ValueError("Use an opaque raw Cycles still with one compositor layer")
    tree = scene.node_tree
    allowed = {"R_LAYERS", "COMPOSITE", "GLARE", "MIX_RGB"}
    if any(n.type not in allowed for n in tree.nodes):
        raise ValueError("Use a fresh unwarped graph before lens or denoise effects")
    (source,) = [n for n in tree.nodes if n.type == "R_LAYERS"]
    (output,) = [n for n in tree.nodes if n.type == "COMPOSITE"]
    layer = scene.view_layers[0]
    if (
        source.scene != scene
        or source.layer != layer.name
        or not layer.use
        or not output.inputs[0].is_linked
    ):
        raise ValueError("Link the current view layer to the composite output")
    old = layer.cycles.denoising_store_passes
    node = None
    try:
        layer.cycles.denoising_store_passes = True
        source.layer = layer.name
        sockets = (
            output.inputs[0].links[0].from_socket,
            source.outputs["Denoising Albedo"],
            source.outputs["Denoising Normal"],
        )
        if not all(pin.enabled for pin in sockets):
            raise ValueError("Missing Cycles guide passes")
        node = tree.nodes.new("CompositorNodeOutputFile")
        node.base_path = str(folder)
        node.location = (output.location.x, output.location.y - 320)
        node.format.file_format = "OPEN_EXR"
        node.format.color_depth = "32"
        node.format.color_mode = "RGB"
        node.file_slots.clear()
        for key, pin in zip(NAMES, sockets):
            node.file_slots.new(key)
            tree.links.new(pin, node.inputs[-1])
        return node
    except Exception:
        if node:
            tree.nodes.remove(node)
        layer.cycles.denoising_store_passes = old
        source.layer = layer.name
        raise


def _load(path, images, size):
    import bpy

    if path.suffix.lower() != ".exr" or not path.is_file():
        raise ValueError(f"Missing EXR pass: {path}")
    image = bpy.data.images.load(str(path), check_existing=False)
    images.append(image)
    w, h = image.size
    if (
        image.type != "IMAGE"
        or not image.is_float
        or min(w, h) <= 0
        or w * h > 64_000_000
        or (size and (w, h) != size)
    ):
        raise ValueError("Use three aligned single-layer floating-point EXRs")
    return image


def _worker_environment(library_dir):
    """Set the dynamic loader path only for the external denoiser."""
    environment = os.environ.copy()
    if library_dir is None:
        return environment
    libraries = Path(library_dir).expanduser().resolve(strict=True)
    if not libraries.is_dir() or os.pathsep in str(libraries):
        raise ValueError("Choose a single trusted library directory")
    if sys.platform == "win32":
        # Windows uses PATH for DLLs too, so retain its executable search path.
        previous = environment.get("PATH")
        environment["PATH"] = str(libraries) + (
            os.pathsep + previous if previous else ""
        )
    elif sys.platform == "darwin":
        environment["DYLD_LIBRARY_PATH"] = str(libraries)
    else:
        environment["LD_LIBRARY_PATH"] = str(libraries)
    return environment


def finish(scene, passes, worker, output, *, threads=1, library_dir=None, depth=16):
    """Apply one display transform to the HDR result, preserving source files."""
    import bpy

    output = Path(output).absolute()
    worker = Path(worker).resolve(strict=True)
    if output.suffix.lower() != ".png" or output.exists() or output.is_symlink():
        raise ValueError("Choose a new PNG output path")
    if depth not in (8, 16) or not 1 <= threads <= 1024:
        raise ValueError("Choose 8 or 16 bits and a positive thread budget")
    files = [Path(p).resolve(strict=True) for p in passes]
    if len(set(files)) != 3 or len(files) != 3:
        raise ValueError("Supply separate beauty, albedo and normal EXRs")
    settings = scene.render.image_settings
    if settings.color_management != "FOLLOW_SCENE":
        raise ValueError("Use output color management following the scene")
    environment = _worker_environment(library_dir)
    images = []
    old = (settings.file_format, settings.color_mode, settings.color_depth)
    try:
        size = None
        with tempfile.TemporaryFile() as data, tempfile.TemporaryFile() as result:
            for path in files:
                image = _load(path, images, size)
                size = tuple(image.size)
                count = size[0] * size[1] * 4
                pixels = array("f", [0]) * count
                image.pixels.foreach_get(pixels)
                pixels.tofile(data)
                del pixels
                if len(images) > 1:
                    bpy.data.images.remove(images.pop())
            data.seek(0)
            subprocess.run(
                [str(worker), str(size[0]), str(size[1]), str(threads)],
                stdin=data,
                stdout=result,
                env=environment,
                check=True,
            )
            if result.tell() != count * 4:
                raise ValueError("The worker returned an incomplete image")
            result.seek(0)
            pixels = array("f")
            pixels.fromfile(result, count)
        images[0].pixels.foreach_set(pixels)
        images[0].update()
        settings.file_format = "PNG"
        settings.color_mode = "RGB"
        settings.color_depth = str(depth)
        with tempfile.TemporaryDirectory(dir=output.parent) as temp:
            png = Path(temp) / "finished.png"
            images[0].save_render(str(png), scene=scene)
            with png.open("rb") as source, output.open("xb") as target:
                shutil.copyfileobj(source, target)
    finally:
        settings.file_format, settings.color_mode, settings.color_depth = old
        for image in images:
            bpy.data.images.remove(image)


def main():
    import bpy

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--worker", type=Path, required=True)
    cli.add_argument(
        "--library-dir",
        type=Path,
        help="Trusted OIDN runtime directory (typically bin on Windows, lib on macOS/Linux)",
    )
    cli.add_argument("--threads", type=int, default=1)
    cli.add_argument("--depth", type=int, default=16, choices=(8, 16))
    for name in NAMES:
        cli.add_argument(name, type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    finish(
        bpy.context.scene,
        [args.beauty, args.albedo, args.normal],
        args.worker,
        args.output,
        threads=args.threads,
        library_dir=args.library_dir,
        depth=args.depth,
    )


if __name__ == "__main__":
    main()
