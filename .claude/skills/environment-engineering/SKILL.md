---
name: environment-engineering
description: Build and maintain the Blender 5.3 scene: camera projection, 2.5D geometry, plate materials, collections, scripts and saved versions. Use for any bpy scene construction or Blender API error.
---

# Environment engineering

## Scene layout
One script per phase, `scripts/phaseNN_<name>.py`, safe to run twice: it deletes and rebuilds only its own collection. Collections: `ENV_plates`, `FX_water`, `FX_reflection`, `FX_clouds`, `FX_vegetation`, `FX_light`, `FX_mist`. Each can be hidden without breaking another.

Save versions `blender/sky_vNN_<phase>.blend`; never overwrite an approved one. Use relative paths (`bpy.ops.file.make_paths_relative()`), no cache or temp paths. The live Blender may hold the user's unsaved work: look before clearing or loading.

## 2.5D rule
The camera does not move, so parallax is invisible. Use depth for ordering, haze, light and mist, and displaced proxies to receive light and shadow (docs/LOCKED-VISUAL-TECHNIQUES.md). Default to one card per layer, sized to fill the frame at its distance; use a mesh grid only where something deforms.

Card at distance d for a perspective camera: `width = 2*d*tan(cam.angle_x/2)`, `height = width*9/16`. Verify pixel registration by rendering against the plate.

## Blender 5.3 facts (tested here)
- Compositor: `scene.compositing_node_group`; `scene.node_tree` does not exist.
- `Action.fcurves` does not exist; actions use layers, strips and channelbags. Prefer drivers for loop motion.
- Engine id: `BLENDER_EEVEE`. Transparency: `material.surface_render_method` = `DITHERED` or `BLENDED`.
- For video output set `image_settings.media_type` first. We render PNG sequences instead.
- Find nodes by `type`, never by name.

## Materials
Plate: Image Texture (sRGB, extension CLIP) -> Emission -> Mix with Transparent by alpha. Masks and depth: Non-Color. `BLENDED` for soft mist and clouds, with cards well separated in depth so sorting is stable; `DITHERED` needs more samples and can shimmer.

Loop nodes: use `scripts/lib/skyloop.py` (`evolving_noise`, `falling_noise`, `value_node`). Drivers use only `frame`, so files open without script permission.

## Checks
- Static render against plate: mean absolute error below 2/255.
- Script run twice gives the same object count.
- `bpy.utils.blend_paths(absolute=False)` lists only `//` paths, and all exist.
- Headless reproduction works: `blender -b file.blend -f 1`.
