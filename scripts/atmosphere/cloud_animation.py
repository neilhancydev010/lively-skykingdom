"""The painted clouds billow with the wind and slowly change shape. No cloud is added and none is redrawn: the painting itself is
moved by a few pixels, colour and edge together. Every part travels round a small ellipse, tops leaning with the wind, and the turn is
handed on from left to right, so a slow swell runs through the cloud and nothing stops and slides back. One sharp copy is read:
cross-fading two shifted copies was tried and measured; over a few pixels it cancels the movement and blurs the cloud.
Each layer has its own size, speed and seed. Planet, sun and blue sky are held."""
import math

import bpy

from atm_config import CLOUDS, H, W
from atm_nodes import coord, noise, pixel
from nodes import T, plate_parts, prune

HOLD = {"sky": 0, "cloud_front": 1, "cloud_sea": 2}          # channel of cloud_move.png


def attach():
    for name, c in CLOUDS.items():
        m = bpy.data.objects["PLATE_" + name].data.materials[0]
        nt = m.node_tree
        paint, _, em = plate_parts(m)
        t = T(nt, 5200)
        uv = coord(t, nt)
        px = pixel(t, uv)
        ctl = t.group("ATM_Controls")
        on = t.mul(ctl["Master"], ctl["Clouds"])
        if name in HOLD:
            on = t.mul(on, t.tex("assets/atmosphere/cloud_move.png", uv)[HOLD[name]])
        q = t.sep(px)
        lag = t.tex("assets/atmosphere/swirl.png", t.v("ADD", t.v("SCALE", px, scale=1 / (8 * c["wave"] * .7)), (c["seed"] * .137, c["seed"] * .211, 0)), repeat=True)
        T_ = t.group("WATER_Clock")["T"]
        a = t.mul(2 * math.pi, t.sub(t.sub(T_, t.div(q[0], c["wave"])), t.mul(lag[0], .6)))
        a2 = t.mul(2 * math.pi, t.sub(t.sub(t.mul(T_, 2), t.div(q[0], c["wave"] * .37)), t.mul(lag[1], .9)))
        size = t.add(.55, t.mul(.9, lag[2]))                                                              # some parts are livelier
        roll = t.v("SCALE", t.xyz(t.add(t.m("COSINE", a), t.mul(.22, t.m("COSINE", a2))), t.mul(.55, t.add(t.m("SINE", a), t.mul(.22, t.m("SINE", a2))))), scale=t.mul(size, c["roll"]))
        sw = t.v("SUBTRACT", noise(t, t.v("SCALE", px, scale=1 / c["cell"]), c["seed"], .30, 1, True), (.5, .5, .5))
        sw = t.v("SCALE", t.v("MULTIPLY", sw, (1, .7, 0)), scale=c["swirl"] * 2.6)
        q = t.sep(t.v("SUBTRACT", px, t.v("SCALE", t.v("ADD", roll, sw), scale=on)))
        n = t.new("ShaderNodeTexImage", extension="EXTEND")                          # Linear: exact at rest; Cubic blurs
        n.image = paint.image
        t.put(t.xyz(t.div(q[0], W), t.sub(1, t.div(q[1], H))), n.inputs[0])
        a, col = n.outputs["Alpha"], n.outputs["Color"]
        # sunlight finds and leaves the bright tops as the cloud turns; the mean stays
        lit = t.mul(t.sub(noise(t, t.v("SCALE", px, scale=1 / (c["cell"] * 1.4)), c["seed"] + 50, .26, 1), .5), t.mul(t.step(t.lum(col), .18, .55), t.sub(1, t.step(t.lum(col), .62, .88))))      # nearly white cloud has no room to brighten
        gain = t.add(1, t.mul(t.mul(lit, 4 * c["sun"]), t.mul(ctl["Master"], ctl["Cloud Light"])))
        col = t.v("SCALE", col, scale=gain)
        # hand over: every use of the still picture now gets the moving one
        for l in list(nt.links):
            if l.from_node == paint:
                nt.links.new(a if l.from_socket.name == "Alpha" else col, l.to_socket)
        prune(nt)
    return list(CLOUDS)
