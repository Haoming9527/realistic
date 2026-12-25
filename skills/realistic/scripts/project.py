"""Create the working folders for one Blender or Three.js project."""

import argparse
import stat
from pathlib import Path

FOLDERS = ("source", "assets", "previews", "reviews", "deliverables")


def _check(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    # Reject redirected directories, including Windows junctions and dangling links.
    if stat.S_ISLNK(info.st_mode) or (
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    ):
        raise ValueError(f"Refusing a linked directory {path}")
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError(f"Expected a directory at {path}")


def create(path):
    """Add missing folders and return their paths in display order."""
    root = Path(path)
    if not str(path).strip() or root.absolute().name in ("", ".."):
        raise ValueError("Choose a project directory")
    folders = tuple(root / name for name in FOLDERS)
    # Catch conflicts before adding even the first missing folder.
    for folder in (root, *folders):
        _check(folder)
    root.mkdir(parents=True, exist_ok=True)
    _check(root)
    for folder in folders:
        folder.mkdir(exist_ok=True)
        _check(folder)
    return folders


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", metavar="project-directory")
    try:
        for folder in create(cli.parse_args().directory):
            print(f"{folder.name}/")
    except (OSError, ValueError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
