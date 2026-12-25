#!/usr/bin/env python3
"""Phase 1, step 2: soft mattes, hidden-area fills and the layer stack.

Layers are peeled front to back in linear light. At each step
    P = a*F + (1-a)*B
holds exactly: a is the matte, B the filled background, F the solved layer colour.
Run after phase01_masks.py.
"""
import json

from scipy import ndimage as ndi

from phase01_common import *

I = source()
P0 = to_lin(I)
L = lum(I)
ids = json.load(open(MASKS / "semantic_ids.json"))
lab = cv2.imread(str(MASKS / "semantic_ids.png"), 0)
M = {n: lab == v for n, v in ids.items()}


def union(names):
    return np.any([M[n] for n in names], 0)


# name, semantic regions, matte kind; back to front
STACK = [
    ("sky", ["sky"], "base"),
    ("mountain", ["mountain"], "edge"),
    ("cloud_mid", [], "cloud"),
    ("far_lands", ["islands", "far_ridge", "far_cliff", "fall_far"], "edge"),
    ("cloud_sea", ["cloud_sea"], "fade"),
    ("plateau", ["plateau", "valley_woods", "river_strip"], "edge"),
    ("castle_ruins", ["castle", "ruins_right"], "edge"),
    ("falls", ["fall_right", "fall_centre", "fall_left", "fall_broken"], "fall"),
    ("cloud_front", [], "cloud"),
    ("ruins_near", ["arches", "bushes", "ledge"], "leaf"),
    ("bank", ["flower_slope", "boulders"], "leaf"),
    ("pool", ["pool"], "edge"),
    ("cascade", ["cascade"], "edge"),
    ("lily_pads", ["lily_pads"], "edge"),
    ("pool_rim", ["pool_rim"], "leaf"),
    ("shrub", ["shrub"], "leaf"),
    ("tree_limbs", ["tree_limbs"], "leaf"),
    ("tree_leaves", ["tree"], "leaf"),
    ("front_boulders", ["front_boulders"], "edge"),
    ("near_flowers", ["near_flowers"], "leaf"),
]
LIMB = poly([(0,150),(60,130),(100,108),(120,80),(130,0),(152,0),(150,50),(140,92),(175,98),(200,85),(225,60),(262,44),(290,40),(300,50),(262,58),(235,78),(212,103),(236,112),(236,134),(200,140),(150,160),(110,180),(70,205),(50,230),(0,300)],
            [(455,68),(480,75),(510,92),(560,97),(605,100),(640,106),(640,112),(600,108),(555,106),(505,100),(470,84)])
M["tree_limbs"] = M["tree"] & LIMB & (blur(L, 1) < .5)
M["tree"] = M["tree"] & ~M["tree_limbs"]
# Thin bark strips and specks beside a limb move with the limb; only solid leaf masses count as leaves there.
solid_leaf = morph(morph(M["tree"], -4), 4)
strip = M["tree"] & ~solid_leaf & morph(M["tree_limbs"], 9)
M["tree_limbs"] |= strip
M["tree"] &= ~strip

names = [s[0] for s in STACK]
owner = np.zeros((H, W), np.int32)                # which layer each pixel is seen in
for k, (_, regs, _) in enumerate(STACK):
    if regs:
        owner[union(regs)] = k
owner0 = owner.copy()
is_near = owner0 >= names.index("ruins_near")



def cloud_matte(name, P):
    """Brightness matte inside a hand-placed zone, read from the picture with nearer layers already removed."""
    c = blur(lum(to_srgb(P)), 1.2)
    if name == "cloud_front":
        z = blur(poly(*CLOUD_FRONT), 5) * (1 - blur(poly(*SUNLIT_ROCK), 3))
        return smooth(c, .36, .60) * smooth(z, .1, .9)
    return smooth(c, .47, .68) * smooth(blur(poly(*CLOUD_MID), 3), .15, .9)


soft = {}
# Broad fade where the plateau's haze meets the cloud bank: there is no real edge there.
haze_seam = blur(poly([(845, 575), (905, 575), (905, 790), (835, 790)]), 8)


def matte(kind, name, m, P, B):
    if kind == "cloud":
        return soft[name]
    if kind == "fall":
        return np.clip(guided(I, blur(m, 1), 5, 4e-4), 0, 1) * smooth(blur(m, 2), .08, .6)
    if kind == "fade":
        top = smooth(blur(m, 14), .15, .85)
        return np.where(morph(m, 40), top, 0)
    g = np.clip(guided(I, m.astype(np.float32), 3 if kind == "edge" else 2, 1e-4), 0, 1)
    g[morph(m, -3)] = 1
    g[~morph(m, 3)] = 0
    if kind == "edge":
        return g * (1 - haze_seam) + blur(m, 14) * haze_seam if name == "plateau" else g
    # leaf: place each pixel on the line from the background to the nearby leaf colour
    core = morph(m, -2)
    F = fill(P, core)
    F = np.where(core[..., None], blur(P * core[..., None], 3) / np.maximum(blur(core, 3), 1e-3)[..., None], F)
    v = F - B
    t = ((P - B) * v).sum(-1) / np.maximum((v * v).sum(-1), 2e-3)
    conf = smooth(np.sqrt((v * v).sum(-1)), .06, .22)      # low contrast: trust the outline instead
    a = conf * np.clip(t, 0, 1) + (1 - conf) * g
    a[morph(m, -3)] = 1
    a[~morph(m, 3)] = 0
    return a


P, T = P0.copy(), np.ones((H, W), np.float32)     # T: how much of this depth is still seen from the front
removed = np.zeros((H, W), bool)
report = {}
for k in range(len(STACK) - 1, 0, -1):
    name, regs, kind = STACK[k]
    if kind == "cloud":
        soft[name] = cloud_matte(name, P)
    m = owner == k if regs else soft[name] > .5
    leafy = kind == "leaf"
    if regs:                                       # give the uncovered pixels to the nearest layer behind
        ok = [j for j in np.unique(owner[~m]) if j < k]
        src = np.isin(owner0, ok)
        if name == "tree_leaves":
            limb = src & (owner0 == names.index("tree_limbs"))
            src &= ~limb
        far, at = ndi.distance_transform_edt(~src, return_indices=True)
        new = owner0[at[0], at[1]]
        # Distant layers get 70 px of padding; deeper hidden areas fall to the cloud bank or sky.
        deep = (far > 70) & (new < names.index("ruins_near"))
        yy = np.arange(H)[:, None]
        new = np.where(deep, np.where((yy > 440) & (k > names.index("cloud_sea")), names.index("cloud_sea"), 0), new)
        if name == "tree_leaves":
            new = np.where(morph(limb, 10) & solid_leaf, names.index("tree_limbs"), new)
        owner = np.where(m, new, owner)
    band = morph(m, 6 if leafy else 3)
    removed |= m
    touch = band | (T < 1e-3) | ((soft[name] > 0) if kind == "cloud" else False) | (morph(m, 40) if kind == "fade" else False)
    B = P.copy()
    if name == "plateau":
        touch |= haze_seam > .01
    halo = morph(m, 6 if leafy else 2)
    for j in np.unique(owner[touch]):
        if j >= k:
            continue
        zone_j = touch & (owner == j)
        seen = owner0 == j
        if names[j] in ("plateau", "falls") and "cloud_front" in soft:   # do not learn cliff colours from cloud
            seen &= soft["cloud_front"] < .03
        if names[j] == "mountain" and "cloud_mid" in soft:
            seen &= soft["cloud_mid"] < .03
        clean = seen & ~halo & (np.abs(P - P0).max(-1) < 1e-6)
        if clean.sum() < 50:
            clean = seen & ~m
        if clean.sum() < 20:
            continue
        est = fill(P, clean)
        if leafy:                                  # win back true background inside small gaps
            extra = seen & ~morph(m, 1) & (np.abs(to_srgb(P) - to_srgb(est)).max(-1) < .07)
            est = fill(P, clean | extra)
        B[zone_j] = est[zone_j]
    a = matte(kind, name, m, P, B)
    if leafy:                                      # sharpening halos around leaves travel with the leaf
        a = np.where(band & (np.abs(P - B).max(-1) > .004), np.maximum(a, .02), a)
    a = np.where(a < .015, 0, np.where(a > .985, 1, a)).astype(np.float32)
    hidden = T < 1e-3
    if kind in ("cloud", "fall", "fade") or name == "plateau":
        w = a if name != "plateau" else np.where(haze_seam > .01, a, 1)
        B = np.where(hidden[..., None], B, P + (B - P) * w[..., None])
    B = np.where(((a > 0) | hidden)[..., None], B, P)
    # Raise the matte just enough that the layer colour stays inside 0..1.
    need = np.maximum((B - P) / np.maximum(B, 1e-6), (P - B) / np.maximum(1 - B, 1e-6)).max(-1)
    a2 = np.where(a > 0, np.maximum(a, np.where(hidden, 0, np.clip(need, 0, 1))), 0).astype(np.float32)
    F = np.where((a2 > 0)[..., None], B + (P - B) / np.maximum(a2, 1e-6)[..., None], 0)
    F = np.where((a2 > 0)[..., None], np.clip(F, 0, 1), fill(F, a2 > .6))
    save16(LAYERS / f"{k:02d}_{name}.png", np.dstack([to_srgb(F), a2]))
    save16(MASKS / f"layer_{name}.png", a2)
    report[name] = dict(order=k, coverage=float(a2.mean()), raised=float(((a2 - a) > .1).mean()))
    T = T * (1 - a2)
    P = B.astype(np.float32)
save16(LAYERS / "00_sky.png", np.dstack([to_srgb(P), np.ones((H, W), np.float32)]))
save16(MASKS / "layer_sky.png", np.ones((H, W), np.float32))
json.dump({"space": "1672x941, sRGB-encoded colour, straight alpha, blend in linear light",
           "back_to_front": [f"{i:02d}_{n}.png" for i, n in enumerate(names)]},
          open(LAYERS / "stack.json", "w"), indent=1)
for n, r in report.items():
    print(f"{r['order']:2d} {n:15s} cover {r['coverage']:.3f}  matte raised on {r['raised']*100:.2f}%")

C = np.zeros_like(P0)
for i, n in enumerate(names):
    x = load16(LAYERS / f"{i:02d}_{n}.png")
    C = to_lin(x[..., :3]) * x[..., 3:] + C * (1 - x[..., 3:])
e = np.abs(to_srgb(C) - I)
print("rebuild error: mean %.6f max %.4f (1/255 = 0.0039)" % (e.mean(), e.max()))
