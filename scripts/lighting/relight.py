"""Puts the light maps on the painting. LIGHT_Relight: colour out = colour in x fixed gain x (1 + moving shade). It is the last step before
each plate's emission, so every earlier system (material, wind, leaf light, glow) is left as it was. Water plates are not touched."""
import bpy

from nodes import T, group

WATER = ("PLATE_pool", "PLATE_cascade", "PLATE_fall_", "PLATE_river_strip", "PLATE_lily_pads")
SKY = ("PLATE_sky", "PLATE_cloud_mid", "PLATE_cloud_sea", "PLATE_cloud_front")
NAMES = ("Master", "Moving Shade", "Fixed Light")


def controls():
    g = bpy.data.node_groups.new("LIGHT_Controls", "ShaderNodeTree")
    o = g.nodes.new("NodeGroupOutput")
    for i, n in enumerate(NAMES):
        g.interface.new_socket(n, in_out="OUTPUT", socket_type="NodeSocketFloat")
        v = g.nodes.new("ShaderNodeValue")
        v.name = v.label = n
        v.outputs[0].default_value = 1.0
        v.location = (-250, -110 * i)
        g.links.new(v.outputs[0], o.inputs[i])


def build_group():
    import math
    t, i, done = group("LIGHT_Relight", ["Color:v", "Coord:v"], ["Color:v", "Gain:v"])
    c = t.group("LIGHT_Controls")
    ph = t.mul(t.group("WATER_Clock")["T"], 2 * math.pi)
    ch = [x for m in "abc" for x in t.tex(f"assets/lighting/move_{m}.png", i["Coord"], exact=True)[:3]][:8]
    tot = 0
    for k in range(4):
        w = t.mul(ph, k + 1)
        for j, f in ((k, "COSINE"), (k + 4, "SINE")):
            tot = t.add(tot, t.mul(t.sub(ch[j], .5), t.m(f, w)))
    move = t.add(1, t.mul(t.mul(tot, 1 / 1.5), t.mul(c["Master"], c["Moving Shade"])))
    fx = t.tex("assets/lighting/fixed.png", i["Coord"], exact=True)[4]
    fx = t.v("SCALE", t.v("SUBTRACT", fx, (.5, .5, .5)), scale=t.mul(.25, t.mul(c["Master"], c["Fixed Light"])))
    gain = t.v("SCALE", t.v("ADD", fx, (1, 1, 1)), scale=move)
    done(Color=t.v("MULTIPLY", i["Color"], gain), Gain=gain)


def attach():
    out = []
    for o in bpy.data.objects:
        if not o.name.startswith("PLATE_") or o.name.startswith(WATER) and o.name != "PLATE_pool_rim" or o.name in SKY:
            continue
        m = o.data.materials[0]
        if any(n.type == "GROUP" and n.node_tree.name == "LIGHT_Relight" for n in m.node_tree.nodes):
            continue
        em = next(n for n in m.node_tree.nodes if n.type == "EMISSION")
        # the painting's own unmoved coordinate: light stays with the place, the plant moves through it
        nt = m.node_tree
        at = next(n for n in nt.nodes if n.type == "ATTRIBUTE" and n.attribute_name == "plate_uvz")
        t = T(nt, 5200)
        z = t.sep(at.outputs["Vector"])[2]
        uv = t.v("DIVIDE", at.outputs["Vector"], t.xyz(z, z, z))
        s = em.inputs["Color"]
        g = t.group("LIGHT_Relight", Color=s.links[0].from_socket, Coord=uv)
        nt.links.new(g["Color"], s)
        out.append(o.name[6:])
    return out
