"""Foam. Whitewater is part of each fall and falls with it; the cascade's foot has its own spreading foam."""
from nodes import card, group, overlay_material


def build_groups():
    # body: how thick the water is here (plumes). Foam appears where clumps form, more and more as the water breaks up.
    t, i, done = group("WATER_Whitewater", ["Clumps:f", "Body:f", "Down:f", "Amount:f"], ["Foam:f"])
    grow = t.add(.35, t.mul(.65, t.step(i["Down"], .05, .6)))
    f = t.mul(t.mul(i["Clumps"], grow), t.add(.7, t.mul(i["Body"], .3)))
    done(Foam=t.m("MINIMUM", t.m("MAXIMUM", t.mul(f, i["Amount"]), 0), .8))


def build_foot(info, cam, col):
    box = info["pool"]["foot_box"]

    def mat(t):
        uv = t.new("ShaderNodeUVMap").outputs[0]
        th, r, w, _, _ = t.tex("assets/water/foot_coords.png", uv, exact=True)
        T = t.group("WATER_Clock")["T"]
        slow = t.m("POWER", r, .75)                                          # water slows as it spreads
        wob = t.tex("assets/water/foot_foam.png", t.xyz(th, t.sub(t.mul(slow, .30), T)), repeat=True)[1]
        th2 = t.add(th, t.mul(t.sub(wob, .5), .10))
        a = t.tex("assets/water/foot_foam.png", t.xyz(th2, t.sub(t.mul(slow, .62), t.mul(T, 2))), repeat=True)[0]
        b = t.tex("assets/water/foot_foam.png", t.xyz(t.add(th2, .37), t.sub(t.mul(slow, .95), t.mul(T, 3))), repeat=True)[0]
        f = t.mul(t.add(t.mul(a, .6), t.mul(b, .5)), w)
        c = t.group("WATER_Controls")
        return (.20, .27, .33, 1), t.m("MINIMUM", t.mul(t.mul(f, .62), t.mul(c["Master"], c["Foot Foam"])), .7)
    o = card("FOAM_cascade_foot", box, 10.47, cam, col)
    o.data.materials.append(overlay_material("WATER_foot_foam", mat))
