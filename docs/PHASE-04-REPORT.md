# Phase 4 report: water, waterfalls, reflections and caustics

**Status: complete and locked by the user on 2026-12-25.** Only water moves. No plant, cloud or light animation was started. The source image and all 141 locked or recorded files from Phases 1 to 3 are unchanged by checksum.

## Previews, in `renders/preview/phase04/`
Each clip is exactly one loop: 150 frames, 5.000 s, 30 fps, no audio. Set the player to repeat.

| File | Shows |
|---|---|
| `01-complete-water-loop.mp4` | whole picture, 1920x1080 |
| `02-all-waterfalls.mp4` | six falls together, enlarged |
| `03-fall-*.mp4` | each fall beside the painting |
| `04-pool-reflections.mp4` | pool, painting above |
| `05-river-shimmer.mp4` | river strip, 8x enlarged |
| `06-foam-and-spray.mp4` | cascade foot and great fall |
| `07-caustics.mp4` | real strength, and 5x stronger |
| `08-water-only.mp4` | water with the rest dimmed |
| `09-`, `10-` stills | falls and pool against the painting |

## How it works
**Falls.** Pattern = f(place across the fall, time since the water left the lip - now). It wraps once in 5 s, so water speeds up as it drops, never resets, and never passes the same pattern twice on one trip. Falling times follow real height: the great fall is about 60 m tall and takes 4.2 s; the cascade is about 1 m and takes 0.7 s. Each fall has its own maps, seed, speed, foam, roughness and colour level. The painting is split into a still part (light, colour, main strands) and moving detail. Near the lip the painted gaps between strands stay put, as rock parts the water there.

**Flow maps.** One per fall plus the river. They steer two overlapping carries of the painting's own detail, and give speed and direction.

**Pool.** 56 waves in each of 8 periods, plus rings from the cascade, with real wavelengths for their periods. Waves of one period add up to one stored picture, so hundreds of waves cost eight lookups. One ripple field moves the reflection and drives its light and the sun flecks.

**River.** Flecks drift towards the lip inside the painted 10 rows.

**Foam and particles.** Whitewater falls with each fall. Foam spreads from the cascade foot. Nine Geometry Nodes emitters make spray and mist, spaced by Poisson disk; positions are direct functions of the frame.

**Caustics.** Light focused by ripples on wet, sunlit rock at the waterline.

**Controls.** Node group `WATER_Controls`: a master and 15 separate strengths. 0 is the painting, 1 the delivered look. Collections sit under `WATER_SYSTEM`.

## Required tests (`scripts/water/water_all.sh`): all pass
| Test | Result |
|---|---|
| 1. Each system alone | 12 systems; none changes a pixel outside its area |
| 2. Falls stay in their masks | yes; outlines are quiet by design |
| 3. Direction | all six fall and gain speed; great fall 2.0 to 2.7 px per frame, cascade 3.0 to 4.5 |
| 4. Reflections recognisable | likeness 0.997 or better (1 = identical) |
| 5. Ripples inside the pool | change outside: 0 |
| 6. River thickness | moving rows 429 to 438, same as painted |
| 7. Spray in its region | yes |
| 8. Foam follows water | same clock and path as the fall, by construction |
| 9. Holes, black edges | none |
| 10. Flicker | largest frame-to-frame brightness jump under 0.002; at most 34 pixels of the picture flash in any frame, mainly glints on the pool |
| 11. Frame 151 = frame 1 | difference 0.0003, below a quarter of one screen colour step |
| 12. Works in the 2.5D scene | Phase 2 geometry checks pass; a moved copy renders identical pixels |

Average colour shift is under 1.2 for every water body except the cascade (1.6, slightly lighter). About 1 is the smallest visible.

## Performance, 1672x941
| | Per frame | 150 frames |
|---|---|---|
| Phase 3 scene, 16 samples | 1.8 s | 4.5 min |
| Phase 4 scene, 16 samples | about 2.3 s | 5.8 min |
| **Phase 4 scene, 1 sample (used)** | **0.7 s** | **1.8 min** |

One sample gives exactly the same pixels as 16, tested, because nothing varies inside a pixel. Later phases with soft shadows or fog may need more. The first frame on a machine takes up to 30 s to compile shaders. Blender used about 2.2 GB. Two renders at once are no faster and nearly fill memory.

## Approximated or left out
- **Reflections are not ray traced.** The painted reflection is moved, as decided. Only the cascade's reflection is linked to its source; clouds and plants follow when they move.
- **Caustics are approximated and faint:** 592 pixels, at most 6% brighter. The pool is dark with no visible bed, so wet rock at the waterline is the only honest place. EEVEE cannot compute real caustics.
- **Waves on the pool are not a simulation.** They do not bounce off the banks or lilies.
- **No true see-through water.** Thin and thick water differ by colour and brightness; the rock behind is not rendered through it.
- **Two thin painted trickles** right of the central fall stay still. They have no mask of their own.

## Remaining issues
- The great fall looks a little silkier than the painted one, whose finest texture cannot move without shimmering.
- The broken and distant falls are 25 to 50 px wide in the source, so their clips look soft when enlarged.
- Clouds at the falls' feet are still until Phase 7, so mist rises in front of motionless cloud.
- I judged motion from frames, time slices and measurements, not by watching playback. Your eye on the looping clip is the real test.

## Found and fixed
Silky, featureless first version; brown shadows in blue water; lip gaps lost; a rock edge inside the great fall's outline; a beat in the cascade that stills could not show; a cascade pattern too long to be seen falling; pool glints flashing; spray like sprinkled dots.

## Changes to earlier work
- `phase02_verify.py` now skips the new water objects and accepts that groups 05 and 06 moved into `WATER_SYSTEM`.
- The hidden pool shape is cut to the visible pool, as promised in Phase 3.
- Do not re-run Phase 2 or 3 build scripts: they would overwrite `blender/sky-kingdom.blend`. Saved copies: `_p04_before` and `_p04_v01`.
