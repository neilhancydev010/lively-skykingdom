"""Where plants are, and how they divide into clumps and leaves. Poisson disk sampling with a fixed seed. No plant is added."""
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[1])]
from phase01_common import LAYERS, MASKS, ROOT, blur, cv2, load16, morph, np, poly, smooth
from scipy.spatial import cKDTree

from veg_config import *

OUT = ROOT / "assets/vegetation"


def poisson(mask, r, seed):
    """Points in the mask, never closer than r, with no gap wider than about 2r. Same seed, same points."""
    ys, xs = np.where(mask)
    o = np.random.default_rng(seed).permutation(len(xs))
    P = np.stack([xs[o], ys[o]], -1)
    g, cell, keep = {}, r / 2 ** .5, []
    for p in P:
        c = (int(p[0] / cell), int(p[1] / cell))
        if any((q := g.get((c[0] + i, c[1] + j))) is not None and (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2 < r * r for i in range(-2, 3) for j in range(-2, 3)):
            continue
        g[c] = p
        keep.append(p)
    return np.array(keep, np.float32).reshape(-1, 2)


def leaves(rgb, mask, seeds, rounds=4, k=9):
    """Cut the mask into leaf-sized pieces that follow the painted light and dark (seeded local clustering)."""
    ys, xs = np.where(mask)
    lab = cv2.cvtColor(rgb.astype(np.float32), cv2.COLOR_RGB2LAB)[ys, xs]
    P, C = np.stack([xs, ys], -1).astype(np.float32), seeds.copy()
    S = np.median(cKDTree(seeds).query(seeds, 2)[0][:, 1])
    L = np.zeros((len(C), 3), np.float32)
    L[:] = lab[cKDTree(P).query(C)[1]]
    for _ in range(rounds):
        d, n = cKDTree(C).query(P, k)
        cost = (d / S) ** 2 + ((lab[:, None] - L[n]) ** 2).sum(-1) / 14 ** 2
        a = n[np.arange(len(P)), cost.argmin(1)]
        c = np.maximum(np.bincount(a, minlength=len(C)), 1)[:, None]
        C2 = np.stack([np.bincount(a, P[:, i], len(C)) for i in (0, 1)], -1) / c
        L = (np.stack([np.bincount(a, lab[:, i], len(C)) for i in range(3)], -1) / c).astype(np.float32)
        C = np.where(c > 1, C2, C).astype(np.float32)
    out = np.full(mask.shape, -1, np.int32)
    out[ys, xs] = a
    return out, C


def layer(name):
    a = load16(LAYERS / (PLANTS[name]["file"] + ".png"))
    return a[..., :3], a[..., 3]


def plant_mask(name):
    """0 stone, bark, water; 1 leaf, petal, grass."""
    rgb, a = layer(name)
    if name in ("tree_leaves", "shrub"):
        m = np.ones_like(a)
        if name == "tree_leaves":                                      # limbs painted into this layer are bark, not leaves
            y, x = np.mgrid[:H, :W]
            bark = np.zeros((H, W), np.uint8)
            for n, (_, pts, r0, r1) in LIMBS.items():
                for i in range(len(pts) - 1):
                    cv2.line(bark, pts[i], pts[i + 1], 1, max(1, int(round(2.0 * (r0 + (r1 - r0) * i / (len(pts) - 1))))))
            L = rgb @ np.array([.2126, .7152, .0722], np.float32)
            busy = blur(np.abs(L - blur(L, 2.5)), 4) / (blur(L, 4) + .05)  # leaves are busy with light and dark, bark is even
            sunlit = blur(poly([(140, 158), (178, 150), (205, 137), (262, 146), (292, 190), (292, 220), (190, 220), (140, 182)]), 2)      # glare hides their pattern
            m = (1 - blur(bark, 1.5)) * np.maximum(smooth(busy, .07, .16), sunlit)
        if name == "shrub":
            m *= 1 - smooth(np.arange(H, dtype=np.float32), 726, 742)[:, None]
    else:
        lab = cv2.cvtColor(rgb.astype(np.float32), cv2.COLOR_RGB2LAB)
        green = smooth(-lab[..., 1] + .35 * np.maximum(lab[..., 2], 0), 3.5, 9)
        petal = smooth(np.hypot(lab[..., 1], np.minimum(lab[..., 2], 0)), 9, 18) * (lab[..., 2] < 0)
        m = np.maximum(green, petal)
        if name == "bank":
            sl = blur(load16(MASKS / "region_flower_slope.png"), 3)
            white = smooth(lab[..., 0], 45, 62) * (np.arange(W) < 262)
            tufts = blur(poly([(500, 612), (500, 560), (560, 560), (580, 596), (560, 612)]), 4)
            m = np.maximum(m, white) * np.maximum(sl, tufts)
        if name == "ruins_near":
            bush = blur(load16(MASKS / "region_bushes.png"), 4)
            m = np.maximum(m * bush, .05 * m)                    # ivy that clings to stone stays with the stone
            m[:, :48] *= smooth(np.arange(H, dtype=np.float32), 300, 345)[:, None]            # trunk
        if name == "near_flowers":
            glare = smooth(lab[..., 0], 55, 75) * smooth(lab[..., 2], 6, 14)                      # sunlit water held in this layer
            m = np.maximum(.75, m) * (1 - .8 * blur(glare, 3))
            held = blur(poly([(140, 758), (345, 758), (345, 800), (300, 806), (215, 803), (150, 800)]), 4)      # a strip of pool painted into this layer
            m *= 1 - .97 * np.clip(held * 1.15, 0, 1)
        if name == "pool_rim":
            m *= .9
        m = blur(blur(m, 1.5) > .30, 2.2) * np.maximum(m, .55) if name in ("bank", "pool_rim") else m
        m = blur(m, 2.0)
    m = m * blur(morph(a > .1, 7), 2)                                  # stay with the plant, plus room for its moving outline
    return np.clip(m, 0, 1).astype(np.float32)


def edge_fade():
    y, x = np.mgrid[:H, :W].astype(np.float32)
    return smooth(np.minimum(np.minimum(x, W - 1 - x), np.minimum(y, H - 1 - y)), 0, EDGE)
