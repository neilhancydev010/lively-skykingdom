# Environment animation specification

| Setting | Locked value |
|---|---|
| Duration | 5 s at 30 fps, frames 1 to 150 |
| Loop | state at 151 equals state at 1; 151 is never in the video |
| Resolution | 1920x1080, 16:9 |
| Camera | stationary; no zoom, shake or cut |
| Audio | none |
| Output | MP4, H.264 High, yuv420p, BT.709, CRF 16 |

Loop time is `t = (frame-1)/150`. Motion uses whole cycles, noise moving in a circle, or two-phase flow, all in `scripts/lib/skyloop.py`.

## Wind (locked by the user, 2026-12-25)
A gentle breeze blows from left to right. One cause, but each system answers in its own way and time:

| System | Response |
|---|---|
| Leaves | gentle; inherit branch motion, plus at most about 2 px of their own |
| Large branches | slower and subtler than leaves |
| Small plants | more noticeable |
| Clouds | slow drift, a different speed for each layer |
| Waterfall mist | lifts from the base, then joins the breeze |
| Waterfalls | gravity only, downwards |
| River strip | its own visible direction, towards the lip |
| Pool | extremely subtle, local ripples; painted reflections stay |

Directions are in `assets/masks/flow_water.png` and `flow_air.png`. Avoid mechanical synchronisation. Keep parallax negligible: the camera is fixed.

## Starting values
To be tuned in previews. Movement is at 1920 px width.

| System | Cycles per loop | Peak movement |
|---|---|---|
| Far falls | 1 | texture only, outline fixed |
| Main falls | 1 to 2 | texture only, outline fixed |
| River strip above right fall | 1 | texture only |
| Small cascade | 3 to 5 | texture only, outline fixed |
| Spray and mist | 1 to 3 | opacity up to about 0.25 |
| Pool ripples | circular noise | 2 to 8 px near, under 2 px far |
| Caustics | from ripples | up to 8% brightness |
| Outer branches | 1 | 1.5 to 3 px |
| Twigs and vines | 1 to 2 | 2 to 5 px |
| Leaves, flowers, grass | 1 to 4 | 1 to 4 px |
| Far clouds | circular noise | 1 to 4 px |
| Cloud sea and fog | circular noise, slow flow | 3 to 10 px |
| Sun shafts | circular noise | up to 10% of own strength |
| Cloud shade on land | circular noise | up to 4% |
| Plant glow | 1 | up to 3% |
| Whole-frame brightness | 1 | up to 0.5% |

Never moves: rock, ruins, castle, mountain, islands, planet, sun disc, trunk.

## Plants as built in Phase 5
Pixels at 1672 px width, peak from rest. Settings: `scripts/vegetation/veg_config.py`.

| Part | Peak | Cycles per loop |
|---|---|---|
| Trunk, stone, castle, plateau outlines | 0 | - |
| Main limb, middle | 1.0 | 1 to 4, stiff |
| Branch tips | 2.2 | 1 to 4, delayed |
| Tree leaves, on top of their branch | 0.85 | 5, 7, 9, 12 |
| Shrub, near flowers | 1.4 | 1 to 4, plus leaves |
| Flower slope | 1.0 | 1 to 4, plus leaves |
| Ivy and vines | 0.8 | 1 to 4, late |
| Pool rim plants | 0.55 | 1 to 4, plus leaves |
| Plateau woods | light only, 1.6% | 1 to 4 |
| Leaf light | 3%, rarely 6% | with the leaves |
| Flower glow | steady, 2.1% | 0 |

## Light as built in Phase 6
Settings: `scripts/lighting/light_config.py`.

| Part | Amount | Cycles per loop |
|---|---|---|
| Sun position and strength | fixed | 0 |
| Fixed light shaping | up to about 9% at rest | 0 |
| Shade of moving plants | 99% under 8.5%, one pixel 17% | 1 to 4 |

## Air as built in Phase 7
Pixels at 1672 px width. Settings: `scripts/atmosphere/atm_config.py`.

| Part | Amount | Cycles per loop |
|---|---|---|
| Sky and mountain clouds | 0.8 to 1.1 px from rest | 1 and 2 |
| Cloud sea, front clouds | 1.0 to 1.5 px from rest, under the starting value | 1 and 2 |
| Valley fog, mist | drifts right, about 5 px per second as measured | circular patterns |
| Far haze | opacity up to 8.5% | circular patterns |
| Rays | vary 8% of own strength | 1 to 4 |
| Cloud shade on land | up to 4% | circular patterns |
| Pollen | 26 specks | 1 |
| Whole-frame brightness | 0.25% | - |

Clouds are held still at the planet, sun, falls and cut layer edges.

## Animals as built in Phase 7.5
Settings: `scripts/wildlife/life_config.py`.

| Part | Amount | Loop |
|---|---|---|
| Circling and travelling storks | three each, 9 to 15 m/s | one path lasts 15 s; birds 5 s apart |
| Cliff storks | two, 9 to 12 m/s | one path lasts 10 s |
| Butterflies | five, up to 1.3 m/s | 5 s each, own timing |

Pool ripples are calmed under the soft edge of the near flowers.

## Balance set in Phase 8
Sunrays 62%, valley fog 75%; all else as accepted. Animals now follow `scripts/world_balance/life_config.py`, which replaces the Phase 7.5 placement.

## People as built in Phase 7.75
Settings: `scripts/inhabitants/people_config.py`.

| Part | Amount | Loop |
|---|---|---|
| Two carriers | 1.24 m/s | one path lasts 10 s; five seconds apart |
| Ten others | small gestures and shifts of weight | 5 s, own timing |

## Order of dependence
Wind drives plants and ripples. Plants drive shadows and shafts. Ripples drive reflection, glints and caustics. Falls drive spray, spray feeds mist. No system invents its own copy of another's motion.
