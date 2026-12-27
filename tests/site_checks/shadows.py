"""Light and shelter on mountain faces and in the valley air."""


class ShadowChecks:
    def test_shade_follows_projecting_rock_above_the_snow_surface(self):
        import numpy as np

        from showcase.mountains.cirque import local_shelter

        rows, cols = np.mgrid[:66, :78].astype(float)
        snow = np.stack((cols, rows, 0.25 * cols), axis=-1)
        patch = np.s_[4:-4, 6:-6]
        extent = np.ones(rows[patch].shape)
        self.assertLess(local_shelter(snow, patch, extent).max(), 1e-6)
        snow[:, 40:46, 2] += 10
        near = local_shelter(snow, patch, extent)
        self.assertGreater(near[34, 36], 0.25)
        self.assertLess(near[34, 43], near[34, 36])
        self.assertLess(near[34, 10], 1e-6)
        self.assertLessEqual(near.max(), 1)
        self.assertEqual(near[1, :].max(), 0)

    def test_shadows_limit_the_sunlit_air_before_the_camera(self):
        import numpy as np

        from showcase.mountains import aerial

        # Sun points down the valley. The crest rises 20 m above the
        # camera, shading a low sightline and clearing the high one.
        x = np.arange(-4.0, 4.0, 3.0, dtype=np.float32)
        ridge = np.column_stack((x, np.full_like(x, 1040.0), np.full_like(x, 20.0)))
        sun = (0.0, 1.0, 0.05)
        grid = aerial.integrate(aerial.horizon([ridge], sun), sun, cols=65, rows=33)
        rays = np.array(
            [[0, 800, 0], [0, 800, 40], [0, 400, 0], [80, 800, 0]], np.float32
        )
        low, high, before, clear = aerial.sample(grid, rays)
        self.assertLess(low, 0.82)
        self.assertGreater(low, 0.45)
        self.assertGreater(high, 0.99)
        self.assertGreater(before, 0.99)
        self.assertGreater(clear, 0.95)
        self.assertTrue((grid >= 0.0).all() and (grid <= 1.0001).all())

    def test_shadows_include_only_terrain_beyond_each_air_sample(self):
        import numpy as np

        from showcase.mountains import aerial

        blockers = np.array([[0, 80, 53], [0, 400, 36], [0, 640, 34]], np.float32)
        h, k = aerial.horizon([blockers], (0.0, 1.0, 0.0))
        m = aerial.ACROSS // 2
        np.testing.assert_array_equal(h[[0, 2, 7], m], [53, 36, 34])
        np.testing.assert_array_equal(k[[0, 2, 7], m], [1, 5, 8])
        self.assertLess(h[9, m], -1000)

    def test_shelter_above_a_terrace_is_directional_and_independent_of_scale(self):
        import numpy as np

        from showcase.mountains.aerial import sky_view

        y, x = np.mgrid[:67, :81].astype(np.float32)
        terrain = np.stack((x, y, 0 * x), axis=-1)
        np.testing.assert_allclose(sky_view(terrain), 1)
        terrain[:, 40:, 2] = 22
        exposed = sky_view(terrain)
        # Beside the wall three of eight transects meet the cliff. The
        # terrace above it still sees the entire sky.
        self.assertLess(exposed[32, 36], 0.68)
        self.assertGreater(exposed[32, 16], exposed[32, 36])
        self.assertEqual(exposed[32, 48], 1)
        self.assertEqual(exposed.shape, x.shape)
        np.testing.assert_allclose(sky_view(terrain * 3), exposed, atol=1e-6)
        np.testing.assert_allclose(
            sky_view(terrain[:, ::-1]), exposed[:, ::-1], atol=1e-6
        )

    def test_ridge_casts_a_shadow_into_the_valley(self):
        from types import SimpleNamespace
        from unittest.mock import patch

        import numpy as np

        from showcase.mountains import depth

        # A 150 m high ridge blocks a light rising 1 m for every 4 m
        # along the valley. At 200 m behind it a ray clears it at 100 m.
        light = SimpleNamespace(
            matrix_world=SimpleNamespace(col=(None, None, (0, 1, 0.25)))
        )
        scene = SimpleNamespace(objects={"Western sky bounce": light})

        class MockEdges(tuple):
            def foreach_get(self, _property, _target):
                pass

        mesh = SimpleNamespace(
            calc_loop_triangles=lambda: None,
            loop_triangles=MockEdges(),
            edges=MockEdges(),
        )
        ridge = np.array([[0.0, 0.0], [3600.0, 3800.0], [10.0, 150.0]])
        with patch.object(depth, "surfaces", return_value=[(mesh, ridge)]):
            wind = depth.wind(scene)
        surface, shadow, distance = wind[100, 340].astype(float) / 255
        self.assertAlmostEqual(surface * 690 - 400, 10, delta=1.5)
        self.assertAlmostEqual(shadow * 690 - 400, 100, delta=1.5)
        self.assertAlmostEqual(distance * 2000, 200, delta=4)
