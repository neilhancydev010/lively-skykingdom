"""Phase 5, step 2: add the living plants to the Phase 4 scene.
blender -b --factory-startup --python-exit-code 1 -P scripts/vegetation/build_vegetation_scene.py
Opens blender/sky-kingdom_p04_v01.blend (never changed) and writes blender/sky-kingdom.blend."""
import json
import pathlib
import sys

import bpy

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/vegetation"), str(ROOT / "scripts/water")]
bpy.ops.wm.open_mainfile(filepath=str(ROOT / "blender/sky-kingdom_p04_v01.blend"))
bpy.context.scene.frame_set(1)
D, sc = bpy.data, bpy.context.scene

import bioluminescence
import leaf_animation
import leaf_subsurface
import tree_nodes
import vegetation_materials as vm
import wind_field
from veg_config import *

vm.controls()
wind_field.build_nodes()
leaf_subsurface.build_nodes()
bioluminescence.build_nodes()
for n in PLANTS:
    leaf_animation.build_nodes(n, sway=n != "tree_leaves")
print("NODES", {n: vm.build(n) for n in PLANTS})
vm.far_woods()

g = tree_nodes.wind_group(sc.camera)
for n in ("PLATE_tree_leaves", "PLATE_tree_limbs", "PROXY_tree_leaves", "PROXY_tree_limbs"):
    tree_nodes.attach(D.objects[n], g)
sk = tree_nodes.skeleton(json.load(open(ROOT / "assets/vegetation/tree.json")), sc.camera, D.collections["07_Foreground_Tree"])
tree_nodes.attach(sk, g, first=True)

D.orphans_purge(do_local_ids=True, do_linked_ids=False, do_recursive=True)
sc.render.filepath = "//../renders/preview/phase05/frame_"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "blender/sky-kingdom.blend"), check_existing=False)
print("SAVED")
