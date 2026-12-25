"""Check survey boundaries without invoking Blender or downloading terrain."""

import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec("numpy"), "NumPy required for the terrain builder")
class Survey(unittest.TestCase):
    def test_smoothing_never_connects_opposite_edges(self):
        import numpy as np

        from showcase.mountains.alpine import neighbor

        for axis in (0, 1):
            for side in (1, -1):
                grid = np.zeros((68, 80))
                view = np.swapaxes(grid, 0, axis)[::side]
                view[-1] = 100
                for step in (1, 2, 4, 8, 16):
                    grid += 0.25 * (neighbor(grid, step, axis) + neighbor(grid, -step, axis) - 2 * grid)
                self.assertEqual(view[0].max(), 0)
                self.assertGreater(view[-2].min(), 0)
