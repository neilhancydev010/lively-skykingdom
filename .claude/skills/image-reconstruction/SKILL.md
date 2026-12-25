---
name: image-reconstruction
description: Turn the source image into depth, masks, layers and clean plates. Use for segmentation, depth estimation, alpha mattes, inpainting behind foreground objects, and mask-edge problems.
---

# Image reconstruction

Never edit `assets/source/source.png`. Record its SHA-256 before and after work.

## Working plate
Work at the source size, 1672x941. Scale to 1920x1080 only after the layers are combined. Phase 1 is built by `scripts/phase01_*.py`; read `docs/PHASE-01-REPORT.md` for limits before moving any layer. Blend layers in linear light, straight alpha, in the order of `assets/layers/stack.json`.

## Outputs
- `assets/depth/depth_refined.png`: 16-bit, 1 = near, 0 = far. Load as Non-Color.
- `assets/masks/layer_<name>.png` (soft mattes) and `region_<name>.png` (semantic regions): 16-bit grey, white = included.
- `assets/masks/flow_water.png`, `flow_air.png`: R and G direction, B speed.
- `assets/layers/NN_<name>.png`: RGBA, straight alpha, colour bled past the edge, hidden areas already filled.

## Method
1. Depth: a local monocular model gives relative order only. Correct it with masks: sky and planet to 0, each waterfall to its cliff's depth, pool to a smooth ramp.
2. Masks: start from model or colour/luma selection, then fix by polygon. Falls, pool and cascade need hand-checked outlines; they set the silhouette.
3. Leaves against bright sky: make a luminance matte within a rough tree mask, not a hard polygon. The sun's bloom crosses the leaves, so keep bloom in the sky layer.
4. Edge colour: estimate foreground colour where alpha is between 0 and 1. Otherwise moving leaves carry a sky-coloured fringe.
5. Clean plates: fill only what motion can reveal, i.e. maximum displacement plus 8 px. Classical inpainting suits thin gaps; large fills need painted or cloned texture.

## Checks
- `sum of layers over clean plates` reproduces the plate: mean absolute error below 1/255 outside filled areas.
- View each layer over mid-grey, black and magenta at 200%.
- Shift each moving layer by its maximum displacement: no holes, doubles or fringe.
- Depth has no steps across a single surface.

Run with `.venv/bin/python`; setup is in docs/phase00/DEPENDENCIES.md.
