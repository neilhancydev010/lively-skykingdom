"""Soft shade of passing clouds on the land: broad, slow, a few percent, no mean, so exposure stays. The sun itself never changes.
The pattern lies on the ground: flattened by distance, and stretched away from the sun."""
import bpy

from atm_config import SHADE
from atm_nodes import coord, pixel
from nodes import T, group


def build():
    t, i, done = group("ATM_CloudShade", ["Color:v", "Coord:v", "Amount:f"], ["Color:v"])
    c = t.group("ATM_Controls")
    q = t.sep(pixel(t, i["Coord"]))
    lean = t.xyz(t.sub(q[0], t.mul(.35, q[1])), q[1])
    f = t.group("ATM_Billow", Pixel=lean, Drift=(85, 4, 0), Cell=(330, 105, 1), Seed=61.0)["Fac"]
    s = t.mul(t.sub(t.step(f, .34, .66), .5), t.mul(2, t.mul(i["Amount"], t.mul(c["Master"], c["Cloud Shade"]))))
    # shade is a little cooler than sun: blue sky still fills it
    done(Color=t.v("MULTIPLY", i["Color"], t.xyz(t.add(1, s), t.add(1, t.mul(.97, s)), t.add(1, t.mul(.88, s)))))


def attach():
    for n, a in SHADE.items():
        nt = bpy.data.objects["PLATE_" + n].data.materials[0].node_tree
        s = next(x for x in nt.nodes if x.type == "EMISSION").inputs["Color"]
        t = T(nt, 7800)
        nt.links.new(t.group("ATM_CloudShade", Color=s.links[0].from_socket, Coord=coord(t, nt), Amount=a)["Color"], s)
    return list(SHADE)
