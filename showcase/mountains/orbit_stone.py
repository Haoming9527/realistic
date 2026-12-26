"""Build the WebGL rock detail tile from terrain.py's SWISSIMAGE sample (©swisstopo)."""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image


def smooth(field, steps, mode="reflect"):
    """Apply a separable three-tap filter at successively wider spacings."""
    for step in steps:
        for axis in (0, 1):
            rows = field.swapaxes(0, axis)
            pad = np.pad(rows, ((step, step), (0, 0)), mode=mode)
            blurred = 0.5 * rows + 0.25 * (pad[: -2 * step] + pad[2 * step :])
            field = blurred.swapaxes(0, axis)
    return field


def tile(field, size):
    """Crossfade strips a tile apart, keeping the same variance in the overlap."""
    for axis in (0, 1):
        rows = field.swapaxes(0, axis)
        overlap = len(rows) - size
        t = (np.arange(overlap, dtype=np.float32)[:, None] + 0.5) / overlap
        weight = 0.5 - 0.5 * np.cos(t * np.pi)
        result = rows[:size].copy()
        result[:overlap] = (
            weight * rows[:overlap] + (1 - weight) * rows[size:]
        ) / np.sqrt(weight**2 + (1 - weight) ** 2)
        field = result.swapaxes(0, axis)
    return field


def pack(survey):
    """R stores local brightness. G and B approximate relief slopes right and down."""
    if survey.shape != (2048, 2048, 3) or survey.dtype != np.uint8:
        raise ValueError("Expected the 2048 × 2048 RGB survey from terrain.py")

    # This outcrop avoids deep shadows at the foot of the wall. Keep 102.4 m
    # at the survey's 10 cm spacing, with an extra 25.6 m to blend each edge.
    gray = survey[32:1312, 496:1776].mean(axis=2, dtype=np.float32)
    tone = np.log(np.maximum(gray, 32))
    steps = (1, 2, 4, 8, 16, 32, 32)
    detail = tone - smooth(tone, steps)
    # Equalize local contrast without amplifying noise in flat, pale rock.
    rms = np.sqrt(smooth(detail**2, steps) + 0.075**2)
    detail = tile(detail / rms, 1024)
    detail = 0.55 * detail + 0.45 * smooth(detail, (1,), "wrap")

    # Combine broad ledges and fine fractures before taking the gradient.
    relief = smooth(detail, (1,), "wrap") + 1.2 * smooth(detail, (1, 2, 4), "wrap")
    dx = np.roll(relief, -1, 1) - np.roll(relief, 1, 1)
    dy = np.roll(relief, -1, 0) - np.roll(relief, 1, 0)
    slope = np.sqrt((dx.var() + dy.var()) / 2)
    if slope == 0:
        raise ValueError("The survey contains no rock detail")
    packed = np.stack(
        (0.36 * detail / detail.std(), 0.235 * dx / slope, 0.235 * dy / slope),
        axis=2,
    )
    packed = 120 * np.tanh(packed)
    packed -= packed.mean(axis=(0, 1), dtype=np.float64)
    # Place the wrap on low-contrast JPEG block boundaries in this sample.
    packed = np.roll(packed, (-392, 48), axis=(0, 1))
    return np.clip(np.rint(127.5 + packed), 0, 255).astype(np.uint8)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("survey", type=Path, help="detail/rock.npy from terrain.py")
    parser.add_argument("output", type=Path, help="mountain-rock.jpg")
    args = parser.parse_args()
    data = pack(np.load(args.survey, allow_pickle=False))
    # Each channel carries independent data. Preserve all three at full resolution.
    Image.fromarray(data).save(
        args.output, "JPEG", quality=90, subsampling=0, optimize=True
    )


if __name__ == "__main__":
    main()
