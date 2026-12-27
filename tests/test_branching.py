"""Check branching scale, topology, taper and detail stability in Blender."""

import shutil
import subprocess
import sys
import unittest
from pathlib import Path

BLENDER = shutil.which("blender")


@unittest.skipUnless(BLENDER, "Blender unavailable")
class BranchTests(unittest.TestCase):
    def test_channels(self):
        result = subprocess.run(
            [
                BLENDER,
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "-t",
                "1",
                "--python-exit-code",
                "1",
                "-P",
                str(Path(__file__).resolve()),
                "--",
                "verify",
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=45,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Verified branches", result.stdout)


def verify():
    from itertools import pairwise
    from math import isfinite

    import bpy
    from mathutils import Vector

    sys.path.insert(
        0, str(Path(__file__).resolve().parents[1] / "skills/realistic/scripts")
    )
    import branching
    import parts

    check = unittest.TestCase()
    base = Vector((1, -2, 3))
    material = parts.mat("Test", (0.5, 0.25, 0.15))

    for kind, end in [("tree", (1, -1, 9)), ("lightning", (3, -2, -4))]:

        def make(levels, seed=42, *, scale=1.0, kind=kind, end=end):
            units = bpy.context.scene.unit_settings
            units.scale_length = scale
            obj = branching.branch(
                kind, base, end, 0.1, material, kind=kind, levels=levels, seed=seed
            )
            check.assertAlmostEqual(units.scale_length, scale)
            assert obj.scale == Vector((1, 1, 1))
            assert obj.data.materials[0] == material
            bpy.context.view_layer.update()
            lead = obj.data.splines[0].points
            for point, target in [(lead[0], base), (lead[-1], Vector(end))]:
                world_m = (obj.matrix_world @ point.co.xyz) * scale
                check.assertLess((world_m - target).length, 1e-6)
            check.assertAlmostEqual(obj.data.bevel_depth * lead[0].radius * scale, 0.1)
            if levels == 1:
                mesh = obj.to_mesh()
                assert len(mesh.polygons) > 0
                assert all(isfinite(v.co.length) for v in mesh.vertices)
                obj.to_mesh_clear()
            return [
                [(tuple(p.co.xyz), p.radius) for p in s.points]
                for s in obj.data.splines
            ]

        small = make(1)
        paths = make(3)
        assert 1 < len(small) < len(paths)
        assert paths[: len(small)] == small
        assert paths == make(3)
        assert paths[0] != make(0, 17)[0]
        # Changing the scene units preserves the seeded forks and taper.
        scaled = make(1, scale=0.01)
        for path, other in zip(small, scaled, strict=True):
            for (xyz, radius), (raw, taper) in zip(path, other, strict=True):
                check.assertLess((Vector(xyz) - Vector(raw) * 0.01).length, 1e-6)
                check.assertEqual(radius, taper)
        span = Vector(end) - base
        assert Vector(paths[0][0][0]) == Vector()
        assert Vector(paths[0][-1][0]) == span
        # Each limb starts at an interior point of an older, thicker limb.
        parents = {}
        for i, path in enumerate(paths):
            if i:
                xyz, radius = path[0]
                assert radius < parents[xyz]
            parents.update(path[1:-1])
            for (a, ra), (b, rb) in pairwise(path):
                assert a != b and ra > rb > 0
                if kind == "lightning":
                    assert (Vector(b) - Vector(a)).dot(span) > 0
                    if i:
                        assert (span - Vector(b)).dot(span) > 0
        assert any(abs(xyz[0]) > 0.01 for xyz, _ in paths[0][1:-1])

    with check.assertRaises(ValueError):
        branching.branch("Test", base, base, 0.2, None, kind="tree")
    with check.assertRaises(ValueError):
        make(5)
    print("Verified branches")


if __name__ == "__main__":
    if sys.argv[-1:] == ["verify"]:
        verify()
    else:
        unittest.main()
