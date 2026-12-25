"""Phase 4, step 3: add the water system to the Phase 3 scene.
blender -b --factory-startup --python-exit-code 1 -P scripts/water/build_water_scene.py
Opens blender/sky-kingdom_p03_v01.blend (never changed) and writes blender/sky-kingdom.blend. No geometry is rebuilt."""
import json
import pathlib
import sys

import bpy

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/water"))
bpy.ops.wm.open_mainfile(filepath=str(ROOT / "blender/sky-kingdom_p03_v01.blend"))
bpy.context.scene.frame_set(1)

import caustics_system, foam_system, pool_reflection, river_animation, water_particles, waterfall_animation, waterfall_materials

D, sc = bpy.data, bpy.context.scene
cam = sc.camera
info = json.load(open(ROOT / "assets/water/water.json"))
TREE = {"WATERFALLS": ["WATERFALL_LEFT", "WATERFALL_CENTER", "WATERFALL_RIGHT", "WATERFALL_BROKEN_CLIFF", "WATERFALL_DISTANT", "WATERFALL_FOREGROUND"],
        "RIVER_SYSTEM": ["UPPER_RIVER_STRIP"],
        "POOL_SYSTEM": ["POOL_SURFACE"],
        "WATER_EFFECTS": ["FOAM", "SPRAY", "MIST", "CAUSTICS"]}
top = D.collections.new("WATER_SYSTEM")
sc.collection.children.link(top)
C = {}
for a, bs in TREE.items():
    p = D.collections.new(a)
    top.children.link(p)
    for b in bs:
        C[b] = D.collections.new(b)
        p.children.link(C[b])
for o, c in (("fall_left", "WATERFALL_LEFT"), ("fall_centre", "WATERFALL_CENTER"), ("fall_right", "WATERFALL_RIGHT"), ("fall_broken", "WATERFALL_BROKEN_CLIFF"),
             ("fall_far", "WATERFALL_DISTANT"), ("cascade", "WATERFALL_FOREGROUND"), ("river_strip", "UPPER_RIVER_STRIP"), ("pool", "POOL_SURFACE")):
    o = D.objects["PLATE_" + o]
    for u in list(o.users_collection):
        u.objects.unlink(o)
    C[c].objects.link(o)
for n in ("05_Water_Surfaces", "06_Waterfalls"):                 # emptied by the move above
    if not D.collections[n].objects:
        D.collections.remove(D.collections[n])

waterfall_animation.build()
foam_system.build_groups()
waterfall_materials.build_groups()
waterfall_materials.build(info)
river_animation.build(info)
pool_reflection.build_groups(info)
pool_reflection.build(info)
foam_system.build_foot(info, cam, C["FOAM"])
caustics_system.build(info, cam, C["CAUSTICS"])
water_particles.build(cam, {"Spray": C["SPRAY"], "Mist": C["MIST"]})

D.orphans_purge(do_local_ids=True, do_linked_ids=False, do_recursive=True)
sc.render.filepath = "//../renders/preview/phase04/frame_"
sc.eevee.taa_render_samples = 1                              # tested: identical to 16 samples, since nothing varies inside a pixel
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "blender/sky-kingdom.blend"), check_existing=False)
print("NODES", {m.name: len(m.node_tree.nodes) for m in D.materials if m.name.startswith("WATER_")})
