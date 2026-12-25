# Phase 9: audit of the 29 techniques

Checked in the scene itself (`docs/phase09/scene-audit-final.json`), not only in old reports. Every group, material or object named under Implementation was found in the scene by the script that writes this page.

The register keeps its own words (Specified, Prototyped, Implemented, Accepted). This page is stricter: what the register calls Implemented but is a stand-in is called Approximated here.

Totals: Implemented 19, Approximated 7, Prototype 1, Rejected 1, Unused 1.

**One fact covers many rows.** The visible layers are the painting, moved and multiplied by maps. Light, shade and surface were computed by Blender on hidden shapes and stored. Little of it is computed again in each frame.

## 1. Displacement mapping

| | |
|---|---|
| Status | Implemented |
| Location | all painted layers |
| Implementation | Geometry nodes group SKY_ViewRelief moves the points of 41 layers along the line of sight, by a depth map |
| Evidence | docs/PHASE-02-REPORT.md |
| Quality | Successful. Under a fixed camera it shows only through shadow and overlap |
| Impact | Low in the still, needed for the shadow shapes |
| Recommendation | Preserve |

## 2. Procedural textures

| | |
|---|---|
| Status | Implemented |
| Location | hidden stone, moss, bark, soil, grass shapes; mist; distant air |
| Implementation | Noise recipes MAT_*; noise in SKY_Air and in the mist particles |
| Evidence | docs/PHASE-03-REPORT.md |
| Quality | Successful; surfaces were baked into stored pictures, so the noise is not computed live there |
| Impact | Low to medium |
| Recommendation | Preserve |

## 3. Alpha masking

| | |
|---|---|
| Status | Implemented |
| Location | every layer, animal and person |
| Implementation | Soft alpha per layer, blended far to near |
| Evidence | docs/PHASE-01-REPORT.md; alpha of all final frames is fully opaque |
| Quality | Successful. 3 specks remain at one repaired edge |
| Impact | High |
| Recommendation | Preserve |

## 4. Fractal trees

| | |
|---|---|
| Status | Implemented |
| Location | upper left tree, shrub |
| Implementation | Seeded five-level branch skeleton drives VEG_WindBranches. The skeleton itself is not rendered |
| Evidence | docs/PHASE-05-REPORT.md; VEG_FractalTree is hidden in the scene |
| Quality | Successful as motion driver; no fractal tree is visible as such |
| Impact | Medium, motion only |
| Recommendation | Preserve |

## 5. Soft shadows

| | |
|---|---|
| Status | Approximated |
| Location | canopy, ivy, arches, shrub, bank |
| Implementation | Rendered in EEVEE on hidden shapes with a 0.9 degree sun, stored as looping maps, applied by LIGHT_Relight |
| Evidence | docs/PHASE-06-REPORT.md |
| Quality | Limited: far layers cast nothing |
| Impact | Low to medium |
| Recommendation | Preserve |

## 6. Planar reflections

| | |
|---|---|
| Status | Prototype |
| Location | pool |
| Implementation | The painted reflection, moved by ripples. A traced mirror was built, compared and refused by the user |
| Evidence | docs/PHASE-06-REPORT.md; no plane probe in the scene |
| Quality | Limited: clouds and plants do not move in the reflection; only the cascade does |
| Impact | High, but it is not a computed reflection |
| Recommendation | Preserve the painted one, by user direction |

## 7. Flow map distortion

| | |
|---|---|
| Status | Implemented |
| Location | five falls, cascade, river |
| Implementation | Flow and coordinate maps with two crossfaded phases, WATER_TwoPhase |
| Evidence | docs/PHASE-04-REPORT.md; water off removes more than half of all frame-to-frame change |
| Quality | Successful |
| Impact | High |
| Recommendation | Preserve |

## 8. Particle systems

| | |
|---|---|
| Status | Implemented |
| Location | spray, fall mist, motes |
| Implementation | Geometry nodes: 5 spray, 4 mist and 1 mote system, each on whole cycles |
| Evidence | docs/PHASE-04-REPORT.md, docs/PHASE-07-REPORT.md |
| Quality | Successful; spray is fine and easy to miss |
| Impact | Low to medium |
| Recommendation | Preserve |

## 9. Ambient occlusion

| | |
|---|---|
| Status | Approximated |
| Location | rock joints, plant bases |
| Implementation | EEVEE contact shade on hidden shapes, stored; fixed part 2% at most |
| Evidence | docs/PHASE-06-REPORT.md |
| Quality | Successful at its small size |
| Impact | Very low |
| Recommendation | Preserve |

## 10. Volumetric lighting

| | |
|---|---|
| Status | Implemented |
| Location | air under the tree |
| Implementation | A real EEVEE volume was rendered once and stored as a constant and four cycles; played by ATM_Sunrays. Not computed live |
| Evidence | docs/PHASE-07-REPORT.md; assets/atmosphere/rays_*.png |
| Quality | Successful. This is the ray look chosen by the user for the final version |
| Impact | High |
| Recommendation | Preserve |

## 11. Shadows

| | |
|---|---|
| Status | Implemented |
| Location | moving shade of plants; slow cloud shade |
| Implementation | Stored cast shadows in LIGHT_Relight; cloud shade in ATM_CloudShade |
| Evidence | docs/PHASE-06-REPORT.md, docs/PHASE-07-REPORT.md |
| Quality | Successful; the cloud shade is not cast by the visible clouds |
| Impact | Medium |
| Recommendation | Preserve |

## 12. Advanced shading

| | |
|---|---|
| Status | Implemented |
| Location | pool, falls, thin leaves, wet stone |
| Implementation | Principled and translucent shading turned into gains: WATER_PoolLight, WATER_FallLight, VEG_LeafLight |
| Evidence | docs/PHASE-03-REPORT.md; both shader types found in these groups |
| Quality | Limited: wet highlight is faint because the waterline lies in painted shade |
| Impact | Medium |
| Recommendation | Preserve |

## 13. Ray tracing

| | |
|---|---|
| Status | Rejected |
| Location | nowhere in the final picture |
| Implementation | EEVEE ray tracing is off. Cycles was used for reference stills only |
| Evidence | docs/PHASE-06-REPORT.md; scene setting use_raytracing = False |
| Quality | Tested: flashing specks |
| Impact | None |
| Recommendation | Omit |

## 14. Poisson disk sampling

| | |
|---|---|
| Status | Implemented |
| Location | leaf clumps, flower phases, motes |
| Implementation | Seeded points with minimum distance, made by scripts and stored |
| Evidence | docs/PHASE-05-REPORT.md |
| Quality | Successful, invisible by nature |
| Impact | Low |
| Recommendation | Preserve |

## 15. Texture splatting

| | |
|---|---|
| Status | Implemented |
| Location | rock, moss, soil, grass, leaf on hidden shapes |
| Implementation | Three weight maps mixed by SKY_SplatAdd; the result is stored in assets/materials/surface |
| Evidence | docs/PHASE-03-REPORT.md |
| Quality | Successful |
| Impact | Low |
| Recommendation | Preserve |

## 16. Turbulence textures

| | |
|---|---|
| Status | Implemented |
| Location | fog sheets, haze, cloud drift |
| Implementation | Looping billow group ATM_Billow |
| Evidence | docs/PHASE-07-REPORT.md |
| Quality | Successful |
| Impact | Medium |
| Recommendation | Preserve |

## 17. Edge wear

| | |
|---|---|
| Status | Implemented |
| Location | near arches |
| Implementation | Curvature mask baked into the surface picture |
| Evidence | docs/PHASE-03-REPORT.md |
| Quality | Limited: visible only when enlarged, as specified |
| Impact | Very low |
| Recommendation | Preserve |

## 18. Subsurface scattering

| | |
|---|---|
| Status | Approximated |
| Location | backlit leaves, petals |
| Implementation | Translucent shading of thin leaves in VEG_LeafLight; no true subsurface shader is in the scene |
| Evidence | docs/PHASE-05-REPORT.md |
| Quality | Successful for leaves |
| Impact | Low to medium |
| Recommendation | Preserve |

## 19. Global illumination

| | |
|---|---|
| Status | Approximated |
| Location | undersides, arches |
| Implementation | EEVEE fast GI on hidden shapes, checked against Cycles, stored as a fixed 1 to 2% map |
| Evidence | docs/PHASE-06-REPORT.md; the fast GI switch is still on in the scene but the rendered layers do not use it |
| Quality | Limited: too small to notice alone |
| Impact | Very low |
| Recommendation | Preserve |

## 20. Tile color variation

| | |
|---|---|
| Status | Implemented |
| Location | stone blocks, leaf clumps |
| Implementation | 3.5% variation per block, baked |
| Evidence | docs/PHASE-03-REPORT.md |
| Quality | Successful, subtle |
| Impact | Very low |
| Recommendation | Preserve |

## 21. Peeling paint

| | |
|---|---|
| Status | Unused |
| Location | nowhere |
| Implementation | The artwork has no painted surface |
| Evidence | No material or map for it in the scene; user decision |
| Quality | Not applicable |
| Impact | None |
| Recommendation | Omit. Not to be claimed as implemented |

## 22. Interior mapping

| | |
|---|---|
| Status | Approximated |
| Location | 16 castle recesses |
| Implementation | Dark recess shading from a stored opening mask, not a live room lookup |
| Evidence | docs/PHASE-03-REPORT.md |
| Quality | Limited: openings are about 15 px wide |
| Impact | Very low |
| Recommendation | Preserve |

## 23. Decal projection

| | |
|---|---|
| Status | Implemented |
| Location | ruins, bank, rim, boulders |
| Implementation | Projected marks as separate meshes |
| Evidence | docs/PHASE-03-REPORT.md; 9 decal objects are rendered (older reports say ten) |
| Quality | Successful |
| Impact | Low |
| Recommendation | Preserve |

## 24. Physically based rendering

| | |
|---|---|
| Status | Implemented |
| Location | hidden stone, plant, soil and water shapes |
| Implementation | Principled shading on the hidden shapes supplies light, shade and surface gains. The visible layers are the painting times these gains |
| Evidence | docs/PHASE-03-REPORT.md; visible materials are emission only |
| Quality | Limited: the picture is a relit painting, not a full physical render |
| Impact | Medium |
| Recommendation | Preserve |

## 25. Caustics

| | |
|---|---|
| Status | Approximated |
| Location | wet rock at the pool edge |
| Implementation | Pattern derived from the ripples, 592 px, 6% at most |
| Evidence | docs/PHASE-04-REPORT.md |
| Quality | Limited: faint |
| Impact | Very low |
| Recommendation | Preserve |

## 26. Atmospheric scattering

| | |
|---|---|
| Status | Approximated |
| Location | mountain, islands, clouds |
| Implementation | Haze sheets and SKY_Air by distance; no physical scattering model |
| Evidence | docs/PHASE-07-REPORT.md |
| Quality | Successful in look |
| Impact | Medium to high |
| Recommendation | Preserve |

## 27. Fog

| | |
|---|---|
| Status | Implemented |
| Location | valley, falls, bank |
| Implementation | Three moving fog sheets; valley at 75% since Phase 8 |
| Evidence | docs/PHASE-07-REPORT.md; air off changes 17% of the picture by more than 5 of 255 |
| Quality | Successful. Sheets, not a volume |
| Impact | High |
| Recommendation | Preserve |

## 28. Slight emissive materials

| | |
|---|---|
| Status | Implemented |
| Location | shaded flowers |
| Implementation | Small lift by VEG_Glow |
| Evidence | docs/PHASE-05-REPORT.md |
| Quality | Successful at the wanted level |
| Impact | Very low |
| Recommendation | Preserve |

## 29. Bioluminescence

| | |
|---|---|
| Status | Implemented |
| Location | two shaded flower patches |
| Implementation | Steady glow, 2.1% at most, falling off on nearby leaves |
| Evidence | docs/PHASE-05-REPORT.md |
| Quality | Successful at the wanted level: not noticed at first look |
| Impact | Very low |
| Recommendation | Preserve |
