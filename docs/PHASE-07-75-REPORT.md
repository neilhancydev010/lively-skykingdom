# Phase 7.75: the inhabitants

Status: built, tested, awaiting review. Phase 8 not started. Previews: `renders/preview/phase07_75/`.

## 1. Who lives there
Twelve people in eight places. Sizes are pixels in the 1672 px picture; multiply by 1.15 for 1080p.

| Place | People | What they do | Distance | Height |
|---|---|---|---|---|
| Ruined arch, right | 1 | stands looking out, cloak moving in the wind | 335 m | 9 px |
| Old bridge ruin | 2 | one talks with a hand, one listens | 334 m | 9 px |
| Meadow below it | 2 | an adult stands with a child, who waves | 359 m | 8 and 6 px |
| River bank | 1 | sits resting | 433 m | 7 px standing |
| Hill path, left | 2 | walk with baskets on their backs | 440 m | 7 px |
| Garden terrace | 1 | works the ground with a hoe | 526 m | 6 px |
| Castle terrace | 2 | talk between the columns | 632 m | 5 px |
| Castle terrace edge | 1 | looks out over the land | 632 m | 5 px |

No building, road or platform was added. Every place was already in the painting.

## 2. Choices
- **Size comes from the scene's own distances.** Nobody was enlarged.
- **The stone ledge at the front left stays empty.** A person there would be about 47 px tall and the first thing anyone sees.
- **Clothing** is linen, ochre, madder red and brown. Faces have no features, since none could be seen.

## 3. How they are made
- Solid 3D bodies with jointed legs, arms, neck and back. Robes follow the knees and lean with the Phase 5 wind.
- Each is drawn at eight times size and averaged down, so small figures stay steady.
- They are lit as the painter lit the castle: warm from the left, blue in shade.
- Each casts its own outline as a soft shadow, away from the painted sun, with a darker touch under the feet.
- Distant people take on some of the painted air. Falls, fog, clouds, shrub, tree and rays are nearer and cover them.

## 4. Loop
- The carriers share one path that lasts ten seconds. They walk five seconds apart, so each ends where the other began. Both ends of the path are hidden under trees.
- They walk at 1.24 m/s, and a standing foot slips 0.3 mm a frame.
- Everyone else repeats small movements exactly every five seconds, each with their own timing.

## 5. Tests
All 19 pass; see `validation.txt`.
- Frame 151 equals frame 1.
- With people switched off, the picture equals Phase 7.5.
- On average 356 of 1.57 million pixels show a person or a shadow.
- Nobody is brighter than the brightest stone nearby (62% to 88% of it).
- The carriers move most. The other seven groups move less than a quarter as much.

## 6. Faults found and fixed
- **Dark carriers** seemed to hover, because their legs matched the hillside. They now have lighter clothes, longer robes and light from the painter's side.
- **White blocks.** In the first full render every person was a white block, yet the tests passed. Blender had changed the colours on saving. Files are now written exactly and read back, and a new test compares finished frames with how each person should look. It failed on the faulty frames.

## 7. Cost
Finished frame: 1.4 to 1.6 s, as before. People pictures, once: about two minutes.

## 8. Limits
- At normal size the people are very quiet. The castle group is close to invisible unless you look for it.
- The carriers look alike, because each takes over the other's place.
- The same small scenes repeat every five seconds.
- Ground shadows are drawn from each outline, not from the true shape of the land.
- Foliage at the ends of the hill path is a hand-placed mask.
- The slight compression change at the video restart remains for Phase 10.
- Motion was judged from frames and measurements, not by watching playback.

## 9. Evidence
| File | Shows |
|---|---|
| `overview-marked.png`, `complete-still.png` | the kingdom, with and without markers |
| `01-inhabited-areas.mp4` | the most interesting areas |
| `02-people-close-1.mp4`, `03-people-close-2.mp4` | each activity, enlarged |
| `grounding-and-scale.png` | before and after at each place |
| `character-sheet.png` | the figures, large |
| `04-complete-inhabited.mp4`, `05-three-loops.mp4` | complete loop, three loops in a row |

## 10. Earlier work preserved
Checksums of Phases 1 to 7.5 and the source painting were checked again. `sky-kingdom_p0775_before.blend` is the accepted Phase 7.5 scene. Rebuild: `scripts/inhabitants/inhabitants_all.sh`. Off switch: `FOLK_Controls`.
