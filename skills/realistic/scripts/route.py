#!/usr/bin/env python3
"""Choose one scene check. Reads no project data and never starts a renderer."""

import argparse
import json
from pathlib import Path

if __package__:
    from . import validate_scene
else:
    import validate_scene


ENGINES = {
    "blender": "blender/blender-kit.md",
    "threejs": "three/three-kit.md",
    "godot": "godot/guide.md",
    "unreal": "unreal/guide.md",
}
LIMITS = {
    "photo": "Protect the delivery crop. Review one finished image per composition.",
    "film": "Use only the two or three locked stills, including diagnostics. "
            "Inspect motion in scene data between them. Hold the full render for approval.",
    "interactive": "Check the running build at the target resolution and device settings. "
                   "Review two or three repeatable views.",
}

# Choose by observed behavior. Inputs, tolerances and the repair belong to the project.
MEASURE = {
    "blender": "Run preflight.py inside Blender. Compare evaluated instances and unique mesh data with the render log.",
    "threejs": "Read renderer.info after the same complete frame and count unique geometry in the loaded scene.",
    "godot": "Read Performance monitors in the running target build and check MultiMesh visibility groups.",
    "unreal": "Capture stat unit and stat RHI on the target RHI. Inspect asset references with Size Map.",
}
CHECKS = {
    "capacity": "Queue excess jobs and remeasure. Unknown memory or scratch costs cannot certify a parallel launch.",
    "growth": "Investigate positive deltas under the same workload. Protect silhouette, variation and movement.",
    "handoff": "Reopen the package away from the source tree and verify dependencies, renderer and output settings.",
    "resume": "Check the approved revision, decode remaining images and verify dependent simulation history first.",
    "reference": "Compare fixed landmarks in the intended crop. A common offset suggests "
                 "camera or crop error. Check local offsets against an independent dimension.",
    "framing": "Check clipping before obstruction. Verify the intended overlap and preserve deliberate crops.",
    "contact": "Measure the intended gap at the bearing surfaces. Confirm on the mesh, since "
               "overlapping bounds alone cannot prove contact. Preserve deliberate gaps.",
    "detail": "Compare the projected width with blur and pixel size. Check the same edge at delivery "
              "scale. Preserve broad shape and avoid adding detail that aliases in motion.",
    "motion": "Separate camera, lens and subject motion. Check near and far landmarks through the "
              "transition and preserve intentional cuts, holds and sliding.",
    "surface": "Match the exposed layer to the reference. Check map scale, channels and color spaces. "
               "Wear should stay attached while gloss responds "
               "to light or view direction. Preserve the silhouette.",
    "lighting": "Trace the source to a visible receiver. Enabling it should brighten the receiver "
                "while a shielded patch stays stable.",
    "shadow": "Check that a caster inserted outside the sampled camera rays darkens the predicted "
              "patch while an unobstructed patch stays stable.",
    "bounce": "Trace the lit donor to a shaded receiver. In a controlled pair, changing the hidden "
              "donor from blue to red at matched luminance should add red and remove blue in shade. "
              "Refresh affected transport. Keep an isolated patch stable.",
    "reflection": "Check reflected sightlines. On a camera move, track the reflection against "
                  "attached marks. For a controlled pair instead lock the camera and move a bright "
                  "feature. Its old reflection should dim, its destination brighten and a control hold.",
    "continuity": "Only measure continuity with four existing captures, one pair per crossing direction, "
                  "with time, exposure, grain and jitter fixed. Compare against same-side noise and parallax. "
                  "Otherwise inspect scene state across the boundary without extra views.",
    "exposure": "Check linear readings on a consistent patch. Protect intentional darkness and locked grades.",
}

# Entries name the first operation in the engine guide. No runtime dependencies here.
TOOLS = {
    "blender": {
        "framing": "Use blocking.py with the active camera and the subject mesh pattern.",
        "contact": "Export evaluated parts with scene_bounds.blender_bounds.",
        "surface": "Check pbr_maps.material UVs on moving geometry and inspect the normal convention.",
        "light": "Use lightpath.py with a visible receiver and the exact light name.",
        "reflection": "Use glints.py for area lights or sightline.py for reflected meshes.",
        "continuity": "Inspect evaluated visibility, modifiers and camera keys on both sides of the change.",
        "exposure": "For a new adaptive shot use camera.adaptation.blender_shot on a copy.",
    },
    "threejs": {
        "framing": "Check frameSubjects, then visibleCoverage at the failing pose.",
        "contact": "Export only the relevant roots and descendants with sceneBounds.",
        "surface": "Check pbrMaterial for supplied maps or surface for procedural detail.",
        "light": "For a directional shadow use inspectShadow. Otherwise trace the source and check range and layers.",
        "reflection": "For a plane, test reflectionPoint against its footprint. Check environment coverage on curved surfaces.",
        "continuity": "Inspect LOD, culling and probe selection at the boundary in the browser.",
        "exposure": "Call response.step(linearLuminance, dt, metres) with elapsed seconds and distance "
                    "walked after collisions. Use zero metres for mounted cameras.",
    },
    "godot": {
        "framing": "Check the active Camera3D projection and clipping, then confirm the drawn pose with capture.gd.",
        "contact": "Use scene_bounds.gd measure on live MeshInstance3D nodes.",
        "surface": "Check Kit.surface on imported UVs or Kit.finish for local triplanar detail. "
                   "Kit.surface reads roughness from red. Route packed ORM channels separately.",
        "light": "Inspect light range, masks and caster settings. For a new focused source use Kit.spot.",
        "reflection": "Check live reflection support for changing surroundings. For a static interior, "
                      "run check_renderer.gd only if a separate fixture is allowed before using Kit.room_probe.",
        "continuity": "Inspect visibility ranges and probe boundaries at the same poses in the target renderer.",
        "exposure": "Check active camera attributes and renderer support before enabling native auto exposure.",
    },
    "unreal": {
        "framing": "Use Shot.framing on required contours together, then Rig.inspect for blockers. Verify the actual viewport.",
        "contact": "Export the selected actors with scene_bounds.unreal_bounds. Check for inflated component bounds.",
        "surface": "Check material instance inputs, linear mask channels and the normal map convention.",
        "light": "Check fixture aim, receiver coverage, mobility, range and contact shadows in the Lit viewport.",
        "reflection": "Inspect the active reflection method. Check off-screen coverage separately from diffuse GI.",
        "continuity": "Check streaming, detail and lighting transitions at target scalability after warm-up.",
        "exposure": "Inspect camera and post-process volume overrides along the same timed path.",
    },
}
STATIC = {
    "threejs": "Use bakeBounce for a single bounce between planes under directional sun. "
               "For directional sun or emissive meshes use bakeHybrid with original-UV rectangular "
               "plane receivers and probes for moving subjects. Neither baker traces spotlights or point lights. "
               "For unsupported sources or shapes check the project's baker. Keep shadows and reflections live.",
    "godot": "For supported static receivers check lightmap UVs and bake LightmapGI in the editor. Verify moving receivers separately.",
    "unreal": "Check the active GI method. For static lighting verify lightmap UVs and rebuild changed transport. "
              "With Lumen GI inspect coverage and allow updates to settle.",
}


def choose(engine, output, issue, fixed=False):
    guides = [ENGINES[engine]]
    verify = CHECKS[issue]
    if fixed and issue != "bounce":
        raise ValueError("--fixed applies only to bounce with fixed contributors")
    if issue in ("capacity", "growth", "handoff", "resume"):
        guides.append("workflow/production.md")
        if issue == "capacity":
            first = MEASURE[engine] + " Run capacity.py on the worker with auto host memory, a reserve and measured peaks. Count unified memory once. Supply dedicated VRAM separately."
            guides.append("workflow/local.md")
        elif issue == "resume" and output == "film":
            first = "Use production.py frames on existing numbered output. Check the actual span for each shot."
            guides.append("workflow/film.md")
        elif issue == "growth":
            first = MEASURE[engine] + " Run production.py stage against the previous matching scope."
        else:
            first = MEASURE[engine] + " Run production.py stage with required dependencies for this revision."
            if issue == "resume":
                verify = "Check saved source, caches and accepted output against the last valid checkpoint."
    elif issue == "reference":
        first = (
            "Inspect sources first. Use reference_fit.py for corresponding screen landmarks in a matched view. "
            "For an uncertain effect, check comparable work and renderer support before testing a method."
        )
        guides = ["scene/reference.md"]
    elif issue == "detail":
        first = (
            "Check actual render dimensions and scaling first. Locate the first pass with jagged edges, "
            "texture shimmer or unstable highlights before choosing a filter. With a compatible "
            "track, use detail.py on the feature endpoints and the measured width and normal."
        )
        guides = ["scene/detail.md"]
    elif issue == "motion":
        if output == "interactive":
            first = "Measure elapsed time and actual pose changes after controls and constraints before driving secondary motion or sound."
            verify = "Check a stop, reversal and restart. Effects tied to travel should settle when blocked and resume without a jump."
            guides.append("workflow/interactive.md")
        elif output == "film":
            first = (
                "Track stable landmarks between keys. Use projection.py for right-handed tracks with "
                "a centered pinhole camera and square pixels. Otherwise use native projection."
            )
            guides = ["camera/motion.md"]
        else:
            first = "Inspect the existing shutter interval, subject velocity and direction of blur in the scene."
            guides = ["scene/detail.md"]
            verify = "Compare moving contours with a stationary edge. Keep intended motion cues."
    elif issue == "bounce":
        if engine == "blender":
            first = "In Cycles check diffuse bounces and trace indirect light once. Avoid adding the same light as a bake."
        elif fixed:
            first = STATIC[engine]
        else:
            first = (
                "Keep changing sources, donors and blockers out of static transport. Check the project's "
                "live GI on the target renderer. Report missing support. Use --fixed only if contributors stay fixed."
            )
    elif engine == "godot" and output == "film" and issue == "reflection":
        first = (
            "Inspect existing probe bounds, update mode and renderer settings against the locked stills. "
            "Skip separate probe renders and report unverified support."
        )
    elif issue == "exposure" and output == "photo":
        first = "Check the existing exposure and display transform once before changing the lights."
        guides = ["scene/look.md"]
    else:
        key = "light" if issue in ("lighting", "shadow") else issue
        first = TOOLS[engine][key]
        if issue == "contact":
            first += " Declare intended relationships and run geometry_check.py on the bounds."
            guides = ["scene/geometry-check.md"]
        elif issue == "surface":
            guides.append("scene/look.md")
        elif issue == "exposure" and engine in ("blender", "threejs"):
            guides = ["camera/adaptation.md"]
        if issue == "exposure":
            verify += " Replay the same timed transition from the same initial meter state."
    if issue in validate_scene.CHECKS:
        guides.append("scene/validation.md")
    return {
        "first": first,
        "verify": verify,
        "budget": LIMITS[output],
        "guides": ["references/" + path for path in guides],
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("engine", choices=ENGINES)
    cli.add_argument("output", choices=LIMITS)
    cli.add_argument("issue", choices=CHECKS)
    cli.add_argument("--fixed", action="store_true",
                     help="The bounce contributors stay fixed. The camera or receiver may move.")
    cli.add_argument("--plan-out", type=Path, metavar="NEW_FILE",
                     help="Write a blank validation manifest for existing controlled captures only")
    args = cli.parse_args()
    try:
        result = choose(args.engine, args.output, args.issue, args.fixed)
        if args.plan_out:
            if args.issue not in validate_scene.CHECKS:
                cli.error("No controlled pixel test for this issue. Omit --plan-out.")
            template = validate_scene.plan([args.issue])
            with args.plan_out.open("x", encoding="utf-8") as f:
                json.dump(template, f, indent=2)
                f.write("\n")
            result["pending"] = (
                "Fill the template with existing controlled evidence and calibrated limits. "
                "Run validate_scene.py on the completed manifest."
            )
        print(json.dumps(result, indent=2))
    except (OSError, ValueError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
