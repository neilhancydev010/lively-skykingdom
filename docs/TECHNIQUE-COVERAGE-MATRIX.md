# Technique coverage matrix

M = main phase, s = supporting phase. Details are in [the register](LOCKED-VISUAL-TECHNIQUES.md). Phases 0, 9 and 10 introduce no technique: 0 plans, 9 and 10 check all of them.

| # | Technique | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | Fit | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Displacement mapping |  | M | s | s |  |  |  |  | Strong | Accepted |
| 2 | Procedural textures |  |  | M | s |  |  | s |  | Strong | Implemented |
| 3 | Alpha masking | M |  |  |  | s |  | s |  | Strong | Accepted |
| 4 | Fractal trees |  |  |  |  | M | s |  |  | Supporting | Implemented |
| 5 | Soft shadows |  |  |  |  | s | M |  |  | Strong | Implemented |
| 6 | Planar reflections |  |  |  | M |  | s |  |  | Strong | Prototyped |
| 7 | Flow map distortion |  |  |  | M |  |  | s |  | Strong | Implemented |
| 8 | Particle systems |  |  |  | M |  |  | s |  | Strong | Implemented |
| 9 | Ambient occlusion |  |  | s |  |  | M |  |  | Supporting | Implemented |
| 10 | Volumetric lighting |  |  |  |  |  | s | M |  | Strong | Implemented |
| 11 | Shadows |  |  |  |  | s | M | s |  | Strong | Implemented |
| 12 | Advanced shading |  |  | M | s |  |  |  |  | Strong | Implemented |
| 13 | Ray tracing |  |  |  | s |  | M |  |  | Supporting | Prototyped |
| 14 | Poisson disk sampling |  |  |  | s | M |  | s |  | Supporting | Implemented |
| 15 | Texture splatting |  | s | M |  |  |  |  |  | Strong | Implemented |
| 16 | Turbulence textures |  |  |  | s |  |  | M |  | Strong | Implemented |
| 17 | Edge wear |  |  | M |  |  |  |  |  | Supporting | Implemented |
| 18 | Subsurface scattering |  |  | s |  | M |  |  |  | Strong | Implemented |
| 19 | Global illumination |  |  | s |  |  | M |  |  | Supporting | Implemented |
| 20 | Tile color variation |  |  | M |  |  |  |  |  | Supporting | Implemented |
| 21 | Peeling paint |  |  | M |  |  |  |  |  | No visible target | Specified |
| 22 | Interior mapping |  |  | M |  |  |  |  |  | Marginal | Implemented |
| 23 | Decal projection |  |  | M |  |  |  |  |  | Supporting | Implemented |
| 24 | Physically based rendering |  |  | M | s | s | s |  |  | Strong | Implemented |
| 25 | Caustics |  |  |  | M |  | s |  |  | Marginal | Implemented |
| 26 | Atmospheric scattering |  |  |  |  |  | s | M |  | Strong | Implemented |
| 27 | Fog |  |  |  | s |  |  | M |  | Strong | Implemented |
| 28 | Slight emissive materials |  |  | M |  | s | s |  |  | Supporting | Implemented |
| 29 | Bioluminescence |  |  |  |  | M |  |  | s | Marginal | Implemented |

Phase 8 combines every system built so far; only techniques with work specific to it are marked.

## Audit after each phase
For each technique marked M or s in that phase, record in PRODUCTION-LOG.md: the script or node group, the preview file, the measured acceptance result, and the new status. Anything not done gets a reason and stays open.
