"""The 9 px river above the right fall: slow flecks drifting towards the lip. Outline and thickness stay as painted."""
from config import RIVER, W
from nodes import D, T, plate_parts, prune
from waterfall_materials import local_uv


def build(info):
    me = D.objects["PLATE_river_strip"].data
    m = me.materials[0].copy()
    m.name = "WATER_river_strip"
    me.materials[0] = m
    paint, uv, em = plate_parts(m)
    t = T(m.node_tree, 2600 * 3)
    x0, y0, x1, y1 = info["river_strip"]["box"]
    lv = local_uv(t, uv, (x0, y0, x1, y1))
    p = "assets/water/%s_river_strip.png"
    across, age, move, _, _ = t.tex(p % "coords", lv, exact=True)
    now, ctl = t.group("WATER_Clock")["T"], t.group("WATER_Controls")
    r = lambda u, k, dv: t.tex(p % "stream", t.xyz(u, t.sub(t.add(t.mul(age, k), dv), now)), repeat=True)
    wander = t.mul(t.sub(r(across, .7, .4)[3], .5), 8)
    u = t.add(across, t.mul(wander, RIVER["sway"] / (x1 - x0)))
    a, b = r(u, 1.0, 0), r(u, 1.5, .37)
    ripple = t.add(t.mul(t.sub(a[0], .5), 8 * .65), t.mul(t.sub(b[1], .5), 8 * .6))
    fx, fy, fs, _, _ = t.tex(p % "flow", lv)
    lead = t.xyz(t.mul(t.sub(fx, .5), 2.2 / (x1 - x0)), t.mul(t.sub(fy, .5), -.8 / (y1 - y0)))     # follow the mapped direction, under 1 px
    still = t.v("ADD", lv, t.v("SCALE", lead, scale=ripple))
    base = t.lerp(paint.outputs["Color"], t.tex(p % "base", still, color=True)[4], .28)
    slope = t.xyz(t.mul(ripple, .06), 0, t.mul(ripple, .10))
    lit = t.group("WATER_FallLight", Slope=slope, Rough=.25)
    gain = t.mul(t.m("EXPONENT", t.sub(t.mul(ripple, RIVER["gain"]), RIVER["gain"] ** 2 / 2)), t.add(1, t.mul(t.sub(lit["Ratio"], 1), .4)))
    col = t.v("ADD", t.v("SCALE", base, scale=gain), t.v("SCALE", (.85, .95, 1), scale=t.mul(a[2], RIVER["glint"])))
    t.L.new(t.lerp(paint.outputs["Color"], col, t.mul(move, t.mul(ctl["Master"], ctl["River"]))), em.inputs["Color"])
    prune(m.node_tree)
