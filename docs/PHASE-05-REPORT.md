# Phase 5 report: vegetation, branching tree, wind and living glow

**Status: complete, awaiting user approval.** Plants now move with one gentle breeze beside the Phase 4 water. The source image and all 214 recorded files from Phases 1 to 4 are unchanged by checksum. No plant was added.

## Previews, in `renders/preview/phase05/`
Each clip is exactly one loop: 150 frames, 5.000 s, 30 fps, no audio. Set the player to repeat.

| File | Shows |
|---|---|
| `10-water-and-plants.mp4` | **the whole picture, 1920x1080, with the Phase 4 water** |
| `01-foreground-tree.mp4` | tree, 2x |
| `02-branch-hierarchy.mp4` | branch end, beside its skeleton with movement x6 |
| `03-leaf-movement.mp4` | single leaves beside the resting picture, 9x |
| `04-foreground-plants.mp4` | tree, near flowers, shrub |
| `05-middle-and-far.mp4` | ruins with ivy; plateau woods |
| `06-grass-and-small-plants.mp4` | flower slope, ledge grass, pool rim |
| `07-leaf-light.mp4` | sun through leaves, and the change x3 |
| `08-glowing-flowers.mp4` | both patches, glow off, and the glow alone x25 |
| `09-wind.mp4` | the gust on each plant, beside the result |

## How it works
**One wind.** Gusts cross from left to right at 2 to 3 m/s near the camera and 8 m/s over the plateau, using each layer's real distance. A gust needs 1.4 s to cross the tree. Four uneven whole-cycle parts make gusts and lulls, not a steady swing.

**Branching tree.** The painted limbs were traced. Smaller branches then grew from them by space colonisation: leaf clusters pull the nearest branch, and the same rule repeats at each size. Result: 2,250 points in five levels. Each point is a damped spring that turns under the leaves it carries, and carries everything beyond it. Stillness of the trunk and delay of the twigs come from stiffness, not hand-set timing. Geometry Nodes bend the tree meshes. The skeleton itself is hidden, ready for Phase 6 shadows.

**Leaves.** 1,384 leaf-sized pieces in the tree, and about 4,400 on other plants, were cut along painted light and dark. Each turns about its own stalk at two of four rates (1 to 2.4 per second), harder in a gust. Some hardly move.

**Small plants.** Clumps are springs of differing softness. Hanging vines swing slowly and late, most at the tip. Ivy on stone stays with the stone.

**Leaf light.** EEVEE shades each leaf twice with the scene's lamps, at rest and turned. The ratio multiplies the painting. The sun is behind the leaves, so most of the change is light passing through.

**Glow.** The two shaded patches give off their own colour, slightly bluer, with a soft fall-off onto nearby leaves. It is steady. Sunlit flowers get none.

**Controls.** Node group `VEG_Controls`: a master and ten strengths. 0 is the resting picture, 1 the delivered look.

## Tests (`scripts/vegetation/vegetation_loop_validation.py`): all 42 pass
| Acceptance test | Result |
|---|---|
| Left-to-right breeze | set by the wind formula and real distances; not measured from the frames |
| Branches answer differently | trunk 0.00 px, mid-limb 0.98, tips 2.1 to 2.2 (measured from frames) |
| Subtle leaves | leaf movement alone 0.85 px at most in 98% of leaf area |
| Silhouettes kept | largest measured movement 2.2 px in a 1672 px picture |
| Near moves more than far | tree 2.2, shrub 1.1, near flowers 0.9, slope 0.5, ivy 0.2, plateau 0.0 px |
| Stable mattes, no gaps | at most 11 px ever leave the painting's local colours by over 0.10 |
| Leaf light | 3% for 99% of the tree, 6.4% at most |
| Glow | 2.1% at most |
| Water unchanged | no visible difference from Phase 4 outside the plants, 7 frames compared |
| Loop | frame 151 differs from frame 1 by 0.0006, under a quarter of one colour step |
| No flicker or sparkle | at most 35 px flash in a frame; Phase 4 water alone has 34 |
| Not in step | typical likeness between two plants 0.37 (1 = identical timing) |
| Portable | a moved copy renders identical pixels |

## Performance, 1672x941, 1 sample
Phase 4: 0.7 s per frame. **Phase 5: 1.0 to 1.4 s, about 2.5 to 3.5 min for the loop.** The first frame takes up to 50 s while shaders compile, then about 4 s. New maps take 64 MB on disk.

## Approximated or left out
- **Leaves are pieces of the painting, not modelled leaves.** They turn in the picture plane; the tilt towards the camera is shown only by light.
- **Plateau trees change in light only.** At 408 m, 5 cm of sway would be 0.2 px, which would only shimmer.
- **The Poisson and branching techniques add no visible geometry.** They place leaves, clumps and twigs for movement. Added grass would have changed your planting.
- **Subsurface scattering** is EEVEE's approximation, mainly thin-leaf translucency.
- **Reflections of the shrub and tree in the pool** do not follow the plants. The water is locked, and the shrub moves about 1 px, less than the ripples.
- **Shadows and sun rays do not move with the leaves yet.** That belongs to Phases 6 and 7.
- **Movement fades out within 26 px of the picture's edge**, so the canopy's top edge is almost still.
- **Lily pads** stay still.

## Remaining issues
- A strip of pool is painted into the flower layer beside the sun's reflection. At some moments its edge shows as a dotted line about 40 px long. **It is already in the locked Phase 4 water and I missed it then.** The plants do not make it worse. Fixing it means changing how that strip joins the pool.
- Moving leaves are very slightly softer than still ones.
- I judged motion from frames, time slices and measurements, not by watching playback.

## Found and fixed
Comb-like first skeleton; softened leaf edges from automatic texture shrinking; stone edges shifting under ivy; green patches flickering on bark; a thin low branch far too stiff; pool water swaying with the flowers.

## Changes to earlier work
- The Phase 3 petal lift (1.6%) is replaced by the new glow (2.1% at most).
- `phase02_verify.py` checks the tree at rest and skips the hidden skeleton.
- Rebuild with `scripts/vegetation/vegetation_all.sh`. It starts from `sky-kingdom_p04_v01.blend`. Do not run earlier phases' build scripts: they overwrite `blender/sky-kingdom.blend`. Saved copies: `_p05_before`, `_p05_v01`.
