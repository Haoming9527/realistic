"""Offline tests plus optional UE_ROOT reflection checks. See guide for native smoke."""

import base64
import importlib.util
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, call, patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "realistic" / "scripts"


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


stage = load("ue_stage", "unreal/ue_stage.py")
projection = load("ue_reference_projection", "projection.py")


class Framing(unittest.TestCase):
    def test_director_matches_two_scales_and_aspects(self):
        for eye, target, size, lens in [
            ([-0.25, -0.5, 1.15], [0, 0, 0.93], [720, 1280], 65),
            ([20, 50, 9], [-5, 10, 12], [1920, 1080], 24),
        ]:
            key = dict(frame=10, eye=eye, target=target, lens_mm=lens)
            track = dict(frames=[key], sensor_width_mm=32, size=size)
            offsets = {"rim": [target[0] + 0.06, target[1], target[2] + 0.03]}
            ref = projection.project(key, size, 32, offsets)["rim"]
            shot = stage.Shot.from_track(track, 10)
            result = shot.project(stage.from_blender(offsets["rim"]))
            self.assertAlmostEqual(result["depth_m"], ref["depth_m"])
            for a, b in zip(result["pixel"], ref["xy_px"]):
                self.assertAlmostEqual(a, b)
            with self.assertRaises(ValueError):
                stage.Shot.from_track(track, 11)

    def test_projection_and_solar_direction(self):
        shot = stage.Shot((0, 0, 2), (0, 4, 2))
        self.assertEqual(shot.angles, (0, 90))
        self.assertFalse(shot.project((3, 0, 1))["in_frame"])
        self.assertIsNone(shot.project((1, -2, 2))["pixel"])
        self.assertEqual(stage.sun_angles((270, 25, 700)), (-25, 90, 700))
        with self.assertRaises(ValueError):
            stage.sun_angles((45, -1, 80))
        with self.assertRaises(ValueError):
            stage.Shot((0, 0, 0), (0, 0, 0))
        with self.assertRaises(ValueError):
            stage.Shot((0, 0, 0), (0, 1, 1), focal_mm=float("nan"))

    def test_physical_test_regions(self):
        shot = stage.Shot((0, 0, 1), (2, 0, 1), focal_mm=36)
        self.assertEqual(shot.patch(shot.target), [632, 352, 16, 16])
        with self.assertRaises(ValueError):
            shot.patch((2, 0.999, 1))
        with self.assertRaises(ValueError):
            shot.patch((-1, 0, 1))


class MockEditor(unittest.TestCase):
    def setUp(self):
        ue = self.ue = Mock()
        context = patch.dict(sys.modules, {"unreal": ue})
        context.start()
        self.addCleanup(context.stop)
        self.editor = ue.get_editor_subsystem.return_value
        self.editor.get_active_viewport_config_key.return_value = "Viewport1"
        self.editor.get_pilot_level_actor.return_value = None
        self.cam, self.sun = Mock(), Mock()
        self.editor.spawn_actor_from_class.side_effect = [self.cam, self.sun]
        self.cine = self.cam.get_cine_camera_component.return_value
        self.settings = {}
        ue.CameraFilmbackSettings.side_effect = Mock
        self.cine.set_editor_property.side_effect = self.settings.__setitem__
        self.cine.get_editor_property.side_effect = self.settings.__getitem__
        self.cine.get_world_transform.return_value.is_near_equal.return_value = True
        self.shot = stage.Shot((1, 0, 2), (4, 0, 2), (1, 1))

    def test_setup_light_focus_and_blocker(self):
        ue = self.ue
        rig = stage.Rig(self.shot, sun=(35, 15, 2700))
        ue.CameraFocusSettings.assert_called_once_with(
            focus_method=ue.CameraFocusMethod.MANUAL,
            manual_focus_distance=300.0,
            smooth_focus_changes=False,
        )
        ue.Vector.assert_any_call(100, 0, 200)
        self.sun.get_editor_property.return_value.set_intensity.assert_called_with(2700)
        actor, mesh = Mock(), Mock()
        actor.get_components_by_class.return_value = [mesh]
        mesh.get_materials.return_value = [None]
        ue.SystemLibrary.line_trace_single.side_effect = [Mock(), None]
        checks = rig.inspect(actor, {"a": (4, 0, 2), "b": (4, 0.1, 2),
                                     "c": (-4, 0, 2)}, "Visibility")
        self.assertEqual(checks["materials"], [[None]])
        self.assertEqual([a["blocked"] for a in checks["anchors"].values()],
                         [True, False, None])
        rig.close()
        self.assertEqual(self.editor.destroy_actor.call_args_list,
                         [call(self.sun), call(self.cam)])

    def test_failure_restores_selection_and_removes_only_camera(self):
        self.cine.get_editor_property.side_effect = [50]
        with self.assertRaises(ValueError):
            stage.Rig(self.shot)
        self.editor.destroy_actor.assert_called_once_with(self.cam)
        self.editor.set_selected_level_actors.assert_called_once_with(
            self.editor.get_selected_level_actors.return_value
        )

    def test_changed_framing_stops_traces_and_captures_until_restored(self):
        shot = stage.Shot((1, 0, 2), (4, 0, 2), (720, 1280))
        rig = stage.Rig(shot)
        pose = self.cine.get_world_transform.return_value
        moved = Mock()
        moved.is_near_equal.return_value = False
        actor = Mock()
        actor.get_components_by_class.return_value = []
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "portrait.png"
            for change in [
                patch.dict(self.settings, current_focal_length=70),
                patch.dict(self.settings, constrain_aspect_ratio=False),
                patch.object(self.settings["filmback"], "sensor_width", 24),
                patch.object(self.settings["filmback"], "sensor_height", 36),
                patch.object(self.cine, "get_world_transform", return_value=moved),
            ]:
                with change:
                    with self.assertRaises(RuntimeError):
                        rig.inspect(actor, {"center": shot.target}, "Visibility")
                    with self.assertRaises(RuntimeError):
                        rig.capture(path)
            moved.is_near_equal.assert_called_with(pose)
            self.ue.SystemLibrary.line_trace_single.assert_not_called()
            self.ue.AutomationLibrary.take_high_res_screenshot.assert_not_called()
            rig.inspect(actor, {"center": shot.target}, "Visibility")
            self.ue.SystemLibrary.line_trace_single.assert_called_once()
            rig.capture(path)
            self.ue.AutomationLibrary.take_high_res_screenshot.assert_called_once()
            rig.close()

    def test_async_capture_contract(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "preview café.png"
            rig = stage.Rig(self.shot)
            path.write_bytes(b"previous")
            with self.assertRaises(FileExistsError):
                rig.capture(path)
            path.unlink()
            task = rig.capture(path)
            call = self.ue.AutomationLibrary.take_high_res_screenshot.call_args
            self.assertEqual(call.args[2], path.resolve().as_posix())
            task.is_task_done.return_value = False
            with self.assertRaises(RuntimeError):
                rig.close()
            task.is_task_done.return_value = True
            path.write_bytes(base64.b64decode(
                "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk"
                "+A8AAQUBAScY42YAAAAASUVORK5CYII="
            ))
            self.assertEqual(rig.result(), path.resolve())
            with self.assertRaises(ValueError):
                stage.check_png(path, (720, 1280))
            path.write_bytes(path.read_bytes()[:-4])
            with self.assertRaises(ValueError):
                rig.result()
            rig.close()

    def test_invalid_viewports_do_not_queue_or_steal_locks(self):
        with tempfile.TemporaryDirectory() as folder:
            rig = stage.Rig(self.shot)
            for viewport, pilot, exact in [
                ("None", None, True), ("Viewport1", self.cam, True), ("Viewport1", None, False)
            ]:
                self.editor.get_active_viewport_config_key.return_value = viewport
                self.editor.get_pilot_level_actor.return_value = pilot
                self.editor.get_exact_camera_view.return_value = exact
                with self.assertRaises(RuntimeError):
                    rig.capture(Path(folder) / "unused.png")
            self.ue.AutomationLibrary.take_high_res_screenshot.assert_not_called()
            rig.close()

    def test_unbound_capture_task_still_allows_cleanup(self):
        with tempfile.TemporaryDirectory() as folder:
            rig = stage.Rig(self.shot)
            task = self.ue.AutomationLibrary.take_high_res_screenshot.return_value
            task.is_valid_task.return_value = False
            task.is_task_done.return_value = False
            with self.assertRaisesRegex(RuntimeError, "did not start"):
                rig.capture(Path(folder) / "failed.png")
            self.assertIsNone(rig.task)
            rig.close()
            self.editor.destroy_actor.assert_called_once_with(self.cam)


@unittest.skipUnless(os.environ.get("UE_ROOT"), "Set UE_ROOT to a UE source checkout")
class EngineHeaders(unittest.TestCase):
    """Check the actual reflected declarations, without building or importing Unreal."""

    def source(self, relative):
        path = Path(os.environ["UE_ROOT"]) / "Engine" / "Source" / relative
        return path.read_text(encoding="utf-8-sig")

    def reflected(self, header, method):
        match = re.search(
            r"UFUNCTION\([^\n]*(?:BlueprintCallable|BlueprintPure)[^\n]*\)\s+"
            r"[^;{}()]+\b" + method + r"\(([^;{}]*)\)", header,
        )
        self.assertIsNotNone(match, f"Missing reflected {method}")
        return match[1]

    def test_automation_task_and_viewport(self):
        lib = self.source("Developer/FunctionalTesting/Public/AutomationBlueprintFunctionLibrary.h")
        self.assertTrue(re.search(r'ScriptName\s*=\s*"AutomationLibrary"', lib),
                        "Missing AutomationLibrary Python name")
        args = self.reflected(lib, "TakeHighResScreenshot")
        self.assertRegex(args, r"int32 ResX,\s*int32 ResY,\s*FString Filename,")
        for arg in ("Camera", "bCaptureHDR", "Delay", "bForceGameView"):
            self.assertRegex(args, rf"\b{arg}\s*=")
        for name in ("IsValidTask", "IsTaskDone"):
            self.reflected(lib, name)
        viewport = self.source("Editor/LevelEditor/Public/LevelEditorSubsystem.h")
        for name in ("GetActiveViewportConfigKey", "GetPilotLevelActor"):
            self.reflected(viewport, name)

    def test_editor_and_camera_properties(self):
        editor = self.source("Editor/UnrealEd/Public/Subsystems/EditorActorSubsystem.h")
        args = self.reflected(editor, "SpawnActorFromClass")
        self.assertRegex(args, r"ActorClass,.*Location,.*Rotation.*bool bTransient")
        for name in ("GetSelectedLevelActors", "SetSelectedLevelActors", "DestroyActor"):
            self.reflected(editor, name)
        self.reflected(self.source("Runtime/CinematicCamera/Public/CineCameraActor.h"),
                       "GetCineCameraComponent")
        cine = self.source("Runtime/CinematicCamera/Public/CineCameraComponent.h")
        for name in ("CurrentFocalLength", "Filmback", "FocusSettings"):
            self.assertTrue(
                re.search(rf"UPROPERTY\([^\n]*EditAnywhere[^\n]*\)\s+\w+ {name};", cine),
                f"Missing editable camera property {name}",
            )

    def test_geometry_material_and_light_calls(self):
        base = "Runtime/Engine/Classes/"
        kismet = self.source(base + "Kismet/KismetSystemLibrary.h")
        self.assertTrue(re.search(r'ScriptName\s*=\s*"SystemLibrary"', kismet),
                        "Missing SystemLibrary Python name")
        args = self.reflected(kismet, "LineTraceSingle")
        self.assertRegex(args, r"WorldContextObject,.*Start,.*End,.*TraceChannel,.*"
                               r"bTraceComplex,.*ActorsToIgnore,.*DrawDebugType,.*OutHit,")
        actor = self.source(base + "GameFramework/Actor.h")
        self.assertTrue(re.search(r'ScriptName\s*=\s*"GetComponentsByClass"', actor),
                        "Missing GetComponentsByClass Python name")
        for cls, method in (("Mesh", "GetMaterials"), ("Light", "SetIntensity"),
                            ("Scene", "SetMobility")):
            self.reflected(self.source(f"{base}Components/{cls}Component.h"), method)
