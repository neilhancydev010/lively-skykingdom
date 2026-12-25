"""Phase 6, step 3: turn rig passes into light maps for the painting. .venv/bin/python scripts/lighting/light_maps.py [PASSDIR]
Reads assets/lighting/passes (seq: one frame in two; sun, sky, fast, off: single frames).
move_a, move_b, move_c.png  gain change = sum over k=1..4 of a_k cos(2 pi k T) + b_k sin(2 pi k T): whole cycles, so it loops exactly
fixed.png                   constant gain, stored as 0.5 + 4 (gain - 1)
All maps are ratios: 1 means "leave the painting alone"."""
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

import ambient_occlusion

ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "assets/lighting/passes"
OUT = ROOT / "assets/lighting"
H, W = 941, 1672
CYC = (1, 2, 3, 4)
SUN_SHARE = .62         # share of light on a sunlit surface that comes straight from the sun; the rest is sky and bounce
SHADOW_LIMIT = .30      # largest swing of any spot
SHAPE, SHAPE_LIMIT, TINT_LIMIT = .24, .09, .03
SOLID = ["01_mountain", "03_far_lands", "05_plateau", "06_castle_ruins", "09_ruins_near", "10_bank", "14_pool_rim", "15_shrub", "18_front_boulders", "19_near_flowers"]
LUM = np.array([.2126, .7152, .0722], np.float32)
g = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
fin = lambda a: np.nan_to_num(a.astype(np.float32))


def owner():
    """Which layer is in front at each pixel, and how much of it shows."""
    files = sorted((ROOT / "assets/layers").glob("[0-9][0-9]_*.png"))
    own, vis = np.zeros((H, W), int), np.ones((H, W), np.float32)
    names = [f.stem for f in files]
    for i, f in enumerate(files):
        a = cv2.imread(str(f), -1)[..., 3] / 65535
        own[a > .5] = i
        vis = np.where(a > .5, a, vis * (1 - a))
    return own, vis.astype(np.float32), names


def main():
    files = sorted((SRC / "seq").glob("sun_*.npz"))
    fr = np.array([int(f.stem[-4:]) for f in files])

    def rd(f):
        d = np.load(f)
        c = fin(d["Cover"])[..., 0]
        s = (fin(d["Shadow"])[..., 0] - (1 - c)) / np.maximum(c, .05)
        o = fin(d["Ambient_Occlusion"])[..., 0] / np.maximum(c, .05)
        return np.clip(s, 0, 1), np.clip(o, 0, 1), c
    with ThreadPoolExecutor(4) as ex:
        sh, ao, co = (np.stack(x) for x in zip(*ex.map(rd, files)))
    own, vis, names = owner()
    sure = (co.min(0) > .6).astype(np.float32)          # the same thing stays in this pixel for the whole loop
    edge = np.zeros((H, W), np.uint8)                   # outlines between layers move with the plant: that is not a shadow
    edge[:, 1:] |= own[:, 1:] != own[:, :-1]
    edge[1:] |= own[1:] != own[:-1]
    sure *= cv2.dilate(edge, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) == 0
    sun, sky, fast, off = (np.load(SRC / f"single/{n}_0040.npz") for n in ("sun", "sky", "fast", "off"))
    E1, E2 = fin(sun["Diffuse_Direct"]), fin(sky["Diffuse_Direct"])
    open_sun = (E1 @ LUM) / np.maximum(sh[np.abs(fr - 40).argmin()], .08)      # sunlight if nothing stood in the way
    open_sun = np.clip(open_sun / np.percentile(open_sun[sure > 0], 90), 0, 1)
    ph = 2 * np.pi * np.outer(CYC, (fr - 1) / 150)
    basis = np.concatenate([np.cos(ph), np.sin(ph)]) * 2 / len(fr)
    share = SUN_SHARE * g(open_sun, 2)
    mean = sh.mean(0)
    lit = 1 - share + share * mean
    C = np.stack([(b[:, None, None] * sh).sum(0) for b in basis]) * share / lit
    A = np.stack([(b[:, None, None] * ao).sum(0) for b in basis]) * .5
    soft = lambda q: np.stack([g(x * sure, 1.3) / np.maximum(g(sure, 1.3), .25) for x in q]) * g(sure, 1.0)
    C, A = soft(C), soft(A)
    M = C + A
    swing = np.sqrt((M ** 2).sum(0)) * 1.6
    M *= np.minimum(1, SHADOW_LIMIT / np.maximum(swing, 1e-6))

    # ---- fixed part
    paint = cv2.imread(str(ROOT / "assets/source/source.png"))[..., ::-1].astype(np.float32) / 255
    P = np.log((paint ** 2.2) @ LUM + .01)
    B = fin(fast["Combined"]) - fin(off["Combined"])
    alb = np.maximum(fin(sun["Diffuse_Color"]), .03)
    E = E1 + E2 + np.clip(B / alb, -.1, .1)
    E = np.maximum(E, .02)
    fixed = np.ones((H, W, 3), np.float32)
    aom = ao.mean(0)
    for i, n in enumerate(names):
        if n not in SOLID:
            continue
        k = ((own == i) * (vis > .9) * sure).astype(np.float32)
        if k.sum() < 50:
            continue
        nb = lambda a, s: g(a * k, s) / np.maximum(g(k, s), 1e-3)
        s = 22
        e = np.log(E @ LUM)
        e = g(e, 1.2)
        d, p = e - nb(e, s), P - nb(P, s)
        cor = nb(d * p, 7) / np.sqrt(nb(d * d, 7) * nb(p * p, 7) + 1e-6)          # does the shape's light agree with the painter's?
        agree = np.clip((cor - .05) / .35, 0, 1) * (d * p > 0)
        w = g(agree.astype(np.float32), 1.5) * k * cv2.erode(k, np.ones((3, 3)))
        inside = g(cv2.erode(k, np.ones((5, 5))), 1.5)
        gain = np.exp(np.clip(SHAPE * d, -SHAPE_LIMIT, SHAPE_LIMIT) * w * inside)
        hue = np.log(E / (E @ LUM)[..., None])
        hue = np.stack([hue[..., c] - nb(hue[..., c], 60) for c in range(3)], -1)
        tint = np.exp(np.clip(.20 * hue, -TINT_LIMIT, TINT_LIMIT) * inside[..., None] * k[..., None])
        occ = 1 + (ambient_occlusion.fixed(aom, nb) - 1) * inside
        far = .5 if i < 9 else 1.0
        tint = tint if i >= 9 else 1.0              # the far relief is too rough to say which face looks at the sun
        fixed = np.where(k[..., None] > 0, 1 + far * (gain[..., None] * tint * occ[..., None] - 1), fixed)
        # no change of overall level inside a layer
        q = k > 0
        fixed[q] /= ((paint[q] ** 2.2 * fixed[q]) @ LUM).sum() / ((paint[q] ** 2.2) @ LUM).sum()
    u16 = lambda a: np.clip(a * 65535 + .5, 0, 65535).astype(np.uint16)
    enc = .5 + 1.5 * M
    for n, ch in (("move_a", (0, 1, 2)), ("move_b", (3, 4, 5)), ("move_c", (6, 7, 7))):
        cv2.imwrite(str(OUT / f"{n}.png"), u16(np.stack([enc[c] for c in ch], -1))[..., ::-1])
    cv2.imwrite(str(OUT / "fixed.png"), u16(.5 + 4 * (fixed - 1))[..., ::-1])
    np.savez_compressed(OUT / "rest.npz", shadow=mean.astype("f2"), ao=aom.astype("f2"), swing=(np.sqrt((M ** 2).sum(0)) * 1.4).astype("f2"), sure=sure.astype("u1"))
    a = np.abs(M).sum(0)
    print(f"MAPS moving shade: {int((a > .01).sum())} px change by over 1%, strongest {a.max():.3f}; fixed gain {fixed.min():.3f} to {fixed.max():.3f}, mean {fixed.mean():.5f}, over 1% on {(np.abs(fixed - 1).max(-1) > .01).mean() * 100:.1f}% of the picture")


main()
