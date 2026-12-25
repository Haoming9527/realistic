"""Scene-linear metering and reproducible camera response for one Blender shot."""

import itertools
import math
from statistics import median


def meter(rgb):
    """Robust luminance of sampled scene-linear sRGB triplets, before exposure."""
    values = []
    for r, g, b in rgb:
        if not all(map(math.isfinite, (r, g, b))):
            raise ValueError("Use finite RGB samples")
        values.append(max(0.0, 0.2126 * r + 0.7152 * g + 0.0722 * b))
    if not values:
        raise ValueError("Meter a visible surface")
    return median(values)


class Response:
    """Keep one controller per continuous take. Time in seconds, distance in metres."""

    def __init__(self, *, reference=0.18, limit=2.0, close=0.22, open_up=0.95):
        if not all(math.isfinite(x) and x > 0 for x in (reference, close, open_up)):
            raise ValueError("Choose a positive reference and response times")
        if not math.isfinite(limit) or not 0 <= limit <= 10:
            raise ValueError("Exposure limit must be between 0 and 10 stops")
        self.reference, self.limit = reference, limit
        self.close, self.open_up = close, open_up
        self.ev = self.phase = self.gait = 0.0

    def step(self, luminance, dt, metres=0.0):
        """Return relative exposure in stops and local right/up offsets in metres."""
        if not all(math.isfinite(x) and x >= 0 for x in (luminance, dt, metres)):
            raise ValueError("Use nonnegative finite light, time and distance")
        if not dt and metres:
            raise ValueError("Distance requires elapsed time")
        if dt:
            stops = (
                math.log2(self.reference) - math.log2(luminance)
                if luminance
                else self.limit
            )
            target = max(-self.limit, min(self.limit, stops))
            tau = self.close if target < self.ev else self.open_up
            self.ev += (target - self.ev) * -math.expm1(-dt / tau)
            self.phase += math.pi * metres / 0.75
            self.gait += (min(1.0, metres / dt / 1.35) - self.gait) * -math.expm1(
                -dt / 0.12
            )
        return (
            self.ev,
            self.gait * 0.007 * math.sin(self.phase),
            self.gait * 0.011 * math.sin(2 * self.phase),
        )


def blender_shot(
    scene, track, luminances, *, walking=False, focus_m=None, f_stop=5.6, **response
):
    """Create one editable camera and key display exposure on a fresh scene."""
    import director
    import rail
    from mathutils import Vector

    animation = scene.animation_data
    if animation is not None:
        path = scene.view_settings.path_from_id("exposure")
        if any(curve.data_path == path for curve in animation.drivers):
            raise ValueError("The scene already drives exposure")
        action = animation.action
        if action and hasattr(action, "layers"):
            # Layered actions in Blender 4.4+ expose curves per animation slot.
            curves = (
                curve
                for layer in action.layers
                for strip in layer.strips
                if animation.action_slot
                for bag in [strip.channelbag(animation.action_slot)]
                if bag is not None
                for curve in bag.fcurves
            )
        else:
            curves = action.fcurves if action else ()
        if any(curve.data_path == path for curve in curves):
            raise ValueError("Use a fresh scene without existing exposure keys")
    if focus_m is not None and not all(
        math.isfinite(x) and x > 0 for x in (focus_m, f_stop)
    ):
        raise ValueError("Use a positive focus distance and aperture")
    poses = rail.sample(track)["frames"]
    if len(poses) != len(luminances) or any(p.get("cut") for p in poses[1:]):
        raise ValueError("Supply one meter value per frame of a single continuous shot")
    dt = scene.render.fps_base / scene.render.fps
    base = scene.view_settings.exposure
    controller = Response(**response)
    previous = None
    adjusted, keys = [], []
    for pose, luminance in zip(poses, luminances):
        eye, target = Vector(pose["eye"]), Vector(pose["target"])
        travel = (eye - previous).length if walking and previous is not None else 0.0
        ev, x, y = controller.step(luminance, dt if previous is not None else 0, travel)
        previous = eye
        back = (eye - target).normalized()
        right = Vector(pose.get("up", [0, 0, 1])).cross(back).normalized()
        shift = right * x + back.cross(right) * y
        adjusted.append(dict(pose, eye=list(eye + shift), target=list(target + shift)))
        keys.append((pose["frame"], base + ev))

    camera = director.blender_camera(scene, dict(track, frames=adjusted))
    if focus_m is not None:
        dof = camera.data.dof
        dof.use_dof = True
        dof.focus_distance = focus_m
        dof.aperture_fstop = f_stop
    for frame, exposure in keys:
        scene.view_settings.exposure = exposure
        scene.view_settings.keyframe_insert("exposure", frame=frame)
    scene.frame_set(scene.frame_current, subframe=scene.frame_subframe)
    return camera


def readings(anchors):
    """Densify sparse (frame, luminance) pairs by linear interpolation in stops."""
    keys = list(anchors)
    if not keys or any(
        type(f) is not int or not math.isfinite(y) or y <= 0 for f, y in keys
    ):
        raise ValueError("Use integer frames and positive linear luminances")
    result = []
    for (a, left), (b, right) in itertools.pairwise(keys):
        if b <= a:
            raise ValueError("Use increasing frame numbers")
        start = math.log2(left)
        slope = (math.log2(right) - start) / (b - a)
        result.extend(2 ** (start + i * slope) for i in range(b - a))
    return result + [keys[-1][1]]


def lens_falloff(image, corner_stops=0.0):
    """Return a new scene-linear float Blender image. Zero bypasses the pass."""
    if not math.isfinite(corner_stops) or not 0 <= corner_stops <= 4:
        raise ValueError("Use 0 to 4 stops of lens falloff")
    if corner_stops == 0:
        return image
    import bpy
    import numpy as np

    width, height = image.size
    if not image.is_float or image.channels != 4 or min(width, height) < 1:
        raise ValueError("Supply a loaded, linear, floating-point RGBA image")
    pixels = np.empty((height, width, 4), dtype=np.float32)
    image.pixels.foreach_get(pixels.ravel())
    x = 2 * np.arange(width, dtype=np.float32) + 1 - width
    y = 2 * np.arange(height, dtype=np.float32) + 1 - height
    r2 = (x**2 + y[:, None] ** 2) / float(width**2 + height**2)
    pixels[:, :, :3] /= (1 + (2 ** (corner_stops / 2) - 1) * r2[:, :, None]) ** 2
    output = bpy.data.images.new(
        "Lens falloff", width, height, alpha=True, float_buffer=True
    )
    output.alpha_mode = image.alpha_mode
    output.pixels.foreach_set(pixels.ravel())
    output.update()
    return output
