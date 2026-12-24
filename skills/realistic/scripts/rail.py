#!/usr/bin/env python3
"""Sample a new camera move at every integer frame of each shot."""

import argparse
import json
import sys

import projection


def endpoint(h, other_h, slope, other_slope):
    """Limit a one-sided derivative to preserve the first interval's direction."""
    value = slope + h / (h + other_h) * (slope - other_slope)
    if slope == 0 or (value > 0) != (slope > 0):
        return 0
    return 3 * slope if abs(value) > 3 * abs(slope) else value


def tangents(times, values):
    """PCHIP derivatives in units per frame, including uneven key spacing."""
    spans = [b - a for a, b in zip(times, times[1:])]
    slopes = [(b - a) / h for a, b, h in zip(values, values[1:], spans)]
    if len(slopes) == 1:
        return slopes * 2

    result = [endpoint(spans[0], spans[1], slopes[0], slopes[1])]
    for i in range(1, len(slopes)):
        left, right = slopes[i - 1], slopes[i]
        if left == 0 or right == 0 or (left > 0) != (right > 0):
            result.append(0)
        else:
            a, b = spans[i - 1], spans[i]
            w1, w2 = a + 2 * b, 2 * a + b
            result.append((w1 + w2) / (w1 / left + w2 / right))
    result.append(endpoint(spans[-1], spans[-2], slopes[-1], slopes[-2]))
    return result


def hermite(a, b, da, db, span, u):
    value = a + (b - a) * u * u * (3 - 2 * u)
    value += span * u * (1 - u) * ((1 - u) * da - u * db)
    if not projection.number(value):
        raise ValueError("Nonfinite interpolation")
    # Keep floating-point roundoff at an extremum inside the keyed interval.
    return min(max(a, b), max(min(a, b), value))


def shot(keys):
    """Keep the exact poses and frame-specific overrides at the keys."""
    if len(keys) == 1:
        yield keys[0]
        return
    times = [key["frame"] for key in keys]
    rows = [
        [*key["eye"], *key["target"], key["lens_mm"], *key.get("up", [0, 0, 1])]
        for key in keys
    ]
    rates = list(zip(*(tangents(times, channel) for channel in zip(*rows))))
    for i, (start, end) in enumerate(zip(times, times[1:])):
        yield keys[i]
        span = end - start
        for frame in range(start + 1, end):
            u = (frame - start) / span
            values = [
                hermite(a, b, da, db, span, u)
                for a, b, da, db in zip(rows[i], rows[i + 1], rates[i], rates[i + 1])
            ]
            yield {
                "frame": frame,
                "eye": values[:3],
                "target": values[3:6],
                "lens_mm": values[6],
                "up": values[7:],
            }
    yield keys[-1]


def sample(track):
    projection.validate(track)
    frames = []
    keys = []
    for key in track["frames"]:
        if key.get("cut") and keys:
            frames.extend(shot(keys))
            keys = []
        keys.append(key)
    frames.extend(shot(keys))
    dense = dict(track, frames=frames)
    # Even valid keys can produce an undefined sight line between them.
    projection.validate(dense)
    return dense


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("track", help="sparse projection JSON, or - for stdin")
    args = cli.parse_args()
    try:
        if args.track == "-":
            data = json.load(sys.stdin, object_pairs_hook=projection.unique_keys)
        else:
            with open(args.track, encoding="utf-8") as stream:
                data = json.load(stream, object_pairs_hook=projection.unique_keys)
        print(json.dumps(sample(data), allow_nan=False))
        return 0
    except (OSError, ValueError, OverflowError) as error:
        print(f"Camera rail failed. {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
