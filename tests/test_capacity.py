"""Run the production budget check against an isolated output directory."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPT = Path(__file__).resolve().parents[1] / "skills/realistic/scripts/capacity.py"


class Capacity(unittest.TestCase):
    def check(self, status, *args, remaining=0, scratch=0):
        with TemporaryDirectory() as output:
            result = subprocess.run(
                [sys.executable, "-IB", str(SCRIPT), output, "--jobs", "4", "--remaining",
                 str(remaining), "--reserve", "0", "--scratch", str(scratch), *args],
                capture_output=True, text=True,
            )
            self.assertEqual(list(Path(output).iterdir()), [])
            self.assertEqual(result.returncode, status, result.stderr)
            if status != 2:
                return json.loads(result.stdout)

    def test_separate_pools(self):
        report = self.check(1, "--pool", "ram", "50", "10", "--pool", "gpu", "25", "10",
                            "--metric", "bytes", "90", "70")
        self.assertEqual(report["max_jobs"], 2)
        self.assertEqual(report["delta"], {"bytes": -20})

    def test_unified_exact_fit(self):
        self.assertEqual(self.check(0, "--pool", "shared", "40", "10")["max_jobs"], 4)

    def test_storage_only(self):
        self.assertFalse(self.check(0)["memory_checked"])
        self.assertEqual(self.check(1, remaining=10**30)["max_jobs"], 0)
        self.assertEqual(self.check(1, scratch=10**30)["max_jobs"], 0)

    def test_invalid(self):
        self.check(2, "--pool", "gpu", "100", "0")
        self.check(2, "--pool", "ram", "3", "1", "--pool", "ram", "3", "2")
        self.check(2, remaining=-1)
