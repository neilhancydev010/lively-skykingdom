"""Phase 6, step 4. blender -b --factory-startup --python-exit-code 1 -P scripts/lighting/build_lighting_scene.py
Opens sky-kingdom_p05_v01.blend (never changed), adds the light, writes blender/phase06-lighting.blend and the working scene."""
import pathlib
import sys

import bpy

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/lighting"), str(ROOT / "scripts/water")]
bpy.ops.wm.open_mainfile(filepath=str(ROOT / "blender/sky-kingdom_p05_v01.blend"))
import master_lighting
import relight

sc = bpy.context.scene
sc.frame_set(1)
relight.controls()
relight.build_group()
print("RELIT", relight.attach())
rig = master_lighting.build(sc.camera)               # kept in the file, never rendered with the picture
bpy.context.window.scene = sc
sc.render.filepath = "//../renders/preview/phase06/frame_"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "blender/phase06-lighting.blend"), check_existing=False)
print("SAVED")
