---
name: vegetation-and-wind
description: Wind motion for the foreground tree, leaves, vines, flowers, grass and shrubs. Use for mesh or UV deformation of plants, or when foliage looks like rubber.
---

# Vegetation and wind

Work on cut-out layers with clean plates behind them (image-reconstruction).

## Hierarchy
Total offset = branch + twig + leaf, each with its own mask, scale and rhythm.
| Part | Peak at 1920 px | Cycles per loop |
|---|---|---|
| Trunk, stone, thick limbs | 0 | - |
| Outer branches | 1.5 to 3 px | 1 |
| Twigs, vines (tips) | 2 to 5 px | 1 to 2 |
| Leaves | 1 to 3 px | 2 to 4 |
| Flowers, grass tips | 2 to 4 px | 1 to 3 |
| Plateau trees far away | under 0.5 px, or shading only | 1 to 2 |

## Method
1. Paint a stiffness map per layer: 0 at the root or attachment, rising to 1 at the tips. Multiply every offset by it. Squaring the value gives a natural bend.
2. Wind is one field crossing the scene from one side. Phase = `dot(position, wind_dir)/wavelength`, so gusts travel. Do not give plants unrelated phases.
3. Leaves: high-frequency `evolving_noise` offset in x and y, plus 3 to 6% brightness variation as they turn. The brightness shift does more than the displacement.
4. Gust envelope: `0.6 + 0.4*wave(frame, 1)`, applied to all amplitudes, delayed by position.
5. Lean: wind pushes one way and plants spring back. Offset the wave with a constant bias rather than swinging evenly about the rest pose.

Shader UV offset is the default for leaves. Use a mesh grid with a driven displacement only for a whole branch, since UV offsets cannot carry a silhouette past its card; leave transparent padding.

## Avoiding rubber
Rubber comes from smooth, large, low-frequency stretch. Keep branch motion rigid (rotation about its joint), put the noise at leaf scale, and keep neighbouring pixels' offset difference under about 0.3 px per px.

## Checks
- Trunk, arches and rock: zero difference from static.
- No sky-coloured fringe at 200% at the extreme frames.
- Freeze leaves, then branches: each alone still looks natural.
- The reflection of moving plants near the pool does not contradict them.
