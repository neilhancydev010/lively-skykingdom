# Phase 6 report: light, shadow, contact shade and bounce light

**Status: complete, awaiting user review.** All tests pass. The source image and every recorded file of Phases 1 to 5 are unchanged by checksum. Checkpoint: `blender/phase06-lighting.blend`. Before-copy: `blender/sky-kingdom_p06_before.blend`.

## Previews, in `renders/preview/phase06/`
Clips are one loop: 150 frames, 5.000 s, no sound.

| File | Shows |
|---|---|
| `07-complete-lighting.mp4` | **the whole picture, 1920x1080** |
| `08-before-and-after.png` | Phase 5 beside Phase 6, enlarged |
| `01-sun-and-sky-only.mp4` | light on the hidden shapes, painting removed |
| `02-shadow-only.mp4` | sunlight reaching each spot |
| `03-ambient-occlusion.png` | contact shade |
| `04-bounce-light-comparison.png` | bounce methods beside a path-traced reference |
| `05-ray-tracing-comparison.png` | ray tracing on pool and cliff |
| `06-moving-leaf-shadows.mp4` | leaf shade, and the added light x6 |
| `passes.png` | all light passes and maps |

## How it works
The painting already holds its light. Lighting it again would double every shadow. So a second scene, `LIGHT_RIG`, holds the hidden 3D shapes with one sun and one sky. It answers only: how would light *change* here? The answer multiplies the painting. A value of 1 leaves it alone.

| Part | Source | Limit |
|---|---|---|
| Painted light | the painting | untouched |
| Fixed light shaping | direct sun and sky, bounce, on the shapes; used only where shape and painter agree | about 9% |
| Fixed contact shade | ambient occlusion | 2% |
| Moving shade | shadows and contact shade of swaying plants, rendered for 75 moments of the loop | 17% at one pixel; 99% under 8.5% |
| Haze in the light | left to Phase 7 | - |

- **Sun:** one lamp aimed from the painted sun, warm, 0.9 degrees wide to allow for haze. It never moves.
- **Moving shade** is stored as whole-cycle waves (1 to 4 per loop), so it loops exactly and render grain averages out.
- **Water, sky, clouds and lily pads** receive nothing from this phase.

## Which "ray tracing"
No hardware ray tracing is available on this machine, and EEVEE does not path trace. Likeness is to one Cycles still.

| Method | What it is | Error against Cycles | Specks | Result |
|---|---|---|---|---|
| None | sun and sky only | 0.253 stops | 0 | - |
| Fast GI | scan of the depth picture (screen-space) | 0.167 | 0 | **used**, for the fixed map |
| Screen tracing | rays through the visible picture, probes for misses | 0.160 | 316 px, then 1 in the next frame | rejected: would sparkle |
| Screen, full size | the same at full resolution | 0.152 | 3 px, then 1,036 | rejected: would sparkle |
| Probes only | stored light | 0.168 | 0 | no better than fast GI |
| Baked probe grid | stored light over the foreground | 0.293 | 380 px | rejected: worse |
| Cycles | real path tracing, one still, 42 s at half size | reference | - | reference only |

All EEVEE methods took 7.8 to 9.3 s per rig frame at 32 samples, against 6.8 s with none. Bounce changed the shapes by only 1 to 2%, so it is a fixed map: no cost per frame and no flicker.

The traced pool shows a flat grey sky, because the clouds are flat pictures that hold no light for it. Your approved painted reflections stay.

## Test results
| Test | Result |
|---|---|
| Frame 151 equals frame 1 | 0.00055 (limit 0.00098) |
| Light switched off equals Phase 5 | 0.00012 |
| Water, sky and clouds against Phase 5 | 0.00032 at most |
| Exposure, colourfulness | -0.006%, +0.01% |
| Pixels ever white over the loop | 5,222 before, 5,264 after |
| Whole-picture brightness | varies 0.107% (limit 0.5%) |
| Shade against the traced shadow at the shrub | likeness 0.95, no delay |
| Shadow edge, near to far caster | 5 to 35 mm wide, always widening |
| Sparkle | 35 px, the same as Phase 5 |

Time: 1.11 s per frame, against 1.0 to 1.4 s in Phase 5.

## Faults found and fixed
- The waterfalls were relit at first: only their old names were excluded. Now all water is left out.
- Plant outlines crossing a pixel looked like shadows. Outlines are now masked.
- A straight-edged warm patch on the plateau came from rough far geometry. Far layers now get no tint.
- The first strength was too faint to see, and was raised.
- The clipping test compared a whole loop with one still. It now compares loop with loop.

## Known limits
- **The tree casts no shade on the flower slope.** The sun is low and behind the tree, so its shadow falls towards the camera, out of view. Dappled light there would be false. Moving shade is in the canopy, ivy, arches, shrub and the rock below it.
- Shapes are fronts without backs. Mountain and islands cast nothing. Cycles showed a false dark patch on the lower cliff for this reason, so its light is never applied.
- The effect is small on purpose. Look for warmer rock tops, rounder stones and arches, and quiet shimmer in the leaves.

Rebuild: `scripts/lighting/lighting_all.sh`
