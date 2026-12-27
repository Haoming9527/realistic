"""Keep attribution with the independently distributed parts of Realistic."""

import json
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"


class DistributionNotices(unittest.TestCase):
    def test_portable_site(self):
        credits = (WEB / "credits.txt").read_text(encoding="utf-8")
        html = (WEB / "index.html").read_text(encoding="utf-8")
        self.assertIn((ROOT / "LICENSE").read_text(encoding="utf-8"), credits)
        self.assertIn('href="credits.txt"', html)
        self.assertIn("Copyright (c) 2026 GitHub Inc.", html)
        for font in (WEB / "fonts").glob("*.woff2"):
            notice = "DMSans" if font.name.startswith("DM-Sans") else "InstrumentSerif"
            path = font.with_name(notice + "-OFL.txt")
            self.assertIn(path.name, credits)
            self.assertIn("SIL OPEN FONT LICENSE", path.read_text(encoding="utf-8"))

    def test_terrain_attribution(self):
        for path in (WEB / "index.html", WEB / "credits.txt", ROOT / "README.md", ROOT / "README_zh-CN.md"):
            self.assertIn("©swisstopo", path.read_text(encoding="utf-8"))
        with (WEB / "media/mountain.glb").open("rb") as source:
            source.seek(12)
            length, kind = struct.unpack("<I4s", source.read(8))
            self.assertEqual(kind, b"JSON")
            asset = json.loads(source.read(length))["asset"]
        self.assertIn("©swisstopo", asset["copyright"])

    def test_vendored_code(self):
        vendor = ROOT / "tests/vendor/three"
        notice = (vendor / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("three.js authors", notice.lower())
        self.assertIn("Permission is hereby granted", notice)
        dependencies = json.loads((ROOT / "package-lock.json").read_text(encoding="utf-8"))
        for name, package in dependencies["packages"].items():
            with self.subTest(package=name):
                self.assertIn(package.get("license"), {"MIT", "Apache-2.0", "BSD-3-Clause"},
                              "Review new terms and required notices before changing the allowed licenses.")
