"""Caustics: sunlight thrown by the ripples on to wet, sunlit rock at the waterline. Light only, no more than about 8%."""
import math

from nodes import card, overlay_material
from config import H, W


def build(info, cam, col):
    x0, y0, x1, y1 = info["pool"]["box"]

    def mat(t):
        uv = t.new("ShaderNodeUVMap").outputs[0]
        now, ctl = t.group("WATER_Clock")["T"], t.group("WATER_Controls")
        tot = 0.0
        for k, (na, nb) in enumerate(((6, 9), (11, 13))):
            q = t.tex(f"assets/water/focus_{k}.png", uv)
            for n, re, im in ((na, q[0], q[1]), (nb, q[2], q[3])):
                ph = t.mul(now, 2 * math.pi * n)
                tot = t.add(tot, t.add(t.mul(t.sub(re, .5), t.m("COSINE", ph)), t.mul(t.sub(im, .5), t.m("SINE", ph))))
        tot = t.mul(tot, 8 / 2.0)                                             # deviation about 1
        # brightness of focused light is 1 / (1 - bend): thin bright lines, wide dim gaps
        focus = t.div(1, t.m("MAXIMUM", t.sub(1.25, t.mul(tot, .55)), .28))
        focus = t.m("MAXIMUM", t.sub(focus, .85), 0)
        full = t.v("ADD", t.v("MULTIPLY", uv, ((x1 - x0) / W, (y1 - y0) / H, 1)), (x0 / W, 1 - y1 / H, 0))
        paint = t.tex("assets/source/source.png", full, color=True)[4]
        w = t.tex("assets/water/caustic_where.png", uv)[0]
        k = t.mul(t.mul(focus, w), t.mul(t.mul(ctl["Master"], ctl["Caustics"]), .14))
        return t.v("MULTIPLY", paint, (1.0, .90, .72)), t.m("MINIMUM", k, .2)
    o = card("CAUSTICS_waterline", (x0, y0, x1, y1), 8.0, cam, col)
    o.data.materials.append(overlay_material("WATER_caustics", mat, additive=True))
