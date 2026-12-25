# Phase 0: source analysis

Map image: `renders/preview/phase00/environment-map.png`. Data: [environment-map.json](environment-map.json). Rebuild both with `.venv/bin/python scripts/phase00_map.py`. Outlines are hand-placed guides in source pixels, not finished masks.

## Source file
`assets/source/source.png`: PNG, 1672x941, 8-bit sRGB, 2,769,104 bytes, SHA-256 `347307bf5991ef6727cd91c70474860745460cc18e776d956a4c7511162b157a`. Unchanged since first inspected. The file has no embedded title, author or history, so its content cannot prove where it came from; the user names it as the original.

## Map and motion
| Area | IDs | Motion | Main techniques (register numbers) |
|---|---|---|---|
| Foreground plants | V1 to V6 | leaves and tips lead, trunk still | 3, 4, 14, 18 |
| Plateau trees, valley woods | V7, V8 | under 0.5 px, or shading only | 3, 26 |
| Reflective pool | W1 | calm ripples | 1, 6, 7, 12, 25 |
| River strip | W2 | gentle flow towards the lip | 7, 16 |
| Falls | F1 to F6 | downward flow, outline fixed | 3, 7, 8, 16 |
| Rocks and cliffs | R1 to R5, R7 to R9 | none | 1, 9, 15, 23, 24 |
| Floating islands | R6 | none | 26 |
| Ruins | A1 to A3 | stone none; vines on A1 move | 17, 20, 22, 23 |
| Mountains | M1, M2 | none | 26 |
| Clouds | C1 to C5 | slow change of shape | 7, 16, 27 |
| Mist and haze | H1 to H3 | slow drift and density | 8, 16, 26, 27 |
| Planet | S1 | none | 3 |
| Glow candidates | G1, G2 | faint, slow | 28, 29 |

All 29 techniques stay in [the register](../LOCKED-VISUAL-TECHNIQUES.md); those not listed here (light, shadow, shading and paint) act across areas or have no target.

## Measurements
- **Sun:** visible through the canopy at about (279, 160). The scene is backlit from the upper left. Light travels down and to the right, towards the camera. Shafts fan out from this point.
- **Sun glint in the pool:** about (259, 795).
- **Horizon:** halfway between sun and glint, about y = 478. The picture's middle is 470, so the camera is nearly level. This is an estimate.
- **River strip:** about 150 px long but only 9 to 10 px high. Movement there will be a quiet shimmer, not clear waves.
- **Glow candidates:** G1 mean brightness 41 of 255 and G2 between 52 and 58, both in shade. Flowers beside the sun glint measure 89 and are excluded.

## Finding: pool reflections are painted, not true mirrors
About y = 478 as the mirror line, the right fall (y 437 to 700) would reflect at y 256 to 519, above the pool. The painting shows it near (1325, 910). The dark plant-like reflection near (940, 850) is also not below the shrub. A strict mirror would therefore replace the artwork's reflections with different ones.

**Consequence for Phase 4:** the painted reflections stay as the base and are distorted by the ripples. Movement of falls, clouds and plants is passed to the matching painted reflection by hand-placed links, not by a mirror.

## Depth test
The local model separates tree, arches, ledge, pool rim, shrub and flowers cleanly. It gives almost no separation among castle, mountain, islands and sky, and no clear edge for the falls. Those need depth set by mask in Phase 1.
