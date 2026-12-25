---
name: sky-wallpaper
description: Master workflow for the Living Sky Kingdom animated wallpaper. Use at the start of every production phase or animation request, to review the 29 locked techniques, pick the specialist skill, and run the quality gates.
---

# Living Sky Kingdom: master workflow

Aim: a real place that is continuously alive, not a picture that has been animated.

## Before every phase (required)
1. Read `docs/LOCKED-VISUAL-TECHNIQUES.md`, the locked register of 29 techniques. None may be dropped or replaced silently.
2. Read this phase's section in `docs/PHASED-PRODUCTION-PLAN.md` and its column in `docs/TECHNIQUE-COVERAGE-MATRIX.md`.
3. Read the end of `docs/PRODUCTION-LOG.md` for decisions and open questions.
4. Run `python scripts/check_techniques.py`. Fix any mismatch first.
5. Call Blender `get_addon_status` and `get_scene_info`. Do not clear unsaved user work.
6. Give the user a short plan listing the phase's techniques, then build only that phase.

## Specialist skills
| Phase | Skills |
|---|---|
| all | environment-director |
| 1 | image-reconstruction |
| 2, 3 | environment-engineering |
| 4 | water-and-reflections |
| 5 | vegetation-and-wind |
| 6, 7 | atmosphere-and-lighting |
| 8, 9 | seamless-loop-engineering |
| 10 | wallpaper-production |

## Other references
Materials: `docs/MATERIAL-AND-SHADING-SPECIFICATION.md`. Motion: `docs/ENVIRONMENT-ANIMATION-SPECIFICATION.md`. Engine and budget: `docs/RENDERING-AND-PERFORMANCE.md`.

## After every phase (required)
1. Pass gates A to G in `docs/QUALITY-ACCEPTANCE-CRITERIA.md`, with evidence in the log.
2. Update technique status in both register and matrix, then run `check_techniques.py` again. Status needs a script, a render and a check. Only the user's approval makes it Accepted.
3. Save a new .blend version. Never overwrite a finished phase or `assets/source/source.png`.
4. Report results, faults and render time. Then stop and wait for direction.

## Always
Fixed camera; 5 s, 30 fps, 150 frames; frame 151 equals frame 1. No new objects unless the user asks. Paid or cloud services and new packages need approval.
