# Phase 9 baseline

Taken on 2026-12-25 before the Phase 9 tests.

| | |
|---|---|
| Accepted scene | `blender/phase08-cinematic.blend`, same as `sky-kingdom_p08c_v01.blend` |
| Blender | 5.3.0, EEVEE, 1 sample, filter 0, compositor on CPU at full precision |
| Camera | `SKY_Camera`, 38.6 mm, no animation |
| Frames | 1 to 150 at 30 fps, 5.000 s; 151 is a check frame |
| Render | 1672x941, 16-bit PNG, opaque; enlarged to 1920x1080 (Lanczos) for video |
| Colour | sRGB, view Standard, no look, exposure 0, gamma 1 |
| Earlier video setting | H.264, CRF 12, `mbtree=0:ipratio=1:pbratio=1`, bt709, yuv420p, about 30 Mbit/s |
| Render time | 2.3 s a frame, about 6 min a loop, on a quiet machine |
| Peak memory of Blender | 3.5 GB |
| Machine | 8 threads, 15 GB, Intel Iris Xe |
| Free disk | 403 GB |
| Backup | `backups/phase08-accepted/`, 2.2 GB, checksums in `backups/phase08-accepted.sha256` (4537 files) |
| Backup test | opened, 0 files missing, one frame rendered from it |
| Source artwork | sha256 `347307bf5991ef6727cd91c70474860745460cc18e776d956a4c7511162b157a`, unchanged |
