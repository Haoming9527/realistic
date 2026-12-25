"""Create a gentle orbit or bind a sampled projection track to a Blender camera."""

import argparse
import json
import math

import projection
import rail


def orbit(
    eye, target, *, degrees=18, frames=120, lens_mm=40, sensor=36, size=(1920, 1080)
):
    """Arc around a fixed subject in metres, keeping radius and eye height constant."""
    if type(frames) is not int or frames < 2 or not projection.number(degrees):
        raise ValueError("Use at least two frames and a finite arc angle")
    eye = projection.vector(list(eye), "eye")
    target = projection.vector(list(target), "target")
    dx, dy, _ = projection.subtract(eye, target)
    track = {
        "size": list(size),
        "sensor_width_mm": sensor,
        "anchors": {"subject": target},
        "frames": [],
    }
    for index in range(frames):
        t = index / (frames - 1)
        # Quintic easing has zero velocity and acceleration at both endpoints.
        angle = math.radians(degrees) * t**3 * (10 + t * (6 * t - 15))
        c, s = math.cos(angle), math.sin(angle)
        position = [target[0] + c * dx - s * dy, target[1] + s * dx + c * dy, eye[2]]
        track["frames"].append(
            {"frame": index + 1, "eye": position, "target": target, "lens_mm": lens_mm}
        )
    projection.validate(track)
    return track


def blender_camera(scene, track, name="Director"):
    """Add an editable, unparented camera for one shot. Leave scene settings alone."""
    import bpy
    from mathutils import Matrix, Vector

    poses = rail.sample(track)["frames"]
    if any(f.get("cut") for f in poses[1:]):
        raise ValueError("Use a separate camera per shot")
    if track["sensor_width_mm"] < 1 or any(p["lens_mm"] < 1 for p in poses):
        raise ValueError(
            "Blender needs at least 1 mm for sensor width and focal length"
        )
    data = bpy.data.cameras.new(name)
    data.sensor_fit = "HORIZONTAL"
    data.sensor_width = track["sensor_width_mm"]
    camera = bpy.data.objects.new(name, data)
    scene.collection.objects.link(camera)
    camera.rotation_mode = "QUATERNION"
    previous = None
    for pose in poses:
        camera.location = pose["eye"]
        back = Vector(projection.subtract(pose["eye"], pose["target"])).normalized()
        right = Vector(pose.get("up", [0, 0, 1])).cross(back).normalized()
        rotation = Matrix((right, back.cross(right), back)).transposed().to_quaternion()
        if previous is not None and previous.dot(rotation) < 0:
            rotation.negate()
        previous = rotation
        camera.rotation_quaternion = rotation
        data.lens = pose["lens_mm"]
        camera.keyframe_insert("location", frame=pose["frame"])
        camera.keyframe_insert("rotation_quaternion", frame=pose["frame"])
        data.keyframe_insert("lens", frame=pose["frame"])
    # The rail is already eased. Avoid adding a second ease on every subframe.
    for block in (camera, data):
        animation = block.animation_data
        action = animation.action
        if bpy.app.version >= (4, 4, 0):
            curves = (
                action.layers[0].strips[0].channelbag(animation.action_slot).fcurves
            )
        else:
            curves = action.fcurves
        for curve in curves:
            for key in curve.keyframe_points:
                key.interpolation = "LINEAR"
    scene.frame_set(scene.frame_current, subframe=scene.frame_subframe)
    return camera


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--eye", nargs=3, type=float, required=True)
    cli.add_argument("--target", nargs=3, type=float, required=True)
    cli.add_argument("--degrees", type=float, default=18)
    cli.add_argument("--frames", type=int, default=120)
    cli.add_argument("--lens-mm", type=float, default=40)
    cli.add_argument("--sensor", type=float, default=36)
    cli.add_argument("--size", nargs=2, type=int, default=[1920, 1080])
    try:
        print(json.dumps(orbit(**vars(cli.parse_args())), allow_nan=False))
    except (ValueError, OverflowError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
