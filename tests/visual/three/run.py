"""Run from the checkout via uv run --with playwright --with pillow tests/visual/three/run.py."""

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SCRIPTS = ROOT / "skills/realistic/scripts"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / ".work/quality/three")
    parser.add_argument(
        "--gpu", choices=("auto", "require", "software"), default="auto"
    )
    parser.add_argument(
        "--baseline",
        type=Path,
        help="Compare each view to the matching variant of an earlier capture",
    )
    parser.add_argument(
        "--max-change",
        type=float,
        help="Fail if any normalized mean RGB difference exceeds this value",
    )
    args = parser.parse_args()
    if args.max_change is not None and (
        not args.baseline or not 0 <= args.max_change <= 1
    ):
        parser.error("Use --max-change in [0,1] with --baseline")

    with tempfile.TemporaryDirectory() as folder:
        stage = Path(folder)
        for file in ("index.html", "scenes.mjs"):
            shutil.copy2(HERE / file, stage)
        shutil.copytree(ROOT / "tests/vendor/three", stage / "lib")
        shutil.copy2(SCRIPTS / "three/kit.mjs", stage)
        for scene in ("studio", "pier"):
            for variant in ("before", "after"):
                output = args.out / scene / variant
                cmd = [
                    sys.executable,
                    str(SCRIPTS / "three/browser_check.py"),
                    str(stage),
                    str(output),
                    "--gpu",
                    args.gpu,
                ]
                if args.baseline:
                    cmd.extend(["--baseline", str(args.baseline / scene / variant)])
                if args.max_change is not None:
                    cmd.extend(["--max-change", str(args.max_change)])
                for camera in ("start", "detail"):
                    cmd.extend(
                        ["--view", f"/?scene={scene}&variant={variant}&camera={camera}"]
                    )
                subprocess.run(cmd, check=True)
                for index, camera in enumerate(("start", "detail"), 1):
                    shutil.copyfile(
                        output / f"view-{index}.png", output / f"{camera}.png"
                    )


if __name__ == "__main__":
    main()
