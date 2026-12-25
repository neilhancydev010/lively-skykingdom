"""Haze and fog as soft sheets standing between the painted layers at their true distances, so nearer things stay clear of them.
Opacity = painted place x drifting billows. Colour comes from the painted air at that spot. Beer-Lambert: opacity = 1 - exp(-density)."""
from atm_config import H, SHEETS, W
from atm_nodes import pixel
from nodes import card, overlay_material


def build(cam, col, kinds, warm=None):
    made = []
    for name, c in SHEETS.items():
        if c["kind"] not in kinds:
            continue

        def mat(t, c=c):
            uv = t.new("ShaderNodeUVMap").outputs[0]
            place = t.tex(f"assets/atmosphere/fog_{c['mask']}.png", uv)[c["channel"]]
            ctl = t.group("ATM_Controls")
            b = t.group("ATM_Billow", Pixel=pixel(t, uv), Drift=(c["drift"], -.12 * c["drift"], 0), Cell=(*c["cell"], 1), Seed=c["seed"])["Fac"]
            dens = t.mul(t.mul(place, t.step(b, *c["soft"])), t.mul(c["alpha"], t.mul(ctl["Master"], ctl[c["kind"]])))
            air = t.tex("assets/atmosphere/air.png", uv, color=True)[4]
            if warm:
                air = warm(t, uv, air, b)
            return air, t.sub(1, t.m("EXPONENT", t.mul(dens, -1.15)))
        o = card("ATM_" + name, (0, 0, W, H), c["d"], cam, col)
        o.data.materials.append(overlay_material("ATM_" + name, mat))
        made.append(name)
    return made
