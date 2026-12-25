# Production log

## 2026-12-25: setup
- Audited hardware, tools, skills, plugins and MCP servers. Installed nothing.
- Wrote eight project skills, loop helpers, a loop checker and documentation.
- Decision: use view transform Standard and Emission plates, so the artwork's colours are kept.
- Decision: drive motion from `frame` with whole cycles or circular noise, not keyframes.
- Decision: depth is for ordering, haze and light. A fixed camera shows no parallax.
- Tested in a separate headless Blender: frame 151 identical to frame 1. The open Blender scene was not changed.
- Open: pool or turquoise river; approval of Phase 1 packages.

## 2026-12-25: locked specification
- Registered 29 techniques, all at status Specified. None is in the scene yet.
- Adopted the new phase order, which replaces the one from setup.
- Decision: EEVEE for animation, Cycles CPU for reference stills only, from a benchmark.
- Decision: add light and shadow to plates by relight ratio, to avoid doubling painted light.
- Correction: setup notes called EEVEE volumetrics slow on this GPU. Measured, they cost about 1 s per frame.
- Finding: no painted surface for peeling paint; interior mapping has only a few openings, some 15 px wide.
- Open: water direction, peeling paint, bioluminescence strength, Phase 1 packages.

## 2026-12-25: Phase 0
- User locked: calm pool as painted; gentle flow in the river strip; peeling paint unused; glow extremely subtle on shaded lower-left flowers; composition and palette preserved.
- A. Plan: map the artwork, check dependencies. B. Script: `scripts/phase00_map.py`. No .blend, since nothing was built.
- C. Preview: `renders/preview/phase00/environment-map.png`. D. Inspected twice: added missing boulders and valley woods, removed a false cliff notch, moved a glow candidate out of bright light.
- E. Technique audit: all 29 remain; statuses unchanged at Specified, as Phase 0 builds none.
- F. Performance: depth model 1.4 s and 632 MB on CPU. G. Result: complete, for user review.
- Finding: painted pool reflections are not true mirrors, so technique 6 now distorts the painted ones.
- Installed the approved packages and model inside the project. ONNX Runtime was not needed.
- Proposed, not decided: light wind from left to right.
- Next: Phase 1 plan awaits approval.

## 2026-12-25: Phase 1
- User approved with refinements: breeze left to right with separate responses, masks and depth at 1672x941, painted reflections kept, negligible parallax.
- A. Plan: PHASE-01-PLAN.md. B. Scripts: `phase01_*.py`. No .blend; the scene starts in Phase 2.
- C. Previews: `renders/preview/phase01/`. D. Inspected over several rounds; faults and fixes are in PHASE-01-REPORT.md.
- E. Technique 3 is now Prototyped. All 29 remain.
- F. Performance: about 75 s to rebuild everything; depth model 7.4 s and 1.3 GB at full size.
- G. Result: acceptance tests pass, with listed limits. Awaiting user approval.
- Decision: blend in linear light, as Blender does.
- Decision: leaves inherit branch motion, plus at most about 2 px of their own.

## 2026-12-25: Phase 1 accepted, Phase 2 built
- User approved Phase 1. All 81 source, mask, layer and depth files are locked by checksum in `phase01-accepted.sha256`.
- A. Brief: the user's Phase 2 message. B. Scripts: `phase02_*`; scene `blender/sky-kingdom.blend`, copy `sky-kingdom_p02_v01.blend`.
- C. Previews: `renders/preview/phase02/`. D. Inspected over four builds; faults and fixes are in PHASE-02-REPORT.md.
- E. Technique 1 is now Implemented and 3 Accepted. Texture splatting had a supporting role here but waits for Phase 3 materials.
- F. Performance: 50 s for a full rebuild with previews and checks; 2 to 3 s for one still.
- G. Result: acceptance tests pass, with listed limits. Awaiting user approval.
- Decision: render at 1672x941, scale the finished frame to 1920x1080.
- Decision: the fixed camera is essential; geometry is only correct from its position.
- Blender 5.3 note: modifier inputs are set through `modifier.properties.inputs.<identifier>.value`.

## 2026-12-25: Phase 2 accepted, Phase 3 built
- User approved Phase 2 and locked camera and composition for good. Its files are locked in `phase02-accepted.sha256`.
- A. Brief: the user's Phase 3 message. B. Scripts `phase03_*`; `sky-kingdom.blend` (fast), `sky-kingdom_p03_live.blend` (editable master), `sky-kingdom_p03_v01.blend` (saved copy).
- C. Previews: `renders/preview/phase03/`. D. Inspected over five rounds; faults and fixes are in PHASE-03-REPORT.md.
- E. Nine techniques now Implemented, two Prototyped, displacement Accepted. Peeling paint stays unused for lack of a painted surface. All 29 remain.
- F. Performance: 1.8 s per frame; 10.8 s if all materials ran live.
- G. Result: all checks pass, with listed limits. Awaiting user approval.
- Decision: materials change the painting only through a lit-detail to lit-smooth ratio.
- Decision: static surfaces are stored as images; water, clouds and flower glow stay live.
- For Phase 4: trim the hidden pool surface at the shoreline; raise the wet-rock highlight with moving light.

## 2026-12-25: Phase 3 completed, Phase 4 built
- User recorded Phase 3 as completed and opened Phase 4. Its files are recorded in `phase03-files.sha256`.
- A. Brief: the user's Phase 4 message. B. `scripts/water/`, `assets/water/`; `sky-kingdom_p04_before.blend` and `_p04_v01.blend`.
- C. Previews: `renders/preview/phase04/`. D. Inspected over seven rounds; faults and fixes are in PHASE-04-REPORT.md.
- E. Flow maps, particles and caustics Implemented; planar reflections, Poisson spacing and turbulence Prototyped. All 29 remain.
- F. Performance: 0.7 s per frame at 1 sample, proven identical to 16.
- G. Result: all twelve required tests pass, with listed limits. Awaiting user approval.
- Decision: falls are driven by time since the lip, with real falling times.
- Decision: pool waves are summed by period into eight stored pictures.
- Decision: render with one Blender at a time.

## 2026-12-25: Phase 4 locked, Phase 5 built
- User recorded Phase 4 as complete and locked. Its files are recorded in `phase04-accepted.sha256`.
- A. Brief: the user's Phase 5 message. B. `scripts/vegetation/`, `assets/vegetation/`; `sky-kingdom_p05_before.blend` and `_p05_v01.blend`.
- C. Previews: `renders/preview/phase05/`. D. Inspected over five rounds; faults and fixes are in PHASE-05-REPORT.md.
- E. Fractal trees, Poisson spacing, subsurface scattering and bioluminescence Implemented. All 29 remain.
- F. Performance: 1.0 to 1.4 s per frame at 1 sample.
- G. Result: all 42 tests pass, with listed limits. Awaiting user approval.
- Decision: branch delay comes from spring stiffness in one shared wind.
- Decision: plateau trees change in light only; no plant was added.
- Decision: the flower glow is steady, by user direction.
- Open: a faint dotted line in the locked Phase 4 pool, beside the sun's reflection. Needs the user's decision.

## 2026-12-25: Phase 5 approved, Phase 6 built
- User called the Phase 4 water and Phase 5 vegetation systems approved, and opened Phases 6 and 7 together. Phase 5 files are recorded in `phase05-accepted.sha256`.
- A. Brief: the user's Phase 6 and 7 message. B. `scripts/lighting/`, `assets/lighting/`; `light-rig.blend`, `phase06-lighting.blend`, `sky-kingdom_p06_before.blend` and `_p06_v01.blend`.
- C. Previews: `renders/preview/phase06/`. D. Faults and fixes are in PHASE-06-REPORT.md.
- E. Soft shadows, dynamic shadows, ambient occlusion and global illumination Implemented; ray tracing tested and not used, so Prototyped. All 29 remain.
- F. Performance: 1.1 s per frame.
- G. Result: all tests pass, with listed limits. Phase 7 followed without a pause, by user direction.
- Decision: hidden shapes answer only how light would change; the answer multiplies the painting.
- Decision: water, sky, clouds and lily pads are never relit.

## 2026-12-25: Phase 7 built
- A. Brief: the same message. B. `scripts/atmosphere/`, `assets/atmosphere/`; `phase07-atmosphere.blend` and `sky-kingdom_p07_v01.blend`.
- C. Previews: `renders/preview/phase07/`. D. Faults and fixes are in PHASE-07-REPORT.md.
- E. Volumetric lighting, turbulence, scattering and fog Implemented, the last two as approximations. All 29 remain.
- F. Performance: 1.4 to 1.6 s per frame.
- G. Result: all tests pass, with listed limits. Awaiting user review of Phases 6 and 7. Phase 8 not started.
- Decision: rays come from a real volume, single scattering, stored as whole cycles.
- Decision: painted clouds move slightly in place; none is added.
- Decision: Blender runs under a memory limit, one at a time.
- Open: the faint dotted line in the locked Phase 4 pool. Needs the user's decision.

## 2026-12-25: Phases 6 and 7 approved, Phase 7.5 built
- User recorded Phases 1 to 7 as completed and accepted, and opened Phase 7.5. This request allows birds and butterflies; the earlier rule against wildlife is lifted for them only.
- A. Brief: the user's Phase 7.5 message. B. `scripts/wildlife/`, `scripts/pool_repair/`, `assets/wildlife/`, `assets/pool_repair/`; `wildlife-rig.blend`, `phase07-5-living-ecology.blend`, `sky-kingdom_p075_before.blend` and `_p075_v01.blend`.
- C. Previews: `renders/preview/phase07_5/`. D. Faults and fixes are in PHASE-07-5-REPORT.md.
- E. No technique status changed. All 29 remain.
- F. Performance: 1.7 s per frame.
- G. Result: all tests pass, with listed limits. Awaiting user review. Phase 8 not started.
- Closed: the dotted line in the pool. Ripples moved the water under the flowers' soft edge.
- Decision: animals are rendered once and shown at their own distance.
- Open for Phase 10: slight compression change where the video restarts.

## 2026-12-25: Phase 7.5 approved, Phase 7.75 built
- User accepted Phase 7.5 and opened Phase 7.75, then Phase 8 after a review. People are now allowed; the earlier rule against characters is lifted for them only.
- A. Brief: the user's Phase 7.75 and 8 message. B. `scripts/inhabitants/`, `assets/inhabitants/`; `people-rig.blend`, `phase07-75-inhabited.blend`, `sky-kingdom_p0775_before.blend` and `_p0775_v01.blend`.
- C. Previews: `renders/preview/phase07_75/`. D. Faults and fixes are in PHASE-07-75-REPORT.md.
- E. No technique status changed. All 29 remain.
- F. Performance: 1.4 to 1.6 s per frame.
- G. Result: all tests pass, with listed limits. Awaiting user review. Phase 8 not started.
- Decision: people keep their true size for their distance; the front ledge stays empty.

## 2026-12-25: Phase 7.75 approved, Phase 8 built
- User accepted Phase 7.75 and asked for more visible, more beautiful animals, then Phase 8 without a stop between.
- A. Brief: the user's wildlife refinement and Phase 8 message. B. `scripts/world_balance/`, `assets/world_balance/`; `wildlife-rig-p08.blend`, `phase08-world-balance.blend`, `sky-kingdom_p08_before.blend` and `_p08_v01.blend`.
- C. Previews: `renders/preview/phase08/`. D. Findings are in PHASE-08-REPORT.md.
- E. No technique status changed. All 29 remain.
- F. Performance: 1.5 s per frame.
- G. Result: all tests pass, with listed limits. Awaiting user review. Phases 9 and 10 not started.
- Decision: animals gain visibility from place and light, not size. Sunrays 62% and valley fog 75%, to bring back the painting's depth.

## 2026-12-25: Phase 8 cinematic stage built, Phase 8 approved, Phase 9 opened
- User asked for more cinematic light, then accepted Phase 8 while the last render was running.
- Built: `scripts/cinema/`, `assets/cinema/`, `phase08-cinematic.blend`; previews in `renders/preview/phase08_cinematic/`. All 14 tests pass. 2.3 s per frame.
- No technique status changed.

## 2026-12-25: Phase 9 done, Phase 10 package made
- User direction: final version keeps the cinematic stage but has the sun rays of Phase 8 before it. Built as `phase10-final.blend` with `assets/cinema_final/` and `scripts/cinema_final/`. The accepted scene is unchanged.
- Phase 9: loop passes in 21 places. Restart jump traced to compression and removed. Reports: PHASE-09-REPORT.md, PHASE-09-TECHNIQUE-AUDIT.md.
- Phase 10: `release/` made. Moved copy renders an identical frame. Report: PHASE-10-REPORT.md.
- Open: live test on Omarchy (needs approval), Windows test, brightness 0.81% against a limit of 0.5%.

## 2026-12-25: final touch-up, by user request
- Brightness drift 0.81% to 0.29%. Light sharpening after enlarging. User name removed from the final scene. Smallest file set (304 MB) tested: identical frame.
- Rendered and encoded again; all tests pass. Open: live test on Omarchy (needs approval), Windows test.
