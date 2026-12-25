"""How the tree bends. Every skeleton node is a small damped spring hinge: wind pushes the leaves it carries, the hinge turns, and
everything beyond it is carried along. Thick limbs hardly turn; thin ones turn more and, being softer, later. Small angles add up
linearly, so each gust cycle can be solved exactly and stored as one picture."""
from fractal_tree_system import *
from wind_field import *


def bend(t):
    """Complex movement (px) and turn of every node per SWAY cycle."""
    P, par, lev, r = t["pos"], t["parent"], t["level"], t["radius"]
    n = len(P)
    order = topo(par)
    q = delay(P[:, 0], P[:, 1], PLANTS["tree_leaves"]["depth"], PLANTS["tree_leaves"]["wind"])
    rng = np.random.default_rng(SEED + 1)
    area = np.where(np.arange(n) >= t["traced"], 1.0, .15)
    own = np.exp(2j * np.pi * rng.uniform(-.10, .10, (n, 1)))         # each twig's own eddy
    fx = area[:, None] * spectrum(q) * own
    fy = area[:, None] * (spectrum(q * 1.15 + .4, ACROSS) * .62 + spectrum(q) * .16)
    Fx, Fy, Mx, My = fx.copy(), fy.copy(), fx * P[:, 1:], fy * P[:, :1]    # sums over everything beyond the hinge
    for i in order[::-1]:
        if par[i] >= 0:
            for a in (Fx, Fy, Mx, My):
                a[par[i]] += a[i]
    torque = (My - P[:, :1] * Fy) - (Mx - P[:, 1:] * Fx)
    f0, z = np.array([LEVELS[l] for l in lev]).T
    turn = torque / (r[:, None] + .8) ** 3.1 * spring(f0, z)
    turn[lev == 0] *= .15
    u, th = np.zeros((n, len(SWAY), 2), complex), np.zeros((n, len(SWAY)), complex)
    for i in order:
        p = par[i]
        if p >= 0:
            d = P[i] - P[p]
            u[i, :, 0] = u[p, :, 0] - th[p] * d[1]
            u[i, :, 1] = u[p, :, 1] + th[p] * d[0]
            th[i] = th[p]
        th[i] = th[i] + turn[i]
    return u, th


def series(C, cyc, T=150):
    """Time series from complex strengths; cycle axis is the last."""
    e = np.exp(2j * np.pi * np.outer(cyc, np.arange(T) / T))
    return np.real(C @ e)


def tree_field(t, box):
    """Movement of every picture point near the tree, per cycle: smooth blend of the nearest branches."""
    u, th = bend(t)
    x0, y0, x1, y1 = box
    yy, xx = np.mgrid[y0:y1, x0:x1]
    Q = np.stack([xx, yy], -1).reshape(-1, 2).astype(float)
    own = np.hypot(*np.moveaxis(series(np.moveaxis(u, 1, -1), SWAY), 1, 0)).max(-1)
    # soft limit: no twig may travel much further than its neighbours
    lim = PLANTS["tree_leaves"]["sway"]
    k = lim / np.percentile(own, 86)
    amp = own * k
    s = k * np.where(amp > 1e-9, lim * 1.08 * np.tanh(amp / (lim * 1.08)) / np.maximum(amp, 1e-9), 1)
    u, th = u * s[:, None, None], th * s[:, None]
    d, n = cKDTree(t["pos"]).query(Q, 10)
    w = np.exp(-(d - d[:, :1]) / 5.0)
    w /= w.sum(1, keepdims=True)
    out = np.zeros((len(Q), len(SWAY), 2), complex)
    for j in range(10):
        r = np.clip(Q - t["pos"][n[:, j]], -14, 14)
        a = th[n[:, j]]
        out[..., 0] += w[:, j, None] * (u[n[:, j], :, 0] - a * r[:, 1:])
        out[..., 1] += w[:, j, None] * (u[n[:, j], :, 1] + a * r[:, :1])
    out = out.reshape(y1 - y0, x1 - x0, len(SWAY), 2)
    f = edge_fade()[y0:y1, x0:x1, None]
    for k_ in range(len(SWAY)):
        for c in (0, 1):
            z = out[..., k_, c]
            out[..., k_, c] = (blur(z.real, 5) + 1j * blur(z.imag, 5)) * f[..., 0]
    return out, u, th
