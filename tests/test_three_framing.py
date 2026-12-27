"""Run joint visibility checks using the project's offline Three.js build."""

import subprocess
import unittest

if __package__:
    from .three_runtime import FIXTURES, requires_three
else:
    from three_runtime import FIXTURES, requires_three


@requires_three
class JointVisibility(unittest.TestCase):
    def test_camera_rays(self):
        subprocess.run(
            ["node", FIXTURES / "framing.mjs"], check=True, timeout=15
        )
