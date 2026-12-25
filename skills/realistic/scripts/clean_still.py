#!/usr/bin/env python3
"""Denoise one developed RGB8 PNG into a new file. Requires NumPy and Pillow."""

import argparse
import struct
from pathlib import Path

try:
    import numpy as np
    from PIL import Image, PngImagePlugin
except ImportError:
    np = None


def neighbors(rgb, radius):
    """Yield shifted views of the interior, excluding the center."""
    _, height, width = rgb.shape
    span = radius * 2
    for y in range(span + 1):
        for x in range(span + 1):
            if (y, x) != (radius, radius):
                yield rgb[:, y : y + height - span, x : x + width - span]


def despike(rgb):
    """Replace isolated outliers only when the surrounding 5x5 area is quiet."""
    center = rgb[:, 2:-2, 2:-2]
    samples = neighbors(rgb, 2)
    low = next(samples).copy()
    high = low.copy()
    total = low.copy()
    for sample in samples:
        np.minimum(low, sample, out=low)
        np.maximum(high, sample, out=high)
        total += sample
    # A one-pixel opening in a small numeral can have a uniform inner ring.
    # Include the outer ring so nearby matching pixels protect the opening.
    span = (high - low).max(axis=0)
    outlier = np.maximum(center - high, low - center).max(axis=0) > 32
    cleaned = np.where((span <= 64) & outlier, total / 24, center)
    # On quiet surfaces, even a faint stroke can span the local color range.
    # Narrow the smoothing cutoff there, with a floor for quantization noise.
    return cleaned, np.clip(span, 6, 24)


def smooth(rgb, cutoff):
    """Use one weight per RGB neighbor. Exclude colors beyond the RMS cutoff."""
    center = rgb[:, 1:-1, 1:-1]
    total = center.copy()
    weights = np.ones(center.shape[1:], dtype=np.float32)
    for sample in neighbors(rgb, 1):
        distance = ((sample - center) ** 2).sum(axis=0) / (3 * cutoff**2)
        weight = np.maximum(0, 1 - distance) ** 2
        total += sample * weight
        weights += weight
    return total / weights


def denoise(pixels, strength=1.0):
    """Filter an H x W x 3 uint8 array, preserving size and display range."""
    if not 0 < strength <= 1:
        raise ValueError("Choose a strength above 0 and at most 1")
    # A 2-pixel neighborhood followed by two 1-pixel passes needs 4 rows
    # of overlap on each side. Float buffers stay local to each strip.
    padded = np.pad(pixels, ((4, 4), (4, 4), (0, 0)), mode="reflect")
    result = np.empty_like(pixels)
    for row in range(0, len(pixels), 64):
        source = pixels[row : row + 64]
        strip = padded[row : row + len(source) + 8]
        rgb = strip.transpose(2, 0, 1).astype(np.float32, order="C")
        cleaned, cutoff = despike(rgb)
        first = smooth(cleaned, cutoff[1:-1, 1:-1])
        filtered = smooth(first, cutoff[2:-2, 2:-2] * (2 / 3)).transpose(1, 2, 0)
        result[row : row + 64] = np.rint(source + strength * (filtered - source))
    return result


def color_tags(info):
    """Carry display gamma, chromaticities and sRGB intent through Pillow."""
    tags = PngImagePlugin.PngInfo()
    if "srgb" in info:
        tags.add(b"sRGB", bytes([info["srgb"]]))
    if "gamma" in info:
        tags.add(b"gAMA", struct.pack(">I", round(info["gamma"] * 100000)))
    if "chromaticity" in info:
        values = [round(v * 100000) for v in info["chromaticity"]]
        tags.add(b"cHRM", struct.pack(">8I", *values))
    return tags


def clean(source, output, strength):
    with source.open("rb") as stream:
        # Pillow also reports RGB for 16-bit PNGs, silently dropping low bits.
        header = stream.read(26)
        if header[12:16] != b"IHDR" or header[24:26] != b"\x08\x02":
            raise ValueError("Use an opaque 8-bit RGB PNG")
        with Image.open(stream, formats=["PNG"]) as image:
            if image.is_animated or "transparency" in image.info:
                raise ValueError("Use a single opaque still")
            image.verify()
        with Image.open(stream, formats=["PNG"]) as image:
            pixels = np.asarray(image)
            info = image.info
    result = Image.fromarray(denoise(pixels, strength))
    with output.open("xb") as stream:
        result.save(
            stream, "PNG", pnginfo=color_tags(info), icc_profile=info.get("icc_profile")
        )


def main():
    cli = argparse.ArgumentParser(
        description=__doc__,
        epilog="Inspect fine texture and single-pixel glints. Both can resemble noise.",
    )
    cli.add_argument("source", type=Path, metavar="RAW.png")
    cli.add_argument("output", type=Path, metavar="NEW.png")
    cli.add_argument(
        "--strength",
        type=float,
        default=1.0,
        help="blend fraction above 0 through 1 (default 1). Try 0.5 for a lighter pass",
    )
    args = cli.parse_args()
    if args.output.suffix.lower() != ".png" or args.output.exists():
        cli.error("Choose a new .png output path")
    if np is None:
        cli.error("This optional filter requires NumPy and Pillow")
    try:
        clean(args.source, args.output, args.strength)
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    main()
