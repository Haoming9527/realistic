"""Check the shipped vocabulary and sample natural-language diagnoses."""

import json
import os
import subprocess
import sys
import unittest
from hashlib import sha256
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "realistic" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import techniques


class TechniqueSearch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = techniques.read_index()

    def test_legacy_stdout_encoding(self):
        for options in ([], ["--json"]):
            out = subprocess.check_output(
                [sys.executable, "-BS", SCRIPTS / "techniques.py", "Camera Lag", *options],
                env={**os.environ, "PYTHONIOENCODING": "cp1252"},
                encoding="cp1252", timeout=10,
            )
            self.assertIn("Camera Lag", out)
            if options:
                self.assertIn("−", json.loads(out)[0]["action"])

    def test_terms(self):
        # Sorted category/term pairs keep both cloud-shadow applications.
        pairs = sorted(f"{e.category}\t{t}" for e in self.entries for t in e.terms)
        self.assertEqual(len(pairs), 360)
        self.assertEqual(len({e.category for e in self.entries}), 17)
        self.assertEqual(
            sha256("\n".join(pairs).encode()).hexdigest(),
            "fed84bbf40c2f4f1147175dc451da80b8ec50fbfdafffbbe4ab6b8a1919dd605",
        )
        for e in self.entries:
            self.assertTrue(
                all(len(x.split()) >= 3 for x in [e.symptom, e.action, e.check])
            )

    def test_exact_term_lookup(self):
        for e in self.entries:
            for term in e.terms:
                results = techniques.rank(self.entries, term)
                self.assertIn(e, results[:2], term)

    def test_problem_matching(self):
        for query, result in (
            ("antialiasing", "Anti-Aliasing"),
            ("pixelated edges", "Anti-Aliasing"),
            ("moiré", "Mipmapping"),
            ("moire pattern", "Mipmapping"),
            ("shimmering textures", "Mipmapping"),
            ("heat shimmer", "Heat Shimmer"),
            ("specular shimmer", "Specular Anti-Aliasing"),
            ("shader caching", "Shader Caching"),
            ("waxy faces", "Skin Shading"),
            ("wall light leak", "Light Leaking Prevention"),
            ("foot placement", "Foot IK / Foot Placement"),
            ("colour bleeding", "Color Bleeding"),
            ("GTAO", "GTAO"),
            ("texture mapping", "UV Mapping"),
            ("volumetric lighting", "Volumetric Fog"),
            ("surface subscattering", "Subsurface Scattering (SSS)"),
            ("tesselated textures", "Displacement"),
            ("inverse kinematics", "IK (Inverse Kinematics)"),
            ("skeletal animation", "Skeletal Animation"),
            ("caustics for liquid", "Water Caustics"),
            ("fractal patterns for lightning", "Lightning"),
            ("fractal tree branches", "Recursive Branching"),
            ("alpha masking for leaves", "Alpha Cutout"),
        ):
            self.assertIn(result, techniques.rank(self.entries, query)[0].terms, query)
        self.assertEqual(techniques.rank(self.entries, "zzzz"), [])

    def call(self, *argv, code=0):
        r = subprocess.run(
            [sys.executable, "-ESB", SCRIPTS / "techniques.py", "--json", *argv],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        self.assertEqual(r.returncode, code, r.stderr)
        if r.stdout.strip():
            return json.loads(r.stdout)

    def test_filter_output_and_errors(self):
        self.assertEqual(len(self.call("--list")), 17)
        for row in self.call(
            "--mode", "offline", "--category", "lighting", "--limit", "200"
        ):
            self.assertIn(row["mode"], ("both", "offline"))
            self.assertEqual(row["category"], "Lighting")
        self.assertEqual(len(self.call("Cloud Shadows", "--limit", "2")), 2)
        self.assertEqual(self.call("zzzz", code=1), [])
        self.call("--limit", "0", code=2)

    def test_delivery_modes(self):
        for mode in ("offline", "interactive"):
            for query, term in (("use anti-pixel shaders", "Anti-Aliasing"),
                                ("use PBR materials", "PBR Materials")):
                with self.subTest(mode=mode, query=query):
                    result = self.call(query, "--mode", mode, "--limit", "1")
                    self.assertIn(term, result[0]["terms"])
        self.assertIn("Anti-Aliasing", self.call("jagged edges", "--mode", "offline")[0]["terms"])
        self.call("--category", "unknown", code=2)


if __name__ == "__main__":
    unittest.main()
