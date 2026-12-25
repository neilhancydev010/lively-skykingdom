# Phase 10: final export and delivery

Status: package complete, 2026-12-25. **Live wallpaper test on Omarchy: waiting for the user's approval. Windows: not tested.**

## 1. Summary
The five-second silent wallpaper is exported, checked and packed in `release/`. It has the accepted cinematic look with the changes asked for by the user: the sun rays of Phase 8 before the cinematic stage, and a final touch-up (steady brightness, a little more crispness). No package was installed, no wallpaper changed, no Git command run.

## 2. Scene
| | |
|---|---|
| Final scene | `blender/phase10-final.blend`, sha256 `98a112654767bd4f196f269cf997f550efd1d92491494d818af109e364eb3d42` |
| Accepted Phase 8 scene, kept | `blender/phase08-cinematic.blend` and `sky-kingdom_p08c_v01.blend` |
| Blender | 5.3.0 |
| Its own maps and scripts | `assets/cinema_final/`, `scripts/cinema_final/` |
| Backups | `backups/phase08-accepted/` (opened and rendered), `backups/phase10-final/`; the version before the touch-up is in `backups/phase10-before-touch-up/` |

`blender/sky-kingdom.blend` is still the accepted Phase 8 scene.

## 3. Output
1920x1080, 30 fps, 150 frames, 5.000 s, H.264 High level 4.1, yuv420p, bt709, 39.0 Mbit/s, 24,401,478 bytes, starts at 0, fast start, one stream, **no audio**. No local path or user name is in the file.
sha256 `ab6965002abf643578498e49d139923cc825117afe887e00bf9100b68e5fa717`

## 4. Render and export
1. `scripts/lib/sky_render.py` renders frames 1 to 151 from the final scene in one run: EEVEE, 1672x941, 16-bit PNG, view Standard. One test frame came first.
2. Frames 1 to 150 are the master, kept in `renders/final/frames/`. They are opaque, with no labels.
3. `scripts/release/raw.py` enlarges to 1920x1080, sharpens lightly and converts to bt709.
4. `scripts/release/encode.py RAW OUT 12 12 1` encodes. `scripts/release/measure.py` compares the file with the raw film.

## 5. Encoding choice
CRF 12, preset medium, one key frame, with the first and last frames coded almost without loss. Reason: this is the only tested setting that removes the texture jump at the restart. Details in the [Phase 9 report](PHASE-09-REPORT.md), section 6.

## 6. Loop checks
| Test | Result |
|---|---|
| Rendered frames, 21 places, 5 measures | pass |
| Encoded file, step at restart 0.69 against 0.62 ordinary, 0.79 largest | pass |
| Six loops: 900 frames, 30.000 s, even intervals, six restarts at 0.69 | pass |
| Average coding error | 0.60 of 255 |
| Playing in mpv without a window, six restarts, hardware decoding | no dropped frame; one extra frame held at each restart |

## 7. Omarchy
| | |
|---|---|
| Installed | Omarchy 4.6.3, OWE 0.2.20, Hyprland 0.57.2, 1920x1080 at 60 Hz |
| Native video backgrounds | yes; mp4, m4v, mov, webm, mkv, avi. mpvpaper is not needed |
| Active theme | matte-black |
| Folder | `~/.config/omarchy/backgrounds/matte-black/`, does not exist yet |
| Format | same codec and pixel format as Omarchy's own loop videos |
| Selector | Super + Ctrl + W, confirmed in the installed key bindings |
| **Copying and choosing the wallpaper** | **not done, needs approval** |

**Unverified until then:** live looping, scaling, power use, behaviour under windows and after sleep. OWE's program text says it plays short loops as several copies, which should avoid the held frame. That has not been seen working with this file.

Manual test: follow `release/RELEASE-NOTES.md`, watch six restarts, run `owe status` and `owe render-status`, open a fullscreen window, then lock and wake the screen.

## 8. Windows
Prepared from Lively's own pages, version 2.2.1.0. **Not tested on Windows.** The file is ordinary H.264, which Lively's default player, mpv, plays. Steps, codec notes and a checklist are in the release notes. The pages do not name exact menu labels for adding a video.

## 9. Performance
- Render: 6.9 min for 156 frames; peak 3.3 GB; graphics 26% busy.
- Playback in mpv without a window: 13% of one core, 0.13 GB, graphics 9% busy. Drawing to the screen will add to this.

## 10. Portability
- The scene, assets and scripts were copied to another folder with a space in its name. It opened with 0 files missing, and a rendered frame was **identical** to the final one.
- All image paths are relative. No linked libraries, fonts, add-ons or caches are needed. Blender MCP is not needed.
- The scene needs only 303 MB of the 2.4 GB in `assets/`; list in `docs/phase09/files-the-scene-needs.json`. This smaller set was tested alone in another folder: the frame was identical.
- Rebuilding from scripts needs Python packages from `requirements.txt`, FFmpeg and Linux tools (systemd-run).

## 11. For GitHub (nothing was changed or deleted)
| Advice | What |
|---|---|
| Include | `docs/`, `scripts/`, `requirements.txt`, `blender/phase10-final.blend`, `assets/source/`, the assets in the list above, `release/` |
| Git LFS | `*.blend`, `*.exr`, large `*.png` in `assets/` |
| Release attachment | the four files in `release/` |
| Leave out | `renders/` (25 GB), `backups/`, `.venv/`, `models/`, `__pycache__/`, all `*.npy` |
| Over GitHub's 100 MB limit | `assets/cinema/moving.npy`, `assets/cinema_final/moving.npy`, `assets/wildlife/seq/cliff.npy`, `assets/world_balance/seq/cliff.npy`, the six-loop proof |

- Leaving out `.npy` files is safe for opening and rendering. They are only needed to rebuild or test.
- The final `.blend` and the video do not contain the computer's user name (`scripts/release/neutral_path.py`). Older `.blend` files may.
- Check that you may publish the source artwork, and choose a licence.

## 12. Limits and open items
- Live playback on Omarchy: unverified. Windows: not tested.
- Other small defects: Phase 9 register.
- The root `README.md` was not edited in Phase 10. Its status line was edited shortly before the instruction to leave it alone arrived, and is now out of date.

## 13. Checklist
| Item | State |
|---|---|
| Accepted scene preserved | done |
| Opens from a moved copy | done |
| Final silent MP4 | done |
| File inspected | done |
| Six loops | done in the file; live test open |
| Release package and checksums | done |
| Omarchy instructions match the installed version | done |
| Nothing installed or changed on the system | true |
| Windows instructions | prepared, not tested |
| No Git command | true |
