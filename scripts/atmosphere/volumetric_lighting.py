"""Sunrays under the tree. The light was measured in a real EEVEE volume behind the moving leaves (air_render.py) and is stored as a
constant and four whole cycles (atmosphere_maps.py). Here it is added in front of the tree, thinned and thickened by drifting air."""
import math

from atm_config import H, RAYS, W
from atm_nodes import pixel
from nodes import card, overlay_material


def build(cam, col):
    def mat(t):
        uv = t.new("ShaderNodeUVMap").outputs[0]
        base = t.mul(t.tex("assets/atmosphere/rays_0.png", uv, exact=True)[0], 2)
        ch = [x for m in "abc" for x in t.tex(f"assets/atmosphere/rays_{m}.png", uv, exact=True)[:3]][:8]
        ph = t.mul(t.group("WATER_Clock")["T"], 2 * math.pi)
        tot = 0
        for k in range(4):
            for j, f in ((k, "COSINE"), (k + 4, "SINE")):
                tot = t.add(tot, t.mul(t.sub(ch[j], .5), t.m(f, t.mul(ph, k + 1))))
        light = t.m("MAXIMUM", t.add(base, t.mul(tot, .5)), 0)
        air = t.group("ATM_Billow", Pixel=pixel(t, uv), Drift=(110, 12, 0), Cell=(210, 160, 1), Seed=71.0)["Fac"]
        ctl = t.group("ATM_Controls")
        s = t.mul(t.mul(light, t.add(1, t.mul(t.sub(air, .5), .35))), t.mul(RAYS["strength"], t.mul(ctl["Master"], ctl["Rays"])))
        return (1.0, .74, .45, 1), s
    o = card("ATM_Sunrays", (0, 0, W, H), RAYS["d"], cam, col)
    o.data.materials.append(overlay_material("ATM_Sunrays", mat, additive=True))
    return "Sunrays"
