"""Phase 7.75, step 2. blender -b --factory-startup --python-exit-code 1 -P scripts/inhabitants/build_inhabited_scene.py
Opens blender/phase07-5-living-ecology.blend (never changed), adds the people, writes blender/phase07-75-inhabited.blend.
Each group is one card just in front of the land it stands on; falls, fog, clouds, shrub, tree and rays are nearer and cover it."""
import json
import pathlib
import sys

import bpy

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/inhabitants"), str(ROOT / "scripts/water")]
bpy.ops.wm.open_mainfile(filepath=str(ROOT / "blender/phase07-5-living-ecology.blend"))
from nodes import T, card
from people_config import GROUPS, H, W

D, sc = bpy.data, bpy.context.scene
sc.frame_set(1)
g = D.node_groups.new("FOLK_Controls", "ShaderNodeTree")
g.interface.new_socket("Master", in_out="OUTPUT", socket_type="NodeSocketFloat")
v = g.nodes.new("ShaderNodeValue")
v.name = v.label = "Master"
v.outputs[0].default_value = 1.0
g.links.new(v.outputs[0], g.nodes.new("NodeGroupOutput").inputs[0])
col = D.collections.new("INHABITANTS_SYSTEM")
sc.collection.children.link(col)
boxes = json.load(open(ROOT / "assets/inhabitants/boxes.json"))
for name, c in GROUPS.items():
    m = D.materials.new("FOLK_" + name)
    m.use_nodes = True
    m.surface_render_method, m.use_transparent_shadow = "BLENDED", False
    m.node_tree.nodes.clear()
    t = T(m.node_tree)
    x0, y0, x1, y1 = boxes[name]
    uv = t.new("ShaderNodeUVMap", uv_map="UVMap").outputs[0]
    s = t.new("ShaderNodeTexImage", extension="CLIP", interpolation="Closest")          # card and picture share one pixel grid
    im = D.images.load(f"//../assets/inhabitants/seq/{name}/0001.exr")
    im.name, im.source, im.alpha_mode = "FOLK_" + name, "SEQUENCE", "CHANNEL_PACKED"
    im.colorspace_settings.name = "Linear Rec.709"
    s.image = im
    u = s.image_user
    u.frame_duration, u.frame_start, u.frame_offset, u.use_cyclic, u.use_auto_refresh = 150, 1, 0, True, True
    t.put(uv, s.inputs[0])
    p = t.sep(uv)
    n = t.new("ShaderNodeTexImage", extension="EXTEND")                                 # the painted air of Phase 7
    n.image = D.images.load("//../assets/atmosphere/air.png", check_existing=True)
    t.put(t.xyz(t.add(x0 / W, t.mul(p[0], (x1 - x0) / W)), t.add(1 - y1 / H, t.mul(p[1], (y1 - y0) / H))), n.inputs[0])
    vis, a = t.group("FOLK_Controls")["Master"], s.outputs["Alpha"]
    light = t.v("ADD", t.v("SCALE", s.outputs["Color"], scale=c["clear"]), t.v("SCALE", n.outputs["Color"], scale=t.mul(a, 1 - c["clear"])))
    e, tr, ad, out = (t.new("ShaderNode" + k) for k in ("Emission", "BsdfTransparent", "AddShader", "OutputMaterial"))
    t.put(light, e.inputs["Color"])
    t.put(vis, e.inputs["Strength"])
    b = t.sub(1, t.mul(a, vis))
    t.put(t.xyz(b, b, b), tr.inputs["Color"])
    for q, w in ((tr.outputs[0], ad.inputs[0]), (e.outputs[0], ad.inputs[1]), (ad.outputs[0], out.inputs[0])):
        m.node_tree.links.new(q, w)
    card("FOLK_" + name, boxes[name], c["order"], sc.camera, col).data.materials.append(m)
print("FOLK cards", [(o.name, round(o.location.y, 1)) for o in col.objects])
sc.render.filepath = "//../renders/preview/phase07_75/frame_"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "blender/phase07-75-inhabited.blend"), check_existing=False)
print("SAVED")
