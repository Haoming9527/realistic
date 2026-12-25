#!/usr/bin/env python3
"""Compare the value hierarchy and color of corresponding areas in two SDR views."""

import argparse
import json
import struct
import zlib
from pathlib import Path

if __package__:
    from .media.continuity import load
    from .projection import fields, number, unique_keys
    from .review import PNG, chunk, require
else:
    from media.continuity import load
    from projection import fields, number, unique_keys
    from review import PNG, chunk, require

SIDES = ("reference", "capture")


def rectangle(spec, side, size):
    if isinstance(spec, dict):
        fields(spec, SIDES)
        spec = spec[side]
    require(
        isinstance(spec, list) and len(spec) == 4 and all(map(number, spec)),
        "Use fractional [left, top, width, height] boxes",
    )
    x, y, w, h = spec
    require(
        min(x, y) >= 0 and min(w, h) > 0 and max(x + w, y + h) <= 1 + 1e-12,
        "Region outside image",
    )
    width, height = size
    left, right = round(x * width), round((x + w) * width)
    top, bottom = round(y * height), round((y + h) * height)
    require(left < right and top < bottom, "Region smaller than one pixel")
    return left, top, right, bottom


def measure(image, box):
    (width, _), pixels = image
    x, y, right, bottom = box
    stride = 3 * (right - x)
    area = (right - x) * (bottom - y)
    rows = range(3 * (width * y + x), 3 * (width * bottom + x), 3 * width)
    rgb = [
        sum(sum(pixels[i + channel : i + stride : 3]) for i in rows) / area
        for channel in range(3)
    ]
    r, g, b = rgb
    return {
        "box_px": [x, y, right - x, bottom - y],
        "rgb": [round(v, 2) for v in rgb],
        "luma": round(0.2126 * r + 0.7152 * g + 0.0722 * b, 2),
    }


def inspect_pair(manifest, root, sheet=None):
    fields(manifest, [*SIDES, "focus", "regions"])
    regions, focus = manifest["regions"], manifest["focus"]
    require(
        isinstance(regions, dict)
        and len(regions) >= 2
        and all(name.strip() for name in regions)
        and isinstance(focus, str)
        and focus in regions,
        "Name a focus region and at least one comparison region",
    )
    paths = []
    for side in SIDES:
        name = manifest[side]
        require(isinstance(name, str) and name.strip(), f"Specify the {side} image")
        paths.append((root / name).resolve(strict=True))
    require(not paths[0].samefile(paths[1]), "Supply two distinct images")
    images = [load(p) for p in paths]
    samples = {key: {} for key in regions}
    for side, image in zip(SIDES, images):
        boxes = {k: rectangle(v, side, image[0]) for k, v in regions.items()}
        a, b, c, d = boxes[focus]
        for key, box in boxes.items():
            x, y, r, s = box
            require(
                key == focus or x >= c or y >= d or r <= a or s <= b,
                f"{side} region {key} overlaps the focus",
            )
            samples[key][side] = measure(image, box)

    differences = []
    for key, pair in samples.items():
        before, after = (pair[s] for s in SIDES)
        delta = after["luma"] - before["luma"]
        pair["delta_luma"] = round(delta, 2)
        pair["delta_color_rgb"] = [
            round(new - old - delta, 2) for old, new in zip(before["rgb"], after["rgb"])
        ]
        if key == focus:
            continue
        target, actual = [
            round(samples[focus][s]["luma"] - pair[s]["luma"], 2) for s in SIDES
        ]
        row = {
            "against": key,
            "reference": target,
            "capture": actual,
            "delta": round(actual - target, 2),
        }
        if target * actual < 0:
            row["inspect"] = (
                "Value order reversed. Check key direction and which surfaces receive light."
            )
        elif abs(actual) < abs(target):
            row["inspect"] = (
                "Weaker separation. Inspect fill spill, veiling haze and lost edge light."
            )
        elif abs(actual) > abs(target):
            row["inspect"] = (
                "Stronger separation. Inspect blocked bounce, dark corners and hot highlights."
            )
        differences.append(row)
    if sheet is not None:
        write_sheet(sheet, images)
    return {
        "focus": focus,
        "regions": samples,
        "focus_minus_region_luma": sorted(differences, key=lambda r: -abs(r["delta"])),
    }


def thumbnail(image):
    """Small, uncropped previews only. All measurements use the originals."""
    (w, h), pixels = image
    scale = min(1, 640 / w, 480 / h)
    width, height = max(1, round(scale * w)), max(1, round(scale * h))
    offsets = [3 * ((2 * x + 1) * w // (2 * width)) for x in range(width)]
    rows = []
    for y in range(height):
        start = 3 * w * ((2 * y + 1) * h // (2 * height))
        rows.append(b"".join(pixels[start + i : start + i + 3] for i in offsets))
    return width, height, rows


def write_sheet(path, images):
    require(path.suffix.lower() == ".png", "Use a .png sheet name")
    left, right = map(thumbnail, images)
    width = left[0] + 8 + right[0]
    height = max(left[1], right[1])
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        for i, (w, h, rows) in enumerate((left, right)):
            if i:
                raw.extend(b"\x60" * 24)
            row = y - (height - h) // 2
            raw.extend(rows[row] if 0 <= row < h else b"\x60" * (3 * w))
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    with path.open("xb") as output:
        output.write(
            PNG
            + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(raw))
            + chunk(b"IEND", b"")
        )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("manifest", type=Path)
    cli.add_argument("--sheet", type=Path, help="new private PNG, reference on left")
    args = cli.parse_args()
    try:
        data = json.loads(
            args.manifest.read_text(encoding="utf-8"), object_pairs_hook=unique_keys
        )
        print(
            json.dumps(inspect_pair(data, args.manifest.parent, args.sheet), indent=2)
        )
    except (ValueError, OSError, OverflowError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
