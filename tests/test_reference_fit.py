"""Check framing against a ferry shelter reference and a portrait prop study."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SKILL = Path(__file__).resolve().parents[1] / "skills/realistic"
SCRIPT = SKILL / "scripts/reference_fit.py"


class ReferenceFit(unittest.TestCase):
    def cli(self, target, actual, *args, limit=8, code=0):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "target.json"
            path.write_text(json.dumps(target), encoding="utf-8")
            result = subprocess.run(
                [
                    sys.executable,
                    "-EBS",
                    SCRIPT,
                    path,
                    "-",
                    "--max-error-px",
                    str(limit),
                    *args,
                ],
                input=json.dumps(actual),
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        if code == 2:
            self.assertNotIn("Traceback", result.stderr)
            self.assertFalse(result.stdout)
            return
        report = json.loads(result.stdout)
        self.assertEqual(report["passed"], code == 0)
        return report

    def test_shelter_at_preview_scale(self):
        guide = SKILL / "references/scene/reference.md"
        section = guide.read_text(encoding="utf-8").split("## Measure framing error")[1]
        target = json.loads(section.split("```json\n")[1].split("```")[0])
        preview = {"size": [960, 540], "anchors": dict(target["anchors"])}
        self.cli(target, preview, limit=0)
        preview["anchors"]["post"] = [0.30, 0.18]
        report = self.cli(target, preview, code=1)
        self.assertEqual(report["issues"], [["post", "drift"]])
        self.assertAlmostEqual(report["points"]["post"]["delta_px"][0], 153.6)
        self.assertEqual(report["points"]["joint"]["error_px"], 0)

    def test_chair_portrait_track(self):
        target = {
            "size": [600, 900],
            "anchors": {"seat": [0.5, 0.5], "top": [0.5, 0.25]},
        }
        camera = {"eye": [0, 0, 0], "target": [0, 1, 0], "lens_mm": 36}
        track = {
            "size": [400, 600],
            "sensor_width_mm": 36,
            "anchors": {"seat": [0, 1, 0], "top": [0, 1, 0.375]},
            "frames": [dict(camera, frame=4)],
        }
        self.assertEqual(self.cli(target, track, limit=0)["frame"], 4)
        track["frames"].append(dict(camera, frame=7, anchors={"seat": [0.03, 3, 0.04]}))
        self.cli(target, track, code=2)
        self.cli(target, track, "--frame", "5", code=2)
        self.cli(target, track, "--frame", "7", limit=10)
        report = self.cli(target, track, "--frame", "7", code=1)
        self.assertEqual(report["issues"], [["seat", "drift"]])
        self.assertEqual(report["points"]["seat"]["delta_px"], [6, -8])
        track["anchors"]["top"] = [0, -1, 0]
        report = self.cli(target, track, "--frame", "4", code=1)
        self.assertEqual(report["issues"], [["top", "behind_or_at_eye"]])

    def test_unavailable_points_never_pass(self):
        target = {
            "size": [100, 100],
            "anchors": {"a": [0.1, 0.2], "b": [0.2, 0.3], "c": [0.99, 0.4]},
        }
        actual = dict(target, anchors={"b": None, "c": [1, 0.4]})
        report = self.cli(target, actual, limit=100, code=1)
        self.assertEqual(
            report["issues"], [["a", "missing"], ["b", "missing"], ["c", "offscreen"]]
        )
        self.assertEqual(report["points"]["c"]["delta_px"], [1, 0])
        self.assertNotIn("error_px", report["points"]["b"])

    def test_invalid_input(self):
        view = {"size": [100, 100], "anchors": {"post": [0.5, 0.4]}}
        for point in (None, [True, 0], [0, 1], [-0.1, 0], [0], [0, float("nan")]):
            with self.subTest(point=point):
                self.cli(dict(view, anchors={"post": point}), view, code=2)
        self.cli(dict(view, anchors={}), view, code=2)
        self.cli(view, dict(view, size=[100, 99]), code=2)
        self.cli(view, view, "--frame", "1", code=2)
        self.cli(view, view, limit=-1, code=2)
        self.cli(view, view, limit="inf", code=2)


if __name__ == "__main__":
    unittest.main()
