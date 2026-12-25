"""One person as a solid, jointed body at time t: numpy only, exact over five seconds, no randomness at run time.
figure(name, t) gives vertices in the world, faces and colours. Feet are planted: a standing foot never moves, a walking foot stays where it lands."""
import math
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/inhabitants"), str(ROOT / "scripts/wildlife")]
from flight import gust, world
from people_config import *

TAU = 2 * math.pi
wave = lambda t, k, ph: math.sin(TAU * k * t / LOOP + ph)
step = lambda x, a, b: (lambda q: q * q * (3 - 2 * q))(min(1, max(0, (x - a) / (b - a))))
bump = lambda t, a, b, e=.35: step(t % LOOP, a, a + e) * (1 - step(t % LOOP, b - e, b))
V3 = lambda *a: np.array(a, float)


def rot(axis, a):
    c, s = math.cos(a), math.sin(a)
    return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis])


# ------------------------------------------------------------------ the carriers' path
_p = np.array(HILL, float)
_l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_p, axis=0), axis=1))]


def hill(u):
    """Feet on the path at path time u seconds: picture position, metres walked."""
    q = u / (HILL_TURNS * LOOP)
    s = q * _l[-1]
    k = np.ones(5) / 5
    x, y = (np.mean([np.interp(s + o, _l, _p[:, i]) for o in (-2, -1, 0, 1, 2)]) for i in (0, 1))      # corners rounded
    return np.array([x, y]), s * PEOPLE["carrier0"]["d"] / F


def place(name, t):
    """World position of the feet, facing angle, picture position."""
    c = PEOPLE[name]
    if c["do"] != "walk":
        return world(*c["at"], c["d"]), math.radians(c["face"]), np.array(c["at"], float)
    u = (t + c["turn"] * LOOP) % (HILL_TURNS * LOOP)
    p, _ = hill(u)
    return world(*p, c["d"]), math.radians(82), p


# ------------------------------------------------------------------ solid shapes
def loft(P, A, B, C, n=12, flat=None):
    """Rings round the points P, half widths A (sideways) and B (front to back), colour C per ring; closed at both ends."""
    P = np.array(P, float)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    V, K, Q = [], [], []
    for p, t, a, b, c in zip(P, T, A, B, C):
        x = V3(1, 0, 0) - t * t[0]
        if flat is not None or np.linalg.norm(x) < .3:
            x = V3(1, 0, 0) if flat is not None else V3(0, 1, 0) - t * t[1]
        x /= np.linalg.norm(x)
        y = V3(0, 1, 0) if flat is not None else np.cross(t, x)
        for k in range(n):
            V.append(p + a * math.cos(TAU * k / n) * x + b * math.sin(TAU * k / n) * y)
            K.append(c)
    for s in range(len(P) - 1):
        for k in range(n):
            Q.append((s * n + k, s * n + (k + 1) % n, (s + 1) * n + (k + 1) % n, (s + 1) * n + k))
    m = (len(P) - 1) * n
    Q += [tuple(range(n))[::-1], tuple(range(m, m + n))]
    return V, K, Q


def ball(c, r, col, n=10):
    z = np.linspace(-1, 1, 8) * .985
    return loft([c + V3(0, 0, r[2] * k) for k in z], [r[0] * math.sqrt(1 - k * k) for k in z], [r[1] * math.sqrt(1 - k * k) for k in z], [col] * 8, n, flat=True)


def reach(a, b, l1, l2, bend):
    """Middle joint of a two-part limb from a to b, bending towards 'bend'."""
    d = b - a
    L = min(np.linalg.norm(d), (l1 + l2) * .999)
    u = d / (np.linalg.norm(d) + 1e-9)
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    w = bend - u * (bend @ u)
    return a + u * x + w / (np.linalg.norm(w) + 1e-9) * math.sqrt(max(0, l1 * l1 - x * x)), a + u * L


def figure(name, t):
    c = PEOPLE[name]
    s, do, sd = c["tall"] / 1.75, c["do"], c["seed"] * 2.399
    foot, face, px = place(name, t)
    g = float(gust(np.array([t]), px[0], px[1], c["d"], 8.0, 1.1)[0])                # the shared wind, as loose cloth feels it
    breath = .5 + .5 * wave(t, 1, sd)
    shift = .018 * wave(t, 1, sd + 1) + .006 * wave(t, 2, sd * 2)                       # weight from foot to foot
    hip, lean, roll, twist = V3(shift, 0, .958), .03, -shift * .6, .05 * wave(t, 1, sd + 2)
    nod, turn = .04 * wave(t, 2, sd), .22 * wave(t, 1, sd + 3)
    feet = [V3(-.11, .04, 0), V3(.12, -.05, 0)]
    hands = [V3(-.25, .07, .82), V3(.25, .05, .82)]
    tool = None
    if do == "walk":
        T = HILL_TURNS * LOOP
        u = (t + c["turn"] * LOOP) % T
        path = hill(T)[1]
        S, ph = path / HILL_STEPS / s, u / T * HILL_STEPS
        slope = (hill(min(T, u + .05))[0] - hill(max(0, u - .05))[0])
        slope = -slope[1] / max(slope[0], 1e-6)
        feet = []
        for k in (0, 1):
            q = (ph + .5 * k) % 1
            y, z = (S * (.30 - q), 0) if q < .6 else (S * (-.30 + .60 * step(q, .6, 1.0)), .13 * math.sin(math.pi * (q - .6) / .4))
            feet.append(V3((-.07, .07)[k], y, z + slope * y))
        sw = math.sin(TAU * ph)
        hip = V3(.012 * sw, 0, .905 + .018 * math.cos(2 * TAU * ph))
        lean, roll, twist, turn = .13, 0, .10 * math.cos(TAU * ph), .05 * wave(t, 1, 0)
        hands = [V3(-.16, .17, 1.17), V3(.24, -.20 * math.cos(TAU * ph) + .04, .84)]    # one hand on the strap, one swinging
    elif do == "sit":
        hip, lean = V3(0, 0, .50), .10 + .02 * breath
        feet = [V3(-.12, .44, .02), V3(.13, .38, .02)]
        hands = [V3(-.10, .34, .60), V3(.13, .32, .60)]
        turn = .35 * wave(t, 1, 1.0)
    elif do == "tell":
        r = bump(t, .5, 2.3) + .7 * bump(t, 3.0, 4.2)
        hands[1] = V3(.25, .05, .82) + r * (V3(.24, .36, 1.16) - V3(.25, .05, .82)) + r * V3(.05 * wave(t, 6, 0), 0, .05 * wave(t, 5, 1))
        hands[0] = hands[0] + .4 * bump(t, 1.0, 2.2) * V3(0, .25, .25)
        lean += .05 * r
    elif do == "listen":
        hands = [V3(-.06, .20, 1.02), V3(.06, .21, 1.03)]                              # folded
        nod += .13 * (bump(t, 2.1, 2.7, .3) + bump(t, 4.2, 4.8, .3))
    elif do == "look":
        if name == "watcher":
            hands = [V3(-.25, .05, .82), V3(.05, -.16, .98)]
    elif do == "stand":
        hands[1] = V3(.30, .04, .74)                                                   # towards the child
        nod += .16 * bump(t, 1.4, 3.6)
        turn = -.1
    elif do == "wave":
        r = bump(t, 1.2, 3.8, .5)
        hands[1] = V3(.27, .05, .84) + r * V3(.05 + .10 * wave(t, 7, 0), .06, .92)
        hands[0] = V3(-.30, .02, .98)
        hip[2] += .015 * r
    elif do == "hoe":
        q = (t % LOOP) / LOOP * 2                                                       # two unhurried strokes, each with a pause
        q -= int(q)
        r = step(q, .05, .42) * (1 - step(q, .50, .68))
        hip, lean, twist, turn = V3(shift, -.10, .90), .62 - .24 * r, 0, 0
        feet = [V3(-.12, .16, 0), V3(.13, -.20, 0)]
        a, b = V3(.02, .28, .92 + .10 * r), V3(.05, .95 - .10 * r, .02 + .42 * r)
        hands = [a + (b - a) * .42, a.copy()]
        tool = (a - (b - a) * .12, b)
    body = rot("z", -twist) @ rot("x", -lean) @ rot("y", roll)
    up = lambda *v: hip + body @ V3(*v)
    neck, chest, head = up(0, 0, .53), up(0, .01, .36), up(0, .02, .69 + .004 * breath)
    H_ = rot("z", -turn - twist) @ rot("x", -(lean * .55 + nod))
    out = []
    dark = tuple(.6 * k for k in c["trim"])
    ank, knees = [], []
    for k, x in enumerate((-.09, .09)):
        h, an = hip + V3(x, 0, -.02), feet[k] + V3(0, 0, .08)
        kn, an = reach(h, an, .44, .43, V3(0, 1, 0))
        ank.append(an)
        knees.append(kn)
        out.append(loft([h, kn, an], [.082, .058, .042], [.082, .06, .045], [c["trim"]] * 3, 8))
        out.append(loft([an + V3(0, -.07, -.03), an + V3(0, .03, -.035), an + V3(0, .17, -.055)], [.035, .042, .03], [.05, .045, .022], [dark] * 3, 8))
        sh = up((-.165, .165)[k], 0, .455)
        el, ha = reach(sh, hands[k] if do != "walk" or k == 0 else hands[k], .29, .27, body @ V3((-.5, .5)[k], -1, -.25))
        out.append(loft([sh + .06 * (sh - el) / .29, sh + .02 * (el - sh), sh + .3 * (el - sh), el, el + .85 * (ha - el)], [.025, .058, .066, .052, .055], [.025, .058, .066, .052, .055], [c["coat"]] * 5, 8))
        out.append(ball(ha, (.036, .036, .05), SKIN, 6))
    # coat: shoulders to waist, then a skirt that follows the knees and the wind
    knee, low = (knees[0] + knees[1]) / 2, (ank[0] + ank[1]) / 2
    hem = c["hem"]
    if do == "sit":
        skirt = [hip + V3(0, .04, .02), (hip + knee) / 2 + V3(0, 0, .03), knee + V3(0, .03, -.02)]
        out.append(loft([up(0, 0, .02)] + skirt, [.15, .16, .17, .15], [.11, .11, .09, .07], [c["coat"]] * 4))
    else:
        f = max(0, min(1, (.50 - hem) / .42))
        end = knee * (1 - f) + low * f
        end = V3(end[0], (knee[1] * (1 - f) + low[1] * f) * .8, hem + .02)
        spread = abs(feet[0][1] - feet[1][1]) * (.26 if hem > .3 else .42)
        blow = V3(.05 + .035 * g, 0, 0) @ rot("z", -face)                                 # cloth leans the way the air goes: to the right
        mid = (hip + end) / 2 + .35 * blow * f
        out.append(loft([up(0, 0, .10), hip, mid, end + blow * (.3 + .7 * f)], [.135, .168, .195 + .02 * f, .20 + .05 * f], [.105, .145, .185 + .5 * spread, .17 + .02 * f + spread], [c["trim"], c["coat"], c["coat"], tuple(.8 * k for k in c["coat"])]))
    out.append(loft([up(0, 0, .02), up(0, 0, .12), chest, up(0, 0, .45), up(0, 0, .505), neck], [.145, .135, .170, .172, .115, .052], [.105, .10, .12 + .004 * breath, .10, .075, .05], [c["coat"]] * 6))
    out.append(loft([neck - V3(0, 0, .03), head - V3(0, 0, .05)], [.05, .048], [.052, .05], [SKIN] * 2, 8))
    out.append(ball(head, (.078, .092, .115), SKIN))
    out.append(ball(head + H_ @ V3(0, -.022, .026), (.088, .096, .108), c["hair"]))
    if do == "hoe":                                                                     # straw hat
        out.append(loft([head + H_ @ V3(0, 0, .05), head + H_ @ V3(0, 0, .07), head + H_ @ V3(0, 0, .15)], [.23, .12, .06], [.23, .12, .06], [CREAM] * 3))
    if c["cloak"]:
        blow = V3(.10 + .07 * g, 0, 0) @ rot("z", -face)
        out.append(loft([neck + body @ V3(0, -.02, .0), up(0, -.05, .42), up(0, -.09, .10), V3(0, -.13, .52) + .5 * blow, V3(0, -.15, .24) + blow], [.07, .205, .215, .235, .26], [.06, .10, .10, .10, .10], [c["cloak"]] * 5))
    if c.get("basket"):
        b = up(0, -.24, .30)
        out.append(loft([b + body @ V3(0, 0, z) for z in (-.24, -.2, .10, .22)], [.13, .17, .21, .20], [.10, .13, .16, .15], [c["basket"]] * 4))
        out.append(ball(b + body @ V3(0, 0, .22), (.18, .13, .08), MOSS))
    if tool:
        a, b = tool
        out.append(loft([a, b], [.018, .018], [.018, .018], [(.20, .13, .07)] * 2, 6))
        out.append(loft([b, b + V3(0, -.16, -.05)], [.09, .09], [.02, .012], [(.10, .10, .11)] * 2, 6))
    V, K, Q = [], [], []
    for v, k, q in out:
        n = len(V)
        V += v
        K += k
        Q += [tuple(i + n for i in f) for f in q]
    return (np.array(V) * s) @ rot("z", -face).T + foot, Q, np.array(K, float), px


if __name__ == "__main__":
    bad = 0
    for n, c in PEOPLE.items():
        a, b = figure(n, 0.0)[0], figure(n if c["do"] != "walk" else f"carrier{1 - c['turn']}", LOOP if c["do"] != "walk" else 0.0)[0]
        z = figure(n, LOOP)[0]
        e = np.abs(z - (b if c["do"] == "walk" else a)).max()
        P = np.stack([figure(n, k / FPS)[0] for k in range(151)])
        st = np.linalg.norm(np.diff(P, axis=0), axis=2) * F / c["d"]
        st = np.where(st > 3, 0, st) if c["do"] == "walk" else st                       # the jump from one hidden end of the path to the other
        bad = max(bad, e)
        print(f"{n:9s} {c['do']:7s} {c['tall'] * F / c['d']:4.1f} px tall, fastest part {st.max():.2f} px a frame, loop error {e:.1e}")
    print("walk", round(hill(10.0)[1] / 10, 2), "m/s, double step", round(hill(10.0)[1] / HILL_STEPS, 2), "m")
    assert bad < 1e-9
    print("PASS loop is exact for every person")
