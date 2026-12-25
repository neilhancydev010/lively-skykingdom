# Living Sky Kingdom

A seamless animated wallpaper: a ruined castle above a sea of clouds, with falling water, drifting mist, wind in the leaves, birds, butterflies and a few tiny people. Five seconds, made to repeat without a visible restart.

[![Living Sky Kingdom](release/living-sky-kingdom-poster.png)](release/living-sky-kingdom-wallpaper.mp4)

**[Download the wallpaper (MP4, 24 MB)](https://github.com/neilhancydev010/lively-skykingdom/raw/main/release/living-sky-kingdom-wallpaper.mp4)** · [Still picture](release/living-sky-kingdom-poster.png) · [Release notes](release/RELEASE-NOTES.md)

| | |
|---|---|
| Picture | 1920x1080, 30 fps |
| Length | 5 seconds, 150 frames, seamless |
| Format | MP4, H.264, yuv420p |
| Sound | none |

## Install

### Omarchy (Linux)
Omarchy 4.6.3 plays video backgrounds by itself. Nothing else is needed.

```bash
git clone https://github.com/neilhancydev010/lively-skykingdom.git
cd lively-skykingdom
THEME=$(cat ~/.local/state/omarchy/current/theme.name)
mkdir -p ~/.config/omarchy/backgrounds/"$THEME"
cp -n release/living-sky-kingdom-wallpaper.mp4 ~/.config/omarchy/backgrounds/"$THEME"/
```

Then press **Super + Ctrl + W** and choose it.

### Windows 10 and 11
1. Install [Lively Wallpaper](https://github.com/rocksdanister/lively).
2. Download the MP4 above and drag it into the Lively window.
3. Choose it as your wallpaper.

Help with codecs, stutter and scaling is in the [release notes](release/RELEASE-NOTES.md).

> **Test status:** the video file and its loop have been measured frame by frame. Live wallpaper playback on Omarchy and on Windows has not been tested yet. Some players hold one extra frame, about 0.04 s, at each restart.

## How it was made
It starts from one still image. The image was split into depth layers and rebuilt in Blender 5.3 behind a fixed camera. Water, wind, clouds, light and life were then added as motion that closes exactly after 150 frames.

- **Water:** five falls, a small cascade, a slow river, and a calm pool that ripples its painted reflection
- **Air:** drifting clouds, three layers of fog, and sun rays taken from a real volume render
- **Plants:** a branch skeleton bends the tree; leaves and flowers follow the same breeze
- **Life:** storks, butterflies and twelve people, kept at their true size for the distance
- **Finish:** cinematic light and colour, done inside Blender

Much of the light and shade was computed once on hidden shapes and stored, so a frame takes about 2.5 seconds on a laptop with integrated graphics. The [technique audit](docs/PHASE-09-TECHNIQUE-AUDIT.md) says plainly what is real, what is approximated and what was left out.

## Open or render it
Needs Blender 5.3. Open `blender/phase10-final.blend`; every file it uses is in this repository. To render all frames:

```bash
blender -b blender/phase10-final.blend --python-exit-code 1 -P scripts/lib/sky_render.py -- frames renders/final/frames 1 150 1
```

To make the video from them (needs FFmpeg):

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/release/raw.py renders/final/frames film.yuv
.venv/bin/python scripts/release/encode.py film.yuv wallpaper.mp4 12 12 1
```

Rendering needs about 3.5 GB of memory. Large working files used only to rebuild the scene from nothing are not included.

## Folders
| Folder | Contents |
|---|---|
| `release/` | the wallpaper, poster, checksums and notes |
| `blender/` | the final scene |
| `assets/` | source image, layers, maps and image sequences |
| `scripts/` | everything that built, rendered and tested it |
| `docs/` | reports for each phase |

Start with the [final report](docs/PHASE-10-REPORT.md) or the [loop and quality report](docs/PHASE-09-REPORT.md).

## Licence
No licence has been chosen yet. Until there is one, please ask before reusing the artwork or code.
