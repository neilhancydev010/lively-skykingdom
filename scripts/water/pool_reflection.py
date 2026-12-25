"""The calm pool: the painted reflection, moved by one ripple field that also drives its light and the sun flecks."""
import math

from config import H, W
from nodes import D, T, group, plate_parts, prune
from waterfall_materials import local_uv


def build_groups(info):
    q = info["pool"]
    t, i, done = group("WATER_Ripples", ["Pool UV:v", "T:f"], ["Slope X:f", "Slope Y:f", "Fine:f"])
    sx = sy = fine = 0.0
    for n in q["waves"]:
        r, g, b, a, _ = t.tex(f"assets/water/waves_{n:02d}.png", i["Pool UV"])
        ph = t.mul(i["T"], 2 * math.pi * n)
        c, s = t.m("COSINE", ph), t.m("SINE", ph)
        k = 2 * q["range"]
        sx = t.add(sx, t.add(t.mul(t.mul(t.sub(r, .5), c), k), t.mul(t.mul(t.sub(g, .5), s), k)))
        y = t.add(t.mul(t.mul(t.sub(b, .5), c), k), t.mul(t.mul(t.sub(a, .5), s), k))
        sy = t.add(sy, y)
        if n >= 9:
            fine = t.add(fine, y)
    done(Slope_X=sx, Slope_Y=sy, Fine=fine)

    # Fresnel light on the rippled surface against the same on still water, eased so it cannot clip
    t, i, done = group("WATER_PoolLight", ["Slope X:f", "Slope Y:f"], ["Gain:f"])
    nr = t.v("NORMALIZE", t.xyz(t.mul(i["Slope X"], .020), t.mul(i["Slope Y"], -.016), 1))
    a, b = t.seen((0, 0, 0, 1), .16, nr, 1.333), t.seen((0, 0, 0, 1), .16, (0, 0, 1), 1.333)
    d = t.div(t.sub(a, b), t.add(t.add(a, b), .001))
    # more sky in slopes that lean away from us, more dark water in slopes that lean towards us
    lean = t.m("TANH", t.mul(i["Slope Y"], .30))
    done(Gain=t.add(1, t.add(t.mul(d, .10), t.mul(lean, .075))))


def build(info):
    me = D.objects["PLATE_pool"].data
    m = me.materials[0].copy()
    m.name = "WATER_pool"
    me.materials[0] = m
    paint, uv, em = plate_parts(m)
    t = T(m.node_tree, 2600 * 3)
    pv = local_uv(t, uv, info["pool"]["box"])
    now, ctl = t.group("WATER_Clock")["T"], t.group("WATER_Controls")
    r = t.group("WATER_Ripples", Pool_UV=pv, T=now)
    on = t.mul(ctl["Master"], ctl["Pool Ripples"])
    sx, sy = t.mul(r["Slope X"], on), t.mul(r["Slope Y"], on)
    look = t.v("ADD", uv, t.xyz(t.div(sx, W), t.div(sy, H)))
    c = t.new("ShaderNodeTexImage", extension="EXTEND")
    c.image = paint.image
    t.L.new(look, c.inputs[0])
    sun, bright, calm, _, _ = t.tex("assets/water/pool_light.png", pv)
    light = t.group("WATER_PoolLight", Slope_X=sx, Slope_Y=sy)["Gain"]
    lk = t.mul(t.mul(ctl["Master"], ctl["Pool Light"]), calm)
    col = t.v("SCALE", c.outputs["Color"], scale=t.add(1, t.mul(t.sub(light, 1), lk)))
    # the cascade's own reflection moves with the cascade, mirrored
    cu, cage, cm, _, _ = t.tex("assets/water/pool_cascade.png", pv, exact=True)
    f = t.tex("assets/water/stream_cascade.png", t.xyz(t.add(cu, t.mul(sx, .03)), t.sub(t.mul(cage, .144), now)), repeat=True)
    col = t.v("SCALE", col, scale=t.add(1, t.mul(t.mul(t.add(t.sub(f[0], .5), t.sub(f[1], .5)), 1.5), t.mul(cm, t.mul(ctl["Master"], ctl["Cascade"])))))
    # the sun's track breaks into short flecks where fine ripples tilt the right way
    fl = t.step(t.add(r["Fine"], t.mul(r["Slope X"], .5)), .55, 2.3)
    fl = t.mul(t.mul(fl, sun), t.mul(ctl["Master"], ctl["Sun Flecks"]))
    col = t.v("ADD", col, t.v("SCALE", (.36, .235, .10), scale=fl))
    t.L.new(col, em.inputs["Color"])
    prune(m.node_tree)

    # hidden pool surface: cut to the visible pool, so it no longer covers the lowest edge of the shoreline rocks
    pm = D.materials["PROXY_pool"]
    n = next(n for n in pm.node_tree.nodes if n.type == "TEX_IMAGE")
    from nodes import image
    n.image = image("assets/masks/region_pool.png")
    cut = next(n for n in pm.node_tree.nodes if n.type == "MATH" and n.operation == "GREATER_THAN")
    pm.node_tree.links.new(n.outputs["Color"], cut.inputs[0])
