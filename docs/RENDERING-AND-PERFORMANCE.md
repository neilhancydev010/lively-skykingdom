# Rendering and performance

Intel i7-1165G7, Iris Xe integrated graphics, 15 GiB RAM shared with the GPU. Blender 5.3.0 finds no Cycles GPU device, so Cycles runs on the CPU.

## Benchmark (2026-12-25)
Stand-in scene: 90,000-face displaced ground, 20,000 leaf cards, glossy water, sun, optional fog. Repeatable with `scripts/tests/bench_engines.py`. The final scene will differ, so re-time it in each phase.

| Setting | Seconds per frame | 150 frames |
|---|---|---|
| EEVEE 1080p, 32 samples | 2.5 to 2.8 | 7 min |
| + ray tracing | 3.9 to 4.2 | 10 min |
| + volume | 2.6 to 4.0 | 10 min |
| + ray tracing and volume | 5.8 to 6.2 | 15 min |
| Cycles CPU, 960x540, 16 samples | 11.4 | 29 min |
| Cycles CPU, 960x540, 16 samples, volume | 16.0 | 40 min |

Cycles scaled to 1080p and 128 samples would be about 6 minutes per frame, or 15 hours in total. That is an estimate from pixel and sample counts, not a measurement.

In one earlier run the first volume frame took 49.7 s, most likely shader compilation, so ignore first-frame times.

## Decision
- **EEVEE** renders all animation.
- **Cycles** renders single still references for judging light, and bakes masks where needed.
- Ray tracing and volume are affordable together. Turn each off if an on/off comparison shows no visible gain.

## Three kinds of "ray tracing"
| Kind | How it works | Limits | Use here |
|---|---|---|---|
| Screen-space (EEVEE ray tracing) | follows rays through what is already on screen | cannot see off-screen or hidden surfaces; can smear at edges | pool, wet rock |
| Probe-based | light stored beforehand at points or planes | approximate, blurred, static unless updated | indirect light, fallback for missed rays |
| Path tracing (Cycles) | follows light through the whole scene | accurate only for real geometry; slow here | reference stills |

This machine has no hardware ray tracing available to Blender. Most of the scene is flat plates, so even path tracing cannot reveal what the painting does not hold. Reports must name the kind used.

## Budgets
- Final frame: 20 s or less, so a full render stays under an hour. Ask the user before going beyond it.
- Preview: 960x540, 16 samples, full 150 frames in about 5 minutes.
- Faces: about 1 million. Textures: 2K unless a close surface needs more.
- One render at a time. Render numbered PNGs so work can resume.

## Measured in Phases 6 and 7
| Work | Time |
|---|---|
| Light rig frame, sun and sky, 32 samples | 6.8 s |
| Light rig frame with bounce, any EEVEE method | 7.8 to 9.3 s |
| Cycles reference still, half size | 42 s |
| Lit air, 75 volume frames, once | 173 s |
| Finished frame, Phase 6 | 1.1 s |
| Finished frame, Phase 7 | 1.4 to 1.6 s |
| Finished frame, Phase 7.5 | 1.7 s |
| Finished frame, Phase 7.75 | 1.4 to 1.6 s |
| Finished frame, Phase 8 | 1.5 s |
| Animal pictures, Phase 7.5, once (Cycles) | about 4 minutes |

- **Bounce light:** EEVEE fast GI, stored as a fixed map. EEVEE ray tracing left flashing specks and is off.
- **Air:** single scattering. It does not appear in reflections or probes.
- **EEVEE "volumetric shadows" stays off.** In 5.3.0 it removed the sun from the volume. Leaves still shade the air without it.
- **Memory:** about 6.6 GB for the full scene, up to 7.1 GB while shaders compile. Graphics memory is ordinary memory here, and an early build was stopped by the system at 8.6 GB.
- Run Blender through `scripts/lib/blender_capped.sh`. After a rebuild, run `scripts/lib/warm_shaders.sh` first; it compiles large shaders one at a time.
- Drive a switch from a scene property. Changing a socket value recompiles its shader, about 75 s.
- **Video loop join:** ordinary H.264 settings change picture quality slightly where the loop restarts. `mbtree=0:ipratio=1:pbratio=1` at CRF 12 reduces it. Settle this in Phase 10.
- **Saving pictures with transparency:** Blender's `Image.save` changed the colours. Use `scripts/inhabitants/exr_out.py`, which writes exactly and reads back.
