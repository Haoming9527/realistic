# Working on Realistic

These instructions apply to contributors in this repository. The installable skill lives in [skills/realistic](skills/realistic/). It must work in a new project with that folder alone.

## Keep the skill general

- Start with the user's brief and the actual project. Preserve the requested subject, medium, engine, composition, timing and delivery constraints. Leave open creative choices to the builder.
- Teach the underlying behavior. Identify a visible problem, explain a plausible cause, give a way to test it and state what should stay unchanged. Put the fix in the relevant guide or tool.
- Derive camera poses, frame numbers, rates, dimensions, effects, sounds, object names and paths from the project. Never require a sample scene, asset or preset. Keep numeric fixtures in tests. Introduce any runnable demonstration in a technical reference as optional **before** its commands.
- Keep [SKILL.md](skills/realistic/SKILL.md) short enough to navigate. Link to focused references. Keep project histories, private paths, benchmark prompts and source posts out of the skill.
- Write repository content in English. [README_zh-CN.md](README_zh-CN.md) is the Chinese translation. Keep both READMEs consistent when public behavior changes.

## Work in the right place

| Change | Where it belongs |
| --- | --- |
| Reusable workflows and tools | [references](skills/realistic/references/) and [scripts](skills/realistic/scripts/) inside the skill |
| Shared data formats | [schemas](skills/realistic/schemas/) and the affected engine adapters |
| TypeScript helpers | Edit [src](src/), run `npm run build`, and include the generated `.mjs` and `.d.mts` files |
| Reproducible checks | [tests](tests/) with small, independent inputs |
| Specific productions and public website | [showcase](showcase/) and [web](web/) |
| Private sources, large intermediates and review records | Ignored `.work/` or the project's private working directory |

Check the existing diff first. Preserve unrelated edits. When splitting work, give contributors separate files and integrate their changes before testing.

Keep each source file at or below 500 physical lines, including tests and generated helpers. Split by responsibility and group related modules in a folder. Keep documented commands and imports stable. Run `python3 -B -m unittest discover -s tests -p test_source_layout.py` to check the limit.

Design shared behavior for Blender, Three.js, Godot and Unreal Engine. State where an adapter supports only part of a workflow. Use the project's renderer, units, axes, color pipeline and clock. Resolve tools from the host environment. Avoid machine-specific paths, processor assumptions and mandatory cloud services.

## Check changes

Run the smallest relevant check first. When changing a general rule, exercise two different inputs, including a case where the suggested fix would be wrong. Prefer geometry, timing and existing pixels over new renders.

From the repository root, use the commands that apply.

```sh
python3 -B -m unittest discover -s tests -p "test_project_portability.py"
python3 -B -m unittest discover -s tests -p "test_skill.py"
python3 -B -m unittest discover -s tests -v
npm test
git diff --check
```

Use `npm ci --ignore-scripts` for a fresh Node setup. The [portability workflow](.github/workflows/portability.yml) lists test dependencies. For packaging changes, verify an isolated install outside the checkout. For web changes, check desktop, touch, keyboard and reduced motion. Keep `web/` independently deployable.

Report what ran, what was skipped and why. Distinguish schema checks, native engine checks and visual judgments. An automated check alone cannot establish photorealism.

## Review visual work

Follow the [blind review procedure](skills/realistic/references/review/blind-review.md) for photorealistic deliverables. Documentation and code checks alone require no creative render.

- Use one standard for every world. Accept the depicted premise. Judge whether the scene looks photorealistic in its own world. Check light, scale, motion and physical interactions together. Check the user's brief separately.
- Use exactly one fresh independent reviewer per round. Share only the neutral brief and anonymous pictures. Provide one finished photograph, two or three locked film frames, or two or three reproducible interactive views.
- Keep the strongest editable version. Verify each correction against the same views and protect what already works. Confidence describes a judgment. It never grants approval.
- Respect user limits. Stop on the first full pass if no decision is pending. If you request human review, wait for it. Record explicit acceptance separately. Render the complete film once after approval.

## Keep comparisons verifiable

Follow the [benchmark protocol](benchmarks/#how-to-compare). Use fresh isolated sessions with the same prompt, model, effort and agreed budget. Select Realistic only in the designated session. Keep extra hints and previous outputs out of both sessions.

Preserve original results and provenance. Label each side accurately and match display sizes. Keep public examples, prompts and records in sync. Keep private logs out of Git. Share approved, redacted evidence through the [benchmark release](https://github.com/Haoming9527/realistic/releases/tag/logs-v1). Check the archive against the displayed runs before publishing.
