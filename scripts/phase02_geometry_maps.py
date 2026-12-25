#!/usr/bin/env python3
"""Phase 2, step 1: a distance map for each layer. Reads Phase 1 assets, writes only assets/geometry/.

R = log distance between the layer's near and far limits, G = fine relief (0.5 = none).
Distances are plausible stage distances in metres, not measurements. Near ground is calibrated on the
pool, taken as a flat plane CAM_H below the camera; beyond the ledge distances are placed by hand.
"""
import json

from scipy import ndimage as ndi

from phase01_common import *

OUT = ROOT / "assets/geometry"
OUT.mkdir(exist_ok=True)
F_PX = (W / 2) / np.tan(np.radians(50 / 2))       # 50 degree lens: an assumption, the picture does not say
HORIZON, CAM_H = 478.0, 2.2
ids = json.load(open(MASKS / "semantic_ids.json"))
lab = cv2.imread(str(MASKS / "semantic_ids.png"), 0)
M = {n: lab == v for n, v in ids.items()}
D = load16(DEPTH / "depth_raw_da2.png")
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32) + .5
plane = CAM_H * F_PX / np.maximum(yy - HORIZON, 1)
# The model gives inverse distance up to scale and offset; the pool plane fixes both.
p = morph(M["pool"], -6)
s, t = np.polyfit(1 / plane[p], D[p], 1)
r = np.corrcoef(1 / plane[p], D[p])[0, 1]
# Far from the pool the fit runs out, so inverse distance eases off instead of being cut.
near_z = np.clip(1 / (.012 * np.logaddexp(0, (D - t) / s / .012)), 3, 130).astype(np.float32)
print(f"pool fit: correlation {r:.3f}")
print("near distances", {n: round(float(np.median(near_z[M[n]])), 1) for n in
      ("near_flowers", "front_boulders", "pool", "pool_rim", "shrub", "boulders", "flower_slope", "tree", "ledge", "arches", "bushes")})


def union(*n):
    return np.any([M[i] for i in n], 0)


def spread(z, known, soft=2.0):
    """Extend a layer's distances under whatever hides it, then smooth lightly."""
    k = morph(known, -2)
    k = k if k.sum() > 40 else known
    lz = np.repeat(np.log(z)[..., None], 3, 2)
    lo, hi = lz[k].min(), lz[k].max() + 1e-4
    return np.exp(blur(fill((lz - lo) / (hi - lo), k)[..., 0], soft) * (hi - lo) + lo)


def puff(m, width):
    """Rounded profile, 0 at the outline and 1 at `width` pixels inside."""
    u = np.clip(ndi.distance_transform_edt(m) / width, 0, 1)
    return blur(np.sqrt(1 - (1 - u) ** 2), 1.5)


lip = np.interp(xx[0], [735, 900, 1110, 1280, 1390, 1500, 1671], [412, 416, 445, 439, 440, 455, 450])[None].astype(np.float32)
rng = np.random.default_rng(11)
wob = blur(rng.standard_normal((H, W)), 28)
right = smooth(xx + 22 * wob / wob.std(), 1420, 1580)      # the right-hand cliff comes forward gradually, not along a ruled line


def cue(m, wide, lim=2.0):
    """Medium-scale shape from the depth model, -1 to 1, positive = nearer."""
    d = fill(np.repeat(D[..., None], 3, 2), morph(m, -2))[..., 0]
    d = blur(d, 4) - blur(d, wide)
    return np.clip(d / d[m].std() / lim, -1, 1) * blur(morph(m, -4), 4)


ground = 420 - 100 * right + 300 * smooth(lip - yy, 0, 95)          # cliff edge, then land running back to the hill
ground = np.where(M["valley_woods"], 540, ground)
ground = ground - 14 * puff(union("plateau", "river_strip", "fall_right", "fall_centre", "castle"), 45)
ground = ground - 9 * cue(M["plateau"], 40)

far = np.full((H, W), 1100, np.float32)
far = np.where(M["islands"], np.where(morph(poly(O["islands"][1]), 5), 930, 1150), far)
far = np.where(M["far_ridge"], 1250, far) - 22 * puff(union("islands", "far_cliff", "far_ridge"), 22)
sea = np.clip(60 * F_PX / np.maximum(yy - HORIZON, 1), 560, 1250)    # the cloud bank lies like a floor
fz = lambda *n: spread(ground, union(*n))
base = fz("plateau", "river_strip", "valley_woods")

# Limbs are given a round section whose radius matches their width on screen.
limb = load16(MASKS / "layer_tree_limbs.png") > .5
dt = ndi.distance_transform_edt(limb).astype(np.float32)
R = np.maximum(cv2.dilate(dt, np.ones((25, 25))), 1)
tz = float(np.median(near_z[M["tree"]]))
tree_z = tz * (spread(near_z, M["tree"], 8) / tz) ** .35       # the model overstates how deep the canopy runs
limb_z = tree_z - np.sqrt(np.maximum(R ** 2 - (R - np.minimum(dt, R)) ** 2, 0)) * tz / F_PX
clumps = blur(rng.standard_normal((H, W)), 16)
clumps = np.clip(clumps / clumps.std() / 2, -1, 1)

# Each fall hangs as one upright sheet just in front of its cliff, slightly rounded across its width.
fall_z = base.copy()
for n, (a, b) in {"fall_left": (690, 797), "fall_broken": (797, 862), "fall_centre": (862, 930), "fall_right": (1240, 1420)}.items():
    fall_z[:, a:b] = np.percentile(base[M[n]], 30)
cf = load16(MASKS / "layer_cloud_front.png")
cm = load16(MASKS / "layer_cloud_mid.png")
Z = {
    "sky": np.full((H, W), 3000, np.float32),
    "mountain": spread(1500 + 500 * smooth(330 - yy, 0, 190), M["mountain"]) - 70 * puff(M["mountain"], 60) - 35 * cue(M["mountain"], 50),
    "cloud_mid": 1330 - 60 * blur(cm, 5),
    "far_lands": spread(far, union("islands", "far_ridge", "far_cliff", "fall_far"), 3),
    "cloud_sea": spread(sea, M["cloud_sea"], 6),
    "plateau": base,
    "castle_ruins": np.where(xx < 1380, 640 - 14 * puff(M["castle"], 26), 335 - 2.5 * puff(M["ruins_right"], 9)),
    "falls": fall_z * .97 - 3 * puff(union("fall_right", "fall_centre", "fall_left", "fall_broken"), 14),
    "cloud_front": blur(base, 30) * .90 - 16 * blur(cf, 9),
    "ruins_near": spread(near_z, union("arches", "bushes", "ledge"), 4) - .45 * puff(M["arches"], 12),
    "bank": spread(near_z, union("flower_slope", "boulders"), 4),
    "pool": np.clip(plane, 6, 60),
    "cascade": spread(near_z, union("boulders")) * .985,
    "lily_pads": np.clip(plane, 6, 60) * .995,
    "pool_rim": spread(near_z, M["pool_rim"], 4),
    "shrub": spread(near_z, M["shrub"], 4) - .15 * clumps,
    "tree_limbs": limb_z,
    "tree_leaves": tree_z - .25 + .3 * clumps,
    "front_boulders": spread(near_z, M["front_boulders"], 3),
    "near_flowers": spread(near_z, M["near_flowers"], 4),
}
# Fine relief: band-passed brightness of the painting. A stand-in for height, not a measurement.
# Amplitude is a share of distance: .0055 is about 10 pixels deep, in proportion to bumps 10 to 30 pixels wide.
RELIEF = {"mountain": .0055, "far_lands": .003, "plateau": .0055, "castle_ruins": .0035, "ruins_near": .0035, "bank": .0045,
          "pool_rim": .0045, "front_boulders": .0045, "tree_limbs": .002, "cloud_front": .004, "cloud_sea": .004, "cloud_mid": .004}
names = [n[3:-4] for n in json.load(open(LAYERS / "stack.json"))["back_to_front"]]
meta = {"f_px": float(F_PX), "horizon": HORIZON, "cam_h": CAM_H, "layers": {}}
last = 1e9
for i, n in enumerate(names):
    x = load16(LAYERS / f"{i:02d}_{n}.png")
    z = np.maximum(Z[n], 2.5).astype(np.float32)
    seen = x[..., 3] > .02
    lo, hi = float(z[seen].min()) * .97, float(z[seen].max()) * 1.03
    e = np.clip(np.log(z / lo) / np.log(hi / lo), 0, 1)
    g = np.full((H, W), .5, np.float32)
    if n in RELIEF:
        l = lum(x[..., :3])
        b = blur(l, 1.6) - blur(l, 14)
        g = .5 + .5 * np.clip(b / (3 * b[seen].std()), -1, 1) * blur(morph(seen, -3), 2)
    save16(OUT / f"{n}.png", np.dstack([e, g, np.zeros_like(e)]))
    sort = min(float(np.median(z[seen])), last * .985)
    last = sort
    meta["layers"][n] = dict(index=i, near=lo, far=hi, sort=sort, relief=RELIEF.get(n, 0.0))
    step = np.abs(np.diff(np.log(z), axis=1))[seen[:, 1:] & seen[:, :-1]]
    print(f"{i:2d} {n:15s} {lo:7.1f} to {hi:7.1f} m   sort {sort:7.1f}   steepest step {100*step.max():.1f}% per px")
# The separate handles for painted water sit over their own layer; use them only where that layer is solid.
for part, src in (("river_strip", "05_plateau"), ("fall_far", "03_far_lands")):
    save16(OUT / f"handle_{part}.png", load16(MASKS / f"region_{part}.png") * (load16(LAYERS / f"{src}.png")[..., 3] > .999))
json.dump(meta, open(OUT / "geometry.json", "w"), indent=1)
