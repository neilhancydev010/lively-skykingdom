#!/usr/bin/env python3
"""Phase 1, step 3: refined relative depth, flow maps, region masks and the 1920x1080 composite.

Depth is relative order (1 near, 0 far), not distance. Near ground keeps the model's shape;
everything beyond is placed by hand, with a trace of the model's local shape.
Flow: R and G hold direction (0.5 = still, G up = down the picture), B holds speed.
"""
import json

from phase01_common import *

I = source()
ids = json.load(open(MASKS / "semantic_ids.json"))
lab = cv2.imread(str(MASKS / "semantic_ids.png"), 0)
M = {n: lab == v for n, v in ids.items()}
D = load16(DEPTH / "depth_raw_da2.png")
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
layer = lambda n: load16(MASKS / f"layer_{n}.png")

# ---- region masks
for n, m in M.items():
    save16(MASKS / f"region_{n}.png", blur(m, .6))
sky = M["sky"]
b = I[..., 2] - I[..., 0]
cx, cy, r = PLANET
cloud = smooth(blur(.62 * lum(I) - 1.0 * b, 1.5), .02, .30) * blur(sky, 1)
disc = np.clip(r - np.hypot(xx - cx, yy - cy) + .5, 0, 1) * sky
planet = disc * (1 - cloud) * smooth(1330 - xx, 0, 60)
cumulus = blur(poly([(1200,172),(1300,145),(1395,115),(1405,60),(1450,0),(1671,0),(1671,240),(1400,238),(1300,200)]) & sky, 6)
cloud = np.maximum(cloud, cumulus * sky)          # keep shaded cloud bodies moving with their bright tops
cloud = cloud * (1 - smooth(blur(planet, 2), .2, .8))
save16(MASKS / "motion_sky_clouds.png", cloud)
save16(MASKS / "fixed_planet.png", planet)
box = blur(poly([(0, 530), (62, 530), (62, 575), (0, 575)], [(22, 778), (110, 778), (110, 835), (22, 835)]), 4)
violet = smooth(I[..., 2] - np.maximum(I[..., 1], I[..., 0] * .95), .02, .12) * box
save16(MASKS / "glow_flowers.png", blur(violet, .7))

# ---- depth
d = np.zeros((H, W), np.float32)
local = D - blur(D, 25)
near_names = ["ledge", "flower_slope", "boulders", "pool_rim", "shrub", "bushes", "arches", "tree", "pool",
              "front_boulders", "near_flowers", "lily_pads", "cascade"]
nearm = np.any([M[n] for n in near_names], 0)
put = lambda n, v: d.__setitem__(M[n], np.broadcast_to(v, (H, W))[M[n]])
put("sky", .01 + .015 * cloud)
put("mountain", .05 + .1 * local)
put("islands", np.where(morph(poly(O["islands"][1]), 5), .115, .085))
put("far_ridge", .09)
put("far_cliff", .10)
put("fall_far", .101)
put("cloud_sea", .09 + .12 * smooth(yy, 400, 760))
face = .19 + .05 * smooth(xx, 1380, 1480) + .02 * smooth(yy, 372, 470)
put("plateau", face + .15 * local)
put("valley_woods", .175 + .02 * smooth(yy, 620, 760))
put("castle", .165)
put("ruins_right", .235)
for n in ("river_strip", "fall_right", "fall_centre", "fall_left", "fall_broken"):
    put(n, .205)
nv = np.clip((D - .11) / (1 - .11), 0, 1)
d[nearm] = (.30 + .70 * nv)[nearm]
# Water is a plane: smooth ramp from far shore to near edge.
pool = M["pool"] | M["lily_pads"]
A = np.c_[xx[pool], yy[pool], np.ones(pool.sum())]
sol = np.linalg.lstsq(A, d[pool], rcond=None)[0]
d[pool] = sol[0] * xx[pool] + sol[1] * yy[pool] + sol[2]
fa = layer("cloud_front")
d = np.where(nearm, d, d + .02 * fa)
save16(DEPTH / "depth_refined.png", np.clip(d, 0, 1))
order = ["sky", "mountain", "far_ridge", "far_cliff", "castle", "plateau", "ledge", "shrub", "near_flowers"]
med = {n: round(float(np.median(d[M[n]])), 3) for n in order + ["islands", "tree", "arches", "pool"]}
print("median depth", med)
assert all(med[a] < med[b] for a, b in zip(order, order[1:])), "depth order is wrong"

# ---- flow
def pack(vx, vy, speed, path):
    n = np.maximum(np.hypot(vx, vy), 1e-6)
    save16(path, np.dstack([.5 + .5 * vx / n * (speed > 0), .5 + .5 * vy / n * (speed > 0), speed]))
    return vx / n * speed, vy / n * speed


vx, vy, sp = (np.zeros((H, W), np.float32) for _ in range(3))
for n in ("fall_right", "fall_centre", "fall_left", "fall_broken", "fall_far", "cascade"):
    m = morph(M[n], 4)
    rows = np.where(M[n].any(1))[0]
    l = np.array([np.where(M[n][y])[0].min() for y in rows], np.float32)
    rr = np.array([np.where(M[n][y])[0].max() for y in rows], np.float32)
    k = cv2.getGaussianKernel(31, 8).ravel()
    sm = lambda a: np.convolve(np.pad(a, 15, mode="edge"), k, "valid")
    dl, dr = np.gradient(sm(l)), np.gradient(sm(rr))
    yi = np.clip(yy.astype(int) - rows[0], 0, len(rows) - 1)
    u = np.clip((xx - l[yi]) / np.maximum(rr[yi] - l[yi], 1), 0, 1)
    slope = np.clip((1 - u) * dl[yi] + u * dr[yi], -.6, .6)
    fall = np.clip((yy - rows[0]) / len(rows), 0, 1)
    vx[m], vy[m] = slope[m], 1
    sp[m] = (.35 + .65 * np.sqrt(fall))[m]        # water gathers speed as it drops
r_ = morph(M["river_strip"], 1)
vx[r_] = np.clip((1332 - xx) / 90, -1, 1)[r_]     # towards the lip of the right fall
vy[r_], sp[r_] = .25, .25
p_ = M["pool"]
rx, ry = xx - 474, (yy - 703) * 3.2               # rings spread from the cascade foot, flattened by perspective
q = np.hypot(rx, ry) + 1
ring = np.exp(-q / 110)
persp = smooth(yy, 700, 940)
vx[p_] = (.35 + rx / q * ring * 2)[p_]
vy[p_] = (.02 + ry / q * ring * .8)[p_]
sp[p_] = (.04 + .08 * persp + .25 * ring)[p_]
W1 = pack(vx, vy, sp, MASKS / "flow_water.png")

ax, ay, asp = np.ones((H, W), np.float32), np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
asp += .20 * cloud * (.6 + .4 * smooth(yy, 0, 330))
asp = np.maximum(asp, .28 * layer("cloud_mid"))
asp = np.maximum(asp, np.where(M["cloud_sea"], .40, 0))
asp = np.maximum(asp, .55 * fa * ~nearm)
for x0, y0, s in ((1335, 700, 70), (888, 595, 40), (742, 525, 45), (474, 700, 14)):   # mist lifts, spreads, then joins the breeze
    g = np.exp(-(((xx - x0) / (1.6 * s)) ** 2 + ((yy - y0) / s) ** 2))
    ax += g * np.clip((xx - x0) / s, -1, 1) * 1.2
    ay -= g * 1.1
    asp = np.maximum(asp, g * .5 * ((~nearm) | (x0 == 474)))
W2 = pack(ax, ay, asp, MASKS / "flow_air.png")

ims = []
for (fx, fy), step, t in ((W1, 15, "water"), (W2, 34, "air")):
    im = np.ascontiguousarray((I * 130).astype(np.uint8))
    for y in range(step // 2, H, step):
        for x in range(step // 2, W, step):
            s = float(np.hypot(fx[y, x], fy[y, x]))
            if s > .03:
                k = (10 + 16 * s) / s * (step / 24)
                c = cv2.applyColorMap(np.uint8([[int(80 + 175 * min(s, 1))]]), cv2.COLORMAP_TURBO)[0, 0, ::-1]
                cv2.arrowedLine(im, (x, y), (int(x + fx[y, x] * k), int(y + fy[y, x] * k)), tuple(int(v) for v in c), 2, cv2.LINE_AA, tipLength=.4)
    if t == "water":                              # the river strip is thinner than the arrow grid
        for x in range(1272, 1412, 14):
            cv2.arrowedLine(im, (x, 434), (int(x + 34 * fx[434, x]), int(434 + 34 * fy[434, x])), (255, 240, 90), 1, cv2.LINE_AA, tipLength=.4)
    ims.append(im.astype(np.float32) / 255)
save8(PREV / "flow-water.png", ims[0])
save8(PREV / "flow-air.png", ims[1])
g = np.clip(d, 0, 1) ** .55
save8(PREV / "depth-refined.png", np.vstack([np.repeat((np.clip(D, 0, 1) ** .55)[..., None], 3, 2), np.repeat(g[..., None], 3, 2)]))
save8(PREV / "special-masks.png", np.hstack([np.repeat(z[..., None], 3, 2)[::2, ::2] for z in (cloud, planet, violet)]))

# ---- 1920x1080 working composite: rebuild at source size, then scale once
from phase01_check import comp, names
full = comp(range(len(names)))
up = lambda a: to_srgb(np.clip(cv2.resize(to_lin(a), (1920, 1080), interpolation=cv2.INTER_LANCZOS4), 0, 1))
C = up(full)
save16(LAYERS / "composite_1920.png", C)
e = np.abs(C - up(I))
print("1920x1080 composite vs scaled source: mean %.6f max %.5f (1/255 = 0.0039)" % (e.mean(), e.max()))
rs = lambda a: cv2.resize(a, (1920, 1080), interpolation=cv2.INTER_LINEAR)
Z = np.zeros((1080, 1920, 3), np.float32)
from phase01_check import LY
for F, a in LY:
    Z = rs(F * a[..., None]) + Z * (1 - rs(a)[..., None])
e = np.abs(to_srgb(Z) - to_srgb(rs(to_lin(I)))).max(-1)
print("for Phase 2, layers scaled one by one instead: mean %.5f, pixels over 0.05: %.2f%%" % (e.mean(), 100 * (e > .05).mean()))
