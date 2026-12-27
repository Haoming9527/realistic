"""Meter-based UE5 shot planning. Only Rig needs Unreal Editor Python."""

from dataclasses import dataclass
from math import atan2, cos, degrees, dist, hypot, isclose, isfinite, radians, sin, tan
from pathlib import Path
import struct
from sys import float_info


def _triple(values):
    x, y, z = map(float, values)
    if not all(map(isfinite, (x, y, z))):
        raise ValueError("Expected three finite coordinates")
    return x, y, z


def _cm(point):
    return tuple(v * 100 for v in _triple(point))


def _snap_edge(pixel, extent):
    """Remove projection roundoff at the two boundaries of a pixel axis."""
    tolerance = 8 * float_info.epsilon * extent
    if abs(pixel) <= tolerance:
        return 0.0
    if abs(pixel - extent) <= tolerance:
        return float(extent)
    return pixel


def from_blender(point):
    """Swap Blender X and Y to preserve image handedness in UE's left-handed world."""
    x, y, z = _triple(point)
    return y, x, z


@dataclass(frozen=True)
class Shot:
    """UE axes (+X forward, +Y right, +Z up), meters, no roll, square pixels."""

    eye: tuple
    target: tuple
    resolution: tuple = (1280, 720)
    focal_mm: float = 35
    sensor_mm: float = 36

    def __post_init__(self):
        object.__setattr__(self, "eye", _triple(self.eye))
        object.__setattr__(self, "target", _triple(self.target))
        width, height = self.resolution
        if not all(type(n) is int and n > 0 for n in (width, height)):
            raise ValueError("Expected positive integer dimensions")
        object.__setattr__(self, "resolution", (width, height))
        if not all(isfinite(n) and n > 0 for n in (self.focal_mm, self.sensor_mm)):
            raise ValueError("Expected a positive focal length and sensor width")
        if dist(self.eye, self.target) < 1e-6:
            raise ValueError("Camera eye and target must differ")

    @classmethod
    def from_horizontal_fov(cls, eye, target, resolution, fov_deg, sensor_mm=36):
        """Match the effective horizontal field of a perspective viewport."""
        if not isfinite(fov_deg) or not 0 < fov_deg < 180:
            raise ValueError("Horizontal field of view must be between 0 and 180 degrees")
        return cls(eye, target, resolution, sensor_mm / (2 * tan(radians(fov_deg) / 2)), sensor_mm)

    @classmethod
    def from_track(cls, track, frame):
        """Sample one exact, Z-up director.py pose. Never interpolate silently."""
        keys = [key for key in track["frames"] if key["frame"] == frame]
        if len(keys) != 1:
            raise ValueError("Expected one exact frame")
        pose = keys[0]
        if tuple(pose.get("up", (0, 0, 1))) != (0, 0, 1):
            raise ValueError("Rolled cameras require a custom orientation")
        return cls(from_blender(pose["eye"]), from_blender(pose["target"]),
                   tuple(track["size"]), pose["lens_mm"], track["sensor_width_mm"])

    @property
    def angles(self):
        x, y, z = (b - a for a, b in zip(self.eye, self.target))
        return degrees(atan2(z, hypot(x, y))), degrees(atan2(y, x))

    def project(self, point):
        """Ideal filmback projection, before near clipping, occlusion or lens effects."""
        pitch, yaw = map(radians, self.angles)
        x, y, z = (b - a for a, b in zip(self.eye, _triple(point)))
        horizontal = x * cos(yaw) + y * sin(yaw)
        forward = horizontal * cos(pitch) + z * sin(pitch)
        if forward <= 1e-8:
            return {"depth_m": forward, "pixel": None, "in_frame": False}
        right = y * cos(yaw) - x * sin(yaw)
        up = z * cos(pitch) - horizontal * sin(pitch)
        w, h = self.resolution
        scale = w * self.focal_mm / (forward * self.sensor_mm)
        u = _snap_edge(w * 0.5 + scale * right, w)
        v = _snap_edge(h * 0.5 - scale * up, h)
        return {"depth_m": forward, "pixel": (u, v), "in_frame": 0 <= u < w and 0 <= v < h}

    def framing(self, landmarks):
        """Report the edge crossed by each requested point, separately from occlusion."""
        if not landmarks:
            raise ValueError("Choose the landmarks that must be readable")
        w, h = self.resolution
        checks = {}
        for name, point in landmarks.items():
            view = self.project(point)
            if view["pixel"] is None:
                outside = ["at_or_behind_eye"]
            else:
                x, y = view["pixel"]
                outside = [edge for edge, crossed in (
                    ("left", x < 0), ("right", x >= w), ("top", y < 0), ("bottom", y >= h)
                ) if crossed]
            checks[name] = dict(view, outside=outside)
        return checks

    def patch(self, point, size=16):
        """Propose a square pixel region for validate_scene.py without clipping it."""
        view = self.project(point)
        if not view["in_frame"] or type(size) is not int or size < 1:
            raise ValueError("Use an in-frame anchor and a positive pixel size")
        left, top = (int(p) - size // 2 for p in view["pixel"])
        w, h = self.resolution
        if min(left, top) < 0 or left + size > w or top + size > h:
            raise ValueError("Patch crosses the image edge")
        return [left, top, size, size]


def sun_angles(sun):
    """Return pitch, yaw along incoming rays and direct normal illuminance."""
    azimuth, elevation, lux = _triple(sun)
    if not (0 < elevation <= 90 and lux > 0):
        raise ValueError("Sun needs a positive lux value and 0 < elevation <= 90")
    return -elevation, (azimuth % 360) - 180, lux


def check_png(path, resolution):
    """Check PNG framing and completion. Decode and inspect separately for quality."""
    with Path(path).open("rb") as f:
        header = f.read(24)
        if header[:16] != b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR" or len(header) != 24:
            raise ValueError("Missing or invalid PNG header")
        if struct.unpack(">II", header[16:24]) != tuple(resolution):
            raise ValueError("Wrong capture resolution")
        f.seek(-12, 2)
        if f.read() != b"\0\0\0\0IEND\xaeB`\x82":
            raise ValueError("Unfinished PNG")
    return Path(path)


class Rig:
    """Own transient actors in one open editor level. Keep alive through capture."""

    def __init__(self, shot, sun=None):
        light = None if sun is None else sun_angles(sun)
        import unreal as ue

        self.ue = ue
        self.shot = shot
        self.editor = ue.get_editor_subsystem(ue.EditorActorSubsystem)
        self.owned = []
        self.task = None
        selected = self.editor.get_selected_level_actors()
        try:
            self.camera = self._spawn(ue.CineCameraActor, shot.angles)
            cine = self.camera.get_cine_camera_component()
            width, height = shot.resolution
            filmback = ue.CameraFilmbackSettings(
                sensor_width=shot.sensor_mm,
                sensor_height=shot.sensor_mm * height / width,
            )
            cine.set_editor_property("filmback", filmback)
            cine.set_editor_property("constrain_aspect_ratio", True)
            cine.set_editor_property("current_focal_length", shot.focal_mm)
            if not isclose(cine.get_editor_property("current_focal_length"),
                           shot.focal_mm, abs_tol=0.001):
                raise ValueError("Choose a focal length within the camera lens limits")
            cine.set_editor_property("focus_settings", ue.CameraFocusSettings(
                focus_method=ue.CameraFocusMethod.MANUAL,
                manual_focus_distance=100 * dist(shot.eye, shot.target),
                smooth_focus_changes=False,
            ))
            self._pose = cine.get_world_transform()
            if light is not None:
                self.sun = self._spawn(ue.DirectionalLight, light[:2])
                component = self.sun.get_editor_property("light_component")
                component.set_mobility(ue.ComponentMobility.MOVABLE)
                component.set_intensity(light[2])
        except Exception:
            self.close()
            raise
        finally:
            self.editor.set_selected_level_actors(selected)

    def _spawn(self, cls, angles):
        ue = self.ue
        actor = self.editor.spawn_actor_from_class(
            cls, ue.Vector(*_cm(self.shot.eye)),
            ue.Rotator(pitch=angles[0], yaw=angles[1]), transient=True,
        )
        if actor is None:
            raise RuntimeError(f"Cannot create {cls} in current level")
        self.owned.append(actor)
        return actor

    def _check_framing(self):
        """Reject editor changes that invalidate the planned landmark pixels."""
        cine = self.camera.get_cine_camera_component()
        if not cine.get_world_transform().is_near_equal(self._pose):
            raise RuntimeError("Camera moved. Restore its pose or stage a new shot.")
        film = cine.get_editor_property("filmback")
        width, height = self.shot.resolution
        if (not cine.get_editor_property("constrain_aspect_ratio")
                or not isclose(film.sensor_width, self.shot.sensor_mm, rel_tol=1e-6)
                or not isclose(film.sensor_height, self.shot.sensor_mm * height / width,
                               rel_tol=1e-6)
                or not isclose(cine.get_editor_property("current_focal_length"),
                               self.shot.focal_mm, abs_tol=0.001)):
            raise RuntimeError("Restore the shot's lens, filmback and constrained aspect ratio.")

    def inspect(self, actor, anchors, channel):
        """Query other collision blockers to named points on one subject."""
        self._check_framing()
        ue = self.ue
        materials = [
            [m.get_path_name() if m else None for m in mesh.get_materials()]
            for mesh in actor.get_components_by_class(ue.MeshComponent)
        ]
        checks = {}
        for label, point in anchors.items():
            result = self.shot.project(point)
            result["blocked"] = None
            if result["in_frame"]:
                hit = ue.SystemLibrary.line_trace_single(
                    self.camera, ue.Vector(*_cm(self.shot.eye)), ue.Vector(*_cm(point)),
                    channel, True, [actor, *self.owned], ue.DrawDebugTrace.NONE,
                )
                result["blocked"] = hit is not None
            checks[label] = result
        return {"materials": materials, "anchors": checks}

    def capture(self, filename, delay=1.0):
        """Queue one PNG, then return control so the editor can draw."""
        if not self.owned or self.task is not None:
            raise RuntimeError("Use one active rig per capture")
        path = Path(filename).expanduser().resolve()
        if path.suffix.lower() != ".png" or not isfinite(delay) or delay < 0:
            raise ValueError("Use a PNG destination and nonnegative delay")
        if path.exists():
            raise FileExistsError(path)
        self._check_framing()
        # The editor capture command pilots the first active viewport and later
        # releases its lock. Never take over a user's or Sequencer's camera.
        level = self.ue.get_editor_subsystem(self.ue.LevelEditorSubsystem)
        key = level.get_active_viewport_config_key()
        if str(key).lower() in ("", "none"):
            raise RuntimeError("Open an active perspective level viewport")
        if level.get_pilot_level_actor(key) is not None:
            raise RuntimeError("Use an unlocked viewport without a piloted camera")
        if hasattr(level, "get_exact_camera_view") and not level.get_exact_camera_view(key):
            raise RuntimeError("Enable Exact Camera View to respect the filmback")
        path.parent.mkdir(parents=True, exist_ok=True)
        task = self.ue.AutomationLibrary.take_high_res_screenshot(
            *self.shot.resolution, path.as_posix(), camera=self.camera, delay=delay,
            force_game_view=True, capture_hdr=False,
        )
        # UE can return an unbound wrapper. Its is_task_done() stays false.
        if task is None or not task.is_valid_task():
            raise RuntimeError("Screenshot did not start. Check viewport and texture size.")
        self.path, self.task = path, task
        return task

    def result(self):
        if self.task is None or not self.task.is_task_done():
            raise RuntimeError("No completed screenshot yet")
        return check_png(self.path, self.shot.resolution)

    def close(self):
        """Release this rig's actors only after the editor finishes drawing."""
        if self.task is not None and not self.task.is_task_done():
            raise RuntimeError("Return control to the editor and wait for capture")
        for actor in self.owned[::-1]:
            if not self.editor.destroy_actor(actor):
                raise RuntimeError("Could not remove a transient actor")
            self.owned.pop()
