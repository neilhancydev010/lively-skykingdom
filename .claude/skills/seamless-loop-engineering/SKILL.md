---
name: seamless-loop-engineering
description: Make and verify the 150-frame seamless loop. Use when adding any animated value, synchronising systems, or diagnosing a jump, flicker, pulse or visible repetition.
---

# Seamless loop engineering

Contract: 30 fps, frames 1 to 150 rendered, state(151) == state(1). `t = (frame-1)/150`.

## Allowed building blocks (scripts/lib/skyloop.py)
- `wave`: sine with whole cycles.
- `evolving_noise`: time moves round a circle in two extra noise dimensions.
- `falling_noise`: pattern tiles along its travel and moves whole repeats.
- `flow_phases`: two offset phases, each reset while invisible.

Not allowed: `noise(t)` in a straight line, frame-seeded random, unbaked simulations, F-curves with eased ends, modifiers that accumulate state. If a simulation is unavoidable, bake it and crossfade the tail into the head.

## Hiding repetition
Every system repeats after 5 s, so avoid memorable events: no single large gust, bright flash or lone moving wisp. Use different whole cycle counts (1, 2, 3, 5) and different phase offsets so that peaks never coincide. Do not leave all systems at rest at frame 1.

## Verification
1. State: compare driven values at frames 1 and 151. Also slope: value(2)-value(1) must match value(152)-value(151).
2. Pixels: render frames 1 and 151 of the scene at preview size; mean difference below 1e-4. Delete 151 afterwards.
3. Sequence: `python scripts/check_loop.py renders/preview/<name>`. It compares the seam with ordinary steps and finds spikes, frozen frames and brightness jumps. For a small moving area, run it on a crop; a full-frame mean hides local faults.
4. Eye: `ffmpeg -stream_loop 5 -i loop.mp4 -c copy test.mp4`, or `mpv --loop-file=inf`.
5. Encoded: 150 frames exactly, 5.000 s, no B-frame delay at the wrap.

Helper regression test: `blender -b --factory-startup --python-exit-code 1 -P scripts/tests/test_loop.py -- <outdir>`

## Diagnosis
| Symptom | Usual cause |
|---|---|
| Jump at wrap | fractional cycles, or frame 151 included |
| Tiny pause at wrap | frame 151 rendered as well as frame 1 |
| Regular pulsing | flow phases without per-pixel offset |
| Sparkle everywhere | too few samples, or a sampling seed that changes per frame |
| All moves together | shared phase and cycles |
