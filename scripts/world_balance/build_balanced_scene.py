"""Phase 8, step 2. blender -b --factory-startup --python-exit-code 1 -P scripts/world_balance/build_balanced_scene.py
Opens blender/phase07-75-inhabited.blend (never changed), swaps the Phase 7.5 animal cards for the refined ones, sets the balance,
writes blender/phase08-world-balance.blend. People, plants, water, clouds and camera are not touched."""
import json
import pathlib
import sys

import bpy

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/world_balance"), str(ROOT / "scripts/water")]
bpy.ops.wm.open_mainfile(filepath=str(ROOT / "blender/phase07-75-inhabited.blend"))
from balance_config import BALANCE
from life_config import BIRDS, FLIES, H, W
from nodes import T, card

D, sc = bpy.data, bpy.context.scene
sc.frame_set(1)
col = D.collections["WILDLIFE_SYSTEM"]
for o in list(col.objects):
    D.objects.remove(o, do_unlink=True)
for x in [m for m in D.materials if m.name.startswith("LIFE_")]:
    D.materials.remove(x)
for x in [i for i in D.images if i.name.startswith("LIFE_")]:
    D.images.remove(x)
boxes = json.load(open(ROOT / "assets/world_balance/boxes.json"))


def material(name, box, c, kind):                                     # the same reading of the pictures as Phase 7.5
    m = D.materials.new("LIFE_" + name)
    m.use_nodes = True
    m.surface_render_method, m.use_transparent_shadow = "BLENDED", False
    m.node_tree.nodes.clear()
    t = T(m.node_tree)
    x0, y0, x1, y1 = box
    uv = t.new("ShaderNodeUVMap", uv_map="UVMap").outputs[0]
    s = t.new("ShaderNodeTexImage", extension="CLIP", interpolation="Closest")
    im = D.images.load(f"//../assets/world_balance/seq/{name}/0001.exr")
    im.name, im.source, im.alpha_mode = "LIFE_" + name, "SEQUENCE", "CHANNEL_PACKED"
    im.colorspace_settings.name = "Linear Rec.709"
    s.image = im
    u = s.image_user
    u.frame_duration, u.frame_start, u.frame_offset, u.use_cyclic, u.use_auto_refresh = 150, 1, 0, True, True
    t.put(uv, s.inputs[0])
    p = t.sep(uv)
    n = t.new("ShaderNodeTexImage", extension="EXTEND")
    n.image = D.images.load("//../assets/atmosphere/air.png", check_existing=True)
    t.put(t.xyz(t.add(x0 / W, t.mul(p[0], (x1 - x0) / W)), t.add(1 - y1 / H, t.mul(p[1], (y1 - y0) / H))), n.inputs[0])
    q, a = t.group("LIFE_Controls"), s.outputs["Alpha"]
    vis = t.mul(q["Master"], q[kind])
    light = t.v("ADD", t.v("SCALE", s.outputs["Color"], scale=c["clear"]), t.v("SCALE", n.outputs["Color"], scale=t.mul(a, 1 - c["clear"])))
    e, tr, ad, out = (t.new("ShaderNode" + k) for k in ("Emission", "BsdfTransparent", "AddShader", "OutputMaterial"))
    t.put(light, e.inputs["Color"])
    t.put(vis, e.inputs["Strength"])
    b = t.sub(1, t.mul(a, vis))
    t.put(t.xyz(b, b, b), tr.inputs["Color"])
    for i, o in ((tr.outputs[0], ad.inputs[0]), (e.outputs[0], ad.inputs[1]), (ad.outputs[0], out.inputs[0])):
        m.node_tree.links.new(i, o)
    return m


for S, kind in ((BIRDS, "Birds"), (FLIES, "Butterflies")):
    for name, c in S.items():
        card("LIFE_" + name, boxes[name], c["order"], sc.camera, col).data.materials.append(material(name, boxes[name], c, kind))
for (g, n), v in BALANCE.items():
    D.node_groups[g + "_Controls"].nodes[n].outputs[0].default_value = v
print("BAL cards", [(o.name, round(o.location.y, 2)) for o in col.objects], "set", BALANCE)
sc.render.filepath = "//../renders/preview/phase08/frame_"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "blender/phase08-world-balance.blend"), check_existing=False)
print("SAVED")
