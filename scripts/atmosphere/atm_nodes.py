"""Shared nodes: switches, looping turbulence and drifting turbulence."""
import math

import bpy

from atm_config import CONTROLS
from nodes import group


def controls():
    g = bpy.data.node_groups.new("ATM_Controls", "ShaderNodeTree")
    o = g.nodes.new("NodeGroupOutput")
    for i, n in enumerate(CONTROLS):
        g.interface.new_socket(n, in_out="OUTPUT", socket_type="NodeSocketFloat")
        v = g.nodes.new("ShaderNodeValue")
        v.name = v.label = n
        v.outputs[0].default_value = 1.0
        v.location = (-250, -110 * i)
        g.links.new(v.outputs[0], o.inputs[i])


def noise(t, p, seed, radius, detail, color=False):
    """Turbulence 0..1 that changes shape in place and returns exactly: two stored patterns circle in opposite directions once per loop,
    so what the eye follows is the change, not a slide. detail 0-1 reads the smooth picture, 2 or more the finely broken one."""
    a = t.mul(t.group("WATER_Clock")["T"], 2 * math.pi)
    c = t.xyz(t.mul(radius, t.m("COSINE", a)), t.mul(radius, t.m("SINE", a)))
    name = "assets/atmosphere/" + ("billow.png" if detail > 1 else "swirl.png")
    off = lambda u, v: t.xyz(t.mul(seed, u), t.mul(seed, v))
    look = lambda w, o: t.tex(name, t.v("SCALE", t.v("ADD", w, o), scale=1 / 8), repeat=True)
    q = t.sep(p)
    one = look(t.v("ADD", p, c), off(.731, .317))
    two = look(t.v("SUBTRACT", t.xyz(q[1], q[0]), c), off(.533, .871))
    if color:
        return t.v("ADD", (.5, .5, .5), t.v("SCALE", t.v("SUBTRACT", t.v("ADD", one[4], two[4]), (1, 1, 1)), scale=.7))
    return t.add(.5, t.mul(.7, t.sub(t.add(one[0], two[1]), 1)))


def build():
    # Drift: pixel position in, two positions that travel with the wind and take turns; each is unseen when it starts again.
    # The turn differs from place to place, so softness never pulses across a whole cloud at once.
    t, i, done = group("ATM_Drift", ["Pixel:v", "Drift:v", "Seed:f", "Patch:f=300"], ["A:v", "B:v", "Mix:f"])
    n = t.tex("assets/atmosphere/swirl.png", t.v("ADD", t.v("SCALE", i["Pixel"], scale=t.div(1 / 8, i["Patch"])), t.xyz(t.mul(i["Seed"], .137), t.mul(i["Seed"], .211))), repeat=True)
    ph = t.m("FRACT", t.add(t.group("WATER_Clock")["T"], t.mul(n[2], 2.2)))
    pb = t.m("FRACT", t.add(ph, .5))
    go = lambda p: t.v("SUBTRACT", i["Pixel"], t.v("SCALE", i["Drift"], scale=t.sub(p, .5)))
    w = t.m("ABSOLUTE", t.sub(t.mul(ph, 2), 1))                          # weight of B: 1 when A starts again
    w = t.mul(t.mul(w, w), t.sub(3, t.mul(2, w)))
    done(A=go(ph), B=go(pb), Mix=w)

    # Billows: drifting, folding turbulence 0..1
    t, i, done = group("ATM_Billow", ["Pixel:v", "Drift:v", "Cell:v", "Seed:f"], ["Fac:f"])
    d = t.group("ATM_Drift", Pixel=i["Pixel"], Drift=i["Drift"], Seed=i["Seed"], Patch=420.0)
    out = []
    for k in "AB":
        p = t.v("DIVIDE", d[k], i["Cell"])
        fold = t.v("SCALE", t.v("SUBTRACT", noise(t, p, 3.7, .22, 1, True), (.5, .5, .5)), scale=1.1)     # domain warp: curls
        out.append(noise(t, t.v("ADD", p, fold), 9.2, .30, 3))
    done(Fac=t.add(t.mul(out[0], t.sub(1, d["Mix"])), t.mul(out[1], d["Mix"])))


def pixel(t, uv):
    from atm_config import H, W
    q = t.sep(uv)
    return t.xyz(t.mul(q[0], W), t.mul(t.sub(1, q[1]), H))


def coord(t, nt):
    """The painting coordinate of a PLATE object."""
    at = next(n for n in nt.nodes if n.type == "ATTRIBUTE" and n.attribute_name == "plate_uvz")
    z = t.sep(at.outputs["Vector"])[2]
    return t.v("DIVIDE", at.outputs["Vector"], t.xyz(z, z, z))
