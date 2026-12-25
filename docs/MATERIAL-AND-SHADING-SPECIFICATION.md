# Material and shading specification

Starting values for Phase 3, to be tuned by eye against the artwork. Base colour is sampled from the plate with its lighting reduced. Dielectrics use IOR 1.45 unless noted; nothing here is metal.

| Material | Where | Roughness | Relief | Colour variation | Special |
|---|---|---|---|---|---|
| Natural rock | cliffs, bank | 0.75 to 0.95 | displacement for large forms, bump for grain | 5 to 10% | splat base layer |
| Wet rock | cascade, waterline | 0.15 to 0.4 | as rock, softened | 30 to 50% darker | coat with IOR 1.33, masked by height above water |
| Moss | rock tops | 0.9 to 1 | fine bump | green to olive, 10% | slight subsurface; grows on upward slopes |
| Soil | gaps on the bank | 0.85 to 1 | small bump | 5% | splat layer, darker when damp |
| Grass | bank, plateau | 0.5 to 0.7 | cards near, texture far | 10% per plant | translucency |
| Leaves | tree, shrubs, vines | 0.35 to 0.6 | normal only | 10% per leaf | translucency 0.3 to 0.5 near the sun |
| Bark | tree at left | 0.8 to 0.95 | displacement along limbs | 5% | moss mask on upper side |
| Water | pool | 0.02 to 0.1 | looping ripple height | darker with depth | IOR 1.33, Fresnel, refraction of bed |
| Waterfall surfaces | falls, cascade | 0.3 to 0.6 | flow-driven normal | white foam to blue-grey | opacity by foam; mostly scattering, little mirror |
| Ancient stone | arches, castle | 0.7 to 0.9 | block joints, chips | 2 to 6% per block | edge wear, decals, tile variation |
| Weathered paint | no visible surface | 0.5 to 0.8 | flake height 1 to 2 mm | faded | held in reserve; see technique 21 |
| Clouds | sky, cloud sea | not a surface | alpha and density | sunlit warm, shade blue | forward scattering towards the sun |
| Fog | valley, fall bases | not a surface | density noise | sampled from nearby cloud | anisotropy 0.3 to 0.6 |
| Emissive vegetation | shaded flowers | as leaves | - | own hue | emission below bloom threshold |

## Rules
- Plate areas: Emission shader, view transform Standard. Light changes arrive only by the relight ratio.
- Rebuilt areas: Principled BSDF, matched to the plate in a static render before anything moves.
- Splat weights always sum to 1. Break borders by height, not by a soft blur.
- No image texture may show the same feature twice in frame. Vary offset, rotation, scale and tint.
- Wear, decals and variation supplement what is painted. Compare on and off at 100% and 200%.
- Interior mapping only on dark recessed openings. The tall near arches show sky and stay open.
- Bake masks that need Cycles-only nodes, so EEVEE and Cycles agree.
- Normal, roughness, mask and depth images are Non-Color.
