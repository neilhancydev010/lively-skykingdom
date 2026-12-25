"""The faint living light of the shaded flowers, lower left. Petals give off a little of their own colour, turned slightly blue,
and a soft fall-off of it touches the leaves around them. It is steady: only the wind moves it. Replaces the Phase 3 petal lift."""
from nodes import group

PETAL, HALO = .019, .020


def build_nodes():
    t, i, done = group("VEG_Glow", ["Coord:v", "Paint:v", "Strength:f"], ["Light:v"])
    m = t.tex("assets/vegetation/far_and_glow.png", i["Coord"])
    lum = t.lum(i["Paint"])
    petal = t.v("SCALE", t.v("ADD", t.v("MULTIPLY", i["Paint"], (.75, .95, 1.25)), (.0, .01, .03)), scale=t.mul(m[1], PETAL * 1.5))
    # leaves near a petal catch its light in their own colour; darker places show it more, as at dusk
    near = t.v("MULTIPLY", t.v("ADD", i["Paint"], (.01, .02, .03)), (.55, .85, 1.25))
    halo = t.v("SCALE", near, scale=t.mul(t.mul(m[2], HALO), t.sub(1, t.m("MINIMUM", lum, .9))))
    done(Light=t.v("SCALE", t.v("ADD", petal, halo), scale=i["Strength"]))
