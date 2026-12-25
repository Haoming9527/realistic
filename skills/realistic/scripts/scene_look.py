#!/usr/bin/env python3
"""Prepare common daylight and linear PBR inputs in the target engine's axes."""

import argparse
import json
import math
from pathlib import Path

if __package__:
    from .projection import fields, number, unique_keys, unit, vector
else:
    from projection import fields, number, unique_keys, unit, vector

ENGINES = ("blender", "threejs", "godot", "unreal")


def prepare(data, engine):
    """Keep base reflectance linear. The application chooses its own light units."""
    if engine not in ENGINES:
        raise ValueError(f"Unknown engine {engine}")
    fields(data, (), ("toward_sun", "materials"))
    if not data:
        raise ValueError("Supply toward_sun or materials")
    result = {}
    if "toward_sun" in data:
        x, y, z = unit(vector(data["toward_sun"], "toward_sun"), "sun direction")
        if z <= 0:
            raise ValueError("Expected daylight above the horizon")
        if engine == "unreal":
            # Swap X and Y for Unreal. Rig.sun takes source angles, before
            # sun_angles() reverses the vector to aim the incoming light.
            result["sun_angles_deg"] = [
                math.degrees(math.atan2(x, y)) % 360,
                math.degrees(math.atan2(z, math.hypot(x, y))),
            ]
        else:
            result["toward_sun"] = [x, y, z] if engine == "blender" else [x, z, -y]
    if "materials" in data:
        materials = data["materials"]
        if not isinstance(materials, dict) or not materials:
            raise ValueError("Expected named materials")
        for name, material in materials.items():
            if not isinstance(name, str) or not name.strip():
                raise ValueError("Expected a nonempty material name")
            fields(material, ("base_color", "roughness", "metalness"))
            color = vector(material["base_color"], f"{name}.base_color")
            for field, values in (("base_color", color), ("roughness", [material["roughness"]]),
                                  ("metalness", [material["metalness"]])):
                if not all(number(v) and 0 <= v <= 1 for v in values):
                    raise ValueError(f"{name}.{field} must be in [0, 1]")
        result["materials"] = materials
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", choices=ENGINES)
    parser.add_argument("look", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.look.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
        print(json.dumps(prepare(data, args.engine), allow_nan=False, indent=2))
    except (OSError, ValueError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
