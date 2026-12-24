"""Build an editable Blender daylight study without rendering any pictures."""

import argparse
import sys
from pathlib import Path


def main(argv):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, required=True, help="A new .blend path")
    cli.add_argument(
        "--elevation",
        type=float,
        default=17,
        help="Height of the sun above the horizon in degrees, between 1 and 70",
    )
    cli.add_argument(
        "--empty",
        action="store_true",
        help="Keep the lighting, camera and architecture, leave the ledge empty",
    )
    args = cli.parse_args(argv)
    if not 1 <= args.elevation <= 70:
        cli.error("Use a sun elevation from 1 to 70 degrees.")
    path = args.output.expanduser().absolute()
    if path.suffix.lower() != ".blend" or path.exists() or path.is_symlink():
        cli.error("Choose a new .blend file.")
    if not path.parent.is_dir():
        cli.error("Create the output directory first.")
    try:
        import bpy
    except ImportError:
        cli.error("Run this script in Blender background mode.")
    if not bpy.app.background or bpy.data.filepath or bpy.app.version < (4, 0, 0):
        cli.error("Start Blender 4+ in background with --factory-startup and no file.")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from window_study import daylight

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    daylight.build(scene, args.elevation, not args.empty)
    bpy.context.view_layer.update()
    if path.exists() or path.is_symlink():
        cli.error("The output path was created during setup. Choose a new file.")
    if "FINISHED" not in bpy.ops.wm.save_as_mainfile(filepath=str(path)):
        raise RuntimeError(f"Blender could not save {path}")
    print(f"Saved {path} with {len(scene.objects)} objects.")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:])
