"""Clumps and single leaves. Each clump is a damped spring in the same wind; each leaf turns about its own stalk at its own pace.
numpy half: maps. Blender half: the shader group that shifts where a plant reads its picture."""
from wind_field import *


def clump_field(name, mask, box):
    """Sway of small plants, per SWAY cycle, px."""
    import plant_distribution as pd
    np, c = pd.np, PLANTS[name]
    x0, y0, x1, y1 = box
    P = pd.poisson(mask > .15, c["clump_r"], SEED + 7)
    n, rng = len(P), np.random.default_rng(SEED + 8)
    q = delay(P[:, 0], P[:, 1], c["depth"], c["wind"])
    f0, z = rng.uniform(*c["f0"], n), rng.uniform(.24, .42, n)
    eddy = (rng.normal(size=(n, 4)) + 1j * rng.normal(size=(n, 4))) * np.array([.16, .16, .14, .12])
    drive = spectrum(q) + eddy
    up = spectrum(q + .3, ACROSS) * .35 + (rng.normal(size=(n, 4)) + 1j * rng.normal(size=(n, 4))) * .06
    H_ = spring(f0, z) * rng.uniform(.6, 1.15, (n, 1))
    C = np.stack([drive * H_, up * H_], -1)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d, j = pd.cKDTree(P).query(np.stack([xx, yy], -1).reshape(-1, 2), min(7, n))
    w = np.exp(-(d / c["clump_r"]) ** 2 * 1.6)
    w /= w.sum(1, keepdims=True) + 1e-9
    out = np.einsum("pj,pjkc->pkc", w, C[j]).reshape(y1 - y0, x1 - x0, 4, 2)
    return out, P


def leaf_field(name, rgb, alpha, mask, box, toward=None):
    """Turning of single leaves, per FLUT cycle, px, and each leaf's resting tilt."""
    import plant_distribution as pd
    np, c = pd.np, PLANTS[name]
    x0, y0, x1, y1 = box
    ok = (mask > .12) & (alpha > .02)
    seeds = pd.poisson(ok, c["leaf_r"], SEED + 3)
    lab, C = pd.leaves(rgb, ok, seeds)
    n, rng = len(C), np.random.default_rng(SEED + 4)
    if toward is not None:                                               # stalk: the side nearest its twig
        v = toward[pd.cKDTree(toward).query(C)[1]] - C
        v = v / np.maximum(np.hypot(*v.T), 1e-6)[:, None]
    else:
        v = np.stack([rng.normal(0, .5, n), np.ones(n)], -1)
        v /= np.hypot(*v.T)[:, None]
    stalk = C + v * c["leaf_r"] * .8
    pick = np.stack([rng.choice(len(FLUT), 2, False, [.32, .30, .22, .16]) for _ in range(n)])
    A = np.zeros((n, len(FLUT)), complex)
    for i, s in ((0, .72), (1, .46)):
        A[np.arange(n), pick[:, i]] += s * np.exp(2j * np.pi * rng.uniform(size=n))
    A *= (rng.uniform(.25, 1, n) ** 1.3)[:, None]                         # some leaves hardly move
    turn = A / (1.35 * c["leaf_r"])
    drift = A * np.exp(1j * rng.uniform(-1, 1, (n, 1))) * .35
    l = lab[y0:y1, x0:x1]
    yy, xx = np.mgrid[y0:y1, x0:x1]
    on = l >= 0
    r = np.stack([xx, yy], -1) - stalk[np.where(on, l, 0)]
    r = np.clip(r, -1.8 * c["leaf_r"], 1.8 * c["leaf_r"])
    out = np.zeros((*l.shape, len(FLUT), 2), complex)
    out[..., 0] = (-turn[l] * r[..., 1:] + drift[l]) * on[..., None]
    out[..., 1] = (turn[l] * r[..., :1] + drift[l] * .4) * on[..., None]
    tilt = rng.normal(0, .42, (n, 2)) + v * [1, -1] * -.25
    tilt = np.clip(tilt, -.85, .85)
    T = np.where(on[..., None], tilt[l], 0)
    cv, s = pd.cv2, 1.5
    w = cv.GaussianBlur(on.astype(np.float32), (0, 0), s) + 1e-3
    g = lambda a: cv.GaussianBlur(a.astype(np.float32), (0, 0), s) / w
    for k in range(len(FLUT)):
        for j in (0, 1):
            out[..., k, j] = g(out[..., k, j].real) + 1j * g(out[..., k, j].imag)
    T = np.stack([g(T[..., j]) for j in (0, 1)], -1)
    return out, T, lab, C


def build_nodes(name, sway):
    """VEG_Move_<plant>: picture coordinate in, moved coordinate and leaf turn out."""
    from nodes import group
    c = PLANTS[name]
    x0, y0, x1, y1 = c["box"]
    t, i, done = group(f"VEG_Move_{name}", ["Coord:v", "Strength:f=1"], ["Coord:v", "Local:v", "Turn:v", "Gust:f"])
    q = t.sep(i["Coord"])
    at = t.xyz(t.div(t.sub(t.mul(q[0], W), x0), x1 - x0), t.div(t.sub(t.mul(q[1], H), H - y1), y1 - y0))
    T_ = t.group("WATER_Clock")["T"]
    w = t.group("VEG_Wind", Coord=i["Coord"], Depth=c["depth"], Speed=c["wind"])

    def total(cyc):
        dx = dy = 0.0
        for k in cyc:
            r, g, b, a, _ = t.tex(f"assets/vegetation/{name}_{k}.png", at, exact=True)
            an = t.mul(T_, 2 * math.pi * k)
            cs, sn = t.m("COSINE", an), t.m("SINE", an)
            dx = t.add(dx, t.add(t.mul(t.sub(r, .5), cs), t.mul(t.sub(g, .5), sn)))
            dy = t.add(dy, t.add(t.mul(t.sub(b, .5), cs), t.mul(t.sub(a, .5), sn)))
        return t.v("SCALE", t.xyz(dx, dy), scale=2 * SCALE)
    turn = t.v("SCALE", total(FLUT), scale=w["Envelope"])
    move = t.v("ADD", turn, total(SWAY)) if sway else turn
    move = t.v("SCALE", move, scale=i["Strength"])
    # picture x runs right and y down; coordinates run up, so moving the plant by (dx, dy) reads from (x - dx, y + dy)
    new = t.v("ADD", i["Coord"], t.v("MULTIPLY", move, (-1 / W, 1 / H, 0)))
    n = t.sep(new)
    loc = t.xyz(t.div(t.sub(t.mul(n[0], W), x0), x1 - x0), t.div(t.sub(t.mul(n[1], H), H - y1), y1 - y0))
    done(Coord=new, Local=loc, Turn=t.v("SCALE", turn, scale=i["Strength"]), Gust=t.mul(w["Gust"], i["Strength"]))
