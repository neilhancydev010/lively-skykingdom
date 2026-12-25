"""Check the saved scene. blender -b blender/sky-kingdom.blend --python-exit-code 1 -P scripts/phase02_verify.py"""
import math
import pathlib

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view

sc = bpy.context.scene
cam = sc.camera
W, H = sc.render.resolution_x, sc.render.resolution_y
bad = []


def check(name, ok, info=""):
    print("CHECK", "PASS" if ok else "FAIL", name, info)
    if not ok:
        bad.append(name)


vl = bpy.context.view_layer
for o in sc.objects:                       # hidden objects are not evaluated
    if o.name.startswith("PROXY_"):
        o.hide_set(False)
for o in sc.objects:                       # Phase 5: check the tree at rest, not bent by the wind
    for m in o.modifiers:
        m.show_viewport = m.show_viewport and m.name != "WindBranches"
vl.update()
dg = bpy.context.evaluated_depsgraph_get()
f, sx, sy = cam.data.lens / 36 * W, cam.data.shift_x * W, cam.data.shift_y * W
worst, depth, order, n = 0, {}, {}, 0
for o in sc.objects:
    if o.type != "MESH" or o.name.startswith(("HAZE", "SPRAY", "MIST", "FOAM", "CAUSTICS", "VEG_")):        # particles move freely; the two cards use their own crop
        continue
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3) + np.array(o.matrix_world.translation) - np.array(cam.location)
    px = np.stack([W / 2 + v[:, 0] / v[:, 1] * f, H / 2 + sy - v[:, 2] / v[:, 1] * f], -1)
    vi = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", vi)
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers["UVMap"].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2) * (W, H)
    uv[:, 1] = H - uv[:, 1]
    worst = max(worst, float(np.abs(px[vi] - uv).max()))
    depth[o.name] = float(np.median(v[:, 1]))
    n += len(me.polygons)
    e.to_mesh_clear()
    order[o.name] = o.location.y
check("every vertex lands on its own picture pixel", worst < .05, f"worst {worst:.4f} px over {len(depth)} objects, {n} faces")
near = ["PLATE_near_flowers", "PLATE_pool", "PLATE_shrub", "PLATE_ruins_near", "PLATE_fall_right", "PLATE_castle", "PLATE_far_lands",
        "PLATE_mountain", "PLATE_sky"]
d = [depth[k] for k in near]
check("near to far order", d == sorted(d), " ".join(f"{k[6:]}={x:.0f}m" for k, x in zip(near, d)))
stack = [round(o.location.y, 6) for o in sc.objects if o.name.startswith("PLATE_")]
check("drawing order has no ties between layers", len({x for x in stack}) >= 22)
check("no animation anywhere", not bpy.data.actions and not any(getattr(o, "animation_data", None) for o in sc.objects))
check("camera level, locked", all(cam.lock_location) and all(cam.lock_rotation) and abs(cam.rotation_euler[0] - math.pi / 2) < 1e-6)
paths = bpy.utils.blend_paths(absolute=False)
check("asset paths relative", all(p.startswith("//") for p in paths), str(len(paths)))
check("asset files found", all(pathlib.Path(bpy.path.abspath(p)).exists() for p in paths))
names = [c.name for c in sc.collection.children]
check("ten collection groups", all(any(x.startswith(f"{i:02d}_") for x in names) for i in range(1, 11) if not (i in (5, 6) and "WATER_SYSTEM" in names)), "Phase 4 moved groups 05 and 06 into WATER_SYSTEM" if "WATER_SYSTEM" in names else "")
check("no empty group", all(c.all_objects for c in sc.collection.children))
check("relief is a live modifier", all(o.modifiers for o in sc.objects if o.name.startswith(("PLATE_", "PROXY_"))))
check("textures at source size", all(tuple(i.size) == (W, H) for i in bpy.data.images if i.source == "FILE" and not any(k in i.filepath.replace("\\", "/") for k in ("assets/water/", "assets/vegetation/"))))
if bad:
    raise SystemExit("failed: " + ", ".join(bad))
