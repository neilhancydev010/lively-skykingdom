# Phase 7.5: living ecology and environmental polish

Status: built, tested, awaiting review. Phase 8 not started. Previews: `renders/preview/phase07_5/`.

## 1. What was added
- White storks in three groups; 6 to 8 are in the air at once, counting those hidden behind the castle or tree.
- Five butterflies at the flowers on the left.
- A repair of the dotted line in the pool.
- One control object, `LIFE_Controls`: Master, Birds, Butterflies.

On average 629 of 1.57 million pixels show an animal.

## 2. Birds
| Group | Place | Wingspan on screen (1672 px picture) | Behaviour |
|---|---|---|---|
| Circling, 3 | over the valley, about 255 m | 13 to 16 px | wide circles in rising air, bank up to 39 degrees |
| Travelling, 3 | sky, about 660 m, from behind the tree to behind the castle | 5 to 6 px | near-straight, slowly sinking, bank up to 9 degrees |
| Cliff, 2 | along the cliff and main fall, about 200 m | 17 to 19 px | gliding past the falls, lifted by rising air |

- They fly at 9 to 15 m/s, with short bursts of wingbeats between glides.
- The first version was too faint in the finished picture. The two nearer groups were brought closer and all were made clearer; sizes are still true to distance.

## 3. Butterflies
| Place | Behaviour |
|---|---|
| White flower at the pool | rests for 58% of the loop, then flies a short loop over the water and lands again |
| Blue flower at the pool | rests throughout, slowly fanning its wings |
| Near flowers | flutters slowly between blossoms |
| Flower slope, upper | flies |
| Flower slope, lower | rests 43% of the loop, then flies |

- They are 18 to 23 px wide near the pool and 6 to 9 px on the slope.
- Colours are muted tawny and cream. Wings let sunlight through. The closest pair of wingbeats matches only 0.21, where 1 is in step.
- They were enlarged by about 45% after the first look, to the size of a large real butterfly (about 8 cm).

## 4. How they join the existing systems
- **Wind:** the Phase 5 wind moves the birds' height and lean and the butterflies' drift. A resting butterfly rides its flower's own sway.
- **Light:** the painting's sun direction, with light through the wings.
- **Air:** distant birds take on the painted air colour. Haze, fog and rays pass in front of them.
- **Depth:** each group stands at its own distance, so nearer things cover it. Where birds fall behind solid castle, tree or shrub, nothing shows through (a small sample, 26 px).

## 5. The dotted line
**Cause.** The near-flower layer has a soft cut edge. Its colours there are exaggerated, so that flowers over *still* water give back the painting exactly. Phase 4 calmed the ripples at the pool's hard outline, but that soft edge reaches a few pixels further. Ripples moved the water beneath it, and single pixels came out too light or too dark.

**Repair.** One small map calms the ripples under that edge and lets them return over about 10 px. Nothing is painted, blurred or replaced.

| Measure | Before | After |
|---|---|---|
| Stray dots at the reported place, whole loop | 29 | 2 |
| Dots caused by ripples along the whole flower edge, five frames | 17 | 0 |
| Movement in the sun's reflection | 100% | 94% |

The repair touches 0.99% of the picture. With animals off, everything outside it equals Phase 7 to within half a screen colour step.

## 6. Loop
- Frame 151 equals frame 1 (largest difference 0.0005).
- Each bird arrives exactly where the next one started, wings and turning included. Its own path lasts 10 or 15 seconds; nothing is reversed.
- Butterflies match in place, speed and wings.
- Movement across the loop point is an ordinary step: 0.0017, where a usual step is 0.0019.
- **Three loops in a row**, measured in the finished video: no jump in the animation. The compressor itself makes a slight quality change at each join: 0.82 of 255, where a usual step is 0.46. A nearly uncompressed test brought it to 0.56, so it comes from the video format. Phase 10 should settle this in the final export.

## 7. Cost
| Work | Time |
|---|---|
| Finished frame | 1.7 s (Phase 7: 1.4 to 1.6 s) |
| Animal pictures, once | about 4 minutes |

Playback is a video, so the animals cost nothing there. One waiting command was stopped when the computer ran low on memory; the render was not affected.

## 8. Limits
- The same flights repeat every five seconds.
- Animals are rendered once and shown as pictures at their distance. To change them, edit `scripts/wildlife/` and rebuild.
- Butterflies cast no shadow on the flowers, and birds are not reflected in the pool.
- Pool butterflies always pass in front of the near flowers, never between them.
- **Small leaf glints remain.** The flowers' own sway from Phase 5 still makes tiny changes on some leaf edges, including a one-pixel cyan dot near a small leaf (x 311, y 815). They vanish when the plants are still, so they are not part of the pool line. Left alone because Phase 5 is accepted.
- The travelling birds are very small at normal size.
- Motion was judged from frames and measurements, not by watching playback.

## 9. Evidence
| File | Shows |
|---|---|
| `01-birds-close.mp4`, `02-butterflies-close.mp4` | close-ups |
| `depth-and-composition.png` | where each animal is, and how far |
| `03-pool-repair.mp4`, `pool-before-and-after.png` | pool before and after |
| `complete-still.png`, `04-complete-ecology.mp4` | complete picture and five-second loop |
| `05-three-loops.mp4` | three loops in a row |
| `first-middle-end.png` | start, middle, end, and Phase 7 |
| `validation.txt` | test results, all passed |

### Artistic check
| Question | Answer |
|---|---|
| Does the world feel larger? | Yes, chiefly through the circling birds over the valley |
| Do the flowers feel inhabited? | Yes, once noticed |
| Do the animals belong? | Yes: same light and air |
| Scale and depth convincing? | Yes |
| Do they follow wind and air? | Yes |
| Do they steal attention? | No |
| Is the pool clean? | Yes, apart from the leaf glints above |
| More alive, not more crowded? | Yes |

## 10. Earlier work preserved
Checksums of Phases 1 to 7 and of the source painting were checked again after this phase. `sky-kingdom_p075_before.blend` is the accepted Phase 7 scene. New files are in `scripts/wildlife/`, `scripts/pool_repair/`, `assets/wildlife/`, `assets/pool_repair/` and the preview folder. Rebuild: `scripts/wildlife/wildlife_all.sh`.
