---
name: water-and-reflections
description: Animate the waterfalls, small cascade and pool, and build matching reflections. Use for flow, foam, spray, ripples, Fresnel, refraction or reflection distortion.
---

# Water and reflections

## Waterfalls
Water accelerates: streaks are short and dense at the lip, long and torn below. Remap height with `v' = sqrt(v)` measured from the lip before adding flow, so speed rises on the way down.

Layers, back to front:
1. Source texture carried downwards by a two-phase flow (`skyloop.flow_phases`): sample twice with offset `flow*(phase-0.5)`, blend by the weights. Keeps the painted look.
2. `skyloop.falling_noise`, stretched vertically, modulating brightness by 10 to 25%.
3. Sparse bright clumps: thresholded falling noise at a different whole number of cycles.
4. Mist at the base (see atmosphere-and-lighting).

Speed sells scale. The great falls are hundreds of metres high, so they must look slow: begin with 1 cycle per loop at the far falls, 1 to 2 at the main falls, 3 to 5 at the small cascade. Whole numbers only.
Multiply everything by the fall's mask so the outline never changes. Fade amplitude at the lip and mask edge.

Two-phase flow can pulse as weights swap. Offset the phase per pixel with static noise to hide it; keep displacement under about 40 px.

## Pool
Calm water, little wind. Build a height field from 2 or 3 `evolving_noise` layers (broad, medium, fine). Compress y with perspective: ripples get smaller and flatter towards the far bank. Add faint rings spreading from the cascade foot, with whole cycles.

The same height field drives everything: its slope offsets the reflection lookup, sets sparkle, and nudges the refracted bed. Separate noises for each would break the illusion.

## Reflection
The painted reflections are not a true mirror of the scene (docs/phase00/SOURCE-ANALYSIS.md). Keep them as the base and distort them with the ripples. Do not mirror the upper plate over them. Where a fall, cloud or plant moves, link that motion to its painted counterpart by a placed mask.
This is image-based, not ray traced; say so in reports.

Offsets: mostly vertical, 2 to 8 px near, under 2 px far. Fresnel: more reflection at the far bank, more dark bed near. `F = 0.02 + 0.98*(1-cos)^5`. The sun glint breaks into short horizontal flecks, clamped so none flash.

## Checks
- Difference between moving and static frames is zero outside water masks.
- Streaks go down, never up, at every frame step. Compare three consecutive frames.
- No sampling of bank or lilies into the water: clamp lookups to the pool mask.
- `scripts/check_loop.py` passes on a crop of each water body.
