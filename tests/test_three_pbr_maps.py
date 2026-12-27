"""Check supplied texture bindings against the offline Three.js build."""

import subprocess
import unittest

if __package__:
    from .three_runtime import FIXTURES, requires_three
else:
    from three_runtime import FIXTURES, requires_three


@requires_three
class ThreePBRMaps(unittest.TestCase):
    def test_materials(self):
        subprocess.run(
            ["node", FIXTURES / "pbr_maps.mjs"], check=True, timeout=15
        )
