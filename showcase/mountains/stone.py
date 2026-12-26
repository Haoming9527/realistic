"""Derive a neutral rock signal for Cycles from a dry patch of SWISSIMAGE."""

import bpy
import numpy as np


def pack_sample(path, label):
    """Pack neighborhood contrast, removing scene lighting and the low-frequency slope."""
    sample = np.load(path, allow_pickle=False).astype(np.float32)
    if sample.ndim == 3:
        sample = sample[:, :, :3].mean(axis=2)
    height, width = sample.shape
    tone = np.log(np.maximum(sample, 8))
    background = tone
    for step in (1, 2, 4, 8, 16, 32, 48):
        for axis in (0, 1):
            field = np.pad(
                background.swapaxes(0, axis), ((step, step), (0, 0)), mode="reflect"
            )
            average = 0.5 * field[step:-step] + 0.25 * (
                field[: -2 * step] + field[2 * step :]
            )
            background = average.swapaxes(0, axis)
    stone = tone - background
    sigma = np.std(stone)
    signal = np.clip(0.5 + 0.22 * stone / max(sigma, 0.04), 0, 1)
    pixels = np.ones((height, width, 4), dtype=np.float32)
    pixels[:, :, :3] = signal[::-1, :, None]
    texture = bpy.data.images.new(label, width, height, alpha=False, float_buffer=False)
    texture.colorspace_settings.name = "Non-Color"
    texture.pixels.foreach_set(pixels.ravel())
    texture.pack()
    return texture


def geology(tree, connect, texture, position, meters, rotation):
    """Sample all three planes of the rock without stretching over steep cliffs."""
    coord = connect(
        tree, "Mapping", Vector=position, Rotation=rotation, Scale=(1 / meters,) * 3
    )
    tile = connect(tree, "TexImage", Vector=coord.outputs[0])
    tile.image = texture
    tile.projection = "BOX"
    tile.projection_blend = 0.32
    tile.extension = "MIRROR"
    tile.interpolation = "Linear"
    return connect(tree, "RGBToBW", Color=tile.outputs["Color"]).outputs[0]


def pack_cliff(directory):
    """Pack cavity, relief and reflectance data from one CC0 cliff survey."""
    # Keep the original alignment of all three channels in Blender. Store
    # the scan as surface properties, with no directional light in the rock.
    pixels = np.ones((1024, 1024, 4), dtype=np.float32)
    for k, suffix in enumerate(("ao", "disp", "diff")):
        path = directory / f"marble_cliff_05_{suffix}_1k.jpg"
        source = bpy.data.images.load(str(path), check_existing=False)
        try:
            if tuple(source.size) != (1024, 1024):
                raise ValueError(f"Unexpected survey size in {path}")
            source.colorspace_settings.name = "Non-Color"
            rgba = np.empty_like(pixels)
            source.pixels.foreach_get(rgba.ravel())
            pixels[:, :, k] = rgba[:, :, :3].mean(axis=2)
        finally:
            bpy.data.images.remove(source)
    # The actual DEM already supplies the large folds. Keep only the
    # shorter return of the scanned rock for the last few centimetres.
    z = pixels[:, :, 1]
    smooth = z.copy()
    for step in (1, 2, 4, 8, 16, 32):
        for axis in (0, 1):
            smooth = 0.5 * smooth + 0.25 * (
                np.roll(smooth, step, axis) + np.roll(smooth, -step, axis)
            )
    z[:] = np.clip(0.5 + 4.9 * (z - smooth), 0, 1)
    texture = bpy.data.images.new("Folds · marble", 1024, 1024, alpha=False)
    texture.colorspace_settings.name = "Non-Color"
    texture.pixels.foreach_set(pixels.ravel())
    texture.pack()
    return texture


def cleavage(tree, connect, texture, position, meters, tilt):
    """Follow the mineral bed through the floor, end faces and overhangs."""
    coord = connect(
        tree, "Mapping", Vector=position, Rotation=tilt, Scale=(1 / meters,) * 3
    )
    sample = connect(tree, "TexImage", Vector=coord.outputs[0])
    sample.image = texture
    sample.projection = "BOX"
    sample.projection_blend = 0.49
    sample.extension = "REPEAT"
    channels = connect(tree, "SeparateColor", Color=sample.outputs["Color"])
    return tuple(channels.outputs[k] for k in (0, 1, 2))
