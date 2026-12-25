# Phase 1 plan: segmentation, depth and alpha masks

**Status: approved with refinements and carried out.** The user asked for work at 1672x941, scaled to 1920x1080 afterwards, so file names and sizes below differ from the result. See [PHASE-01-REPORT.md](PHASE-01-REPORT.md).

Main technique: 3 Alpha masking. It also prepares data for 1, 4, 6, 7, 15, 26 and 27.

## Steps
| # | Work | Output | Check |
|---|---|---|---|
| 1 | Make the working plate: 1920x1080, 16-bit, Lanczos, under 1 px crop | `assets/layers/plate_1920.png` | source hash unchanged; no ringing at edges |
| 2 | Build masks from the Phase 0 outlines, refined by colour, brightness and edges | `assets/masks/*.png` | overlay of each at 200% |
| 3 | Fine leaf matte against sky for tree, vines and shrub | tree, vine and shrub masks | no sky fringe over grey, black and magenta |
| 4 | Hand-check falls, cascade, river strip and pool shoreline | water masks | outline within 1 px of the painting |
| 5 | Run the depth model, then correct it by mask: fixed order for sky, planet, mountain, islands, castle, plateau, falls | `assets/depth/depth_1920.png` | order right at sample points; no steps on one surface |
| 6 | Fill behind moving parts only, by movement range plus 8 px | `assets/layers/clean_*.png` | shift test shows no hole or double edge |
| 7 | Flow direction guides for falls, river strip and pool | `assets/masks/flow_*.png` | arrows drawn over the plate |
| 8 | Rebuild test: stack all layers | error image and contact sheet | mean error under 1/255 outside filled areas |

Scripts: `scripts/phase01_masks.py`, `phase01_depth.py`, `phase01_layers.py`, `phase01_check.py`.

## Layers, front to back
Near flowers and lily pads; front boulders; pool; cascade; bank, boulders and flower slope; tree; near arches with vines; pool rim, shrub and plants; right cliff and ruins; falls and mist; plateau and river strip; castle; cloud sea; far cliff and islands; mountain; clouds; planet; sky.

## You will see
A contact sheet of masks, a corrected depth map, a cut-out of the tree over plain grey, a layer rebuild next to the original, and a short shift test for hidden edges. No animation.

## Hard parts
- **Leaves around the sun:** bloom hides leaf edges. Bloom stays with the sky; those leaves will move least.
- **Falls fading into cloud:** there is no true edge, so these masks end in a soft gradient.
- **Cloud sea against cliffs:** soft and overlapping. Expect one round of correction.
- **Behind the tree canopy:** large hidden sky. Only narrow strips are filled, which limits how far leaves may move.

## Done when
All checks pass, gates A to G are logged, and the user approves the previews.
