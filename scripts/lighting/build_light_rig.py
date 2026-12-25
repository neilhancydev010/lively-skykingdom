"""Phase 6, step 1. blender -b --factory-startup --python-exit-code 1 -P scripts/lighting/build_light_rig.py
Opens sky-kingdom_p05_v01.blend (never changed), adds the LIGHT_RIG scene, writes blender/light-rig.blend."""
import pathlib
import sys

import bpy

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/lighting")]
bpy.ops.wm.open_mainfile(filepath=str(ROOT / "blender/sky-kingdom_p05_v01.blend"))
import master_lighting

sc = master_lighting.build(bpy.context.scene.camera)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "blender/light-rig.blend"), check_existing=False)
print("RIG", len(sc.objects))
