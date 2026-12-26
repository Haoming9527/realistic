#!/usr/bin/env python3
"""Mask matched PNGs, then report an independent reviewer's paired scores."""

import argparse
import hashlib
import json
import secrets
import shutil
import struct
import zlib
from pathlib import Path

from projection import unique_keys
from review import LABEL, picture, require

AXES = ("geometry", "materials", "lighting", "composition", "lived_detail", "fidelity")
BRIEF = """Compare these two anonymous {mode} sets. Read the neutral scene request.
Take the depicted premise as given. Judge photorealism from visible evidence.
Inspect every full A/B pair at equal size, then at original resolution.
Score each set as a whole, including its weakest view. Return a completed
ballot as JSON. Give six integer scores per set in this exact order.

1. Geometry — scale, structure, support and contact.
2. Materials — roughness, texture scale and response to light.
3. Lighting — how well shadows, bounce and exposure agree with the light sources.
4. Composition — legibility, depth, occlusion and framing.
5. Lived detail — evidence of use or appropriate condition for this setting.
6. Fidelity — requested subject and physical behavior across the supplied views.

Use 0 for absent or broken, 1 for major faults, 2 for obvious flaws,
3 for adequate, 4 for strong and 5 for exceptional throughout.
Record one specific observation comparing A and B per numbered pair in order.
Choose A, B, tie or neither independently of the totals. Explain your choice
in the evidence. For repair give a location, likely cause, change and retest.
Do not infer motion quality, controls or speed from stills.
"""


def save(path, value):
    with path.open("x", encoding="utf-8") as file:
        json.dump(value, file, indent=2)
        file.write("\n")


def prepare(source, out, mode, views):
    minimum = 1 if mode == "still" else 2
    require(minimum <= len(views) <= 3, f"Expected {minimum} to 3 views")
    require(
        len(set(views)) == len(views) and all(LABEL.fullmatch(v) for v in views),
        "Use unique simple PNG stems",
    )
    sides = ["before", "after"]
    if secrets.randbelow(2):
        sides.reverse()
    key = dict(zip("AB", sides))
    hashes, identical = {}, []
    seen = {"A": set(), "B": set()}
    blind = out / "blind"
    out.mkdir(parents=True, mode=0o700)
    try:
        blind.mkdir()
        for idx, view in enumerate(views, 1):
            pair = [picture(source / key[label] / (view + ".png")) for label in "AB"]
            require(pair[0][0] == pair[1][0], f"Different image sizes for view {idx}")
            if pair[0][1] == pair[1][1]:
                identical.append(idx)
            for label, (_, pixels, data) in zip("AB", pair):
                require(pixels not in seen[label], f"Repeated view in set {label}")
                seen[label].add(pixels)
                name = f"{label}-{idx}.png"
                (blind / name).write_bytes(data)
                hashes[name] = hashlib.sha256(data).hexdigest()
        require(
            len(identical) < len(views), "Identical sets, no visual comparison needed"
        )
        (blind / "brief.md").write_text(BRIEF.format(mode=mode), encoding="utf-8")
        save(
            blind / "ballot.json",
            {
                "A": [None] * 6,
                "B": [None] * 6,
                "preference": "",
                "evidence": [""] * len(views),
                "repair": "",
            },
        )
        save(
            out / "key.json",
            {
                "key": key,
                "mode": mode,
                "views": views,
                "identical_views": identical,
                "hashes": hashes,
            },
        )
    except Exception:
        shutil.rmtree(out)
        raise
    print(blind)


def report(out, ballot):
    meta = json.loads(
        (out / "key.json").read_text(encoding="utf-8"), object_pairs_hook=unique_keys
    )
    key = meta["key"]
    for name, digest in meta["hashes"].items():
        path = out / "blind" / name
        require(
            not path.is_symlink()
            and hashlib.sha256(path.read_bytes()).hexdigest() == digest,
            f"Changed anonymous file {name}",
        )
    vote = json.loads(ballot.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    require(
        isinstance(vote, dict)
        and set(vote) == {"A", "B", "preference", "evidence", "repair"},
        "Use the supplied ballot fields",
    )
    choice = vote["preference"]
    require(choice in ("A", "B", "tie", "neither"), "Invalid preference")
    notes = vote["evidence"]
    require(
        isinstance(notes, list)
        and len(notes) == len(meta["views"])
        and all(isinstance(t, str) and t.strip() for t in [*notes, vote["repair"]]),
        "Supply one comparison per view and a repair",
    )
    scores = {}
    for label, side in key.items():
        row = vote[label]
        require(
            isinstance(row, list)
            and len(row) == 6
            and all(type(n) is int and 0 <= n <= 5 for n in row),
            "Expected six integer scores from 0 to 5",
        )
        scores[side] = {**dict(zip(AXES, row)), "total": sum(row)}
    delta = {k: scores["after"][k] - scores["before"][k] for k in scores["before"]}
    result = {
        **meta,
        "ballot": vote,
        "scores": scores,
        "preference": key.get(choice, choice),
        "delta": delta,
        "regressions": [k for k in AXES if delta[k] < 0],
    }
    save(out / "report.json", result)
    print(
        json.dumps(
            {k: result[k] for k in ("scores", "preference", "delta", "regressions")}
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    stage = commands.add_parser("prepare")
    stage.add_argument("source", type=Path)
    stage.add_argument("out", type=Path)
    stage.add_argument("--mode", choices=("still", "walk", "film"), default="still")
    stage.add_argument("--views", nargs="+", required=True)
    final = commands.add_parser("report")
    final.add_argument("out", type=Path)
    final.add_argument("ballot", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            prepare(args.source, args.out, args.mode, args.views)
        else:
            report(args.out, args.ballot)
    except (OSError, ValueError, struct.error, zlib.error) as exc:
        parser.error(str(exc))
