# Phase 2 report: environment reconstruction

**Status: accepted by the user on 2026-12-25 and locked.** No animation, no final materials. Phase 1 assets are locked and unchanged (`docs/phase01-accepted.sha256`).

Scene: `blender/sky-kingdom.blend`. Saved copy of this version: `blender/sky-kingdom_p02_v01.blend`.

## Previews, in `renders/preview/phase02/`
| Asked for | File |
|---|---|
| Camera-matched render | `01-camera-match.png` |
| Geometry overview | `02-geometry-overview.png` |
| Wireframe and depth | `03-wireframe.png`, `03-depth.png` |
| Foreground and background separation | `04-separation.png` |
| Displacement | `05-displacement.png` |
| Original against reconstruction | `06-comparison.png`, close-ups in `07-edge-closeups.png` |

## How it is built
- **Camera:** level, locked, 50 degree view, horizon at picture row 478. The lens is shifted, not tilted, so uprights stay upright.
- **Relief on sight lines:** each layer is a grid. A Geometry Nodes modifier slides every vertex along its own line of sight to the distance in that layer's map. Depth is real, yet each vertex keeps its picture position. The modifier's `Shape` and `Fine Relief` inputs can be turned down to zero.
- **Exact texture mapping:** coordinates are weighted by depth and divided again in the shader. Without this the painting drifted slightly inside sloping cells.
- **Two sets of objects:** `PLATE_` objects show the painting. `PROXY_` objects share the same shape in neutral grey, cut to the same outline, and are hidden from renders until lighting needs them in Phases 3 and 6.
- **Distances:** near ground comes from the depth model, calibrated by treating the pool as flat water 2.2 m below the eye (correlation 0.91). Beyond the ledge, distances are placed by hand.
- **Fine relief** comes from the painting's own light and dark, kept in proportion to each bump's width.
- **Separate water handles:** four falls, the small cascade, the pool, the river strip and the far fall can each be animated alone.

About 210,000 faces in total, 116,000 of them rendered. Collections 01 to 10 follow the requested groups; `PROXY_Light_Receivers` holds the hidden shapes. The three `HAZE_` cards in group 09 are empty placeholders for Phase 7.

## Tests
| Test | Result |
|---|---|
| Render against original | mean error 0.00007, largest 0.0017; one 8-bit step is 0.0039 |
| Alignment | 0.000 px shift |
| Silhouettes and stretching from the camera | every vertex within 0.0002 px of its picture position |
| Gaps, with magenta behind the scene | 0 pixels, also with the camera moved 3 cm |
| Near-to-far order | correct, 6 m flowers to 3000 m sky |
| Portability | all paths relative; a moved copy renders the same pixels |
| No animation, camera locked, textures at source size | pass |

Rebuild and retest everything: `scripts/phase02_all.sh`, about 50 s. A frame takes 2 to 3 s including start-up of the render.

## Found and fixed
Texture drift inside sloping cells; relief so deep that rocks became shards from the side; a ruler-straight crease in the right cliff; a big waterfall bent into an S; front clouds with sharp steps; a small double edge at the far fall.

## Limits
- **Only the front is real.** From the side, surfaces are stretched and hidden areas are smooth colour. The camera must stay fixed.
- **Distances are plausible, not measured.** The painting cannot tell us its true scale or lens.
- **Hidden backs:** objects have no rear sides, so shadows cast from behind them will need care in Phase 6.
- **Fine relief follows brightness,** so dark paint can read as a hollow. It is kept shallow for that reason.
- **Castle and islands** have rounded relief only. Walls and towers are not modelled separately, because the picture does not show enough.
- **Narrow arch:** a thin painted wisp in the opening is treated as stone in the hidden grey shape. It is invisible in the render.
- **Drawing order** is fixed per layer by object distance. A layer cannot pass through another.

## Decision for later phases
Render at 1672x941 and scale the finished frame to 1920x1080. Rendering directly at 1920x1080 was tested and strayed further from the scaled original (mean 0.011).

## Technique audit
- 1 Displacement mapping: Implemented.
- 3 Alpha masking: Accepted, through the user's approval of Phase 1; now also used in the scene.
- 15 Texture splatting: supporting role this phase was not started. It needs materials, which belong to Phase 3; the region masks are ready to act as weights.
- All other techniques unchanged. All 29 remain.
