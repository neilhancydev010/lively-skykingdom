# Phase 1 report: segmentation, depth and alpha masks

**Status: accepted by the user on 2026-12-25 and locked.** No animation was made. Source SHA-256 is unchanged.

## Deliverables
| # | Item | Files |
|---|---|---|
| 1 | Semantic map, 29 regions | `assets/masks/semantic_ids.png` + `.json`; previews `semantic-map.png`, `semantic-overlay.png` |
| 2 | Alpha masks | `assets/masks/layer_*.png` (20 soft mattes), `region_*.png` (29), `motion_sky_clouds`, `fixed_planet`, `glow_flowers` |
| 3 | Mask sheet | `mask-sheet.png` |
| 4 | Refined depth | `assets/depth/depth_refined.png` (raw model output kept beside it); preview `depth-refined.png` |
| 5 | Tree layers | `assets/layers/16_tree_limbs.png`, `17_tree_leaves.png`; previews `tree-on-grey.png`, `tree-on-magenta.png` |
| 6 | Layer stack, 20 layers | `assets/layers/00_sky.png` to `19_near_flowers.png`, order in `stack.json`; preview `layer-stack.png` |
| 7 | Hidden-area reconstruction | built into each layer; preview `occlusion-plates.png` |
| 8 | Flow maps | `assets/masks/flow_water.png`, `flow_air.png`; previews `flow-water.png`, `flow-air.png` |
| 9 | Comparison | `comparison.png` |
| 10 | This report | |

Previews are in `renders/preview/phase01/`. All assets are 1672x941, 16-bit, except the label map (8-bit) and `assets/layers/composite_1920.png` (1920x1080).

## Method
Outlines were placed by hand on close-ups, then snapped to image edges. The depth model separated near leaves from distance. Layers were peeled front to back in linear light, with hidden areas filled only from the colours of the layer that owns them. Layers continue beneath whatever covers them.

Rebuild, in order: `phase01_masks.py`, `phase01_layers.py`, `phase01_check.py`, `phase01_depth_flow.py`, all with `.venv/bin/python`. About 75 s in all.

## Acceptance tests
| Test | Result |
|---|---|
| Masks overlaid on original | inspected; outlines follow the image |
| Thin leaves, falls, arches, shrub, flowers | inspected at 3x, still and shifted (`edge-inspection.png`) |
| Missing regions | none: every pixel has a label and is covered |
| Rebuilt against original | mean error 0.0000004, largest 0.0003 (one 8-bit step is 0.0039) |
| 1920x1080 composite against scaled source | largest error 0.0003 |
| Source unchanged | yes |
| Portable | masks and checks reran from a moved folder with spaces in its name; no absolute paths |

The rebuild is exact by construction: it proves nothing was lost, not that the mattes are good. The shift test is the real check on mattes. It moved leaves, shrub and flowers 5 px, limbs 2 px and clouds 4 to 7 px.

## Faults found and fixed
Ghost specks in the sky behind leaves; smears behind limbs; cracks between limbs and leaves; missing pool beneath flowers; dark cliff showing behind the shrub; the ledge and arches first missing from the near mask; solid arches in the far-right ruin; a cut across an island's depth.

## Remaining limits
- **Limbs against leaves:** at 3 px of relative slip, a few faint specks show under the right-hand branch. Leaves must inherit their branch's motion and add at most about 2 px of their own.
- **Leaf gaps:** tiny gaps keep a trace of original sky, which moves with the leaves. Invisible at small movement, visible at large.
- **Hidden areas** are smooth colour, not invented detail. They suit narrow gaps only.
- **Frame edge:** the tree is cut by the top and left edges, so motion must fade to zero there.
- **Falls into mist:** no true edge exists. The matte is soft by judgement.
- **Vines** belong to the arches layer and need a motion mask in Phase 5. Tiny castle windows are not cut out.
- **Depth** is relative order. Values beyond the ledge are set by hand.
- **Scaling:** scaling layers one by one to 1080p puts 0.02% of pixels off by more than 0.05. Rendering at source size and scaling the finished frame avoids it. Decide in Phase 2.

## Technique audit
Technique 3, Alpha masking, moves to Prototyped: script, render and check exist, but it is not in a Blender scene yet. Data is ready for 1, 6, 7, 15, 26 and 27; their status is unchanged. Planar reflection stays registered; no mirror was made.
