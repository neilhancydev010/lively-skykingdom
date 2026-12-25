"""Phase 4, step 2: real water waves for the pool. Run: .venv/bin/python scripts/water/pool_maps.py

Hundreds of small waves cross the pool in perspective. Each has a whole number of cycles in 5 s and the wavelength gravity
gives that period, so they travel at the right speed for their size. All waves with the same period add up to one
unmoving complex picture C, and the live ripple is simply  slope(t) = Re(C) cos(wt) + Im(C) sin(wt).
Eight stored pictures therefore replace hundreds of live waves, and the loop is exact.

waves_NN  slope of the surface, R,G across (cos, sin), B,A towards the camera (cos, sin). In px of reflection movement / RANGE
focus_N   curvature of the same waves near the shore, for caustics: R,G and B,A are two periods
"""
import json
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parents[1])]
from config import *
from phase01_common import LAYERS, MASKS, ROOT, blur, cv2, load16, lum, np, save16, save8, smooth, source, to_lin

OUT = ROOT / "assets/water"
geo = json.load(open(ROOT / "assets/geometry/geometry.json"))
F, HOR, CAM = geo["f_px"], geo["horizon"], geo["cam_h"]
ids = json.load(open(MASKS / "semantic_ids.json"))
lab = cv2.imread(str(MASKS / "semantic_ids.png"), 0)
X0, Y0, X1, Y1 = POOL_BOX
RANGE = 8.0
yy, xx = np.mgrid[Y0:Y1, X0:X1].astype(np.float32)
pool = (lab == ids["pool"])[Y0:Y1, X0:X1]
wat = pool | (lab == ids["lily_pads"])[Y0:Y1, X0:X1]
I = source()[Y0:Y1, X0:X1]

ground = lambda x, y: ((x - W / 2) / F * (F * CAM / (y - HOR)), F * CAM / (y - HOR))       # picture to pool surface, metres
gx, gy = ground(xx, yy)
fx, fy = ground(*np.float32(FOOT))
near = smooth(yy, 700, 930)                                    # 0 far bank, 1 nearest us
mx = CAM / (yy - HOR)                                         # metres per px across, and in depth
my = F * CAM / (yy - HOR) ** 2
inside = cv2.distanceTransform(pool.astype(np.uint8), cv2.DIST_L2, 5)
calm = smooth(inside, 0, 9)                                  # ripples die at the shore, and lookups can never reach past it
rng = np.random.default_rng(90)
r = np.hypot(gx - fx, gy - fy) + .12
ang = np.arctan2(gy - fy, gx - fx)
S, C = [], []
for i, n in enumerate(WAVES):
    w = 2 * np.pi * n / LOOP
    k = w * w / 9.81
    see = np.exp(-(k * np.abs(my) * .42) ** 2)                # waves too small to draw at this distance fade out: nothing can shimmer
    cx, cy, cc = (np.zeros(gx.shape, np.complex64) for _ in range(3))
    for _ in range(56):                                       # breeze from left to right, spread either side
        a = rng.normal(0, .75)
        A = rng.rayleigh(1) * np.exp(1j * rng.uniform(0, 2 * np.pi))
        # the reflected scene shifts with the slope, so amplitudes below are slopes, not heights
        wave = A * np.exp(1j * k * (np.cos(a) * gx + np.sin(a) * gy))
        cx += np.cos(a) * wave
        cy += np.sin(a) * wave
        cc += 1j * wave
    size = np.exp(-((np.log(n) - np.log(6.2)) / .48) ** 2)      # quick small ripples stay faint, or thin painted glints would flash
    norm = size / np.sqrt(56)
    ring = np.zeros_like(cx)
    if n >= 7:                                                # the cascade sends rings outwards
        wob = .35 * np.sin(3 * ang + n) + .25 * np.sin(5 * ang + 2 * n)
        ring = 1.5 * size * np.sqrt(.3 / (r + .3)) * np.exp(-r / 1.9) * np.exp(1j * (k * r + wob + n))
    vx = (cx * norm + ring * np.cos(ang)) * see
    vy = (cy * norm + ring * np.sin(ang)) * see
    S.append((vx, vy))
    C.append((cc * norm + 1j * ring) * see)

rms = lambda j: float(np.sqrt(sum((np.abs(s[j]) ** 2) for s in S)[(near > .6) & pool].mean() / 2))
qx, qy = RIPPLE_X / rms(0), RIPPLE_Y / rms(1)
amp = (.38 + .62 * near) * calm
peak = 0
for n, (vx, vy) in zip(WAVES, S):
    a = np.stack([vx.real * qx, vx.imag * qx, vy.real * qy, vy.imag * qy], -1) * amp[..., None] / RANGE
    peak = max(peak, float(np.abs(a).max()))
    save16(OUT / f"waves_{n:02d}.png", .5 + np.clip(a, -.999, .999) / 2)

# ---------------------------------------------------------------- where the reflected sun breaks into flecks, and the cascade's own reflection
L = lum(I)
warm = smooth(I[..., 0] - I[..., 2], .06, .30) * smooth(L, .30, .62)
sun = np.clip(blur(warm, 7) * 2.2, 0, 1) * calm * np.exp(-((xx - 275) / 105) ** 4)      # only the sun's own track, not bright clouds
glow = blur(L, 6)
save16(OUT / "pool_light.png", np.dstack([sun, smooth(glow, .16, .55) * calm, calm]))
v = np.clip((yy - 705) / 58, 0, 1)
xc = 477 + (yy - 705) * .28
refl = np.exp(-((xx - xc) / 13) ** 2) * smooth(yy, 704, 712) * (1 - smooth(yy, 735, 768)) * calm
u = np.clip((xx - xc) / 40 + .5, 0, 1)
save16(OUT / "pool_cascade.png", np.dstack([u, 1 - v, refl]))

# ---------------------------------------------------------------- foam at the cascade's foot: spreads outwards from it
fxp, fyp = FOOT
BX = (405, 694, 565, 742)
y2, x2 = np.mgrid[BX[1]:BX[3], BX[0]:BX[2]].astype(np.float32)
dx, dy = x2 - fxp - 2, (y2 - fyp) * 3.1
q = np.hypot(dx, dy)
th = (np.arctan2(dy, dx) / (2 * np.pi) + 1.25) % 1           # the seam points up, into the rock
P2 = (lab == ids["pool"])[BX[1]:BX[3], BX[0]:BX[2]]
shore = smooth(cv2.distanceTransform(P2.astype(np.uint8), cv2.DIST_L2, 5), 0, 2)
where = shore * np.exp(-(q / 34) ** 2)
save16(OUT / "foot_coords.png", np.dstack([th, np.clip(q / 90, 0, 1), where]))
n, m = 512, 384
from flow_map_system import plumes, shaped                     # same generators as the falls
f = shaped(rng, (n, m), 7, 13) + .8 * shaped(rng, (n, m), 3, 6)
lace = np.abs(shaped(rng, (n, m), 9, 16))                      # thin joined threads rather than dots
foam = smooth(f / f.std() - 1.1 * lace, .1, 1.5)
save16(OUT / "foot_foam.png", np.dstack([foam, .5 + shaped(rng, (n, m), 14, 30) / 8, foam])[::-1])

# ---------------------------------------------------------------- caustics: sunlight focused by the same waves on to wet, lit rock at the waterline
full = source()
wet = load16(ROOT / "assets/materials/splat_c.png")[..., 1]
rock = np.isin(lab, [ids[k] for k in ("boulders", "pool_rim", "front_boulders", "flower_slope")])
FP = (lab == ids["pool"]) | (lab == ids["lily_pads"])
dist, near_ix = cv2.distanceTransformWithLabels((~FP).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
lit = smooth(blur(lum(full), 1.5), .16, .42)
warmth = smooth(blur(full[..., 0] - full[..., 2], 3), -.02, .10)
where = rock * wet * lit * (.35 + .65 * warmth) * (1 - smooth(dist, 6, 24))
where = np.clip(blur(where, 1.1), 0, 1) * rock
# light bounced off the pool lands on rock above the waterline: read the waves at the mirrored point of the pool
ys, xs = np.where(FP)
at = np.zeros((near_ix.max() + 1, 2), np.float32)
at[near_ix[ys, xs]] = np.stack([xs, ys], -1)
shorept = at[near_ix]
py, px = np.mgrid[0:H, 0:W].astype(np.float32)
mirx = np.clip(shorept[..., 0] - (px - shorept[..., 0]) * 1.2, X0 + 1, X1 - 2)[Y0:Y1, X0:X1]
miry = np.clip(shorept[..., 1] - (py - shorept[..., 1]) * 1.2, Y0 + 10, Y1 - 2)[Y0:Y1, X0:X1]
pick = [WAVES.index(n) for n in (6, 9, 11, 13)]
gxm, gym = ground(mirx, miry)
fc = []
for j in pick:
    n = WAVES[j]
    k = (2 * np.pi * n / LOOP) ** 2 / 9.81
    c = np.zeros(gxm.shape, np.complex64)
    for _ in range(40):
        a = rng.normal(0, 1.0)
        c += rng.rayleigh(1) * np.exp(1j * (rng.uniform(0, 2 * np.pi) + 1.6 * k * (np.cos(a) * gxm + np.sin(a) * gym * .6)))
    fc.append(c / np.sqrt(np.mean(np.abs(c) ** 2)))
for i in (0, 2):
    a = np.stack([fc[i].real, fc[i].imag, fc[i + 1].real, fc[i + 1].imag], -1) / 4
    save16(OUT / f"focus_{i // 2}.png", .5 + np.clip(a, -1, 1) / 2)
save16(OUT / "caustic_where.png", np.repeat(where[Y0:Y1, X0:X1, None], 3, 2))
info = json.load(open(OUT / "water.json"))
info["pool"] = dict(box=list(POOL_BOX), range=RANGE, waves=list(WAVES), foot_box=list(BX))
json.dump(info, open(OUT / "water.json", "w"), indent=1)
print("peak single wave set %.2f of range | caustic area %d px, mean weight %.2f" % (peak, (where > .1).sum(), where[where > .1].mean()))
t = .3
sy = sum((v[1].real * np.cos(2 * np.pi * n * t) + v[1].imag * np.sin(2 * np.pi * n * t)) * qy for n, v in zip(WAVES, S)) * amp
print("reflection movement px: rms near %.2f, far %.2f, largest %.2f" % (sy[(near > .6) & pool].std(), sy[(near < .3) & pool].std(), np.abs(sy[pool]).max()))
G = lambda a: np.repeat(np.clip(a, 0, 1)[..., None], 3, 2)
save8(ROOT / "renders/preview/phase04/parts/pool-maps.png", np.vstack([I, G(.5 + sy / 10), np.dstack([sun, refl, where[Y0:Y1, X0:X1]]) * .8 + I * .25]))
