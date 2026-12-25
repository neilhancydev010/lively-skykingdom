# Phased production plan

These phases replace the earlier list. One phase at a time: build it, show it, report, then wait for the user. Before each, review [the register](LOCKED-VISUAL-TECHNIQUES.md) and [the matrix](TECHNIQUE-COVERAGE-MATRIX.md). Every phase passes gates A to G in [the quality criteria](QUALITY-ACCEPTANCE-CRITERIA.md).

Finished phases are never overwritten: each saves a new `blender/sky_vNN_<phase>.blend`, its own script and its own preview folder.

## Phase 0: Source analysis and hardware audit
- **Goal:** Agree what moves, what stays still, and the open decisions.
- **Delivers:** Motion map over the artwork; decisions logged.
- **Main techniques:** none new.
- **Done when:** User confirms the motion map.

## Phase 1: Image segmentation, depth and alpha masks
- **Goal:** Split the artwork into clean, registered layers.
- **Delivers:** Plate, depth, masks, layers, clean plates.
- **Main techniques:** Alpha masking.
- **Done when:** Layers rebuild the plate; edges clean at 200%.

## Phase 2: 2.5D geometry, terrain and environment reconstruction
- **Goal:** Build the fixed-camera scene and proxy terrain.
- **Delivers:** Scene v02, camera, cards, displaced proxies.
- **Main techniques:** Displacement mapping.
- **Supporting:** Texture splatting.
- **Done when:** Static render differs from the plate by under 2/255.

## Phase 3: PBR materials, shading and surface detailing
- **Goal:** Give rebuilt surfaces believable materials.
- **Delivers:** Material library, splat weights, decals, wear.
- **Main techniques:** Procedural textures, Advanced shading, Texture splatting, Edge wear, Tile color variation, Peeling paint, Interior mapping, Decal projection, Physically based rendering, Slight emissive materials.
- **Supporting:** Displacement mapping, Ambient occlusion, Subsurface scattering, Global illumination.
- **Done when:** Material sheet and in-scene still approved.

## Phase 4: Water, waterfalls, reflections and caustics
- **Goal:** Make falls and pool behave as water.
- **Delivers:** Water, spray, reflection, caustic systems.
- **Main techniques:** Planar reflections, Flow map distortion, Particle systems, Caustics.
- **Supporting:** Displacement mapping, Procedural textures, Advanced shading, Ray tracing, Poisson disk sampling, Turbulence textures, Physically based rendering, Fog.
- **Done when:** Falls go down, outlines fixed, reflection tied to ripples.

## Phase 5: Vegetation, fractal trees and wind
- **Goal:** Move plants as plants.
- **Delivers:** Branch skeleton, leaf motion, flowers, glow.
- **Main techniques:** Fractal trees, Poisson disk sampling, Subsurface scattering, Bioluminescence.
- **Supporting:** Alpha masking, Soft shadows, Shadows, Physically based rendering, Slight emissive materials.
- **Done when:** Trunk still, tips lead, no fringe or rubber.

## Phase 6: Lighting, shadows, AO, GI and ray tracing
- **Goal:** Tie moving things to light.
- **Delivers:** Sun, shadows, AO, indirect light, ratio pass.
- **Main techniques:** Soft shadows, Ambient occlusion, Shadows, Ray tracing, Global illumination.
- **Supporting:** Fractal trees, Planar reflections, Volumetric lighting, Physically based rendering, Caustics, Atmospheric scattering, Slight emissive materials.
- **Done when:** No double shading; brightness stable; compared with a Cycles still.

## Phase 7: Clouds, atmospheric scattering, volumetrics and fog
- **Goal:** Give the air depth and slow life.
- **Delivers:** Clouds, fog, haze, shafts, dust.
- **Main techniques:** Volumetric lighting, Turbulence textures, Atmospheric scattering, Fog.
- **Supporting:** Procedural textures, Alpha masking, Flow map distortion, Particle systems, Shadows, Poisson disk sampling.
- **Done when:** No slide back, pulse or banding.

## Phase 7.5: Living ecology and polish (added by the user)
- **Goal:** More life, not more animation.
- **Delivers:** A few birds and butterflies; the pool's dotted line repaired.
- **Done when:** They loop without a jump, belong to the scene, and earlier phases are unchanged.

## Phase 7.75: The inhabitants (added by the user)
- **Goal:** Show that people live here.
- **Delivers:** Six to twelve tiny people on places already in the painting.
- **Done when:** They stand on the ground, loop without a jump, and reward a close look.

## Phase 8: Integrated environment animation
- **Goal:** Balance all systems as one place.
- **Delivers:** Combined 540p preview.
- **Main techniques:** none new.
- **Supporting:** Bioluminescence.
- **Done when:** No effect draws the eye first; wind agrees across systems.

## Phase 9: Five-second seamless loop engineering
- **Goal:** Prove the loop.
- **Delivers:** Loop report, six-loop preview.
- **Main techniques:** audit of all 29.
- **Done when:** check_loop.py passes on full frame and moving crops.

## Phase 10: Final rendering, quality assurance and cross-platform delivery
- **Goal:** Render, check and package.
- **Delivers:** Master MP4, variants, Linux launcher, Windows guide, Blender project.
- **Main techniques:** audit of all 29.
- **Done when:** 150 frames, 5.000 s; plays on Linux; Windows checked by a person.

## Order and dependencies
Masks (1) feed everything. Proxies (2) carry materials (3), shadows and AO (6). Plant motion (5) must exist before its shadows (6), and leaf proxies before shafts (7). Mist at the falls starts simple in 4 and is finished in 7.

## Risks
| Risk | Response |
|---|---|
| Depth model barely separates distant layers | Set their order by mask in Phase 1 |
| Painted reflections are not true mirrors | Distort the painted ones; no strict mirror |
| One image gives poor geometry behind and beside objects | Fixed camera; proxies used for light only |
| New lighting doubles painted lighting | Relight ratio, clamped to about 0.8 to 1.25 |
| 29 techniques at once look busy | Strength follows fit; Phase 8 reduces whatever stands out |
| Light noise flickers | Enough samples, fixed seeds where suitable, checker after each phase |
| Five-second repeat is noticed | No single memorable event; mixed cycle counts |
| Shared memory runs out | One render at a time; textures at 2K where possible |

## Decisions by the user (2026-12-25)
1. The calm, dark pool stays as painted. The river strip above the right fall flows gently.
2. Peeling paint stays registered but unused.
3. Bioluminescence is extremely subtle, only on shaded flowers at lower left.
4. Composition, geography, architecture and palette are preserved.
5. Phase 1 packages approved, project-local only.
