"""Check terrain inputs and the doorway without invoking Blender or downloading terrain."""

import importlib.util
import unittest
from pathlib import Path


@unittest.skipUnless(
    importlib.util.find_spec("PIL"), "Pillow required for the ridge check"
)
class Doorway(unittest.TestCase):
    def test_mist_maps_cover_the_valley(self):
        from PIL import Image

        media = Path(__file__).resolve().parents[1] / "web/media"
        with Image.open(media / "mountains-depth.png") as depth:
            self.assertEqual(depth.mode, "L")
            self.assertEqual(depth.size, (1920, 1460))
            self.assertIsNone(depth.crop((0, 0, 1920, 590)).getbbox())
            # The valley must have solid rock behind the mist, including
            # near crags in front of the first volume sample at 3160 m.
            near, far = depth.crop((0, 955, 1920, 1460)).getextrema()
            self.assertGreater(near, 0)
            self.assertLess(near * 50, 3160)
            self.assertGreater(far * 50, 5000)
        with Image.open(media / "mountains-sun.png") as sun:
            self.assertEqual(sun.mode, "L")
            self.assertEqual(sun.size, (681, 381))
            low, high = sun.getextrema()
            self.assertLess(low * 690 / 255 - 400, 0)
            self.assertGreater(high * 690 / 255 - 400, 0)

    def test_published_landscape_preserves_the_entrance_relief(self):
        from PIL import Image

        from showcase.mountains.check import measure

        media = Path(__file__).resolve().parents[1] / "web/media"
        with (
            Image.open(media / "arch.png") as arch,
            Image.open(media / "mountains.webp") as scene,
        ):
            self.assertTrue(
                measure(arch.convert("RGB"), scene.convert("RGB"), match_relief=True)
            )

    def test_color_changes_can_preserve_ridge_detail(self):
        from PIL import Image

        from showcase.mountains.check import compare_relief

        with Image.open(
            Path(__file__).resolve().parents[1] / "web/media/arch.png"
        ) as source:
            artwork = source.convert("RGB")

        def original(x, y):
            return artwork.getpixel((x, y))

        def cooler(x, y):
            r, g, b = original(x, y)
            return r * 0.72, g * 0.94, b + 14

        self.assertTrue(compare_relief(original, cooler))
        self.assertFalse(compare_relief(original, lambda x, y: (158, 91, 65)))


@unittest.skipUnless(
    importlib.util.find_spec("numpy"), "NumPy required for the terrain builder"
)
class Survey(unittest.TestCase):
    def test_runoff_converges_down_a_gully(self):
        import numpy as np

        from showcase.mountains.erosion import runoff

        # At each height a recessed gully lies further from the lens.
        u = np.arange(140)[None, :]
        fall = np.broadcast_to(np.linspace(1420, 720, 770)[:, None], (770, 140))
        wall = 0.6 * (900 - fall) - abs(u - 70)
        cut, deposit = runoff(u, fall, np.full_like(u, 720), wall)
        self.assertGreater(cut[:200, 65:75].mean(), 2 * cut[:200, 16:30].mean())
        self.assertGreater(deposit[:200, 65:75].mean(), deposit[-100:, 65:75].mean())
        self.assertTrue(np.isfinite(cut).all())

    def test_dark_snow_preserves_a_narrow_rock_rib(self):
        import numpy as np

        from showcase.mountains.alpine import survey_layers

        elevation = np.zeros((40, 55), dtype=np.float32)
        survey = np.full((*elevation.shape, 3), (108, 131, 156), dtype=np.uint8)
        survey[:, 24:26] = (172, 156, 141)
        cover, grain = survey_layers(elevation, survey)
        self.assertTrue((cover[:, 23] > 0.9).all())
        self.assertTrue((cover[:, 24:26] == 0).all())
        self.assertTrue((cover[:, 26] > 0.9).all())
        self.assertTrue(np.isfinite(grain).all())

    def test_snow_does_not_blanket_a_vertical_cliff(self):
        import numpy as np

        from showcase.mountains.alpine import survey_layers

        elevation = np.tile(np.arange(40, dtype=np.float32) * 10, (40, 1))
        survey = np.full((*elevation.shape, 3), 225, dtype=np.uint8)
        cover, _ = survey_layers(elevation, survey)
        self.assertEqual(cover[:, 4:-4].max(), 0)

    def test_smoothing_never_connects_opposite_edges(self):
        import numpy as np

        from showcase.mountains.alpine import neighbor

        for axis in (0, 1):
            for side in (1, -1):
                grid = np.zeros((68, 80))
                view = np.swapaxes(grid, 0, axis)[::side]
                view[-1] = 100
                for step in (1, 2, 4, 8, 16):
                    grid += 0.25 * (
                        neighbor(grid, step, axis)
                        + neighbor(grid, -step, axis)
                        - 2 * grid
                    )
                self.assertEqual(view[0].max(), 0)
                self.assertGreater(view[-2].min(), 0)

    def test_resistant_beds_project_further(self):
        import numpy as np

        from showcase.mountains.erosion import limestone

        depth, east = np.ogrid[0:240, 0:200]
        ribs, shelf, hardness = limestone(east, depth, 628)
        self.assertTrue(np.isfinite(ribs).all())
        self.assertGreater(
            shelf[hardness > 0.75].mean(), 2 * shelf[hardness < 0.3].mean()
        )

    def test_block_cannot_project_over_a_notch(self):
        import numpy as np

        from showcase.mountains.talus import below_rim

        ground = np.array([[x, 100, 0 if x else -12] for x in range(-10, 11)])
        block = np.array([[-4, 100, -10], [4, 100, -10], [0, 100, -14]])
        blocks = np.array([block, block - [0, 0, 9]])
        self.assertEqual(below_rim(ground, blocks, 100, 100).tolist(), [False, True])

    def test_planar_survey_does_not_add_a_second_slope(self):
        import numpy as np

        from showcase.mountains.erosion import survey_detail

        y, x = np.ogrid[:400, :400]
        incline = 3 * x - 4 * y
        self.assertLess(np.abs(survey_detail(incline)[100:-100, 100:-100]).max(), 0.001)
        incline[180:210, 180:210] += 25
        self.assertGreater(survey_detail(incline)[190, 190], 10)

    def test_oblique_survey_samples_do_not_stretch_the_edge_row(self):
        import numpy as np

        from showcase.mountains.erosion import outcrops

        # The fine transect crosses the southern edge at this bearing.
        # Keep the coarse transect flat to isolate the sampling failure.
        rows = np.arange(2000, dtype=float)
        grid = np.broadcast_to(
            np.where(rows > 1500, np.sin(0.17 * rows) * 30, 0)[:, None], (2000, 3500)
        )
        east = np.linspace(202, 230, 80)
        out = outcrops(grid, east, 34, (808, 2488), 0.38, reflect=True)
        self.assertGreater(np.ptp(out), 1)
        self.assertGreater(np.count_nonzero(np.abs(np.diff(out)) > 0.01), 72)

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

    def test_lateral_channels_change_depth_without_moving_the_projection(self):
        import numpy as np

        from showcase.mountains.chutes import carve, escarpment

        v, u = np.mgrid[1020:1400, 1350:1830]
        p = np.stack(
            ((u - 960) * 3650 / 7160, np.full_like(u, 3650), (956 - v) * 3650 / 7160),
            axis=-1,
        ).astype(np.float32)
        cover = np.full_like(u, 0.3, dtype=np.float32)
        grain = np.zeros_like(cover)
        before = p.copy()
        escarpment("High saddle", p, 7160, 956)
        carve("High saddle", p, cover, grain, 7160, 956)
        self.assertTrue(np.array_equal(p[:7], before[:7]))
        self.assertGreater(np.ptp(p[:, :, 1]), 10)
        self.assertGreater(cover.max(), 0.7)
        self.assertLess(cover.min(), 0.2)
        x, y, z = np.moveaxis(p, -1, 0)
        np.testing.assert_allclose(960 + 7160 * x / y, u, atol=0.001)
        np.testing.assert_allclose(956 - 7160 * z / y, v, atol=0.001)

    def test_cliff_cuts_remove_folded_seams_below_the_measured_shoulder(self):
        import numpy as np

        from showcase.mountains.chutes import escarpment

        v, u = np.mgrid[1210:691:-1, 840:1050]
        folded = v + 6 * np.sin(v / 2.5)
        d = np.full_like(v, 4900)
        p = np.stack(
            ((u - 960) * d / 7160, d, (956 - folded) * d / 7160), axis=-1
        ).astype(np.float32)
        before = p.copy()
        escarpment("Ochre ridge", p, 7160, 956)
        self.assertTrue(np.array_equal(p[folded < 790], before[folded < 790]))
        projected = 956 - 7160 * p[..., 2] / p[..., 1]
        self.assertGreater(np.max(np.diff(folded[80:215], axis=0)), 0)
        self.assertLess(np.max(np.diff(projected[80:215], axis=0)), 0)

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

    def test_saddle_resampling_shortens_stretched_cells_without_moving_crest(self):
        import numpy as np

        from showcase.mountains.chutes import resample

        v, u = np.mgrid[1020:1350, 1470:1690]
        d = 3650 + 43 * np.tanh((v - 1131) / 4)
        p = np.stack(((u - 960) * d / 7160, d, (956 - v) * d / 7160), axis=-1)
        before = p.copy()
        resample("High saddle", p, np.zeros_like(d), np.zeros_like(d), 7160, 956)
        self.assertTrue(np.array_equal(p[:7], before[:7]))

        def longest_edge(mesh):
            return np.linalg.norm(np.diff(mesh, axis=0), axis=2).max()

        self.assertLess(longest_edge(p), 0.5 * longest_edge(before))

    def test_snow_accumulates_on_wide_benches_but_leaves_the_crest_bare(self):
        import numpy as np

        from showcase.mountains.deposits import drifts

        i, j = np.mgrid[0:100, 0:100].astype(np.float32)
        for rise in (0.26, 3.14):
            p = np.stack((j - 50, 3660 + i, -155 + rise * i), axis=-1)
            before = p.copy()
            cover, grain = np.full_like(i, 0.94), np.full_like(i, 0.44)
            exposed = drifts("Western spur", p.copy(), cover.copy(), grain, 7160, 956)
            self.assertEqual(exposed.max(), 0)
            snow = drifts("Ochre ridge", p, cover, grain, 7160, 956)
            self.assertTrue(np.array_equal(p[-1], before[-1]))
            if rise < 1:
                self.assertGreater(snow.max(), 0.8)
                self.assertGreater(np.max(p[..., 2] - before[..., 2]), 0.3)
            else:
                self.assertEqual(snow.max(), 0)

    def test_frost_retreats_from_the_sunlit_shoulder(self):
        import numpy as np
        from showcase.mountains.deposits import frost_line

        i, j = np.mgrid[0:250, 0:36].astype(np.float32)
        p = np.stack((j - 18, 4500 + i, -20 + 0.4 * i), axis=-1)
        cover = np.full_like(i, 0.95)
        front = frost_line("Ochre ridge", p, cover, 7160, 956)
        far = frost_line("Far divide", p, cover, 7160, 956)
        self.assertTrue(np.all(front[-40:] == 0))
        self.assertGreater(far.mean(), front.mean())
        self.assertGreater(front[:40].max(), 0)

    def test_snow_bridges_hollows_below_the_outer_skyline(self):
        import numpy as np
        from showcase.mountains.deposits import frost_line

        i, j = np.mgrid[0:128, 0:90].astype(np.float32)
        z = 182 + 0.4 * i - 2 * np.exp(-((j - 45) ** 2) / 5)
        ground = np.stack((j - 45, 7650 + i, z), axis=-1)
        before = ground.copy()
        snow = frost_line("East arete", ground, np.ones_like(i), 7160, 956)
        np.testing.assert_array_equal(ground[-6:], before[-6:])
        self.assertTrue(np.all((0 <= snow) & (snow <= 1)))
        self.assertGreater(ground[40, 45, 2], before[40, 45, 2])

    def test_saddle_ledge_relief_stays_inside_the_rim(self):
        import numpy as np
        from showcase.mountains.bench import ledges

        i, j = np.mgrid[0:180, 0:280].astype(np.float32)
        p = np.stack(
            ((j + 473) * 3750 / 7160, np.full_like(i, 3750), -i * 3750 / 7160), axis=-1
        )
        before = p.copy()
        ledges("High saddle", p, 7160, 956)
        np.testing.assert_array_equal(before[:6], p[:6])
        self.assertTrue(np.all(p[7:, :, 2] < 0))
        delta = p[:, :, 1] - before[:, :, 1]
        self.assertLess(delta.min(), -9)
        self.assertGreater(delta.max(), 9)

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

    def test_resampling_preserves_order_and_exposure_across_a_cliff(self):
        import numpy as np

        from showcase.mountains.chutes import resample

        v, u = np.mgrid[750:1410, 800:803]
        depth = 4900 + 62 * np.tanh((v - 814) / 3)
        v[v > 822] += 10
        p = np.stack(
            ((u - 960) * depth / 7160, depth, (956 - v) * depth / 7160), axis=-1
        )
        # A ramp records the original row sampled by each new vertex.
        rows = np.broadcast_to(np.linspace(0, 1, len(v))[:, None], v.shape)
        cover = rows.copy()
        grain = 0.5 * rows
        exposure = 1 - rows
        resample("Ochre ridge", p, cover, grain, 7160, 956, exposure=exposure)
        self.assertGreater(np.max(np.abs(cover - rows)), 0.01)
        self.assertTrue(np.all(np.diff(cover, axis=0) > 0))
        np.testing.assert_array_equal(cover[:40], rows[:40])
        np.testing.assert_allclose(grain, 0.5 * cover)
        np.testing.assert_allclose(exposure, 1 - cover)
