"""Where every animal is, which way it faces and what its wings do, as exact functions of time. numpy only; no simulation, no randomness at run time."""
import json
import math
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/vegetation"), str(ROOT / "scripts/world_balance")]
import wind_field
from life_config import *

TAU = 2 * math.pi
sm = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def world(x, y, d):
    return np.stack([(x - W / 2) / F * d, d * np.ones_like(np.asarray(x, float)), CAM_Z + (HOR - y) / F * d], -1)


def gust(t, x, y, d, speed, f0, zeta=.4):
    """The Phase 5 wind at a place, as felt by something that answers with its own delay. Exact over 5 s."""
    q = wind_field.delay(x, y, d, speed)
    C = wind_field.spectrum(q) * wind_field.spring(np.array(f0), zeta)
    k = np.array(wind_field.SWAY)
    return np.real(np.exp(2j * np.pi * np.outer(np.atleast_1d(t), k) / LOOP) @ C)


# ------------------------------------------------------------------ birds
def _path(name, u):
    """World position at path time u (seconds); returns position and how visible the bird is (0 only while hidden behind something solid)."""
    T = BIRDS[name]["turns"] * LOOP
    a = TAU * u / T
    if name == "kettle":                      # 15 s round, about 12 m/s: a wide, uneven turn drawn out by the wind
        th = a + .09 * np.sin(a + .8)
        r = 19.5 * (1 + .06 * np.cos(th + 1.0) + .02 * np.cos(2 * th + .4))
        c = world(612., 224., 250.)
        p = np.stack([c[0] + 1.10 * r * np.cos(th), c[1] + r * np.sin(th), c[2] + 2.6 * np.sin(a + 2.1) + .7 * np.sin(3 * a)], -1)
        return p, np.ones_like(u)
    s = u / T
    if name == "passage":
        s = s + .007 * np.sin(TAU * 2 * s + .6)
        a0, a1 = world(np.array(650.), np.array(128.), 560.), world(np.array(1121.), np.array(226.), 620.)
        p = a0 + (a1 - a0) * s[:, None]
        p[:, 2] += 4 * np.sin(math.pi * s) + .9 * np.sin(TAU * 2.5 * s)
        p[:, 1] += 5 * np.sin(TAU * s)
        return p, sm(s, .01, .05) * (1 - sm(s, .975, .995))
    s = s + .010 * np.sin(TAU * 1.5 * s)
    a0, a1 = world(np.array(800.), np.array(700.), 208.), world(np.array(1716.), np.array(585.), 192.)
    p = a0 + (a1 - a0) * s[:, None]
    p[:, 2] += -5.0 * np.sin(math.pi * s) + 4.5 * sm(s, .42, .72) * (1 - s)          # sinks in still air, is lifted beside the falls and the cliff
    p[:, 1] += 9 * np.sin(math.pi * s)
    return p, sm(s, .005, .03) * (1 - sm(s, .985, .999))


BURST = {"kettle": [(9.2, 1.7)], "passage": [(2.4, 1.9), (9.3, 2.2)], "cliff": [(1.9, 1.9), (7.4, 1.4)]}      # path time and length of wingbeats


def bird(name, i, t):
    """State of bird i of a path at times t. dict of arrays."""
    c = BIRDS[name]
    T = c["turns"] * LOOP
    u = np.mod(t + LOOP * i, T)
    e = 1 / 60
    p, see = _path(name, u)
    pa, pb = _path(name, u - e)[0], _path(name, u + e)[0]
    v = (pb - pa) / (2 * e)
    acc = (pb - 2 * p + pa) / e ** 2
    sp = np.linalg.norm(v, axis=1, keepdims=True)
    f = v / sp
    side = np.cross(f, [0, 0, 1])
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    bank = np.arctan((acc * side).sum(1) / 9.81)                                     # a real turn: lean set by speed and radius
    q = sum(sm(u, a - .25, a + .25) * (1 - sm(u, a + n - .5, a + n + .1)) for a, n in BURST[name])
    ph = TAU * c["beat"] * u + .5 * np.sin(TAU * u / T * 3)
    # air: slow gust seen as a small lift and lean, from the same wind as the plants
    px, py = W / 2 + F * p[:, 0] / p[:, 1], HOR - F * (p[:, 2] - CAM_Z) / p[:, 1]
    g = np.array([gust(tt, x, y, d, 8.0, .45)[0] for tt, x, y, d in zip(t, px, py, p[:, 1])])
    p = p + np.stack([.25 * g, 0 * g, .35 * g - .10 * q * np.sin(ph + .6)], -1)
    bank = bank + np.radians(3.5) * g + np.radians(2) * np.sin(TAU * u / T * 4 + 1)
    glide = np.radians(6 + 2.0 * g)
    inner = glide + q * np.radians(5 + 25 * np.sin(ph))
    outer = np.radians(-3) + q * np.radians(-4 + 21 * np.sin(ph - .9))
    hand = np.radians(5 + 3 * g) + q * np.radians(16 * np.sin(ph - 1.5))
    return dict(pos=p, fwd=f, bank=bank, inner=inner, outer=outer, hand=hand, see=see, beat=q, speed=sp[:, 0])


# ------------------------------------------------------------------ butterflies
def sway(plant, x, y, t):
    """How far the painted flower at (x, y) is carried by the Phase 5 wind, px: read from the same maps the picture uses."""
    from veg_config import FLUT, PLANTS, SWAY
    c = PLANTS[plant]
    A = json.load(open(ROOT / "assets/world_balance/sway.json"))[f"{plant} {x} {y}"]
    d = np.zeros((len(t), 2))
    env = .68 + .36 * gust(t, x, y, c["depth"], c["wind"], 1e6)
    for cyc, w in ((SWAY, 1.0), (FLUT, env)):
        for k in cyc:
            a, an = A[str(k)], TAU * k * t / LOOP
            d += np.stack([a[0] * np.cos(an) + a[1] * np.sin(an), a[2] * np.cos(an) + a[3] * np.sin(an)], -1) * np.reshape(w, (-1, 1))
    return d


def read_sway():
    """Copies the movement of each home flower out of the Phase 5 maps (Blender's Python cannot read them)."""
    import cv2
    from veg_config import FLUT, PLANTS, SCALE, SWAY
    out = {}
    for c in FLIES.values():
        if c["plant"]:
            (x, y), (x0, y0) = c["at"], PLANTS[c["plant"]]["box"][:2]
            out[f"{c['plant']} {x} {y}"] = {k: [float(v) for v in 2 * SCALE * (cv2.imread(str(ROOT / f"assets/vegetation/{c['plant']}_{k}.png"), -1)[y - y0 - 2:y - y0 + 3, x - x0 - 2:x - x0 + 3].reshape(-1, 4).mean(0)[[2, 1, 0, 3]] / 65535 - .5)] for k in SWAY + FLUT}
    json.dump(out, open(ROOT / "assets/world_balance/sway.json", "w"), indent=1)


def _wander(rng, t, top=6, fall=1.15):
    """Smooth, never the same shape twice, exact over 5 s."""
    s = 0
    for n in range(1, top + 1):
        s = s + rng.normal(0, 1) * n ** -fall * np.cos(TAU * n * t / LOOP) + rng.normal(0, 1) * n ** -fall * np.sin(TAU * n * t / LOOP)
    return s / 1.6


def fly(name, t):
    c = FLIES[name]
    x, y = c["at"]
    k = c["d"] / F                                                          # metres per px
    move = sway(c["plant"], x, y, t) if c["plant"] else np.zeros((len(t), 2))

    def where(t):
        rng = np.random.default_rng(c["seed"])
        a, b, z = (_wander(rng, t) for _ in range(3))
        g = gust(t, x, y, c["d"], 1.9, .7)
        lag = gust(t, x, y, c["d"], 1.9, .35)
        if c["rest"] is None:
            s = np.zeros_like(t)
            q = np.stack([c["reach"][0] * a, c["reach"][1] * b], -1)
        else:
            r0, r1 = c["rest"]
            if r1 - r0 >= LOOP:
                return np.zeros((len(t), 2)), np.ones_like(t), np.zeros_like(t)
            v = np.mod(t - r1, LOOP) / (LOOP - (r1 - r0))                   # 0 leaves the flower, 1 has come back; above 1 it sits
            s = np.where(v >= 1, 1.0, 1 - sm(v, 0, .09) * (1 - sm(v, .88, 1)))
            w = np.clip(v, 0, 1)
            out = np.sin(math.pi * w) ** 1.15
            wob = np.sin(math.pi * w) ** 1.5
            bend = np.sin(TAU * w)
            q = np.stack([c["reach"][0] * out - .24 * c["reach"][1] * bend + 9 * wob * a, -abs(c["reach"][1]) * out + .20 * c["reach"][0] * bend + 7 * wob * b], -1)
        q = q + (1 - s)[:, None] * np.stack([.020 / k * g + .012 / k * lag, -.006 / k * g], -1)             # the breeze carries it a few centimetres
        return q, s, z * .10 * (1 - s)
    q, s, z = where(t)
    e = 1 / 60
    v = (where(t + e)[0] - where(t - e)[0]) / (2 * e) * k                   # m/s across the picture
    vz = (where(t + e)[2] - where(t - e)[2]) / (2 * e)
    # wingbeat: whole cycles per loop, quicker when it climbs, with short held glides
    fine = np.arange(0, LOOP, 1 / 240)
    qv = (where(fine + e)[0] - where(fine - e)[0])[:, 1] / (2 * e) * k
    s_f = where(fine)[1]
    rate = c["beat"] * (1 - np.tanh(qv * 1.5) * .28) * (1 - s_f) + .55 * s_f
    n = max(1, round(rate.mean() * LOOP))
    ph = np.interp(np.mod(t, LOOP), np.append(fine, LOOP), np.append(0, np.cumsum(rate)) / rate.sum() * n) * TAU
    rng = np.random.default_rng(c["seed"] + 100)
    held = sm(_wander(rng, t, 5, .5), .62, .95) * (1 - s)                    # brief glides
    beat = np.radians(18 + 58 * np.sin(ph + .35 * np.sin(ph)))
    still = np.radians(36 + 20 * np.sin(ph))                                 # at rest: open to the light, slowly fanned
    ang = (beat * (1 - held) + np.radians(24) * held) * (1 - s) + still * s
    bob = -np.cos(ph) * .0035 * (1 - s) * (1 - held)                          # the body rises on each downstroke
    pos = world(x + q[:, 0] + move[:, 0] * s, y + q[:, 1] + move[:, 1] * s, c["d"])
    pos[:, 1] += z
    pos[:, 2] += bob
    # heading: follows the flight, turned by the wind, and settles to one direction on the flower
    home = {"white_flower": 1.95, "purple_flower": 1.25, "slope_low": 1.8}.get(name, 0.0)
    hv = np.stack([np.cos(home) * .22 * s + v[:, 0], np.sin(home) * .22 * s + vz + .06 * (1 - s)], -1)
    # smoothed around the loop, so it never spins
    N = len(fine)
    F_ = where(fine)
    va = np.stack([np.gradient(np.append(F_[0][:, 0], F_[0][0, 0]))[:-1] * 240 * k, np.gradient(np.append(F_[2], F_[2][0]))[:-1] * 240 + .10], -1) * (1 - F_[1])[:, None] + F_[1][:, None] * .22 * np.array([np.cos(home), np.sin(home)])
    w = np.exp(-.5 * (np.minimum(np.arange(N), N - np.arange(N)) / 240 / .16) ** 2)
    va = np.real(np.fft.ifft(np.fft.fft(va, axis=0) * np.fft.fft(w / w.sum())[:, None], axis=0))
    yaw = np.unwrap(np.arctan2(va[:, 1], va[:, 0]))
    turn = yaw[-1] + ((yaw[0] - yaw[-1] + np.pi) % TAU - np.pi) - yaw[0]
    yaw = np.interp(np.mod(t, LOOP), np.append(fine, LOOP), np.append(yaw, yaw[0] + turn)) + turn * np.floor(t / LOOP)
    pitch = np.radians(36) * (1 - s) + np.radians(50) * s + np.clip(-v[:, 1] * .5, -.3, .45) * (1 - s)
    roll = np.clip(v[:, 0] * .35, -.35, .35) * (1 - s) + np.radians(5) * gust(t, x, y, c["d"], 1.9, 1.2)
    return dict(pos=pos, yaw=yaw, pitch=pitch, roll=roll, wing=ang, rest=s, speed=np.linalg.norm(np.concatenate([v, vz[:, None]], 1), axis=1))


if __name__ == "__main__":
    read_sway()
    t = np.arange(0, LOOP, 1 / 30)
    for n, c in BIRDS.items():
        for i in range(c["turns"]):
            a, b = bird(n, i, np.array([LOOP])), bird(n, (i + 1) % c["turns"], np.array([0.0]))
            assert all(np.abs(a[k] - b[k]).max() < 1e-6 for k in ("pos", "fwd", "bank", "see")) and all(abs(np.sin(a[k] - b[k])).max() < 1e-6 for k in ("inner", "outer", "hand")), (n, i)
        s = bird(n, 0, np.arange(0, c["turns"] * 5, .05))
        P = s["pos"]
        print(n, "speed %.1f..%.1f m/s" % (s["speed"].min(), s["speed"].max()), "bank max %.0f deg" % np.degrees(np.abs(s["bank"]).max()), "climb %.1f..%.1f m/s" % ((s["fwd"][:, 2] * s["speed"]).min(), (s["fwd"][:, 2] * s["speed"]).max()),
              "x %.0f..%.0f" % ((W / 2 + F * P[:, 0] / P[:, 1]).min(), (W / 2 + F * P[:, 0] / P[:, 1]).max()), "y %.0f..%.0f" % ((HOR - F * (P[:, 2] - CAM_Z) / P[:, 1]).min(), (HOR - F * (P[:, 2] - CAM_Z) / P[:, 1]).max()), "span px %.1f..%.1f" % ((F * c["span"] / P[:, 1]).min(), (F * c["span"] / P[:, 1]).max()))
    for n, c in FLIES.items():
        a, b = fly(n, np.array([LOOP, 0.0, 2 * LOOP])), None
        for k, v in a.items():
            d = np.abs(v[0] - v[1]).max()
            assert (d < 1e-6 or k == "yaw" and abs(np.sin((v[0] - v[1]) / 2)).max() < 1e-6), (n, k, d)
        s = fly(n, t)
        P = s["pos"]
        print(n, "speed mean %.2f max %.2f m/s" % (s["speed"].mean(), s["speed"].max()), "x %.0f..%.0f" % ((W / 2 + F * P[:, 0] / P[:, 1]).min(), (W / 2 + F * P[:, 0] / P[:, 1]).max()), "y %.0f..%.0f" % ((HOR - F * (P[:, 2] - CAM_Z) / P[:, 1]).min(), (HOR - F * (P[:, 2] - CAM_Z) / P[:, 1]).max()), "wingspan px %.1f" % (F * c["wing"] * 2.05 / c["d"]), "at rest %.0f%%" % (100 * (s["rest"] > .5).mean()))
    print("PASS loop is exact for every animal")
