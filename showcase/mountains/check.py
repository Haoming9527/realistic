"""Compare the actual doorway portion of a new render against the original artwork."""

import argparse
from pathlib import Path
from statistics import mean, median

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]


def measure(reference, landscape, match_palette=False):
    if reference.size != (1254, 1254) or landscape.size != (1920, 1460):
        raise ValueError("Expected the square doorway and a 1920 by 1460 panorama")

    def pixel(x, y):
        return landscape.getpixel((round(960 + 1.33 * (x - 623)), round(490 + 1.33 * (y - 608))))

    def original(x, y):
        return reference.getpixel((x, y))

    def skyline(sample, x):
        return next((y for y in range(702, 860) if sample(x, y)[1] < 155), 860)

    def sun(sample):
        # Compare the disk with the local sky. The brighter photographic
        # halo clips the red and green channels long before the blue one.
        inner = median(sample(x, y)[2] for x in range(660, 681) for y in range(660, 681))
        outer = median(
            sample(x, y)[2]
            for x in range(635, 706)
            for y in range(635, 706)
            if 31**2 < (x - 670) ** 2 + (y - 670) ** 2 < 35**2
        )
        if inner - outer < 28:
            raise ValueError("Lost the solar limb")
        points = [
            (x, y)
            for y in range(635, 706)
            for x in range(635, 706)
            if sample(x, y)[2] > (inner + outer) / 2
        ]
        if not points:
            raise ValueError("Missing pale solar disk")
        return (*map(mean, zip(*points)), (len(points) / 3.14159) ** 0.5 * 2)

    xs = range(361, 887)
    errors = [abs(skyline(pixel, x) - skyline(original, x)) for x in xs]
    print(f"Crest mean error {mean(errors):.2f}px, worst {max(errors)}px")
    a, b = sun(original), sun(pixel)
    print("Sun center and diameter", tuple(map(round, a)), tuple(map(round, b)))
    ok = mean(errors) < 2 and max(errors) < 5 and all(abs(u - v) < 2 for u, v in zip(a, b))

    # The website starts with the exact illustration and reveals real rock,
    # ice and shade in the registered position before moving the lens.
    if not match_palette:
        return ok

    # Diagnostic for builds that must also keep the warm illustrated palette.
    # Average across patches rather than comparing individual grains.
    def patch(sample, x, y):
        return tuple(
            round(mean(c))
            for c in zip(*(sample(i, j) for i in range(x - 6, x + 7) for j in range(y - 6, y + 7)))
        )

    for name, x, y in [("sky", 581, 501), ("face", 784, 818), ("foot", 590, 920), ("spur", 694, 782)]:
        a, b = patch(original, x, y), patch(pixel, x, y)
        print(name, a, b)
        ok &= max(abs(u - v) for u, v in zip(a, b)) < (20 if name == "spur" else 12)

    def light(sample):
        # Follow the diagonal from the lower shoulder up to the summit.
        return [
            max(patch(sample, x, y)[0] for x in range(start - 15, start + 16, 4)) - patch(sample, 795, y)[0]
            for start, y in [(440, 855), (526, 835), (615, 806), (694, 782), (715, 757)]
        ]

    a, b = light(original), light(pixel)
    print("Western highlight above shaded rock", a, b)
    return ok and median(b) >= 25 and min(b) > 8


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, nargs="?", default=ROOT / "docs/media/mountains.webp")
    parser.add_argument("--reference", type=Path, default=ROOT / "docs/media/arch.png")
    parser.add_argument(
        "--match-palette",
        action="store_true",
        help="Additionally require the illustrated colors and painted highlight",
    )
    args = parser.parse_args()
    with Image.open(args.reference) as ref, Image.open(args.image) as candidate:
        if not measure(ref.convert("RGB"), candidate.convert("RGB"), args.match_palette):
            raise SystemExit("Reference mismatch")
