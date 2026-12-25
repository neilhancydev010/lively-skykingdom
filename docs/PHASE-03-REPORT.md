# Phase 3 report: materials and surface detail

**Status: completed; the user opened Phase 4 on 2026-12-25.** Nothing is animated. Phase 1 and 2 files are unchanged by checksum; geometry was not rebuilt.

## Previews, in `renders/preview/phase03/`
| Asked for | File |
|---|---|
| Material overview | `01-material-overview.png` |
| Stone and cliffs | `02-stone-and-cliffs.png` |
| Wet rock | `03-wet-rock.png` |
| Vegetation | `04-vegetation.png` |
| Architecture | `05-architecture.png` |
| Node documentation | `docs/MATERIAL-NODES.md` |
| Comparison | `07-comparison.png` |
| Performance | below |

Close-ups show four columns: original, with materials, the same at three times the strength, and the material alone on the hidden shapes.

## Checks
| Check | Result |
|---|---|
| Strength 0 gives the original | largest difference 0.0017 |
| Overall change | mean 0.006, 99% of pixels under 0.038 |
| Colour per region | largest shift dE 0.57; about 1 is the smallest visible |
| Brightness per region | largest -1.65%, front boulders |
| Finest detail | +0.6% on average, +3.6% at most, so no sharpening |
| New single-pixel sparkle | none |
| Two frames compared | identical |
| Stored surfaces against live materials | largest difference 0.0006 |
| Flower glow | 1.6% at most |
| Composition, camera, gaps in paths | all Phase 2 scene checks pass |

## Performance, 1672x941, 16 samples, measured alone
| Scene | Per frame | 150 frames |
|---|---|---|
| Phase 2 | 1.0 s | 2.6 min |
| All materials live | 10.8 s | 27 min |
| Static surfaces stored (chosen) | 1.8 s | 4.5 min |

The live master compiles shaders for some 3 minutes the first time it renders on a machine. No geometry was added.

## Found and fixed
Sheen on the pool with hard grey patches; leaf variation as a polygon mosaic; wet highlights as single white pixels; sheen inside painted shadow; no soil found; plateau trees missed because of haze; highlights clipped when stored; glow ignoring the strength control.

## Limits
- **The change is subtle at normal size.** The painting already holds most surface detail and light. `Strength` can be raised without rebuilding.
- **Wet sheen is faint** in the camera view, because the painted waterline lies in shadow. Wet and dry rock differ mostly by darkness there, which only partly meets the technique's own acceptance line. Moving water light in Phases 4 and 6 is the place to improve it.
- **Hidden pool surface** covers the lowest edge of some shoreline rocks. Invisible now; it needs trimming before reflections or shadows in Phases 4 and 6.
- **Hidden shapes' colour** keeps some blue haze and painted light on the castle and cliffs.
- **Stored surfaces do not react to moving lamps.** Phase 6 light must act through the hidden shapes, as planned.
- **Material borders** come from colour and hand outlines, so small patches may be assigned wrongly.

## Techniques
- **Implemented:** 2 procedural textures, 12 advanced shading (see wet sheen above), 15 splatting, 17 edge wear, 20 block variation, 22 interior mapping (16 small castle recesses, barely visible), 23 decals (10), 24 physically based surfaces, 28 slight emission. Displacement keeps its status and gains painted relief in the light response.
- **Prototyped:** 16 turbulence (static in clouds; looping is Phase 7), 18 light through leaves (needs moving leaves in Phase 5).
- **Not used:** 21 peeling paint. There is still no painted surface in the artwork.
- **Not started, supporting role only:** 9 ambient occlusion and 19 global illumination, both led by Phase 6.
