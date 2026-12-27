"""Use the checkout's locked Three.js dependency in Node and offline browser tests."""

import shutil
import unittest
from pathlib import Path

FIXTURES = Path(__file__).resolve().parent / "fixtures/three"
THREE = Path(__file__).resolve().parents[1] / "node_modules/three"
INSTALL = "Run npm ci --ignore-scripts in the repository root."
requires_three = unittest.skipUnless(
    shutil.which("node") and (THREE / "package.json").is_file(),
    f"Node.js and Three.js required. {INSTALL}",
)


def stage_three(destination):
    """Copy only the modules used by the browser fixtures and their MIT notice."""
    files = (
        THREE / "LICENSE",
        THREE / "build/three.module.js",
        THREE / "build/three.core.js",
        THREE / "examples/jsm/objects/Reflector.js",
        THREE / "examples/jsm/geometries/RoundedBoxGeometry.js",
    )
    for source in files:
        if not source.is_file():
            raise FileNotFoundError(f"Missing {source}. {INSTALL}")
    destination.mkdir(parents=True)
    for source in files:
        shutil.copy2(source, destination)
