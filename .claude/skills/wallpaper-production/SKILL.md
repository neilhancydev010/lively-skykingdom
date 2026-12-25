---
name: wallpaper-production
description: Render frames, encode with FFmpeg, and package the wallpaper for Hyprland/Omarchy and Windows. Use for previews, final render, H.264 settings, launchers or playback problems.
---

# Wallpaper production

## Render
PNG sequence to `renders/preview/<phase>/` or `renders/final/<version>/`, named `f_####.png`. Set `render.use_overwrite = False` and `use_placeholder = True` so an interrupted render resumes; after a crash, delete zero-byte placeholders. Final frames 16-bit. View transform `Standard`.

Preview: 960x540, 16 samples. Final: 1920x1080, 64 samples or whatever proves stable. Time three frames first and report the estimate. One Blender render at a time: CPU and GPU share memory on this machine.

    blender -b blender/<file>.blend -o //../renders/preview/<phase>/f_#### -s 1 -e 150 -a

## Encode
    ffmpeg -framerate 30 -start_number 1 -i f_%04d.png -frames:v 150 \
      -vf "scale=1920:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p" \
      -c:v libx264 -preset slow -crf 16 -profile:v high -level 4.1 \
      -x264-params "keyint=30:min-keyint=30:scenecut=0:bframes=0" \
      -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv \
      -movflags +faststart -an out.mp4

libx264 for masters; `h264_vaapi` works here for quick previews. If the sky bands, add a little static grain or lower CRF. 1440p and 4K versions are upscales of a 1672 px source: label them so.

Verify: `ffprobe -v error -count_frames -show_entries stream=nb_read_frames,width,height,pix_fmt,r_frame_rate,duration -of default=nw=1 out.mp4` gives 150 frames, yuv420p, 30/1, 5.0.

## Linux
Omarchy draws the background with its own shell, so read the `omarchy` skill before changing desktop behaviour. The intended player is `mpvpaper` (AUR, not installed; needs approval):

    mpvpaper -o "no-audio loop-file=inf hwdec=auto-safe panscan=1.0" '*' <file>

The launcher finds the video relative to its own location, has start, stop and status, stops only the process it started, and pauses on battery or when covered. Do not add autostart without asking.

## Windows
Guide for Lively Wallpaper (free, open source): add the MP4, fill mode, pause on fullscreen. No scripts that edit the registry. Mark it untested until someone runs it on Windows.

## Checks
Loop viewed for a minute without a hitch; CPU use noted; package works after being moved to a path with spaces.
