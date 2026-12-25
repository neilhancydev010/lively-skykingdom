# Quality acceptance criteria

## Gates for every phase
| Gate | Evidence in PRODUCTION-LOG.md |
|---|---|
| A. Plan | short plan agreed with the user's direction; techniques for the phase listed |
| B. Implementation | script and versioned .blend |
| C. Preview | clip or still in `renders/preview/<phase>/` |
| D. Visual inspection | frames 1, 75 and 150, plus 200% crops, with faults named |
| E. Technique audit | status of each M and s technique; `check_techniques.py` passes |
| F. Performance | seconds per frame, against the 20 s budget |
| G. Result | pass or fail for each criterion; then wait for the user |

Only the user can mark a phase or technique Accepted.

## Measured limits
| Check | Limit |
|---|---|
| Static render against plate | mean error under 2/255 |
| Areas that must not move | no change beyond render noise, under 1/255 |
| Frame 151 against frame 1 | mean difference under 0.0001 |
| Loop seam, spikes, brightness jumps | `check_loop.py` passes, full frame and moving crops |
| Whole-frame brightness over the loop | within 0.5%, smooth |
| Final file | 150 frames, 5.000 s, 30 fps, 1920x1080, yuv420p |

## Judged by eye
- It reads as a place, not a moving picture. Watch it for a minute.
- No effect draws attention to itself. If one does, halve it.
- Water has weight, distance has haze, wind has one direction.
- Reflections, shadows and shafts agree with their causes.
- No halos, rubber, boiling, banding, pulsing or sliding back.
- Composition, geography and colour are still the artwork's.

## Honest reporting
State what was measured, what was only looked at, and what was not tested. Name approximations as such. A technique with little visible effect is reported that way, never as complete.
