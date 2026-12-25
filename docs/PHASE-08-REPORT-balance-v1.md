# Phase 8: wildlife refinement and world balance

Status: built, tested, awaiting review. Phases 9 and 10 not started. Previews: `renders/preview/phase08/`.

## 1. Why the animals were hard to see
Measured on finished Phase 7.75 frames, then checked by eye at 1920x1080.

- **Soaring storks:** placement. Grey birds flew in front of bright, broken cloud.
- **Distant storks:** size and air. About 3 px across, softened by 18% painted air.
- **Cliff storks:** light. They were lit from behind, though the painter lit the rocks from the front left, so they were grey on grey.
- **Pool butterflies:** clutter. They sat among flowers of the same size and brightness.

For most, size was not the cause. Every animal keeps its true body size. Only the storks' paths moved: the distant ones about 80 m nearer, so they look slightly larger (5.9 to 6.6 px wingspan), and the soaring ones 6 m nearer.

## 2. What changed for the animals
| Animals | Change |
|---|---|
| 3 soaring storks | circle moved up into the clear blue between tree and cloud; warmer light through the wings |
| 3 distant storks | path a little nearer (from 650 and 700 m to 560 and 620 m at its two ends), less air; still barely there, on purpose |
| 2 cliff storks | lit from the painter's side, so warm and pale against the shaded cliff |
| Amber butterfly, white flower | rests with wings open, then flies over dark water instead of over other flowers |
| Amber butterfly, water | moved from the flower patch to the dark pool beside it |
| Blue butterfly | new coat with a faint gloss; moved to the purple flower. The quietest of the five |
| 2 on the slope | one now amber; the pale one moved clear of the white flowers |

Wings have veins, thinner paler edges and more light passing through. Flight, wingbeat, gliding, banking and response to the wind are the Phase 7.5 system.

**Separation** is contrast divided by how busy the background is:

| Animals | Before | Now |
|---|---|---|
| Soaring storks | 3.1 | 8.1 |
| Cliff storks | 2.4 | 3.2 |
| Distant storks | 1.4 | 1.1 |
| White flower butterfly | 2.2 | 2.6 |
| Water butterfly | 1.1 | 1.6 |
| Blue butterfly (new place) | 1.9 | 2.1 |
| Slope, high and low | 2.7, 1.8 | 3.5, 2.1 |

The distant storks did not gain by this measure, but their own contrast doubled (8 to 16 of 255) and they show in 57% of sampled views instead of 32%.

## 3. World balance: what the audit found
Every system was measured for amount and speed of movement and for how far it shifts the painting's light.

| Finding | Decision |
|---|---|
| Sunrays put a veil over the left side: ruins 8.7 levels lighter than the painting, islands at 90% of its contrast | rays set to 62% |
| Valley fog flattened the foot of the falls and the low mist | fog set to 75% |
| Great fall moves most, then cascade and sun reflection, then pool and tree; castle, mountain and sky are nearly still | right order for this picture; kept |
| Kingdom's contrast and brightness equal the painting's | kept |
| No burnt whites, no crushed blacks | kept |

Only those two settings changed. Trees, leaves, flowers, falls, river, pool, clouds, shadows, haze, mist at the falls and people are exactly as accepted.

| Place | Lighter than painting, before to now | Contrast against painting, before to now |
|---|---|---|
| Left ruins | +8.7 to +5.9 | 93% to 95% |
| Islands | +5.7 to +3.8 | 90% to 93% |
| Flower slope | +7.0 to +4.6 | 93% to 94% |
| Foot of the great fall | +3.8 to +3.3 | 91% to 92% |
| Low mist | +2.9 to +2.3 | 91% to 93% |

## 4. The brief, point by point
- **Hierarchy.** At 1920x1080 the eye goes to castle and falls, then sun, rays and reflection, then an amber butterfly or a bird, and last the people.
- **One environment.** Plants, birds, butterflies and clothing all read the same wind, each with its own delay. No separate wind was added.
- **Light.** One painted sun. Birds in the sky are lit from behind; those by the cliff, and the people, from the side the painter used for stone.
- **Water.** Unchanged. The painted reflection is kept and the dotted line has not returned.
- **Vegetation.** Unchanged. Small leaf glints from Phase 5 remain.
- **Depth.** Far things are fainter but readable, and nearer the painting than before.
- **Motion.** Nothing needed removing.

## 5. Tests
All 15 pass; see `validation.txt`.
- Frame 151 equals frame 1; motion through the loop point is even.
- With the two old settings and no animals, the picture equals Phase 7.75, people included.
- Animals change nothing outside their own places; about 680 of 1.57 million pixels show one.
- Whole-picture brightness varies 0.25%. The castle does not flicker.
- Three loops in the video: ordinary step 0.45, at the joins 0.81 (of 255).

## 6. Performance
| Item | Phase 8 | Phase 7.75 |
|---|---|---|
| Finished frame | 1.50 s | 1.4 to 1.6 s |
| Complete loop | about 4 minutes | about 4 minutes |
| Animal pictures, once | under 3 minutes | from Phase 7.5 |
| Memory | within the 8 GB limit | within the 8 GB limit |

One extra comparison, with all of Phase 6's light switched off, could not be made: compiling it passed the 8 GB limit and it was stopped. It does not affect the wallpaper.

## 7. Limits
- Motion was judged from frames and measurements, not live playback.
- The distant storks are easy to miss, and were left so.
- Only 4 bird pixels fell behind solid scenery in the frames compared, so cover is lightly tested here. It uses the Phase 7.5 method, which was tested on more.
- The same five seconds repeat, so a careful viewer will learn the butterflies' paths.
- The rays still lighten the left side a little. Removing that fully would cost the sun its warmth.
- The compression change at the video restart remains for Phase 10.

## 8. Evidence
| File | Shows |
|---|---|
| `complete-still.png`, `before-and-after.png` | balanced picture; full comparison |
| `04-complete-world.mp4`, `05-three-loops.mp4` | complete loop, three loops in a row |
| `06-whole-picture-before-after.mp4` | whole picture, before above after |
| `light-and-air.png` | painting, before and after: rays and fog |
| `wildlife-native-size.png` | animals at true desktop size |
| `01-birds-before-after.mp4`, `02-butterflies-before-after.mp4`, `03-wildlife-close.mp4` | animals enlarged |

## 9. Preserved
Checksums of Phases 1 to 7.75 and the source painting were checked again. The accepted scene is `sky-kingdom_p08_before.blend`. Phase 7.5's animals and scripts are untouched; the refined ones are in `assets/world_balance/` and `scripts/world_balance/`. Rebuild: `scripts/world_balance/world_balance_all.sh`. Settings: `balance_config.py`.
