"""Snow accumulation, wind, thaw and exposure of bare terrain."""


class SnowChecks:
    def test_wind_scours_a_rib_and_leaves_the_adjoining_hollow(self):
        import numpy as np

        from showcase.mountains.deposits import scour

        row, col = np.mgrid[:120, -100:101].astype(np.float32)
        wall = np.stack((col, row, 0.57 * row + 5 * np.cos(col * np.pi / 35)), axis=-1)
        deposit = scour(wall, np.ones_like(row))
        self.assertLess(deposit[65, 100], 0.1)
        self.assertGreater(deposit[65, 135], 0.9)
        np.testing.assert_array_equal(scour(wall, np.zeros_like(row)), 0)

    def test_small_notches_in_a_snowy_crest_fade_within_two_wavelengths(self):
        import numpy as np

        from showcase.mountains.cirque import fit_rim

        x = np.arange(997, dtype=np.float32)
        top = 1500 - 0.14 * x + 3 * np.sin(x * 0.04)
        slope = top + 19 + np.arange(150, dtype=np.float32)[:, None]
        notches = np.abs(np.sin(x * np.pi / 8)) ** 6
        target = top + 2.5 * (notches - notches.mean())
        smooth = fit_rim(slope.copy(), top)
        jagged = fit_rim(slope.copy(), target)
        np.testing.assert_allclose(jagged.min(axis=0), target, atol=0.002, rtol=0)
        self.assertGreater(np.diff(jagged, axis=0).min(), 0)
        difference = (jagged - smooth)[:, 100:-100]
        self.assertGreater(difference[0].std(), 0.75)
        self.assertLess(difference[16].std(), 0.02)

    def test_drift_bridges_a_gully_but_leaves_the_rock_rib_exposed(self):
        import numpy as np

        from showcase.mountains.cirque import drift

        y, x = np.mgrid[-80:81, -126:127].astype(np.float32)
        wall = np.zeros_like(x)
        chips = 0.05 * np.cos(0.56 * x + 0.1 * y)
        ridge = 5 * np.exp(-(((x - 15) / 2.2) ** 2))
        gully = -2 * np.exp(-(((x + 15) / 2.2) ** 2))
        rock = chips + ridge + gully
        args = (rock, chips, x[0], y[:, 0])
        bare, _, _, _, dry = drift(wall, np.zeros_like(x), *args)
        surface, cover, _, _, damp = drift(wall, np.full_like(x, 0.5), *args)
        np.testing.assert_array_equal(dry, 0)
        self.assertTrue(np.all((0 <= damp) & (damp <= 1)))
        self.assertGreater(damp.max(), 0.1)
        self.assertEqual(damp[cover > 0.99].max(), 0.0)
        self.assertTrue(np.all(surface >= bare))
        self.assertTrue(np.all((0 <= cover) & (cover <= 1)))
        self.assertGreater(np.min((surface - bare)[x == -15]), 1.0)
        self.assertGreater(np.min(cover[x == -15]), 0.9)
        np.testing.assert_array_equal(surface[x == 15], bare[x == 15])
        np.testing.assert_array_equal(cover[x == 15], 0)

    def test_slides_expose_old_ice_only_where_snow_survives(self):
        import numpy as np

        from showcase.mountains.cirque import avalanche_tracks

        y, x = np.mgrid[-480:210, -197:291].astype(np.float32)
        rock = np.zeros_like(x)
        for depth in (0.0, 6.0):
            bed = rock.copy()
            pack = np.full_like(x, depth)
            exposed = rock.copy()
            avalanche_tracks(bed, pack, rock, rock, x[0], y[:, 0], exposed)
            self.assertTrue(np.all(pack >= 0))
            self.assertTrue(np.all((exposed >= 0) & (exposed <= 1)))
            np.testing.assert_array_equal(exposed[pack == 0], 0)
            if depth == 0:
                np.testing.assert_array_equal(pack, 0)
            else:
                # The cut and its displaced side bank must both be visible.
                self.assertTrue(np.any((exposed > 0.5) & (pack < depth - 0.5)))
                self.assertGreater(pack.max(), depth + 0.5)
                self.assertTrue(np.any((bed > depth) & (pack == 0)))

    def test_thaw_leaves_deep_snow_intact_and_breaks_thin_margins(self):
        import numpy as np

        from showcase.mountains.cirque import spring_thaw

        y, x = np.mgrid[-390:-30, -97:170].astype(np.float32)
        section = np.zeros((3, 3), np.float32)
        rock = np.sin(0.59 * x + 0.21 * y)
        grain = 2 * np.sin(0.28 * x - 0.78 * y)
        for depth in (0.0, 0.62, 6.0):
            bed = np.zeros_like(y)
            pack = np.full_like(y, depth)
            spring_thaw(
                bed, pack, rock, grain, x[0], y[:, 0], section, np.zeros_like(y)
            )
            if depth in (0.0, 6.0):
                np.testing.assert_array_equal(pack, depth)
            else:
                self.assertEqual(pack.min(), 0)
                self.assertGreater(pack.max(), depth)
                self.assertLess(pack.mean(), depth)

    def test_snow_closes_around_exposed_stone(self):
        import numpy as np

        from showcase.mountains.firn import _clip, _shell

        y, x = np.mgrid[-9:10, -13:14].astype(np.float32)
        area = np.maximum(abs(x) - 9, abs(y) - 6)
        field = np.minimum(-area, np.hypot(x, y) - 2.4)
        rock = np.stack((x, y, 0.4 * y), axis=-1)
        supply = np.ones_like(field)
        points, faces, purity, _ = _shell(
            *_clip(rock, field, 1.5 * supply, supply, supply, None, None)
        )
        self.assertTrue(np.isfinite(points).all())
        self.assertGreater(np.ptp(purity), 0.75)
        self.assertGreater((points[:, 2] - 0.4 * points[:, 1]).max(), 1)
        self.assertLess((points[:, 2] - 0.4 * points[:, 1]).min(), -0.2)
        edges = np.stack((faces, np.roll(faces, 1, axis=1)), axis=-1).reshape(-1, 2)
        undirected = np.sort(edges, axis=1)
        _, counts = np.unique(undirected, axis=0, return_counts=True)
        np.testing.assert_array_equal(counts, 2)
        self.assertEqual(len(np.unique(edges, axis=0)), len(edges))

    def test_a_small_drift_needs_support_at_its_foot(self):
        import numpy as np

        from showcase.mountains.firn import _clip, _shell, _supported_patches

        y, x = np.mgrid[-5:6, -6:7].astype(np.float32)
        # Both slopes have a flat step. Only the left one has it at the toe.
        z = 1.6 * np.where(x < 0, np.maximum(y, -1), np.minimum(y, 1))
        ground = np.stack((x, y, z), axis=-1)
        field = np.minimum(1.6 - abs(abs(x) - 3), 3.4 - abs(y))
        layer = np.ones_like(field)
        clipped = _clip(ground, field, layer, layer, layer, None, None)
        kept = _supported_patches(*clipped, field)
        self.assertTrue(np.any(field[x < 0] > 0))
        self.assertFalse(np.any(field[x > 0] > 0))
        # The surviving drape still closes across the clipped rim.
        points, faces, _, _ = _shell(*kept)
        self.assertLess(points[:, 0].max(), 0)
        edges = np.stack((faces, np.roll(faces, 1, axis=1)), axis=-1).reshape(-1, 2)
        self.assertEqual(set(map(tuple, edges)), set(map(tuple, edges[:, ::-1])))

    def test_old_snow_follows_the_sheltered_descent(self):
        import numpy as np

        from showcase.mountains.firn import _gully

        row, col = np.mgrid[:120, :170].astype(np.float32)
        x = col * 0.52
        z = 61 + 0.56 * row
        y = 4990 + 0.71 * row - 0.8 * np.abs(x - 40)
        bed = np.stack((x, y, z), axis=2)
        basin = (z > 115) & (np.abs(x - 40) < 14)
        grade = np.ones_like(z)
        (r, c), _ = _gully(bed, basin - 0.1, basin, grade)
        self.assertTrue(np.all(np.diff(z[r, c]) < 0))
        self.assertGreater(z[r[0], c[0]] - z[r[-1], c[-1]], 40)
        self.assertLess(np.abs(x[r, c] - 40).max(), 1)
        self.assertIsNone(_gully(bed, basin - 0.1, basin, 0 * grade))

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

    def test_eastern_drift_stops_at_the_base_of_a_steep_wall(self):
        import numpy as np

        from showcase.mountains.deposits import frost_line

        # The coarse survey reports snow over the whole area. The finer
        # grid resolves a ~72 degree wall above the supporting bench.
        row, col = np.mgrid[:190, :64].astype(np.float32)
        z = 75 + 0.4 * row + 2.65 * np.maximum(0, row - 88)
        ground = np.stack((col - 32, 7650 + row, z), axis=-1)
        crest = ground[-1].copy()
        snow = frost_line("East arete", ground, np.ones_like(row), 7160, 956)
        self.assertGreater(snow[25:68, 10:-10].mean(), 0.75)
        self.assertEqual(snow[115:170, 10:-10].max(), 0)
        np.testing.assert_array_equal(ground[-1], crest)

    def test_distant_firn_preserves_measured_bare_rock(self):
        import numpy as np

        from showcase.mountains.deposits import frost_line

        row, col = np.mgrid[:128, :100].astype(np.float32)
        cover = np.ones_like(row)
        cover[:, 43:53] = 0
        for name in ("East arete", "Far divide"):
            with self.subTest(name=name):
                ground = np.stack((col, 7650 + row, 100 + 0.44 * row), axis=-1)
                snow = frost_line(name, ground, cover.copy(), 7160, 956)
                np.testing.assert_array_equal(snow[cover == 0], 0)
                self.assertGreater(snow[cover == 1].mean(), 0.6)
