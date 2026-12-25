# Compare matched views

Use this for a requested [comparison](comparison.md). A paired preference cannot authorize delivery. Keep the separate [production review](review-log.md) with one fresh independent reviewer for each round.

## Freeze the test

Choose the prompt, camera poses, physical targets, defects that would veto acceptance and cost budget before inspecting either set. Include a protected feature expected to stay the same. Keep the same hardware, renderer, color transform, resolution and capture settings. Record deviations. A shared scene with different helpers tests the helpers. A claim about whole-agent quality requires separate fresh builds. Use the same rubric across revisions and retain losses and ties.

## Mask and judge

Place display-ready sRGB PNGs in `trial/before/` and `trial/after/` with matching names. Use one to three views for still studies and two or three locked frames or poses for film or walk tests. Pass their stems in order. The tool checks sizes, rejects repeated images within a set and strips metadata. Check the images yourself for watermarks or identifying overlays. Confirm matched cameras separately.

```sh
python3 "$R/scripts/compare_views.py" prepare trial packet --mode walk --views start detail
python3 "$R/scripts/compare_views.py" report packet returned-ballot.json
```

Between commands, send one independent judge only the scene request and contents of `packet/blind/`. Use a fresh context. Keep the random mapping in `key.json` private. Save their returned JSON verbatim. If unclear, ask the same judge to clarify before reporting.

The first command provides the full rubric and ballot. Score each set from 0 to 5 for each of geometry, materials, lighting, composition, lived detail and fidelity. Assess the weakest view as well as the strongest. The maximum is 30. Record the preference separately, allowing a tie or neither. Give a concrete difference for every pair and propose a repair with a visible retest.

## Act on a result

`packet/report.json` maps labels back to conditions. Positive deltas favor the new version. Read every negative axis alongside the judge's notes. Even a strong total can hide a blocked shot or a missing object. Fix the cause and check the protected feature on the same route. Keep one packet per scene and revision.

Check movement, frame pacing and collisions separately for a walk. Check continuity and playback separately for a film. Never infer runtime behavior from stills. Report missing checks, costs and failures alongside visual scores. Retest an unrelated scene before treating a local repair as a reusable default.
