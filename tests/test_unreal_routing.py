"""Projected UE receiver regions must sample the intended evidence."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from skills.realistic.scripts import validate_scene
from skills.realistic.scripts.unreal.ue_stage import Shot


class UnrealRouting(unittest.TestCase):
    def test_projection_keeps_half_open_edges_despite_fov_roundoff(self):
        for w, h in [(1920, 1080), (1080, 1920)]:
            shot = Shot.from_horizontal_fov((0, 0, 0), (1, 0, 0), (w, h), 90)
            for edge, y, z, pixel, visible in [
                ("left", -1, 0, (0, h / 2), True),
                ("top", 0, h / w, (w / 2, 0), True),
                ("right", 1, 0, (w, h / 2), False),
                ("bottom", 0, -h / w, (w / 2, h), False),
            ]:
                with self.subTest(size=(w, h), edge=edge):
                    view = shot.project((1, y, z))
                    self.assertEqual(view["pixel"], pixel)
                    self.assertEqual(view["in_frame"], visible)
                    result = shot.framing({
                        "on": (1, y, z),
                        "inside": (1 + 1e-12, y, z),
                        "outside": (1 - 1e-12, y, z),
                    })
                    self.assertEqual(result["on"]["outside"], [] if visible else [edge])
                    self.assertEqual(result["inside"]["outside"], [])
                    self.assertEqual(result["outside"]["outside"], [edge])

    def test_required_contour_can_leave_frame_while_center_stays_visible(self):
        shot = Shot.from_horizontal_fov((0, 0, 1), (0, 4, 1), (900, 600), 90)
        points = {"hub": (0, 4, 1), "top": (-5, 4, 4), "back": (0, -2, 1)}
        result = shot.framing(points)
        self.assertAlmostEqual(shot.focal_mm, 18)
        self.assertEqual(result["hub"]["outside"], [])
        self.assertEqual(result["top"]["outside"], ["right", "top"])
        self.assertEqual(result["back"]["outside"], ["at_or_behind_eye"])
        self.assertAlmostEqual(result["top"]["pixel"][0], 1012.5)
        self.assertNotIn("blocked", result["hub"])
        with self.assertRaises(ValueError):
            shot.framing({})

    def test_intentional_crop_only_checks_requested_landmarks(self):
        shot = Shot.from_horizontal_fov((0, 0, 0), (1, 0, 0), (600, 900), 60, 24)
        self.assertFalse(shot.project((2, -3, -2))["in_frame"])
        self.assertEqual(shot.framing({"detail": (2, -1, -1)})["detail"]["outside"], [])
        self.assertEqual(shot.framing({"base": (2, -3, -2)})["base"]["outside"], ["left", "bottom"])
        for fov in (0, 180, float("nan"), -3):
            with self.assertRaises(ValueError):
                Shot.from_horizontal_fov(shot.eye, shot.target, shot.resolution, fov)

    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def frame(self, name, left, center, right):
        row = bytes(left) * 10 + bytes(center) * 10 + bytes(right) * 10
        (self.root / name).write_bytes(b"P6\n30 10\n255\n" + row * 10)
        return name

    def test_reflection_requires_arrival_on_the_surface(self):
        shot = Shot((0, 0, 1), (3, 0, 1), (30, 10), focal_mm=36)
        plan = validate_scene.plan(["reflection"])
        check = plan["captures"]["reflection"]
        dark, bright = (40,) * 3, (200,) * 3
        check.update(
            receiver=shot.patch((3, -1, 1), 6),
            control=shot.patch(shot.target, 6),
            arrival=shot.patch((3, 1, 1), 6),
            min_signal=100, max_drift=2,
            before=self.frame("before.ppm", bright, dark, dark),
        )
        for arrival, expected in [(bright, True), (dark, False)]:
            with self.subTest(arrival=arrival):
                check["after"] = self.frame("after.ppm", dark, dark, arrival)
                self.assertEqual(validate_scene.run(plan, self.root)["passed"], expected)

    def test_rotated_view_separates_bounce_from_a_global_tint(self):
        shot = Shot((0, 0, 1), (0, 3, 1), (30, 10), focal_mm=36)
        plan = validate_scene.plan(["bounce"])
        check = plan["captures"]["bounce"]
        cool, warm = (80, 100, 140), (140, 100, 80)
        check.update(
            receiver=shot.patch((1, 3, 1), 6),
            control=shot.patch((-1, 3, 1), 6),
            min_signal=40, max_drift=2,
            before=self.frame("before.ppm", cool, cool, cool),
        )
        for control, expected in [(cool, True), (warm, False)]:
            with self.subTest(control=control):
                check["after"] = self.frame("after.ppm", warm, cool, control)
                self.assertEqual(validate_scene.run(plan, self.root)["passed"], expected)
