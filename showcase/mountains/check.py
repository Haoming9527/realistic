"""Compare the actual doorway portion of a new render against the original artwork."""

import argparse
from pathlib import Path
from statistics import correlation, mean, median, pstdev

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]


def relief(sample):
    """Measure the lit spur in doorway pixels, clear of the sky and the arch."""

    def section(x, y):
        # Average 7 x 5 patches so that grain does not dominate the grooves.
        rows = []
        for j in range(y - 23, y + 46):
            colors = (sample(i, j) for i in range(x - 3, x + 4))
            rows.append(sum(0.299 * r + 0.587 * g + 0.114 * b for r, g, b in colors) / 7)
        return {y - 21 + i: sum(rows[i : i + 5]) / 5 for i in range(len(rows) - 4)}

    # Approximate row of the diagonal every 20 px, from shoulder to summit.
    spine = (855, 855, 855, 850, 845, 840, 835, 828, 822, 816, 810, 806, 800, 791, 784, 773, 752)
    centers, widths, contrasts, grooves = [], [], [], []
    for x, y in zip(range(405, 726, 20), spine, strict=True):
        left, face, right = (section(col, y) for col in (x - 7, x, x + 7))
        # Subtract the flanking patches to isolate lateral, signed detail.
        grooves.extend(face[i] - (left[i] + right[i]) / 2 for i in range(y - 15, y + 20))

        # Contiguous width at half the local rise above the shaded flank.
        shade = median(face[i] for i in range(y + 32, y + 44))
        peak = max(range(y - 16, y + 17), key=face.__getitem__)
        contrasts.append(face[peak] - shade)
        halfway = (face[peak] + shade) / 2
        top = bottom = peak
        while top - 1 in face and face[top - 1] > halfway:
            top -= 1
        while bottom + 1 in face and face[bottom + 1] > halfway:
            bottom += 1
        centers.append((top + bottom) / 2)
        widths.append(bottom - top + 1 if face[peak] > shade else 0)
    return centers, widths, median(contrasts), grooves


def compare_relief(original, pixel):
    a, widths_a, rise_a, grooves_a = relief(original)
    b, widths_b, rise_b, grooves_b = relief(pixel)
    offset = mean(abs(u - v) for u, v in zip(a, b, strict=True))
    thickness = mean(abs(u - v) for u, v in zip(widths_a, widths_b, strict=True))
    # Correlation is independent of overall brightness and contrast. Reject
    # a smooth face even if a trace of the pattern survives quantization.
    score = (
        correlation(grooves_a, grooves_b) if min(pstdev(grooves_a), pstdev(grooves_b)) > 0.5 else 0
    )
    print(f"Spur center mean error {offset:.2f}px, width mean error {thickness:.2f}px")
    print(f"Spur contrast {rise_a:.1f} vs {rise_b:.1f}, groove correlation {score:.2f}")
    return offset <= 5 and thickness <= 7 and rise_b >= 0.35 * rise_a and score >= 0.30


def measure(reference, landscape, match_palette=False, match_relief=False):
    if reference.size != (1254, 1254) or landscape.size not in ((1920, 1460), (3840, 2920)):
        raise ValueError("Expected the square doorway and a 1920×1460 or 3840×2920 panorama")
    scale = landscape.width // 1920

    def pixel(x, y):
        # Project the same doorway coordinates into the native render.
        # Both rasters sample at pixel centers, half a sample from the edge.
        u = round((960.5 + 1.33 * (x - 623)) * scale - 0.5)
        v = round((490.5 + 1.33 * (y - 608)) * scale - 0.5)
        return landscape.getpixel((u, v))

    def original(x, y):
        return reference.getpixel((x, y))

    def skyline(sample, x):
        # Pink or blue snow can be brighter than the rock. The amber sky
        # has considerably less blue than green along the measured ridge.
        for y in range(702, 860):
            _, green, blue = sample(x, y)[:3]
            if green < 155 or blue > green - 13:
                return y
        return 860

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
        return (*map(mean, zip(*points, strict=True)), (len(points) / 3.14159) ** 0.5 * 2)

    xs = range(361, 887)
    errors = [abs(skyline(pixel, x) - skyline(original, x)) for x in xs]
    print(f"Crest mean error {mean(errors):.2f}px, worst {max(errors)}px")
    a, b = sun(original), sun(pixel)
    print("Sun center and diameter", tuple(map(round, a)), tuple(map(round, b)))
    ok = (
        mean(errors) < 2
        and max(errors) < 5
        and all(abs(u - v) < 2 for u, v in zip(a, b, strict=True))
    )

    if match_relief:
        ok &= compare_relief(original, pixel)

    # A warmer or cooler grade can preserve the shape and depth cues.
    if not match_palette:
        return ok

    # Diagnostic for builds that must also keep the warm illustrated palette.
    # Average across patches rather than comparing individual grains.
    def patch(sample, x, y):
        return tuple(
            round(mean(c))
            for c in zip(
                *(sample(i, j) for i in range(x - 6, x + 7) for j in range(y - 6, y + 7)),
                strict=True,
            )
        )

    for name, x, y in [
        ("sky", 581, 501),
        ("face", 784, 818),
        ("foot", 590, 920),
        ("spur", 694, 782),
    ]:
        a, b = patch(original, x, y), patch(pixel, x, y)
        print(name, a, b)
        ok &= max(abs(u - v) for u, v in zip(a, b, strict=True)) < (20 if name == "spur" else 12)

    def light(sample):
        # Follow the diagonal from the lower shoulder up to the summit.
        return [
            max(patch(sample, x, y)[0] for x in range(start - 15, start + 16, 4))
            - patch(sample, 795, y)[0]
            for start, y in [(440, 855), (526, 835), (615, 806), (694, 782), (715, 757)]
        ]

    a, b = light(original), light(pixel)
    print("Western highlight above shaded rock", a, b)
    return ok and median(b) >= 25 and min(b) > 8


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, nargs="?", default=ROOT / "web/media/mountains.webp")
    parser.add_argument("--reference", type=Path, default=ROOT / "web/media/arch.png")
    parser.add_argument(
        "--match-relief",
        action="store_true",
        help="Check the diagonal spur's position, width and grooves independently of the palette",
    )
    parser.add_argument(
        "--match-palette",
        action="store_true",
        help="Additionally require the illustrated colors and painted highlight",
    )
    args = parser.parse_args()
    with Image.open(args.reference) as ref, Image.open(args.image) as candidate:
        if not measure(
            ref.convert("RGB"), candidate.convert("RGB"), args.match_palette, args.match_relief
        ):
            raise SystemExit("Reference mismatch")
