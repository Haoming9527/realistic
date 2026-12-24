"""Locate the objects hiding a subject or cutting off a direct light, without rendering."""

import argparse
import json
import re
import sys
from pathlib import Path


def inspect(
    scene,
    graph,
    subject,
    *,
    receiver=None,
    light=None,
    reflector=None,
    through=None,
    columns=64,
    region=None,
    min_direct=1,
    min_lit=1,
    min_reflected=1,
):
    """Test a proposed arrangement. A clear path says nothing about photographic quality."""
    if __package__:
        from . import lightpath, sightline
    else:
        import lightpath
        import sightline

    if receiver is not None and light is None:
        raise ValueError("Supply a light with the receiver")
    if min(min_direct, min_lit, min_reflected) < 0:
        raise ValueError("Use nonnegative sample counts")
    if not (min_direct or (reflector and min_reflected) or (light and min_lit)):
        raise ValueError("Request at least one direct, reflected or lit sample")
    grid = {"columns": columns, "through": through, "region": region}
    view = sightline.inspect(
        scene, graph, subject, reflector=reflector, trace_blockers=True, **grid
    )
    actions = []
    result = {
        k: view[k]
        for k in (
            "camera",
            "frame",
            "grid",
            "region",
            "rays",
            "direct_sample_bounds",
            "subject_blockers",
            "blocked_subject_hits",
            "unresolved_rays",
        )
    }
    hits = result["subject_hits"] = view["direct_hits"]
    if hits < min_direct:
        if view["subject_blockers"]:
            name, count = view["subject_blockers"][0]
            actions.append(
                f"{name} hides {count} subject samples. Check that overlap first. Separate the permitted silhouettes and recheck the same view."
            )
        elif hits:
            actions.append(
                f"Only {hits} subject samples. Check its size at delivery scale. Increase coverage by changing permitted staging before adding texture."
            )
        else:
            actions.append(
                "No subject samples and no confirmed obstruction. Check framing, clipping and visibility, then sample a tighter region."
            )
    if reflector:
        result.update(
            {
                k: view[k]
                for k in (
                    "reflector_hits",
                    "reflected_subject_hits",
                    "reflected_sample_bounds",
                    "in_reflection",
                )
            }
        )
        if view["reflected_subject_hits"] < min_reflected:
            if not view["reflector_hits"]:
                actions.append(
                    "The reflector has no camera samples. Check the framing and the foreground first."
                )
            else:
                actions.append(
                    "Follow the reflection from the eye toward the mirrored subject. Adjust a permitted position or surface tilt until it crosses the intended visible area."
                )
    if light:
        receiver = subject if receiver is None else receiver
        paths = lightpath.inspect(scene, graph, receiver, light, **grid)
        lamp = scene.objects[light].evaluated_get(graph)
        powered = lamp.data.energy > 0 and any(
            channel > 0 for channel in lamp.data.color
        )
        result.update(
            {
                k: paths[k]
                for k in (
                    "light",
                    "receiver",
                    "receiver_hits",
                    "lit",
                    "full",
                    "partial",
                    "source_samples",
                    "outside_cone",
                    "backfacing",
                )
            }
        )
        result["light_blockers"] = paths["blockers"]
        result["positive_power"] = powered
        if min_lit and not powered:
            actions.append(
                f"Check {light}. Its power or color is zero. Open rays alone cannot light the surface."
            )
        if paths["lit"] < min_lit:
            if not paths["receiver_hits"]:
                if receiver != subject or hits >= min_direct:
                    actions.append(
                        f"The receiver {receiver} has no visible samples. Check its framing and occlusion."
                    )
            elif paths["receiver_hits"] < min_lit:
                actions.append(
                    f"Only {paths['receiver_hits']} receiver samples are visible. No light placement can meet {min_lit} on this grid. Check size and view first."
                )
            elif paths["blockers"] and paths["blocked"] >= max(
                paths["backfacing"], paths["outside_cone"]
            ):
                name, count = paths["blockers"][0]
                if re.search(receiver, name, re.IGNORECASE):
                    actions.append(
                        f"{name} belongs to the receiver and intercepts {count} rays. Inspect the self-shadow and the direction of the key light."
                    )
                else:
                    actions.append(
                        f"{name} interrupts {count} light paths to {receiver}. Inspect the opening or shadow edge. Adjust only an allowed blocker or source and keep a nearby shadow as a control."
                    )
            elif paths["backfacing"] or paths["outside_cone"]:
                if paths["backfacing"] > paths["outside_cone"]:
                    actions.append(
                        "Check the receiver's face winding and which side faces the lamp."
                    )
                else:
                    actions.append(
                        f"Check the aim and outer cone of {light} against the visible receiver."
                    )
    return {**result, "ready": not actions, "next_steps": actions}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--subject", required=True, help="object name regex")
    cli.add_argument(
        "--receiver", help="object name regex, defaults to subject when checking light"
    )
    cli.add_argument("--light", help="exact sun, point or spot object name")
    cli.add_argument("--reflector", help="object name regex for one specular bounce")
    cli.add_argument("--through", help="optically clear object name regex")
    cli.add_argument("--frame", type=int)
    cli.add_argument("--columns", type=int, default=64)
    cli.add_argument(
        "--region", type=float, nargs=4, metavar=("LEFT", "TOP", "RIGHT", "BOTTOM")
    )
    cli.add_argument("--min-direct", type=int, default=1)
    cli.add_argument("--min-lit", type=int)
    cli.add_argument("--min-reflected", type=int)
    args = vars(
        cli.parse_args(
            sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else None
        )
    )
    for count, option in (("min_lit", "light"), ("min_reflected", "reflector")):
        if args[count] is None:
            args.pop(count)
        elif not args[option]:
            cli.error(f"--{count.replace('_', '-')} needs --{option}")
    frame = args.pop("frame")
    try:
        import bpy

        s = bpy.context.scene
        if frame is not None:
            s.frame_set(frame)
        result = inspect(s, bpy.context.evaluated_depsgraph_get(), **args)
    except (ImportError, re.error, ValueError) as exc:
        cli.error(str(exc))
    print(json.dumps(result, indent=2))
    if not result["ready"]:
        raise SystemExit(1)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
