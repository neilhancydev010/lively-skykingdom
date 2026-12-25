"""The one wind. A gust pattern crosses the world from left to right at a real speed, so near plants feel it pass quickly
and far ones slowly. numpy half: spectra for the plant simulation. Blender half: the same formula as a node group.
Value at time t (seconds) and delay q: sum of a_k cos(2 pi (k (t - q) / 5 + p_k)); whole cycles only, so it loops exactly."""
import math

from veg_config import *

# cycles: (strength, start in turns). Uneven strengths and starts make lulls and gusts, not a sine.
ALONG = {1: (1.00, .08), 2: (.62, .41), 3: (.44, .77), 4: (.26, .23)}
ACROSS = {1: (.50, .55), 2: (.70, .12), 3: (.55, .36), 4: (.40, .90)}          # up and down eddies
PEAK = 1.75                                                                     # keeps the along-wind gust within about -1..1


def delay(x, y, depth, speed):
    """Seconds until the gust reaches picture position x at this depth; the front leans and wavers a little with height."""
    import numpy as np
    X = (np.asarray(x, float) - W / 2) / F * depth
    Z = (H * .508 - np.asarray(y, float)) / F * depth
    s = depth / 8.3
    return (X + .22 * Z + .16 * s * np.sin(2.1 * Z / s + 1.3) + .10 * s * np.sin(5.3 * X / s + 3.1 * Z / s)) / speed


def spectrum(q, kind=ALONG):
    """Complex strength per SWAY cycle at delay q: value(t) = Re(sum C_k exp(2 pi i k t / 5))."""
    import numpy as np
    q = np.asarray(q, float)
    return np.stack([kind[k][0] / PEAK * np.exp(2j * math.pi * (kind[k][1] - k * q / LOOP)) for k in SWAY], -1)


def spring(f0, zeta):
    """How a damped spring of natural rate f0 answers each cycle: soft things follow late, stiff things at once."""
    import numpy as np
    r = np.array(SWAY) / LOOP / np.asarray(f0, float)[..., None]
    return 1 / (1 - r ** 2 + 2j * np.asarray(zeta, float)[..., None] * r)


def build_nodes():
    from nodes import group
    t, i, done = group("VEG_Wind", ["Coord:v", "Depth:f=8", "Speed:f=2"], ["Gust:f", "Envelope:f"])
    T_ = t.group("WATER_Clock")["T"]
    c = t.sep(i["Coord"])
    s = t.div(i["Depth"], 8.3)
    X = t.mul(t.sub(c[0], .5), t.mul(i["Depth"], W / F))
    Z = t.mul(t.sub(c[1], 1 - .508), t.mul(i["Depth"], H / F))
    Xs, Zs = t.div(X, s), t.div(Z, s)
    w = t.add(t.mul(t.m("SINE", t.add(t.mul(Zs, 2.1), 1.3)), .16), t.mul(t.m("SINE", t.add(t.mul(Xs, 5.3), t.mul(Zs, 3.1))), .10))
    q = t.div(t.div(t.add(t.add(X, t.mul(Z, .22)), t.mul(w, s)), i["Speed"]), LOOP)
    g = 0.0
    for k, (a, p) in ALONG.items():
        g = t.add(g, t.mul(t.m("COSINE", t.mul(t.add(t.mul(t.sub(T_, q), k), p), 2 * math.pi)), a / PEAK))
    done(Gust=g, Envelope=t.add(.68, t.mul(g, .36)))                       # leaves shake more in a gust and never quite stop
