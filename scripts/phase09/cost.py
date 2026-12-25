"""Cost of each system: hide it, render three frames, compare. blender -b SCENE -P cost.py    Never saves."""
import time
import bpy
sc = bpy.context.scene
sc.render.image_settings.compression = 2
G = {"people": "INHABITANTS_SYSTEM", "animals": "WILDLIFE_SYSTEM", "air sheets, rays, motes": "ATMOSPHERE_SYSTEM"}
def shot():
    t = []
    for f in (30, 31, 32, 33):
        sc.frame_set(f); sc.render.filepath = bpy.app.tempdir + "x.png"; a = time.time(); bpy.ops.render.render(write_still=True); t.append(time.time() - a)
    return min(t[1:])
full = shot()
print(f"COST everything {full:.2f}s")
W = [o for o in sc.objects if o.name.startswith(("PLATE_fall", "PLATE_cascade", "PLATE_river", "PLATE_pool", "SPRAY", "MIST", "FOAM", "CAUSTICS")) and o.name != "PLATE_pool_rim"]
V = [o for o in sc.objects if o.name in ("PLATE_tree_leaves", "PLATE_tree_limbs", "PLATE_shrub", "PLATE_near_flowers", "PLATE_bank", "PLATE_ruins_near", "PLATE_pool_rim")]
C = [o for o in sc.objects if o.name in ("PLATE_sky", "PLATE_cloud_mid", "PLATE_cloud_sea", "PLATE_cloud_front")]
for n, obs in [(k, list(bpy.data.collections[c].all_objects)) for k, c in G.items()] + [("water", W), ("near plants and ruins", V), ("sky and clouds", C)]:
    old = [o.hide_render for o in obs]
    for o in obs: o.hide_render = True
    print(f"COST {n} {full - shot():.2f}s ({len(obs)} objects)")
    for o, h in zip(obs, old): o.hide_render = h
sc.render.use_compositing = False
print(f"COST cinematic stage {full - shot():.2f}s")
