# Living Sky Kingdom: animated wallpaper

| | |
|---|---|
| File | `living-sky-kingdom-wallpaper.mp4`, 24.4 MB |
| Length | 5.000 s, 150 frames, made to repeat without a visible restart |
| Picture | 1920x1080, 16:9, constant 30 fps |
| Video | H.264 High, level 4.1, yuv420p, bt709, about 39 Mbit/s |
| Sound | none; there is no audio stream |
| Still picture | `living-sky-kingdom-poster.png`, 1920x1080 |
| Check | `sha256sum -c SHA256SUMS.txt` |

## Omarchy
Needs an Omarchy version with video backgrounds (checked: 4.6.3, with OWE 0.2.20). Nothing has to be installed.

1. Find the theme's folder name: `cat ~/.local/state/omarchy/current/theme.name`
2. Copy the video without replacing anything:
   ```
   T=$(cat ~/.local/state/omarchy/current/theme.name)
   mkdir -p ~/.config/omarchy/backgrounds/"$T"
   cp -n living-sky-kingdom-wallpaper.mp4 ~/.config/omarchy/backgrounds/"$T"/
   ```
3. Press Super + Ctrl + W and choose it.

- To undo: choose another background, then delete the copied file.
- The background belongs to that theme only. Copy it to another theme's folder to use it there.
- OWE pauses it under fullscreen windows. On battery it keeps playing unless you set `battery_mode = "pause"` in `~/.config/owe/config.toml` and run `owe reload-config`.
- A moving wallpaper uses more power than a still one.

## Windows 10 and 11
**Prepared from Lively's documentation. Not tested on a Windows computer.**

1. Install [Lively Wallpaper](https://github.com/rocksdanister/lively) from the Microsoft Store (Windows 10 version 1809 or later) or its releases page (version 1903 or later).
2. Drag the MP4 into the Lively window and choose it as the wallpaper.
3. Keep the default video player, mpv.

Command line, installer version: `Lively.exe setwp --file "C:\path\living-sky-kingdom-wallpaper.mp4"`

If something is wrong:
- **It does not play on a Windows N, KN or Education edition:** Lively's guide says these need extra codecs. Follow its [Video Guide](https://github.com/lively-community/lively/wiki/Video-Guide).
- **Stutter or a black picture:** turn off GPU decoding in Lively's settings, or update the graphics driver.
- **It stops under other windows:** normal. See Settings, Performance, Wallpaper Playback.
- **Bars or cropping:** the video is 16:9. Change the scaling of this wallpaper in Lively.
- **A tiny hold every 5 s:** see below.

Checklist for the first Windows test: it plays; no sound; fills the screen; six restarts without a black frame or jump; pauses under a fullscreen program; returns after sleep; Task Manager shows Video Decode in use.

## Known limits
- mpv by itself holds one extra frame, about 0.04 s, at each restart. The file is not the cause. Omarchy's OWE has its own handling for this; Lively uses mpv, so a tiny hold is possible there.
- The same actions return every 5 seconds.
- On screens larger than 1080p the picture is enlarged.
