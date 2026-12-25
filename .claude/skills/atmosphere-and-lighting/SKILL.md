---
name: atmosphere-and-lighting
description: Animate clouds, cloud sea, mist, haze, sun shafts and airborne particles with stable light. Use for any atmospheric or lighting effect, or when brightness flickers.
---

# Atmosphere and lighting

## Clouds
Real clouds at this scale barely move in five seconds. A drift cannot return in time without being seen, so:
- Warp cloud plates with `evolving_noise` as a small vector offset: 1 to 4 px for the far sky, 3 to 10 px for the near cloud sea.
- Add direction with a slow two-phase flow (1 cycle), a few pixels long, weighted by mask.
- Give each layer its own seed offset and radius so they do not swell together.
- Edges: warp the alpha with the same offset as the colour. Planet, mountain and castle are separate layers and stay fixed.

## Mist
Soft cards in front of fall bases and between cliff layers. Density = `evolving_noise` x painted gradient mask. Rising spray may use `falling_noise` with y flipped, 1 cycle. Colour is sampled from nearby cloud, never pure white. Peak opacity about 0.25.

## Haze
Use depth: `mix(plate, haze_colour, k*(1-depth))`. The artwork already has haze, so animate only a small variation, up to 3%.

## Sun shafts
Sun is behind the tree at upper left. Two options:
- Image-based: radial shafts in the compositor or a card. Mask of bright sky seen through leaves, blurred away from the sun's position, added at low strength. Fades with distance.
- EEVEE volume with leaf proxies casting shadow: about 1 s extra per frame in the benchmark; check for noise and banding.
Try both in Phase 7 and keep the better one.
Shafts vary with `evolving_noise` across angle, up to 10% of their own strength.

## Light stability
Total frame brightness may vary by at most 0.5% over the loop, always smoothly. Use `wave(frame, cycles=1)`; never per-frame random values. Cloud shadows on land: low-contrast evolving noise, up to 4%, no visible edge.

## Particles
Few, small, out of focus, near the light. Each follows a closed path, or fades to zero before it resets. Up to about 40 in frame.

## Checks
- Mean brightness plotted over 150 frames is a smooth curve (`check_loop.py` reports jumps).
- Contrast-stretched frame shows no banding in the sky; keep 16-bit intermediates and dither the final.
- Mountain and planet edges do not move: difference against static is zero there.
