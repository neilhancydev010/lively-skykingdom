# Material nodes, Phase 3

Built by `scripts/phase03_materials.py`. Editable master: `blender/sky-kingdom_p03_live.blend`. Fast scene: `blender/sky-kingdom.blend`.

## Rule against double lighting
    seen colour = painting x gain
    gain = tint x lit(with surface detail) / lit(smooth) x small local effects
Both "lit" terms are the same Principled surface under the same lamps. Without detail the gain is 1 and the painting is untouched. The ratio is held between 0.80 and 1.25. Shader to RGB makes this EEVEE only.

**Controls:** node group `SKY_Strength`. `Strength` 0 is the painting, 1 the approved look. `Flower Glow` is separate.

## The twelve materials
| # | Material | Node group | Surface settings | Used on |
|---|---|---|---|---|
| 1 | Stone and cliffs | `MAT_rock` | roughness .76 to .94, three octaves, 7% tint | cliffs, islands, mountain, bank |
| 2 | Wet rock | `SKY_WetSheen` | roughness .38, IOR 1.33, 7% darker, broad highlight up to .06, blocked by painted shadow | waterline, cascade, beside the falls |
| 3 | Moss and lichen | `MAT_moss`, `DECAL_lichen` | roughness .90 to 1, green to olive; slight subsurface on hidden shapes | rock tops, ruins |
| 4 | Soil | `MAT_soil` | roughness .86 to .98 | dark pockets between plants |
| 5 | Grass | `MAT_grass` | roughness .52 to .70, upright grain | bank, plateau |
| 6 | Bark | `MAT_bark` | roughness .80 to .95 | tree limbs |
| 7 | Leaves | `MAT_leaf` | roughness .42 to .60, 3.5% per clump, sun through leaves up to 4% | tree, shrub, bushes, flowers, pads |
| 8 | Water | `SKY_Pool` | IOR 1.333, ripple Fresnel ratio, 7% at most | pool |
| 9 | Waterfalls | `MAT_fall` | roughness .30 to .60, grain along the fall | falls, cascade, river strip |
| 10 | Ancient stone | `MAT_stone`, `SKY_Interior`, `DECAL_streak`, `DECAL_crack` | roughness .72 to .90, 3.5% per block, worn edges | arches, castle, right ruins |
| 11 | Air | `SKY_Air` | warped turbulence, 5% density at most, 2% scatter near the sun | three cloud layers |
| 12 | Glowing petals | in bank and near flowers | own colour plus a little blue, under 3% | shaded flowers, lower left |

The sky and planet have no material and stay exactly as painted.

## Shared parts
- `SKY_SplatAdd`: adds one recipe by weight x height, so borders break up naturally. Weights are normalised to 1.
- `SKY_LightRatio`: the ratio above.
- Hidden `PROXY_` shapes use the same recipes as full Principled surfaces, with coat for wetness, translucency for leaves and an estimated unlit colour.

## Maps in `assets/materials/`
| File | Channels |
|---|---|
| `splat_a`, `splat_b`, `splat_c` | rock, moss, soil / grass, stone, bark / leaf, wet, glow |
| `detail` | block variation, edge wear, light through leaves |
| `form` | slope of the painted relief, right and down |
| `normal` | gentle surface direction |
| `interior` | recess position u, v and mask |
| `albedo_*` | unlit colour for hidden shapes |
| `surface/*` | stored result for 13 static layers, at half brightness |

## Why results are stored
Live, the graphs cost about 10.8 s a frame. The camera is fixed and these surfaces do not change, so one stored pixel per picture pixel gives the same image (largest difference 0.0006). Water, clouds and flower glow stay live for later phases. After editing the master, run `scripts/phase03_bake.py` as described in its header, or rebuild everything with `scripts/phase03_all.sh`. A full rebuild recreates the master from its script, so put lasting changes in the script.

## Detail limit
The smallest procedural octave is about 3 px or more, and highlights are broad. Finer detail would flicker once things move.
