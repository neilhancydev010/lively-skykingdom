# Production architecture

A fixed camera looks at layered plates cut from the source artwork. Shaders animate each layer. Blender renders PNG frames, FFmpeg encodes them, and separate players show the video.

    source.png -> plate, depth, masks, clean plates -> Blender layers + FX -> PNG 1..150 -> MP4 -> Linux / Windows player

## Audited system (2026-12-25)
| Item | Found |
|---|---|
| CPU | Intel i7-1165G7, 4 cores / 8 threads |
| GPU | Intel Iris Xe (integrated, shares system memory), Vulkan |
| RAM | 15 GiB, about 9.6 GiB available at audit |
| Display | 1920x1080 at 60 Hz |
| Disk | 423 GB free |
| Blender | 5.3.0, EEVEE; no Cycles GPU device found |
| FFmpeg | n9.1; libx264, h264_vaapi and h264_qsv all encoded a test clip |
| Python | 3.14.10 with numpy and OpenImageIO |
| Source | 1672x941 8-bit RGB, SHA-256 `347307bf5991ef6727cd91c70474860745460cc18e776d956a4c7511162b157a` |

Test render: a simple two-noise material over the source took about 1.3 s per 1080p frame at 16 samples. The full scene will be slower.

## Folders
| Path | Holds |
|---|---|
| `assets/source` | original artwork, never edited |
| `assets/layers`, `depth`, `masks` | Phase 1 output |
| `blender` | versioned scenes, `sky_vNN_<phase>.blend` |
| `scripts` | one script per phase, `lib/skyloop.py`, `check_loop.py`, tests |
| `renders/preview`, `renders/final` | frames and clips |
| `wallpaper` | Linux and Windows packages |

## Phases
See [PHASED-PRODUCTION-PLAN.md](PHASED-PRODUCTION-PLAN.md) and the [locked techniques](LOCKED-VISUAL-TECHNIQUES.md).

## Limitations
- The source shows a calm dark pool, not a large turquoise river. We follow the artwork unless told otherwise.
- One image holds no hidden geometry. Areas behind objects are filled in, and reflections are image-based, not ray traced.
- The source is narrower than 1080p. 1440p and 4K versions would be upscales without real extra detail.
- Five seconds is short for clouds. They can change shape, but cannot travel far and still loop.
- Cycles has no GPU device here and is too slow for the animation. EEVEE is the renderer; see [RENDERING-AND-PERFORMANCE.md](RENDERING-AND-PERFORMANCE.md).
