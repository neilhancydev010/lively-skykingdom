"""Phase 7.5, step 2. blender -b --factory-startup --python-exit-code 1 -P scripts/wildlife/build_ecology_scene.py
Opens blender/phase07-atmosphere.blend (never changed), repairs the pool edge, adds the animals, writes blender/phase07-5-living-ecology.blend.
Each group of animals is one card at its own distance. The painted layers are drawn far to near, so castle, shrub, leaves, haze, fog and rays
cover the animals as they cover anything else at that distance."""
import json
import pathlib
import sys

import bpy

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/wildlife"), str(ROOT / "scripts/water")]
bpy.ops.wm.open_mainfile(filepath=str(ROOT / "blender/phase07-atmosphere.blend"))
from life_config import BIRDS, CONTROLS, FLIES
from life_config import H, W
from nodes import T, card, group

D, sc = bpy.data, bpy.context.scene
sc.frame_set(1)
cam = sc.camera

# ------------------------------------------------------------------ pool: ripple movement eased to rest under the soft edge of the flowers
nt = D.materials["WATER_pool"].node_tree
ctl = next(n for n in nt.nodes if n.type == "GROUP" and n.node_tree.name == "WATER_Controls")
on = ctl.outputs["Pool Ripples"].links[0].to_node                       # Master x Pool Ripples: scales the ripple shift and the light that follows it
waves = next(n for g in [next(n for n in nt.nodes if n.type == "GROUP" and n.node_tree.name == "WATER_Ripples")] for n in [g.inputs["Pool UV"].links[0]])
uses = [l.to_socket for l in on.outputs[0].links]
t = T(nt, 2600 * 9)
hold = t.tex("assets/pool_repair/pool_hold.png", waves.from_socket)[0]
k = t.mul(on.outputs[0], hold)
for s in uses:
    nt.links.new(k, s)
print("ECO pool hold drives", len(uses), "inputs")

# ------------------------------------------------------------------ animals
g = D.node_groups.new("LIFE_Controls", "ShaderNodeTree")
o = g.nodes.new("NodeGroupOutput")
for i, n in enumerate(CONTROLS):
    g.interface.new_socket(n, in_out="OUTPUT", socket_type="NodeSocketFloat")
    v = g.nodes.new("ShaderNodeValue")
    v.name = v.label = n
    v.outputs[0].default_value = 1.0
    g.links.new(v.outputs[0], o.inputs[i])
col = D.collections.new("WILDLIFE_SYSTEM")
sc.collection.children.link(col)
boxes = json.load(open(ROOT / "assets/wildlife/boxes.json"))


def material(name, box, c, kind):
    m = D.materials.new("LIFE_" + name)
    m.use_nodes = True
    m.surface_render_method, m.use_transparent_shadow = "BLENDED", False
    nt = m.node_tree
    nt.nodes.clear()
    t = T(nt)
    uv = t.new("ShaderNodeUVMap", uv_map="UVMap").outputs[0]
    s = t.new("ShaderNodeTexImage", extension="CLIP", interpolation="Closest")       # card and picture share one pixel grid: read back untouched
    im = D.images.load(f"//../assets/wildlife/seq/{name}/0001.exr")
    im.name, im.source, im.alpha_mode = "LIFE_" + name, "SEQUENCE", "CHANNEL_PACKED"
    im.colorspace_settings.name = "Linear Rec.709"
    s.image = im
    u = s.image_user
    u.frame_duration, u.frame_start, u.frame_offset, u.use_cyclic, u.use_auto_refresh = 150, 1, 0, True, True
    t.put(uv, s.inputs[0])
    x0, y0, x1, y1 = box
    p = t.sep(uv)
    at = t.xyz(t.add(x0 / W, t.mul(p[0], (x1 - x0) / W)), t.add(1 - y1 / H, t.mul(p[1], (y1 - y0) / H)))
    q = t.group("LIFE_Controls")
    vis = t.mul(q["Master"], q[kind])
    a = s.outputs["Alpha"]
    n = t.new("ShaderNodeTexImage", extension="EXTEND")                              # colour of the painted air, from Phase 7
    n.image = D.images.load("//../assets/atmosphere/air.png", check_existing=True)
    n.image.colorspace_settings.name = "sRGB"
    t.put(at, n.inputs[0])
    light = t.v("ADD", t.v("SCALE", s.outputs["Color"], scale=c["clear"]), t.v("SCALE", n.outputs["Color"], scale=t.mul(a, 1 - c["clear"])))
    e, tr, ad, out = t.new("ShaderNodeEmission"), t.new("ShaderNodeBsdfTransparent"), t.new("ShaderNodeAddShader"), t.new("ShaderNodeOutputMaterial")
    t.put(light, e.inputs["Color"])
    t.put(vis, e.inputs["Strength"])
    b = t.sub(1, t.mul(a, vis))
    t.put(t.xyz(b, b, b), tr.inputs["Color"])
    nt.links.new(tr.outputs[0], ad.inputs[0])
    nt.links.new(e.outputs[0], ad.inputs[1])
    nt.links.new(ad.outputs[0], out.inputs[0])
    return m


for S, kind in ((BIRDS, "Birds"), (FLIES, "Butterflies")):
    for name, c in S.items():
        ob = card("LIFE_" + name, boxes[name], c["order"], cam, col)
        ob.data.materials.append(material(name, boxes[name], c, kind))
print("ECO cards", [(o.name, round(o.location.y, 2)) for o in col.objects])
sc.render.filepath = "//../renders/preview/phase07_5/frame_"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "blender/phase07-5-living-ecology.blend"), check_existing=False)
print("SAVED")
