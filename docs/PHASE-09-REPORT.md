# Phase 9: loop proof and technical audit

Status: complete, 2026-12-25. Awaiting user review.

## 1. Summary
- **The loop is seamless in the render and now also in the video file.** The restart is no larger than an ordinary step in all 21 places tested, and at all six restarts of the six-loop file.
- One real fault was found and fixed: a texture jump at the restart, caused by compression.
- Brightness drifted by 0.81%, over the project limit of 0.5%. A final touch-up brought it to 0.29%.
- No critical defect.

During this phase the user asked for one picture change: **the sun rays of Phase 8 before the cinematic stage**. All results below are for that final version, `blender/phase10-final.blend`, unless a line says otherwise.

## 2. Baseline
See [BASELINE.md](phase09/BASELINE.md).

## 3. The ray change
- The long added beams and the shafts under the leaves are off. Round the sun and along the accepted rays, the Phase 8 picture shows through.
- There, the average difference from Phase 8 is 0.9 of 255. It was 15.4 in the first cinematic version.
- Elsewhere the cinematic grade is the same. The remaining difference (3.7 of 255) follows the paths of the removed beams.
- Side effects: colour strength 111% of the painting (was 105%), near-black area 0.23% (was 0.03%; the painting has 0.09%).

## 4. Loop results on the rendered frames
Restart as a share of the largest ordinary value. 1.00 means equal to it; the limit is 1.10.

| System | Change | Jerk | Flash | Movement | Change of movement |
|---|---|---|---|---|---|
| great fall | 0.96 | 0.97 | 0.86 | 0.94 | 0.76 |
| centre fall | 0.91 | 0.94 | 0.86 | 0.88 | 0.74 |
| left falls | 0.87 | 0.93 | 0.89 | 0.91 | 0.87 |
| cascade | 0.88 | 0.93 | 0.71 | 0.38 | 0.54 |
| river | 0.63 | 0.50 | 0.32 | 0.67 | 0.80 |
| pool ripples | 0.88 | 0.87 | 0.74 | 0.87 | 0.88 |
| sun on the pool | 0.65 | 0.51 | 0.21 | 0.34 | 0.09 |
| tree | 0.32 | 0.33 | 0.27 | 0.23 | 0.49 |
| shrub | 0.54 | 0.55 | 0.38 | 0.44 | 0.68 |
| near flowers | 0.80 | 0.84 | 0.42 | 0.73 | 0.69 |
| flower slope | 0.83 | 0.85 | 0.33 | 0.88 | 0.77 |
| birds | 0.62 | 0.69 | 0.86 | 0.84 | 0.85 |
| butterflies | 0.74 | 0.67 | 0.47 | 0.39 | 0.57 |
| people | 0.73 | 0.32 | 0.20 | 0.69 | 0.62 |
| clouds, right | 0.52 | 0.83 | 0.52 | 0.63 | 0.73 |
| cloud sea | 0.92 | 0.87 | 0.89 | 0.61 | 0.98 |
| mist at the great fall | 0.94 | 0.94 | 0.88 | 0.91 | 0.78 |
| beams by the islands | 0.69 | 1.01 | 0.93 | 0.75 | 0.83 |
| light on the plateau | 0.65 | 0.94 | 0.70 | 0.82 | 0.74 |
| castle | 0.88 | 0.91 | 0.85 | 0.95 | 0.87 |
| whole picture | 0.83 | 0.89 | 0.90 | 0.94 | 0.94 |

Movement is measured by optical flow. Also:
- Frame 151 equals frame 1; largest difference at any pixel 0.0005 of full scale.
- With one system switched off at a time (water, plants, air, animals, people), the restart step was never the largest of the steps around it.
- Position and speed of every animal and person close exactly, by calculation.

## 5. Six loops of the finished file
900 frames, 30.000 s, no uneven frame interval. Step at the restarts: 0.69 six times. Ordinary 0.62, largest ordinary 0.79 (of 255).

## 6. Encoding
| Setting | Mbit/s | Step at restart | Largest ordinary step |
|---|---|---|---|
| no compression | n/a | 0.51 | 0.62 |
| default crf12 | 21.4 | 1.28 | 0.71 |
| earlier previews | 30.1 | 1.10 | 0.68 |
| no b-frames crf12 | 24.3 | 1.12 | 0.65 |
| gop 15 crf12 | 36.7 | 1.09 | 1.17 |
| gop 5 no-b crf12 | 41.4 | 1.19 | 1.29 |
| all key crf12 | 85.2 | 1.59 | 1.59 |
| all key crf16 | 58.5 | 2.09 | 2.09 |
| all key crf18 | 48.0 | 2.39 | 2.39 |
| earlier, crf8 | 63.5 | 0.86 | 0.68 |
| **Final setting** | 39.0 | **0.69** | 0.79 |

The rows above the last were measured on the first cinematic version, the last on the final one.

- **Cause.** The uncompressed film restarts perfectly. In the file, the last frame carries error from a long chain of predicted frames and the first does not, so texture shifts.
- **More bitrate or more key frames do not cure it.** With key frames only, every frame shimmers.
- **Cure.** Both ends of the file are coded almost without loss, so there is no error to jump between. Nothing is blended, repeated or slowed.
- **A first idea failed:** starting the file from an already running film gave 1.16.
- **Player.** Plain mpv holds one extra frame at each restart. This is separate from the file.

## 7. Visual check
Made from the encoded file, looked at in full size and enlarged.
- **Image quality:** clean; no banding or blocking seen. The softness from enlarging the smaller painting is partly given back.
- **Depth and geometry:** no stretched or detached layers seen.
- **Light and air:** sun, rays, mist and cloud light agree. Rays move gently.
- **Water:** falls run down only; the pool stays calm.
- **Animals and people:** present and small, as accepted.
- **Composition:** unchanged; the castle and falls lead, the animals do not.

Motion was judged from frames and measurements. A person should still watch it live for a minute.

## 8. Techniques
19 implemented, 7 approximated, 1 prototype (planar reflections, kept as painted), 1 rejected (ray tracing), 1 unused (peeling paint). See [the audit](PHASE-09-TECHNIQUE-AUDIT.md).

## 9. Defects
See `renders/preview/phase09/10-visual-defect-register.md`.

## 10. Performance
| | |
|---|---|
| Full render, 151 frames | 6.9 min for 156 frames, 2.6 s a frame |
| Processor, memory, graphics while rendering | 343% of one core, 3.3 GB, 26% busy |
| Largest single cost | the cinematic stage, about 1.7 s a frame while the machine was busy |
| Encoding | under a minute |
| Free disk | 403 GB; `renders/preview` holds 23 GB |

The other per-system costs were measured while a test ran, came out inconsistent, and are not reported.

## 11. Corrections made
1. Encoder setting (defect 1). 2. Rays, by user request. 3. Final touch-up, by user request:
- **Steady brightness:** a counterweight on the slow cloud light, at most 0.7%. The moving pattern stays.
- **Crispness:** a light sharpening of 25% after enlarging, limited so that no pixel passes its neighbours. No halos.
- **Not changed:** the bright specks and leaf glints. Enlarged 7 times, no speck stands out against the painting, and the tree has fewer pinpoints than the painting.

The systems-off test in section 4 was made before the touch-up. All others were repeated after it.

## 12. Integrity
All 11 checksum lists of earlier phases match. The source artwork is unchanged. The accepted cinematic scene, its maps and scripts are kept as they were; the final version has its own.

## 13. Production readiness
**The picture and the file are ready for delivery.** Not yet proven: playback as a live wallpaper on Omarchy, and anything on Windows.
