"""Rock fractures, anchors, deposits and material inputs."""

import importlib.util
import unittest
from pathlib import Path


class RockChecks:
    @unittest.skipUnless(importlib.util.find_spec("PIL"), "Pillow required for terrain")
    def test_cliff_maps_require_the_digest_for_the_correct_channel(self):
        from hashlib import sha256
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        from showcase.mountains import terrain

        def fetch(url):
            return url.rsplit("/", 1)[-1].encode("ascii")

        files = {
            channel: f"marble_cliff_05_{channel}_1k.jpg"
            for channel in ("ao", "diff", "disp")
        }
        self.assertEqual(files.keys(), terrain.CLIFF_SHA256.keys())
        digests = {k: sha256(fetch(v)).hexdigest() for k, v in files.items()}
        with (
            TemporaryDirectory() as tmp,
            patch.object(terrain, "fetch", fetch),
            patch.object(terrain, "CLIFF_SHA256", digests),
        ):
            folder = Path(tmp)
            terrain.cliff(folder)
            self.assertEqual(
                {f.name: f.read_bytes() for f in folder.iterdir()},
                {name: fetch(name) for name in files.values()},
            )
            # An incorrect but intact channel must not replace the existing file.
            with (
                patch.object(terrain, "fetch", lambda url: fetch(files["ao"])),
                self.assertRaisesRegex(ValueError, files["diff"]),
            ):
                terrain.cliff(folder)
            self.assertEqual(
                (folder / files["diff"]).read_bytes(), fetch(files["diff"])
            )

    def test_close_rock_keeps_its_contact_point_and_resolves_the_broken_edge(self):
        import numpy as np

        from showcase.mountains.blocks import weather

        for diameter in (8, 36, 95):
            vertices, faces = weather(np.random.default_rng(2626), diameter)
            a, b, c = vertices[faces.T]
            # Every face points away from the origin on the parent rock.
            # Each radial ray has one intersection. All edges are shared.
            outward = np.einsum("ij,ij->i", np.cross(b - a, c - a), a)
            self.assertGreater(outward.min(), 0.0)
            pairs = np.stack((faces, np.roll(faces, 1, axis=1)), axis=-1).reshape(-1, 2)
            _, uses = np.unique(np.sort(pairs, axis=1), axis=0, return_counts=True)
            self.assertTrue(np.all(uses == 2))
            lengths = np.linalg.norm(a - b, axis=1) * diameter * 0.5
            self.assertLess(np.percentile(lengths, 90), 2.1)

    def test_bedding_cuts_leave_the_heel_and_face_orientation_intact(self):
        import numpy as np

        from showcase.mountains.blocks import bedded, weather

        for span in (8, 24, 64):
            vertices, faces = weather(np.random.default_rng(3750), span)
            intact = vertices.copy()
            bedded(vertices, span)
            if span == 8:
                np.testing.assert_array_equal(vertices, intact)
                continue
            self.assertGreater(np.abs(vertices - intact).max(), 0.01)
            x, y, z = intact.T
            # A cut may wrap under an overhang. Check both the rear
            # heel and the central footprint where the block rests.
            heel = (y >= 0.24) & (z < -0.21)
            sole = (np.abs(x) + 0.75 * np.abs(y) < 0.17) & (z < -0.21)
            for region in (heel, sole):
                self.assertTrue(region.any())
                np.testing.assert_array_equal(vertices[region], intact[region])
            toe = (y < -0.1) & (z < -0.2)
            self.assertGreater(np.abs(vertices[toe] - intact[toe]).max(), 0.01)
            a, b, c = vertices[faces.T]
            outward = np.einsum("ij,ij->i", np.cross(b - a, c - a), a)
            self.assertTrue(np.all(outward > 0))

    def test_chips_break_exposed_faces_but_spare_the_supporting_bed(self):
        import numpy as np

        from showcase.mountains.blocks import weather

        for seed in (3120, 1830):
            xyz, faces = weather(np.random.default_rng(seed), 62)
            # Store the vertices at the precision of a Blender mesh several
            # kilometres from the lens. Thin corners must survive this step.
            world = (xyz * [7, 4, 3] + [145, 3550, -258]).astype(np.float32)
            a, b, c = world[faces.T]
            normal = np.cross(b - a, c - a)
            area = np.linalg.norm(normal, axis=1)
            self.assertGreater(area.min(), 0)
            normal /= area[:, None]

            # Count changes of direction between the two sides of each edge.
            edges = np.stack((faces, np.roll(faces, 1, axis=1)), axis=-1).reshape(-1, 2)
            edges.sort(axis=1)
            order = np.lexsort(edges.T)
            first, second = order.reshape(-1, 2).T // 3
            height = xyz[edges[order[::2]], 2].mean(axis=1)
            dot = np.einsum("ij,ij->i", normal[first], normal[second])
            bent = dot < np.cos(np.radians(4))
            self.assertGreater(bent[height > 0.23].mean(), 0.25)
            self.assertLess(bent[height < -0.5].mean(), 0.10)

    def test_fine_silhouette_features_do_not_extrude_down_the_face(self):
        import numpy as np

        from showcase.mountains.spurs import register

        x = np.arange(200)
        profile = np.full(len(x), 915.0, dtype=np.float32)
        profile[94:99] -= 7
        profile[107:110] += 3
        base = np.broadcast_to(915 + np.arange(500)[:, None], (500, len(x)))
        matched = register(base.astype(np.float32), profile)
        np.testing.assert_allclose(matched[0], profile, atol=0.001)
        self.assertTrue(np.all(np.diff(matched, axis=0) > 0))
        np.testing.assert_allclose(matched[300:], base[300:], atol=0.04)

    def test_close_joints_open_the_rim_and_continue_down_the_face(self):
        import numpy as np

        from showcase.mountains.spurs import joints

        east = np.arange(-100, 100, 0.25, dtype=np.float32)
        along = np.broadcast_to(
            -np.arange(140, dtype=np.float32)[:, None], (140, len(east))
        )
        wall = np.zeros_like(along)
        rim = np.zeros_like(east)
        for name in ("South col", "Near buttress"):
            with self.subTest(name=name):
                cut, top = joints(name, east, along, wall, rim, 0.4)
                # In this flat section the channel and camera-space dip
                # start together. Each joint then follows its own dip.
                # The lower, eroded opening can be wider than its narrow rim.
                self.assertGreater(top.max(), 4)
                self.assertTrue(np.all(cut[0, top > 0] < 0))
                self.assertLessEqual(abs(east[top.argmax()] - east[cut[0].argmin()]), 1)
                self.assertLess(cut[12].min(), -3)
                self.assertFalse(np.array_equal(cut[0] < 0, cut[12] < 0))
                np.testing.assert_array_equal(cut[-1], 0)
        for name in ("Western spur", "High saddle", "East shoulder"):
            rock, line = joints(name, east, along, wall, rim, 0.4)
            np.testing.assert_array_equal(rock, 0)
            np.testing.assert_array_equal(line, 0)

    def test_loose_rock_rests_on_a_shelf_and_clears_the_drop(self):
        import numpy as np

        from showcase.mountains.spurs import deposits

        row, col = np.mgrid[:64, :76].astype(np.float32)
        visible = np.ones_like(col, dtype=bool)
        loose = np.ones_like(row)
        dye = np.zeros_like(row)

        def deposit(slope):
            rock = np.stack((col, row, slope * row), axis=-1)
            return deposits(rock, loose, dye, visible, np.random.default_rng(5), 0.3)

        points, widths, _, axes = deposit(0.5)
        self.assertGreater(len(points), 50)
        self.assertTrue(np.all(np.diff(widths) <= 0.0))
        np.testing.assert_allclose(points[:, 2], 0.5 * points[:, 1])
        # At least one lateral coordinate stays on a measured mesh line.
        on_edge = np.isclose(points[:, :2], np.rint(points[:, :2]))
        self.assertTrue(on_edge.any(axis=1).all())
        np.testing.assert_allclose(np.linalg.det(axes), 1.0, atol=1e-6)
        self.assertEqual(len(deposit(3.0)[0]), 0)

    def test_block_cannot_project_over_a_notch(self):
        import numpy as np

        from showcase.mountains.talus import below_rim

        ground = np.array([[x, 100, 0 if x else -12] for x in range(-10, 11)])
        block = np.array([[-4, 100, -10], [4, 100, -10], [0, 100, -14]])
        blocks = np.array([block, block - [0, 0, 9]])
        self.assertEqual(below_rim(ground, blocks, 100, 100).tolist(), [False, True])

    def test_fallen_blocks_are_closed_and_contain_their_support_point(self):
        from collections import Counter

        import numpy as np

        from showcase.mountains.talus import fracture

        rng = np.random.default_rng(471)
        for _ in range(16):
            vertices, faces = fracture(rng)
            edges = Counter()
            for face in faces:
                poly = vertices[face]
                normal = np.cross(poly[1] - poly[0], poly[2] - poly[0])
                self.assertGreater(normal @ (poly[0] + [0, 0, 0.38]), 0)
                for a, b in zip(face, np.roll(face, 1), strict=True):
                    edges[tuple(sorted([a, b]))] += 1
            self.assertEqual(set(edges.values()), {2})

    def test_fractures_stay_below_both_near_rims(self):
        import numpy as np

        from showcase.mountains.talus import FOREGROUND, split_face

        for name, d in FOREGROUND.items():
            v, u = np.mgrid[0:200, 0:320]
            p = np.stack(
                ((u - 960) * d / 7160, np.full_like(u, d), (956 - v - 1100) * d / 7160),
                axis=-1,
            ).astype(np.float32)
            before = p.copy()
            split_face(name, p, 7160, 956)
            self.assertTrue(np.array_equal(p[:3], before[:3]))
            self.assertGreater(np.std(p[15:, :, 1]), 0.5)
            self.assertGreater((956 - 7160 * p[4:, :, 2] / p[4:, :, 1]).min(), 1100)

    def test_chipping_the_largest_stones_leaves_no_open_edges(self):
        import numpy as np

        from showcase.mountains.talus import fracture, weather_block

        rng = np.random.default_rng(1830)
        vertices, faces = fracture(rng)
        for level in (1, 2):
            chips, triangles = weather_block(vertices, faces, rng, level)
            self.assertGreater(len(chips), len(vertices))
            self.assertTrue(np.isfinite(chips).all())
            # Every directed edge has one and only one reverse edge.
            edges = np.stack(
                (triangles, np.roll(triangles, -1, axis=1)), axis=-1
            ).reshape(-1, 2)
            self.assertEqual(len(edges), len(np.unique(edges, axis=0)))
            self.assertEqual(set(map(tuple, edges)), set(map(tuple, edges[:, ::-1])))
