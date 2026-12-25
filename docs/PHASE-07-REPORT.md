# Phase 7 report: air, rays, fog and clouds

**Status: complete, awaiting user review.** All tests pass. The source image and every recorded file of earlier phases are unchanged by checksum. Checkpoint: `blender/phase07-atmosphere.blend`, copy `blender/sky-kingdom_p07_v01.blend`.

## Previews, in `renders/preview/phase07/`
Clips are one loop: 150 frames, 5.000 s, no sound.

| File | Shows |
|---|---|
| `09-complete-atmosphere.mp4` | **water, plants, light and air together, 1920x1080** |
| `08-before-and-after.png` | Phase 6 beside Phase 7, enlarged |
| `01-distance-and-depth.mp4` | far haze, with and without |
| `02-sunrays.mp4` | rays, and the rays alone x5 |
| `03-fog-layers.mp4` | valley, and the fog alone x5 |
| `04-cloud-movement.mp4` | sky and valley clouds, enlarged |
| `05-clouds-and-light.mp4` | cloud shade on land and sun on clouds, alone x10 |
| `06-waterfall-mist.mp4` | mist at the right fall, enlarged |
| `07-everything-that-moves.mp4` | all movement x3; grey means still |
| `first-middle-end.png`, `loop-end-check.png` | frames 1, 76 and 150, and the loop point |
| `ray-methods.png` | the two ray methods compared |
| `systems.png` | each system alone x6 |

## How each part is made
| Part | Method | Honest label |
|---|---|---|
| Sunrays | a real EEVEE volume, lit by the Phase 6 sun through the moving leaves; stored as whole cycles and added in front of the tree | implemented, **single scattering only** |
| Clouds | the painted clouds themselves, turning slowly, with a swell that runs with the wind | implemented; pictures, not volumes |
| Cloud shade | drifting soft noise on land, up to 4% | approximated; not traced from the clouds |
| Sun on clouds | small slow brightening of cloud tops | approximated |
| Far haze | two thin sheets at 800 and 1,340 m, coloured by the painter's own air | approximated |
| Fog, mist | three soft sheets with drifting density | approximated; not volumes |
| Turbulence | stored seamless patterns moving in circles | implemented |
| Pollen | 26 tiny specks near the arches, fixed seed | implemented |

Unsupported here: multiple scattering, hardware ray tracing, and air in the pool's reflection.

The rays were compared with the common image-based shaft (`shaft_comparison.py`) at equal light. The shaft blew out the sun, put 13 times more glow on the open sky, and followed the leaves only 0.4%, against 6.5%. The volume was kept.

## Test results
| Test | Result |
|---|---|
| Frame 151 equals frame 1 | 0.00055 (limit 0.00098) |
| Air switched off equals Phase 6 | 0.0021 at most, at most 7 px above a quarter colour step |
| Pool and reflections | unchanged, 0.00047 |
| Planet, peak, castle, far ruins | still, 0.001 px or less |
| Clouds | move 0.8 to 1.5 px from rest; no two layers in step |
| Seams between layers | largest patch 5 px; 31 stray px |
| Cloud shade | 99% under 3.9% |
| Rays | point to the sun; vary 8%; none reaches the pool |
| Castle contrast | 100.2% of Phase 6 |
| Whole-picture brightness | varies 0.252% (limit 0.5%); average +1.7%, mostly rays |
| Pixels ever white | 2,009 before, 2,224 after |
| Sparkle | 35 px, the same as Phase 6 |

## Performance
- 1.4 to 1.6 s per frame, about 4 minutes per loop. Phase 6 took 1.1 s.
- Volume, once: 75 frames in 173 s. Tiles of 4 px took about 2.4 s a frame and are used; 8 px took 1.4 to 2.7 s.
- Memory: about 6.6 GB, with peaks near 7.1 GB while shaders compile. Blender runs under a memory limit, because an early build ran out.

## Faults found and fixed
- **A thin jagged line under the floating islands**, and a dark smudge behind the shrub. Soft layer edges held colours that were right only while the clouds rested. All tests had passed; it was seen by eye. Clouds are now held along those cuts, and a new test covers this. It fails on the old scene.
- Clouds first blended two shifted copies. That cancelled the movement and blurred them. Now one copy is read.
- Sun on clouds pushed almost-white cloud beside the sun to pure white. Bright cloud no longer brightens.
- Clouds smeared the cliff edge. They are held there too.
- The volume was black with EEVEE's volumetric shadow option on, so it is off. Leaves still shade the air.
- The first full build ran out of memory. Shaders now compile one at a time.

## Known limits
- **Cloud movement is small:** under the 3 to 10 px planned for the near cloud. In five seconds a real cloud this size barely moves, and more would open seams.
- Clouds turn on small slow paths and return each loop. They cannot travel across the sky in a five-second loop without a visible jump.
- Moving clouds keep about 76% of the painting's finest grain.
- The pool's reflection does not follow clouds, rays or plants.
- Movement was judged from frames and measurements, not from live playback.
- The first opening of the scene in Blender may be slow and need about 7 GB while shaders compile.

Rebuild: `scripts/atmosphere/atmosphere_all.sh`
