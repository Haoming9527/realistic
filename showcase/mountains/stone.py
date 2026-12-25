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
            field = np.pad(background.swapaxes(0, axis), ((step, step), (0, 0)), mode="reflect")
            average = 0.5 * field[step:-step] + 0.25 * (field[: -2 * step] + field[2 * step :])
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
    coord = connect(tree, "Mapping", Vector=position, Rotation=rotation, Scale=(1 / meters,) * 3)
    tile = connect(tree, "TexImage", Vector=coord.outputs[0])
    tile.image = texture
    tile.projection = "BOX"
    tile.projection_blend = 0.32
    tile.extension = "MIRROR"
    tile.interpolation = "Linear"
    return connect(tree, "RGBToBW", Color=tile.outputs["Color"]).outputs[0]
