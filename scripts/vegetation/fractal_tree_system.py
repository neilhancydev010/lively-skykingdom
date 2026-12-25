"""The tree's skeleton. Painted limbs are traced; from them, smaller branches grow by space colonisation: every leaf cluster
pulls the nearest branch towards itself, and the same rule repeats at each size. Fixed seed. It adds nothing visible: it moves the painted tree."""
import json

from plant_distribution import *


def grow():
    N, par, lev, rad, limb = [], [], [], [], []
    for n, (l, pts, r0, r1) in LIMBS.items():
        p = np.array(pts, float)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        u = np.linspace(0, s[-1], max(int(s[-1] / 4), 2))
        q = np.stack([np.interp(u, s, p[:, i]) for i in (0, 1)], -1)
        q = np.stack([cv2.GaussianBlur(np.pad(q[:, i], 8, mode="reflect", reflect_type="odd").reshape(-1, 1), (1, 0), 0, sigmaY=2.0)[8:-8, 0] if len(q) > 9 else q[:, i] for i in (0, 1)], -1)
        up = -1 if not N else int(np.hypot(*(np.array(N) - q[0]).T).argmin())
        for i, c in enumerate(q):
            N.append(c), par.append(up), lev.append(l), rad.append(r0 + (r1 - r0) * i / (len(q) - 1)), limb.append(n)
            up = len(N) - 1
    traced = len(N)
    rgb, a = layer("tree_leaves")
    cnt, comp, st, _ = cv2.connectedComponentsWithStats((a > .5).astype(np.uint8))
    A = poisson((a > .5) & (st[comp, cv2.CC_STAT_AREA] > 900), 8, SEED).astype(float)                       # leaf clusters that pull
    rng = np.random.default_rng(SEED + 2)
    kids, bud, start = np.zeros(6000, int), np.zeros(6000, bool), np.zeros(6000)
    i = 3                                                            # shoots start only at buds, spaced unevenly along a limb
    while i < traced:
        bud[i] = lev[i] > 0 or N[i][0] < 110
        i += int(rng.integers(5, 10)) if lev[i] < 2 else int(rng.integers(3, 7))
    for _ in range(90):
        far = cKDTree(np.array(N)).query(A)[0] > 6.5                  # a cluster stops pulling once a twig reaches it
        A = A[far]
        can = np.array([j for j in range(len(N)) if bud[j] and kids[j] < (1 if j < traced else 2)])
        if not len(A) or not len(can):
            break
        d, n = cKDTree(np.array(N)[can]).query(A)
        n = can[n]
        if not len(A):
            break
        new = 0
        for j in np.unique(n):
            v = A[n == j] - N[j]
            ds = np.hypot(*v.T)
            v = (v / ds[:, None]).sum(0) + .9 * (np.array(N[j]) - N[par[j]]) / 4 * (j >= traced)                 # leaf pull, plus the branch's own heading
            if ds.min() > 60 or np.hypot(*v) < 1e-3:
                continue
            c = N[j] + 4 * v / np.hypot(*v)
            N.append(c), par.append(int(j)), lev.append(-1), limb.append("grown")
            kids[j] += 1
            i = len(N) - 1
            start[i] = 0 if kids[j] > 1 or j < traced else start[j] + 1
            bud[i] = True
            if j >= traced and start[j] % 4 != 3:                     # a twig may fork only every few steps
                bud[j] = False
            new += 1
        if not new:
            break
    n = len(N)
    N, par = np.array(N), np.array(par)
    tips = np.zeros(n)                                               # leaf load carried by each node
    ch = [[] for _ in range(n)]
    for i in range(1, n):
        ch[par[i]].append(i)
    order = topo(par)[::-1]
    for i in order:
        tips[i] += 1 if i >= traced else .25
        if par[i] >= 0:
            tips[par[i]] += tips[i]
    for i in topo(par):                                              # level: the heaviest child carries on, the others step down
        if lev[i] < 0:
            p = par[i]
            grown = [c for c in ch[p] if c >= traced]
            main = p >= traced and i == max(grown, key=lambda c: tips[c])
            lev[i] = min(lev[p] if main else max(lev[p] + 1, 2), 4)
    r = np.array(rad + [0.0] * (n - traced))
    for i in range(traced, n):
        r[i] = .45 * tips[i] ** .4                                    # pipe rule: thickness follows the leaves it feeds
    return dict(pos=N, parent=par, level=np.array(lev), radius=r, load=tips, traced=traced, limb=limb)


def topo(par):
    out, ch = [], [[] for _ in par]
    root = [i for i, p in enumerate(par) if p < 0]
    for i, p in enumerate(par):
        if p >= 0:
            ch[p].append(i)
    st = root[::-1]
    while st:
        i = st.pop()
        out.append(i)
        st += ch[i]
    return out


def save(t):
    json.dump(dict(pos=np.round(t["pos"], 3).tolist(), parent=t["parent"].tolist(), level=t["level"].tolist(), radius=np.round(t["radius"], 3).tolist(), traced=t["traced"]),
              open(OUT / "tree.json", "w"))


COL = {0: (60, 60, 255), 1: (0, 160, 255), 2: (0, 240, 255), 3: (90, 255, 90), 4: (255, 200, 60)}                                # BGR per level


def draw(img, pos, t, k, off=(0, 0), levels=range(5)):
    for i, p in enumerate(t["parent"]):
        if p >= 0 and t["level"][i] in levels:
            a, b = [tuple(int(round((pos[j][c] - off[c]) * k * 8)) for c in (0, 1)) for j in (p, i)]
            cv2.line(img, a, b, COL[int(t["level"][i])], max(1, int(3.4 - .7 * t["level"][i])), cv2.LINE_AA, 3)
    return img
