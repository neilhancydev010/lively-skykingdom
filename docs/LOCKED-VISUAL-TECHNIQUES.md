# Locked visual techniques

The permanent register of 29 techniques. None may be removed or silently replaced. Review it before every phase, and update the status here and in [the coverage matrix](TECHNIQUE-COVERAGE-MATRIX.md) after it. Run `python scripts/check_techniques.py` to confirm both agree.

**Status:** Specified (written down only) -> Prototyped (works in a test) -> Implemented (in the project scene) -> Accepted (user approved a preview). A status rises only with evidence: a script, a render and a check.

**Fit:** how much the artwork offers it. Strong, Supporting (real but minor gain), Marginal (few pixels or hardly visible), No visible target. A weak fit stays registered with the reason; it is not faked to tick a box.

**Relight ratio:** the painting already holds light and shadow, so lighting it again would double them. Proxy geometry is rendered twice, animated and at rest, and only the ratio between them multiplies the plate. Surfaces rebuilt completely use normal PBR lighting instead.

## 1. Displacement mapping
- **Purpose:** Give rebuilt surfaces real relief so light and shadow behave.
- **Target:** Foreground rock bank, cliff faces, pool surface.
- **Fit:** Strong
- **Implementation:** Displace modifier or shader displacement on proxy meshes from depth plus high-pass plate detail; bump only for relief under about 2 px.
- **Dependencies:** Depth map, masks.
- **Performance:** Memory grows with subdivision; stay under about 1M faces in total.
- **Phase:** 2 (also 3, 4)
- **Acceptance:** Outline shifts by no more than 1 px against the plate; no stretched texture at the fixed view.
- **Status:** Accepted
- **Evidence so far:** Sight-line relief on every layer of sky-kingdom.blend; see PHASE-02-REPORT.md. Approved by the user with Phase 2.

## 2. Procedural textures
- **Purpose:** Add detail and motion that never needs a repeating image.
- **Target:** Rock grain, moss breakup, ripples, mist density.
- **Fit:** Strong
- **Implementation:** Noise, Voronoi and gradient nodes; animated ones only through skyloop.py.
- **Dependencies:** skyloop.py.
- **Performance:** Cheap; cost rises with noise detail, keep at 6 or less.
- **Phase:** 3 (also 4, 7)
- **Acceptance:** No visible repeat in frame; frame 151 equals frame 1.
- **Status:** Implemented
- **Evidence so far:** Seven surface recipes in the scene; no repeat visible. Loop helper tested earlier. See PHASE-03-REPORT.md.

## 3. Alpha masking
- **Purpose:** Separate elements so each can move alone.
- **Target:** Tree, leaves, vines, ruins, falls, pool, clouds, planet.
- **Fit:** Strong
- **Implementation:** 16-bit mattes; luminance matte for leaves on sky; edge colour cleaned.
- **Dependencies:** Plate, Phase 1 Python tools.
- **Performance:** Overlapping blended cards cost fill rate.
- **Phase:** 1 (also 5, 7)
- **Acceptance:** Layers rebuild the plate within 1/255 outside filled areas; no fringe at 200%.
- **Status:** Accepted
- **Evidence so far:** 20 mattes rebuild the source and pass a shift test; see PHASE-01-REPORT.md. Approved by the user with Phase 1.

## 4. Fractal trees
- **Purpose:** Give tree motion a true branch hierarchy.
- **Target:** The existing upper-left tree; shrub by the pool.
- **Fit:** Supporting
- **Implementation:** Fit a seeded recursive branch skeleton (L-system or space colonisation) over the painted tree. It drives motion by branch level and casts shadow. It adds no new visible tree.
- **Dependencies:** Tree matte, stiffness map.
- **Performance:** Skeleton is light; leaf proxies as instances.
- **Phase:** 5 (also 6)
- **Acceptance:** Skeleton overlays painted limbs within 5 px; trunk still, tips lead; same seed gives same tree.
- **Status:** Implemented
- **Evidence so far:** Five-level skeleton of 2,250 points bends the painted tree; traced limbs lie inside the painted ones; same seed gives the same tree. See PHASE-05-REPORT.md.

## 5. Soft shadows
- **Purpose:** Shadow edges that widen with distance, as under a real sun.
- **Target:** Leaf shade on bank and ruins.
- **Fit:** Strong
- **Implementation:** Sun lamp angle about 0.5 degrees, larger for haze; used through the relight ratio.
- **Dependencies:** Proxy geometry, sun direction.
- **Performance:** More samples needed; check noise at 32 and 64.
- **Phase:** 6 (also 5)
- **Acceptance:** Penumbra widens with distance; no crawling grain between frames.
- **Status:** Implemented
- **Evidence so far:** **Fully implemented.** One 0.9 degree sun; shadow edge measured from 5 to 35 mm, always widening with distance. Grain averaged out over the loop. See PHASE-06-REPORT.md.

## 6. Planar reflections
- **Purpose:** Make the pool mirror the scene above it.
- **Target:** Foreground pool.
- **Fit:** Strong
- **Implementation:** Keep the painted reflection as the base and distort it with the ripples. Phase 0 found it is not a true mirror of the scene, so motion above is passed to its painted counterpart by placed links. An EEVEE plane probe serves only rebuilt proxies.
- **Dependencies:** Pool mask, waterline, clean plates.
- **Performance:** One extra texture lookup per layer.
- **Phase:** 4 (also 6)
- **Acceptance:** At rest the pool matches the plate; when a fall, cloud or plant moves, its painted reflection moves with it.
- **Status:** Prototyped
- **Evidence so far:** Painted reflection moved by ripples; only the cascade is linked to its reflection. Phase 6 compared traced reflections and kept the painted ones, by user direction. Clouds and plants do not move in the reflection. See PHASE-06-REPORT.md.

## 7. Flow map distortion
- **Purpose:** Move painted water and cloud detail along a direction.
- **Target:** Falls, cascade, pool drift, cloud sea.
- **Fit:** Strong
- **Implementation:** Painted 2D direction map with two-phase blending from skyloop.flow_phases, phase offset per pixel.
- **Dependencies:** Masks, skyloop.py.
- **Performance:** Two samples per layer; cheap.
- **Phase:** 4 (also 7)
- **Acceptance:** Falls only move down; no pulse at the phase swap; outline fixed.
- **Status:** Implemented
- **Evidence so far:** Seven maps, one per fall and the river; every fall measured moving down and speeding up. See PHASE-04-REPORT.md.

## 8. Particle systems
- **Purpose:** Show spray and airborne matter as separate specks.
- **Target:** Fall bases, cascade splash, dust near the sun.
- **Fit:** Strong
- **Implementation:** Geometry Nodes instances whose position is a closed function of frame; no simulation cache.
- **Dependencies:** Fall base positions.
- **Performance:** A few thousand small instances at most.
- **Phase:** 4 (also 7)
- **Acceptance:** No particle pops; count constant between frames 1 and 151; not noticed first.
- **Status:** Implemented
- **Evidence so far:** Nine Geometry Nodes emitters; loop difference 0.0003. See PHASE-04-REPORT.md.

## 9. Ambient occlusion
- **Purpose:** Ground objects where they meet.
- **Target:** Rock joints, plant bases, ruins on the ledge.
- **Fit:** Supporting
- **Implementation:** AO on proxy geometry, used only for new or moving occluders because the plate already contains contact shade.
- **Dependencies:** Proxy geometry, relight ratio.
- **Performance:** Low in EEVEE with ray tracing on.
- **Phase:** 6 (also 3)
- **Acceptance:** No double darkening: static AO change under 2% where nothing moves.
- **Status:** Implemented
- **Evidence so far:** **Approximated.** EEVEE occlusion pass on hidden shapes, not real ray counts. Fixed part capped at 2%; moving part follows plants. See PHASE-06-REPORT.md.

## 10. Volumetric lighting
- **Purpose:** Make sunlight visible in the air.
- **Target:** Shafts from the sun through the tree, upper left.
- **Fit:** Strong
- **Implementation:** EEVEE volume with shadowing leaf proxies, compared with an image-based radial shaft; keep the better one.
- **Dependencies:** Sun position, leaf proxies, fog.
- **Performance:** Added about 1 s per frame in the benchmark.
- **Phase:** 7 (also 6)
- **Acceptance:** Shafts point to the sun; strength varies by 10% or less; no banding or flicker.
- **Status:** Implemented
- **Evidence so far:** **Fully implemented, single scattering.** Real EEVEE volume lit through the moving leaves, stored as whole cycles and added in front of the tree. Compared with an image-based shaft, which blew out the sun and ignored the leaves; the volume was kept. See PHASE-07-REPORT.md.

## 11. Shadows
- **Purpose:** Tie moving things to the surfaces beneath them.
- **Target:** Canopy on bank and ruins; cloud shade on plateau.
- **Fit:** Strong
- **Implementation:** Sun shadows from moving proxies, applied as relight ratio; cloud shade as low-contrast looping noise.
- **Dependencies:** Proxy geometry, Phase 5 motion.
- **Performance:** Included in the EEVEE base cost.
- **Phase:** 6 (also 5, 7)
- **Acceptance:** Shadow follows its caster frame by frame; direction matches painted light.
- **Status:** Implemented
- **Evidence so far:** **Fully implemented** for tree, ivy, shrub and rock below: likeness 0.95 to the traced shadow, no delay. The canopy casts nothing on the visible slope, since the sun is behind it. Cloud shade up to 4%, as drifting noise. See PHASE-06-REPORT.md and PHASE-07-REPORT.md.

## 12. Advanced shading
- **Purpose:** Handle surfaces one simple material cannot.
- **Target:** Wet rock, water, thin leaves.
- **Fit:** Strong
- **Implementation:** Layered shading: wetness coat, Fresnel mixing, translucency, masks from height and depth.
- **Dependencies:** PBR base, masks.
- **Performance:** Few extra closures; avoid stacked transparency.
- **Phase:** 3 (also 4)
- **Acceptance:** Wet and dry rock are told apart by highlight, not only by darkness.
- **Status:** Implemented
- **Evidence so far:** Wet sheen, Fresnel pool and leaf light in the scene; wet highlight is faint in painted shadow. See PHASE-03-REPORT.md.

## 13. Ray tracing
- **Purpose:** Better reflections and indirect light on rebuilt geometry.
- **Target:** Pool, wet rock, contact light.
- **Fit:** Supporting
- **Implementation:** EEVEE ray tracing (screen-space with probe fallback) for frames; Cycles path tracing for single reference stills.
- **Dependencies:** Proxy geometry.
- **Performance:** EEVEE adds about 1.5 s per frame; Cycles CPU far slower.
- **Phase:** 6 (also 4)
- **Acceptance:** Matches a Cycles reference still in direction and rough strength; no edge smearing on screen.
- **Status:** Prototyped
- **Evidence so far:** **Tested, not used in the picture.** Screen tracing left specks that flash (316 px, then 1). Cycles path tracing served as one reference still. No hardware ray tracing here. See PHASE-06-REPORT.md.

## 14. Poisson disk sampling
- **Purpose:** Even but irregular spacing, without clumps or grid.
- **Target:** Leaf proxies, grass tips, flowers, spray emitters, dust.
- **Fit:** Supporting
- **Implementation:** Geometry Nodes Distribute Points in Poisson Disk mode, fixed seed, density from masks.
- **Dependencies:** Masks, surfaces.
- **Performance:** Computed once; do not animate density.
- **Phase:** 5 (also 4, 7)
- **Acceptance:** Minimum spacing holds; identical points on each run and frame.
- **Status:** Implemented
- **Evidence so far:** Spaces leaves, clumps, spray and mist; spacing and repeatability tested. Adds no visible plants. See PHASE-05-REPORT.md.

## 15. Texture splatting
- **Purpose:** Blend ground materials by painted weights.
- **Target:** Bank: rock, moss, soil, grass.
- **Fit:** Strong
- **Implementation:** Weight maps from hue, slope and height, normalised to 1; height-aware blend.
- **Dependencies:** Masks, PBR materials.
- **Performance:** Up to four materials per surface.
- **Phase:** 3 (also 2)
- **Acceptance:** Weights sum to 1; borders follow the painted moss edges.
- **Status:** Implemented
- **Evidence so far:** Seven weights summing to 1 on every solid. See PHASE-03-REPORT.md.

## 16. Turbulence textures
- **Purpose:** Break up smooth motion in air and water.
- **Target:** Clouds, mist, spray, foam.
- **Fit:** Strong
- **Implementation:** Layered or domain-warped 4D noise, looped on a circle.
- **Dependencies:** skyloop.py.
- **Performance:** Each warp adds a noise evaluation; at most two.
- **Phase:** 7 (also 4)
- **Acceptance:** Shapes change without sliding or boiling; loops exactly.
- **Status:** Implemented
- **Evidence so far:** **Fully implemented.** Two stored seamless patterns circle in opposite directions; used for clouds, fog, mist, shade and rays. See PHASE-07-REPORT.md.

## 17. Edge wear
- **Purpose:** Show age on exposed stone corners.
- **Target:** Near arches at left.
- **Fit:** Supporting
- **Implementation:** Curvature or bevel-normal mask with noise breakup, lightening edges and raising roughness.
- **Dependencies:** Arch proxy mesh.
- **Performance:** Bevel node is Cycles only: bake the mask once.
- **Phase:** 3
- **Acceptance:** Visible only at 200%; painted wear not doubled.
- **Status:** Implemented
- **Evidence so far:** On the near arches. See PHASE-03-REPORT.md.

## 18. Subsurface scattering
- **Purpose:** Let light pass through thin living matter.
- **Target:** Backlit leaves near the sun, petals, moss.
- **Fit:** Strong
- **Implementation:** Translucent mix for leaves (thin sheets); true subsurface only for moss and petals.
- **Dependencies:** Leaf mask, sun direction.
- **Performance:** Translucency cheap; subsurface adds noise.
- **Phase:** 5 (also 3)
- **Acceptance:** Leaves brighten when turned between sun and camera, by 6% or less.
- **Status:** Implemented
- **Evidence so far:** Moving leaves change with light passing through: 3% for 99% of the tree, 6.4% at most. EEVEE approximation. See PHASE-05-REPORT.md.

## 19. Global illumination
- **Purpose:** Carry bounced sky and ground light into shade.
- **Target:** Undersides of rock, arches, plants over the pool.
- **Fit:** Supporting
- **Implementation:** EEVEE ray tracing plus light probes on proxies; compare with a Cycles still.
- **Dependencies:** Proxy geometry, sky colour.
- **Performance:** Probe bake once; static bake cannot flicker.
- **Phase:** 6 (also 3)
- **Acceptance:** Shade is tinted by nearby surfaces and stays stable through the loop.
- **Status:** Implemented
- **Evidence so far:** **Approximated.** EEVEE fast GI (screen-space scan), checked against Cycles, applied as a fixed map: bounce was only 1 to 2%. See PHASE-06-REPORT.md.

## 20. Tile color variation
- **Purpose:** Stop repeated blocks and textures looking identical.
- **Target:** Stone blocks of the arches, paving on the ledge, rock textures.
- **Fit:** Supporting
- **Implementation:** Random value per block or cell shifts hue, value and roughness slightly.
- **Dependencies:** Block mask or Voronoi cells.
- **Performance:** Negligible.
- **Phase:** 3
- **Acceptance:** Neighbouring blocks differ by about 2 to 6% in value; no patchwork look.
- **Status:** Implemented
- **Evidence so far:** Blocks and leaf clumps follow painted joints, 3.5%. See PHASE-03-REPORT.md.

## 21. Peeling paint
- **Purpose:** Layered flaking finish on a weathered painted surface.
- **Target:** None found: no painted surface can be seen in the artwork.
- **Fit:** No visible target
- **Implementation:** Not used, by user decision on 2026-12-25: the artwork has no suitable painted surface. The design, a height-masked two-layer material, stays on record.
- **Dependencies:** User decision, arch proxy.
- **Performance:** Negligible.
- **Phase:** 3
- **Acceptance:** If approved: flakes have thickness and shadow, and do not alter the look of the ruins at normal size.
- **Status:** Specified

## 22. Interior mapping
- **Purpose:** Suggest depth inside openings without modelling rooms.
- **Target:** Dark arches in the castle and lower ruins. The tall near arches are see-through and must not use it.
- **Fit:** Marginal
- **Implementation:** View-ray room lookup, or a simple recessed box since the camera is fixed; dark and low contrast.
- **Dependencies:** Opening masks.
- **Performance:** Negligible.
- **Phase:** 3
- **Acceptance:** Reads as a dark recess; no lit rooms or invented objects. Openings are only some 15 px wide, so the gain is small.
- **Status:** Implemented
- **Evidence so far:** Sixteen castle recesses. See PHASE-03-REPORT.md.

## 23. Decal projection
- **Purpose:** Place local marks without changing the base material.
- **Target:** Lichen, damp streaks, cracks on ruins and wet rock by the cascade.
- **Fit:** Supporting
- **Implementation:** Projected masked images or procedural masks on shrink-wrapped cards or by object coordinates.
- **Dependencies:** Proxy surfaces.
- **Performance:** Few decals; low cost.
- **Phase:** 3
- **Acceptance:** Follows the surface; soft edges; adds to, not repeats, painted marks.
- **Status:** Implemented
- **Evidence so far:** Ten projected decals. See PHASE-03-REPORT.md.

## 24. Physically based rendering
- **Purpose:** One consistent response to light for all rebuilt surfaces.
- **Target:** All rebuilt surfaces.
- **Fit:** Strong
- **Implementation:** Principled BSDF with measured-range values. Plate areas keep painted light and receive only relight ratios.
- **Dependencies:** Material specification.
- **Performance:** Base cost.
- **Phase:** 3 (also 4, 5, 6)
- **Acceptance:** Values within the ranges in the material specification; static render matches the plate.
- **Status:** Implemented
- **Evidence so far:** All surfaces share Principled recipes; the image differs from the original by 0.006 on average. See PHASE-03-REPORT.md.

## 25. Caustics
- **Purpose:** Light patterns focused by ripples.
- **Target:** Shallow pool edge, wet rock over the water.
- **Fit:** Marginal
- **Implementation:** Looped Voronoi or ripple-derived pattern, masked to sunlit shallows; image-based, not simulated.
- **Dependencies:** Ripple height field, sun direction.
- **Performance:** Cheap; real path-traced caustics are not affordable here.
- **Phase:** 4 (also 6)
- **Acceptance:** Moves with the ripples; under 8% brightness change; absent in deep or shaded water.
- **Status:** Implemented
- **Evidence so far:** Approximated from ripples on wet rock; 592 px, 6% at most; faint. See PHASE-04-REPORT.md.

## 26. Atmospheric scattering
- **Purpose:** Convey huge distance through colour and contrast.
- **Target:** Mountain, islands, far falls, castle.
- **Fit:** Strong
- **Implementation:** Depth-based extinction and in-scatter, warmer towards the sun. Painted haze exists, so only small changes are added.
- **Dependencies:** Depth map, sun position.
- **Performance:** Compositor or shader maths; cheap.
- **Phase:** 7 (also 6)
- **Acceptance:** Contrast falls steadily with depth; at rest the plate is unchanged within 1%.
- **Status:** Implemented
- **Evidence so far:** **Approximated.** Thin haze sheets at true distances in the painter's own air colour, warmer near the sun. No simulated sky. See PHASE-07-REPORT.md.

## 27. Fog
- **Purpose:** Fill the valley with slow, soft depth.
- **Target:** Cloud sea, cliff bases, mist over the falls.
- **Fit:** Strong
- **Implementation:** Soft cards with looping density between depth layers; EEVEE volume where shadows matter.
- **Dependencies:** Depth order, turbulence.
- **Performance:** Large blended cards cost fill rate; volume about 1 s per frame.
- **Phase:** 7 (also 4)
- **Acceptance:** No hard card edges against cliffs; no visible slide back.
- **Status:** Implemented
- **Evidence so far:** **Approximated.** Five soft sheets with drifting density and exponential opacity, not a filled volume. See PHASE-07-REPORT.md.

## 28. Slight emissive materials
- **Purpose:** A faint lift on selected plants.
- **Target:** A few flowers in the shaded lower left.
- **Fit:** Supporting
- **Implementation:** Emission on the flower mask, at a low level, below bloom threshold.
- **Dependencies:** Flower mask.
- **Performance:** Negligible.
- **Phase:** 3 (also 5, 6)
- **Acceptance:** Not noticed in a still at normal size; off/on difference 3% or less.
- **Status:** Implemented
- **Evidence so far:** Shaded flowers, now part of the Phase 5 glow, 2.1% at most. See PHASE-05-REPORT.md.

## 29. Bioluminescence
- **Purpose:** Quiet sign of life in fantasy plants.
- **Target:** Only shaded flowers at lower left (G1 and G2 on the Phase 0 map), by user decision.
- **Fit:** Marginal
- **Implementation:** Emission through a slow whole-cycle wave with a phase per plant from Poisson points; tint reaches nearby leaves.
- **Dependencies:** Emissive materials, Poisson points.
- **Performance:** Negligible.
- **Phase:** 5 (also 8)
- **Acceptance:** Extremely subtle: not noticed at first look, no flashing or shared pulse; user approves the look.
- **Status:** Implemented
- **Evidence so far:** Two shaded patches, steady by user direction, 2.1% at most, with fall-off onto nearby leaves. See PHASE-05-REPORT.md.
