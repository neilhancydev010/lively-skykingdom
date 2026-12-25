"""A few specks of pollen in the sunlit air under the tree. Same loop-exact particle system as the Phase 4 spray: position is a direct
function of the frame, each speck lives once per loop and is unseen at birth and death."""
import math

import bpy

from atm_config import H, MOTES as E, W
from nodes import overlay_material


def build(cam, col):
    from water_particles import spray_group
    F, HOR = cam.data.lens / 36 * W, cam.data.shift_y * W + H / 2
    g, sm = spray_group()
    g.name = "ATM_Motes"
    x0, y0, x1, y1 = E["box"]
    k = E["d"] / F
    me = bpy.data.meshes.new("ATM_Motes")
    me.from_pydata([((x - W / 2) * k, 0, (HOR - y) * k) for x, y in ((x0, y1), (x1, y1), (x1, y0), (x0, y0))], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new("ATM_Motes", me)
    o.location, o.visible_shadow = (cam.location.x, E["d"], cam.location.z), False
    col.objects.link(o)

    def mat(t):
        a = lambda n: t.new("ShaderNodeAttribute", attribute_name=n).outputs
        r = t.v("LENGTH", a("drop_uv")["Vector"])
        s = t.m("MAXIMUM", t.sub(1, t.mul(r, r)), 0)
        c = t.group("ATM_Controls")
        return (*E["color"], 1), t.mul(t.mul(t.mul(s, s), a("drop_alpha")["Fac"]), t.mul(E["alpha"], t.mul(c["Master"], c["Motes"])))
    sm.inputs["Material"].default_value = overlay_material("ATM_Motes", mat, additive=True)
    mod = o.modifiers.new("Particles", "NODES")
    mod.node_group = g
    area = (x1 - x0) * (y1 - y0) * k * k
    val = {"Count Factor": 1.0, "Spacing": .6 * math.sqrt(area / E["n"]), "Density": 3.0 * E["n"] / area, "Seed": E["seed"], "Lives Min": E["lives"][0], "Lives Max": E["lives"][1], "Side": E["side"] * k,
           "Wind": E["wind"] * k, "Rise": E["rise"] * k, "Drop": E["drop"] * k, "Streak": 0.0, "Size Min": E["size"][0] * k * 1.35, "Size Max": E["size"][1] * k * 1.35}
    for it in g.interface.items_tree:
        if it.item_type == "SOCKET" and it.in_out == "INPUT" and it.name in val:
            getattr(mod.properties.inputs, it.identifier).value = val[it.name]
    o.update_tag()
    return len(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons)
