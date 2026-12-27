"""Measured ridges, erosion, drainage and terrain resampling."""


class LandformChecks:
    def test_tributaries_collect_in_a_fold_and_deepen_downhill(self):
        import numpy as np

        from showcase.mountains.face import _drainage

        row, col = np.mgrid[:400, :420].astype(np.float32)
        trough = 30.0 - 0.33 * np.abs(col - 202)
        water, _, slope = _drainage(col, row, trough, np.ones_like(col))
        self.assertGreater(water[120, 202], water[120, 102] * 3.0)
        self.assertGreater(water[120, 202], water[360, 202] * 3.0)
        self.assertFalse((slope[1:] == 0).any())
        dry, rock, _ = _drainage(col, row, trough, np.zeros_like(col))
        np.testing.assert_array_equal(dry, 0.0)
        np.testing.assert_array_equal(rock, 0.0)

    def test_ravines_join_before_debris_starts_to_settle(self):
        import numpy as np

        from showcase.mountains.face import _drainage, ravines

        level, east = np.mgrid[-180:181, -310:311].astype(np.float32)
        # Two convergent valleys on an inclined rock face, with no
        # prescribed channel positions passed to the erosion solver.
        fold = np.maximum(0.0, level - 12.0) * 0.64
        base = -0.72 * np.abs(np.abs(east) - fold)
        rain = np.ones_like(base)
        zeros = np.zeros_like(east)
        area, settled, slope = _drainage(east, level, base, rain)

        def streams(i):
            return np.count_nonzero(np.diff((area[i] > 350).astype(int)) > 0)

        self.assertEqual(streams(280), 2)
        self.assertEqual(streams(150), 1)
        self.assertAlmostEqual(
            float(area[slope == 0].sum() / rain.sum()), 1.0, places=4
        )
        self.assertAlmostEqual(float(settled[260:].max()), 0.0, places=6)
        self.assertGreater(settled[:80].max(), 1)
        cut, fan = ravines(east, level, zeros, base, rain, zeros)[:2]
        self.assertGreater(cut[150, 310], cut[150, 110] + 11.0)
        # Across the active bed, stronger flow should continue to incise
        # the centre even where both banks have large catchments.
        for bank in (300, 320):
            self.assertGreater(cut[150, 310], cut[150, bank] + 1.0)
        for bank in (285, 335):
            self.assertLess(fan[50, 310], fan[50, bank] - 0.25)
        self.assertGreater(fan[50].max(), 0.7)
        np.testing.assert_array_equal(fan[260:], 0.0)
        np.testing.assert_array_equal(
            ravines(east, level, zeros, base, zeros, zeros)[1], 0.0
        )

    def test_beds_continue_across_ribs_and_break_at_channels(self):
        import numpy as np

        from showcase.mountains.face import limestone

        level, east = np.mgrid[-120:160, -95:96].astype(np.float32)
        bare = np.zeros_like(level)
        channel = (abs(east) < 4).astype(np.float32)
        fan = (level < -65).astype(np.float32)
        plane = (east, level, bare, bare, bare)
        relief, bed = limestone(*plane, bare, bare)
        cut, exposed = limestone(*plane, channel, fan)
        self.assertGreater(np.ptp(relief), 1.0)
        self.assertTrue(np.isfinite(cut).all())
        self.assertTrue(np.all((exposed >= 0) & (exposed <= 1)))
        sheltered = (fan == 0) & (channel == 0)
        np.testing.assert_array_equal(relief[sheltered], cut[sheltered])
        for area in (fan > 0, channel > 0):
            self.assertLess(exposed[area].mean(), 0.4 * bed[area].mean())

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

    def test_saddle_breaks_follow_survey_instead_of_crosshatching_flat_rock(self):
        import numpy as np

        from showcase.mountains.saddle import broken_wall

        # A blank scan with no ledges must not grow a lattice of cracks.
        rise, east = np.mgrid[-275:-205:0.5, -40:40:0.5].astype(np.float32)
        flat = np.zeros_like(rise)
        # Use a sparse source with a single exposed block at the center of
        # one measured section. The other two strikes see unbroken rock.
        scan = np.zeros((1800, 1640), np.float32)
        before = broken_wall(scan, east, rise, flat, flat, flat)
        np.testing.assert_allclose(before, 0, atol=1e-5)
        scan[1706:1718, 1508:1520] = 3
        after = broken_wall(scan, east, rise, flat, flat, flat)
        self.assertGreater(np.abs(after).max(), 1)
        self.assertTrue(np.all(np.abs(after[:, :12]) < 0.01))
        self.assertTrue(np.all(np.abs(after[:, -12:]) < 0.01))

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
