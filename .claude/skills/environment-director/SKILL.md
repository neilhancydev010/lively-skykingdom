---
name: environment-director
description: Art direction and quality gate for Living Sky Kingdom. Use before starting any phase, when judging a preview against the source artwork, or when a change could affect composition, scale, colour or realism.
---

# Environment director

Goal: a real place watched by a fixed camera. Less motion that is right beats more motion.

## What is in the source (assets/source/source.png, 1672x941)
| Depth | Elements | Motion allowed |
|---|---|---|
| Foreground | tree and branches upper left, ruined arches, flowers, mossy rock, shrubs | leaves most, twigs less, trunk and stone none |
| Foreground water | dark reflective pool, small cascade at left | gentle ripples; the cascade falls |
| Middle | cliffs, three main waterfalls, trees on the plateau | water falls; canopy shimmer barely visible |
| Far | castle, mountain, floating islands, hazy distant falls | haze only; land never moves |
| Air | sea of clouds, cumulus at right, mist at fall bases | slow shape change, very small drift |
| Sky | low sun behind the tree at left, crescent planet at right | planet fixed; sun disc fixed |

There is no turquoise river in the source. The water is a calm pool, plus a thin strip of river above the right-hand fall. Do not recolour it or add a river unless the user asks.

## Fixed rules
- Camera never moves, zooms or shakes. Lens and framing match the source.
- Add no objects, animals, people, text or interface.
- The sun is at upper left: shafts and warm light come from there.
- Farther things move less on screen, have less contrast, and shift towards the haze colour.
- Colour: plates are already graded. Use view transform `Standard`, look `None`, and Emission shaders for plates. AgX or direct lights on plates would change the artwork; new light and shadow reach plates only through the relight ratio in docs/LOCKED-VISUAL-TECHNIQUES.md. Fully rebuilt surfaces use PBR and must match the plate at rest.

## Gate for every phase
1. Render with all motion off. Compare with the source at 100%: silhouettes and colour must match outside intended areas.
2. View first, middle and last frames, then crops of each moving edge at 200%.
3. Play at least four loops. Name the first thing that draws the eye. If it is an effect rather than the place, halve that effect.
4. Write result and settings in docs/PRODUCTION-LOG.md. Report what works and what does not.
5. Stop and wait for the user's approval.

## Reject when
Everything moves in step; stone or horizon wobbles; halos follow edges; brightness pulses; clouds visibly slide back; detail turns to mush.
