"""Spray and mist with Geometry Nodes. Position is a direct function of the frame: no simulation, no cache, exact loop.

Emitters are flat patches where water really lands or breaks. Points are Poisson-disk spaced with a fixed seed. Every droplet lives a
whole number of times per loop, starts at a random moment, and is invisible at birth and death, so nothing pops.
"""
import math

import bpy

from config import H, W
from nodes import D, overlay_material

# box: picture rectangle where drops are born. rise, side: px over a life. drop: gravity, px. size: radius px. lives: per loop.
EMIT = {
    "SPRAY_cascade":     dict(kind="Spray", box=(462, 694, 490, 703), d=10.46, n=60, lives=(6, 9), side=13, wind=2, rise=17, drop=20, size=(.55, 1.1), alpha=.20, color=(.22, .32, .40), seed=3),
    "SPRAY_cascade_lip": dict(kind="Spray", box=(464, 626, 474, 634), d=10.462, n=9, lives=(5, 8), side=5, wind=3, rise=3, drop=26, size=(.6, .9), alpha=.18, color=(.30, .38, .45), seed=5),
    "SPRAY_right":       dict(kind="Spray", box=(1283, 520, 1378, 690), d=390.0, n=110, lives=(2, 4), side=7, wind=4, rise=0, drop=60, size=(.7, 1.3), alpha=.10, color=(.55, .60, .68), seed=7),
    "SPRAY_centre":      dict(kind="Spray", box=(878, 480, 903, 585), d=390.1, n=34, lives=(2, 4), side=3, wind=2, rise=0, drop=30, size=(.65, .95), alpha=.09, color=(.66, .69, .74), seed=9),
    "SPRAY_broken":      dict(kind="Spray", box=(830, 528, 848, 570), d=390.2, n=16, lives=(2, 3), side=4, wind=2, rise=0, drop=22, size=(.6, .9), alpha=.08, color=(.55, .55, .56), seed=13),
    "MIST_right":        dict(kind="Mist", box=(1276, 672, 1386, 702), d=389.0, n=46, lives=(1, 2), side=16, wind=16, rise=38, drop=0, size=(11, 25), alpha=.085, color=(.60, .60, .66), seed=17),
    "MIST_centre":       dict(kind="Mist", box=(874, 575, 902, 594), d=389.1, n=18, lives=(1, 2), side=7, wind=8, rise=20, drop=0, size=(6, 12), alpha=.075, color=(.62, .61, .66), seed=19),
    "MIST_left":         dict(kind="Mist", box=(716, 505, 772, 528), d=389.2, n=16, lives=(1, 1), side=8, wind=8, rise=13, drop=0, size=(8, 15), alpha=.05, color=(.70, .67, .66), seed=23),
    "MIST_cascade":      dict(kind="Mist", box=(462, 693, 490, 700), d=10.465, n=16, lives=(1, 2), side=6, wind=5, rise=13, drop=0, size=(4, 8), alpha=.055, color=(.16, .22, .27), seed=29),
}


def spray_group():
    g = D.node_groups.new("WATER_Particles", "GeometryNodeTree")
    I = g.interface
    I.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    for n, k in (("Count Factor", "Float"), ("Spacing", "Float"), ("Density", "Float"), ("Seed", "Int"), ("Lives Min", "Int"), ("Lives Max", "Int"),
                 ("Side", "Float"), ("Wind", "Float"), ("Rise", "Float"), ("Drop", "Float"), ("Size Min", "Float"), ("Size Max", "Float"), ("Streak", "Float")):
        I.new_socket(n, in_out="INPUT", socket_type="NodeSocket" + k)
    I.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = g.nodes, g.links
    i, o = N.new("NodeGroupInput"), N.new("NodeGroupOutput")

    def put(v, s):
        if isinstance(v, bpy.types.NodeSocket):
            L.new(v, s)
        else:
            s.default_value = v

    def m(op, a, b=0.0):
        n = N.new("ShaderNodeMath")
        n.operation = op
        put(a, n.inputs[0])
        put(b, n.inputs[1])
        return n.outputs[0]

    def rnd(k, lo, hi, integer=False):
        n = N.new("FunctionNodeRandomValue")
        n.data_type = "INT" if integer else "FLOAT"
        act = [s for s in n.inputs if s.enabled]
        put(lo, next(s for s in act if s.name == "Min"))
        put(hi, next(s for s in act if s.name == "Max"))
        put(m("ADD", i.outputs["Seed"], float(k)), next(s for s in act if s.name == "Seed"))
        return next(s for s in n.outputs if s.enabled)
    dp = N.new("GeometryNodeDistributePointsOnFaces")
    dp.distribute_method = "POISSON"
    L.new(i.outputs[0], dp.inputs["Mesh"])
    put(i.outputs["Spacing"], dp.inputs["Distance Min"])
    put(i.outputs["Density"], dp.inputs["Density Max"])
    put(i.outputs["Count Factor"], dp.inputs["Density Factor"])
    L.new(i.outputs["Seed"], dp.inputs["Seed"])
    fr = N.new("GeometryNodeInputSceneTime").outputs["Frame"]
    now = m("DIVIDE", m("SUBTRACT", fr, 1.0), 150.0)
    lives = rnd(1, i.outputs["Lives Min"], i.outputs["Lives Max"], True)
    life = m("FRACT", m("ADD", m("MULTIPLY", now, lives), rnd(2, 0.0, 1.0)))
    out = m("SUBTRACT", 1.0, m("POWER", m("SUBTRACT", 1.0, life), 1.6))         # quick start, then air drag
    side = m("MULTIPLY", rnd(3, -1.0, 1.0), i.outputs["Side"])
    curl = m("MULTIPLY", m("SINE", m("MULTIPLY", m("ADD", life, rnd(4, 0.0, 1.0)), 2 * math.pi)), m("MULTIPLY", i.outputs["Side"], .12))
    x = m("ADD", m("ADD", m("MULTIPLY", side, out), m("MULTIPLY", i.outputs["Wind"], life)), m("MULTIPLY", curl, life))
    up = m("MULTIPLY", m("MULTIPLY", rnd(5, .35, 1.0), i.outputs["Rise"]), out)
    z = m("SUBTRACT", up, m("MULTIPLY", i.outputs["Drop"], m("MULTIPLY", life, life)))
    c = N.new("ShaderNodeCombineXYZ")
    L.new(x, c.inputs[0])
    L.new(z, c.inputs[2])
    sp = N.new("GeometryNodeSetPosition")
    L.new(dp.outputs["Points"], sp.inputs["Geometry"])
    L.new(c.outputs[0], sp.inputs["Offset"])
    # visibility: 0 at birth and death
    fade = m("MULTIPLY", m("SMOOTH_MIN", m("MULTIPLY", life, 5.0), 1.0), m("POWER", m("SUBTRACT", 1.0, life), 1.2))
    geo = sp.outputs[0]
    for nm, v in (("drop_alpha", m("MULTIPLY", fade, rnd(6, .35, 1.0))), ("drop_seed", rnd(7, 0.0, 1.0)), ("drop_life", life)):
        st = N.new("GeometryNodeStoreNamedAttribute")
        st.data_type, st.domain = "FLOAT", "POINT"
        st.inputs["Name"].default_value = nm
        L.new(geo, st.inputs["Geometry"])
        L.new(v, next(s for s in st.inputs if s.name == "Value" and s.enabled))
        geo = st.outputs[0]
    gr = N.new("GeometryNodeMeshGrid")
    for k, v in (("Size X", 2.0), ("Size Y", 2.0), ("Vertices X", 2), ("Vertices Y", 2)):
        gr.inputs[k].default_value = v
    uvs = N.new("GeometryNodeStoreNamedAttribute")
    uvs.data_type, uvs.domain = "FLOAT_VECTOR", "POINT"
    uvs.inputs["Name"].default_value = "drop_uv"
    L.new(gr.outputs["Mesh"], uvs.inputs["Geometry"])
    L.new(N.new("GeometryNodeInputPosition").outputs[0], next(s for s in uvs.inputs if s.name == "Value" and s.enabled))
    ins = N.new("GeometryNodeInstanceOnPoints")
    L.new(geo, ins.inputs["Points"])
    L.new(uvs.outputs[0], ins.inputs["Instance"])
    ins.inputs["Rotation"].default_value = (math.pi / 2, 0, 0)                  # face the fixed camera
    size = m("MULTIPLY", rnd(8, i.outputs["Size Min"], i.outputs["Size Max"]), m("ADD", .8, m("MULTIPLY", life, .5)))
    st = N.new("ShaderNodeCombineXYZ")
    L.new(size, st.inputs[0])
    L.new(m("MULTIPLY", size, m("ADD", 1.0, m("MULTIPLY", life, i.outputs["Streak"]))), st.inputs[1])
    st.inputs[2].default_value = 1
    L.new(st.outputs[0], ins.inputs["Scale"])
    rl = N.new("GeometryNodeRealizeInstances")
    L.new(ins.outputs[0], rl.inputs[0])
    sm = N.new("GeometryNodeSetMaterial")
    L.new(rl.outputs[0], sm.inputs["Geometry"])
    L.new(sm.outputs[0], o.inputs[0])
    return g, sm


def build(cam, cols):
    F = cam.data.lens / 36 * W
    HOR = cam.data.shift_y * W + H / 2
    for name, e in EMIT.items():
        g, sm = spray_group()                        # one group per emitter: each has its own material
        g.name = "WATER_" + name
        x0, y0, x1, y1 = e["box"]
        k = e["d"] / F                                # metres per picture pixel at this distance
        me = D.meshes.new(name)
        P = [((x - W / 2) * k, 0, (HOR - y) * k) for x, y in ((x0, y1), (x1, y1), (x1, y0), (x0, y0))]
        me.from_pydata(P, [], [(0, 1, 2, 3)])
        o = D.objects.new(name, me)
        o.location = (cam.location.x, e["d"], cam.location.z)
        o.visible_shadow = False
        cols[e["kind"]].objects.link(o)
        area = (x1 - x0) * (y1 - y0) * k * k

        def mat(t, e=e):
            a = lambda n: t.new("ShaderNodeAttribute", attribute_name=n)
            uv = a("drop_uv").outputs["Vector"]
            r = t.v("LENGTH", uv)
            soft = t.m("MAXIMUM", t.sub(1, t.mul(r, r)), 0)
            soft = t.mul(soft, soft)
            if e["kind"] == "Mist":                   # billows, not discs: turbulence that changes slowly as the puff ages
                n = t.new("ShaderNodeTexNoise", noise_dimensions="3D")
                p = t.v("ADD", t.v("SCALE", uv, scale=1.3), t.xyz(t.mul(a("drop_seed").outputs["Fac"], 40), t.mul(a("drop_life").outputs["Fac"], .5), 0))
                t.put(p, n.inputs["Vector"])
                n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1, 2
                soft = t.mul(soft, t.step(n.outputs[0], .30, .72))
            c = t.group("WATER_Controls")
            al = t.mul(t.mul(soft, a("drop_alpha").outputs["Fac"]), t.mul(e["alpha"] * (1.6 if e["kind"] == "Mist" else 1.5), t.mul(c["Master"], c[e["kind"]])))
            return (*e["color"], 1), al
        sm.inputs["Material"].default_value = overlay_material("WATER_" + name, mat)
        mod = o.modifiers.new("Particles", "NODES")
        mod.node_group = g
        gap = .55 * math.sqrt(area / e["n"])          # Poisson-disk spacing
        val = {"Count Factor": 1.0, "Spacing": gap, "Density": 3.2 * e["n"] / area, "Seed": e["seed"], "Lives Min": e["lives"][0], "Lives Max": e["lives"][1],
               "Side": e["side"] * k, "Wind": e["wind"] * k, "Rise": e["rise"] * k, "Drop": e["drop"] * k, "Streak": 0.0 if e["kind"] == "Mist" else 2.6, "Size Min": e["size"][0] * k * 1.35, "Size Max": e["size"][1] * k * 1.35}
        for it in g.interface.items_tree:
            if it.item_type == "SOCKET" and it.in_out == "INPUT" and it.name in val:
                getattr(mod.properties.inputs, it.identifier).value = val[it.name]
        o.update_tag()
        dg = bpy.context.evaluated_depsgraph_get()
        print("PARTICLES", name, len(o.evaluated_get(dg).data.polygons), "of", e["n"], "wanted")
