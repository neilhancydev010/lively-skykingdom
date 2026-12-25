"""Phase 7 tests on rendered frames. Run: .venv/bin/python scripts/atmosphere/atmosphere_loop_validation.py   Exit code 1 on any failure."""
import json
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

from atm_config import *

ROOT = pathlib.Path(__file__).resolve().parents[2]
P, P6 = ROOT / "renders/preview/phase07", ROOT / "renders/preview/phase06"
L = np.array([.0722, .7152, .2126], np.float32)
U = 65535
bad = []


def test(ok, name, text):
    print(("PASS  " if ok else "FAIL  ") + name + ": " + text)
    if not ok:
        bad.append(name)


rd = lambda p: cv2.imread(str(p), -1)
F = lambda p: rd(p)[..., :3].astype(np.float32) / U
ODD = range(1, 151, 2)


def lums(folder, fr=ODD):
    with ThreadPoolExecutor(6) as ex:
        return np.stack(list(ex.map(lambda f: F(P / f"{folder}/{f:04d}.png") @ L, fr)))


with ThreadPoolExecutor(6) as ex:
    V = np.stack(list(ex.map(lambda f: rd(P / f"frames/{f:04d}.png"), range(1, 152))))
test(V[..., 3].min() == U, "no transparent holes", f"lowest opacity {V[..., 3].min() / U:.4f}")
last, V = V[150, ..., :3], V[:150, ..., :3]
d = np.abs(last.astype(int) - V[0]).max() / U
test(d < 1 / 1020, "frame 151 equals frame 1", f"largest difference {d:.6f}")
d = [np.abs(F(P / f"off/{f:04d}.png") - F(P6 / f"frames/{f:04d}.png")).max(-1) for f in (1, 41, 75, 101, 149)]
# the loop clock now runs 1..2 instead of 0..1, which rounds a little more coarsely in a few pixels of falling water
test(max(x.max() for x in d) < 1 / 255 and max((x > 1 / 1020).sum() for x in d) < 60, "with the air off this is Phase 6: water, plants, light intact",
     f"largest difference {max(x.max() for x in d):.6f}, under one screen colour step (0.0039); at most {max((x > 1 / 1020).sum() for x in d)} px over a quarter step, 5 frames")

Y = V @ L / U
OFF = lums("off")
ids = json.load(open(ROOT / "assets/masks/semantic_ids.json"))
seen = np.zeros((H, W), int)
fs = sorted((ROOT / "assets/layers").glob("[0-9][0-9]_*.png"))
for i, f in enumerate(fs):
    seen[rd(f)[..., 3] > 32767] = i
I = {f.stem[3:]: i for i, f in enumerate(fs)}
yy, xx = np.mgrid[:H, :W]
# the pool: nothing may touch it except specks and rays, which end above it
pool = cv2.erode((seen == I["pool"]).astype(np.uint8), np.ones((7, 7))) > 0
d = np.abs(Y[::2] - OFF)[:, pool].max()
test(d < 1 / 510, "pool and its reflections untouched", f"largest change {d:.6f}")

# ---- clouds: real drift, measured from frames; still things stay still
L8 = [cv2.cvtColor((v / 257 + .5).astype(np.uint8), cv2.COLOR_BGR2GRAY) for v in V[::5]]


def track(box, z=4):
    x0, y0, x1, y1 = box
    w = [cv2.resize(l[y0:y1, x0:x1], None, fx=z, fy=z, interpolation=cv2.INTER_CUBIC) for l in L8]
    di = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    ref = np.mean(w, 0).astype(np.uint8)
    gx = np.hypot(cv2.Sobel(ref, cv2.CV_32F, 1, 0), cv2.Sobel(ref, cv2.CV_32F, 0, 1))
    k = gx > np.percentile(gx, 70)
    abs_ = np.array([np.median(di.calc(ref, f, None)[k], 0) for f in w]) / z
    step_ = np.array([np.median(di.calc(w[i], w[(i + 1) % len(w)], None)[k], 0) for i in range(len(w))]) / z
    return abs_, step_


SPOTS = {"sky clouds, right": (1400, 20, 1640, 200), "clouds at the mountain": (1230, 235, 1390, 300), "cloud sea": (560, 420, 700, 490), "front cloud": (1010, 565, 1160, 635), "front cloud, right": (1490, 760, 1660, 900),
         "planet": (1212, 5, 1262, 140), "peak": (1040, 140, 1150, 205), "castle": (1060, 205, 1180, 335), "islands": (320, 340, 400, 420), "sun": (262, 140, 300, 172), "far ruins": (1590, 310, 1665, 372)}
with ThreadPoolExecutor(6) as ex:
    M = dict(zip(SPOTS, ex.map(track, SPOTS.values())))
R = {k: float(np.hypot(*(a - a.mean(0)).T).max()) for k, (a, _) in M.items()}
print("      measured movement, px: " + ", ".join(f"{k} {v:.2f}" for k, v in R.items()))
cl = [k for k in SPOTS if "cloud" in k]
test(all(.5 < R[k] < 7 for k in cl), "clouds move, slightly", ", ".join(f"{k} {R[k]:.2f}" for k in cl))
# a swell that travels with the wind reaches the right side later. Two windows on the same cloud bank, third of a wave apart
for a_, b_, w_ in (((1010, 565, 1090, 635), (1100, 580, 1180, 640), 560), ((1400, 60, 1500, 190), (1540, 60, 1640, 190), 620)):
    p_ = [np.angle(np.fft.fft(track(b)[0][:, 0] - 1j * 0)[1]) for b in (a_, b_)]
    M[f"lag {a_}"] = ((p_[0] - p_[1]) / (2 * np.pi)) % 1
lags = [v for k, v in M.items() if k.startswith("lag")]
test(all(0 < v < .6 for v in lags), "swell runs with the wind, left to right", f"right side follows {', '.join(f'{5 * v:.1f} s' for v in lags)} later")
still = ["planet", "peak", "castle", "far ruins"]
test(all(R[k] < .12 for k in still), "planet, peak, castle and ruins stay still", ", ".join(f"{k} {R[k]:.3f}" for k in still + ["islands", "sun"]))
sig = np.stack([(lambda q: (q - q.mean()) / (q.std() + 1e-6))(M[k][0][:, 0]) for k in cl])
co = (sig @ sig.T / sig.shape[1] - np.eye(len(cl)))
test(co.max() < .97, "cloud layers do not move in step", f"closest pair {co.max():.2f}")

# a drifting cloud may only show tones that are painted close by; anything else is a seam between layers coming open
k_ = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))


def seam(f):
    o_, c_ = F(P / f"off/{f:04d}.png"), F(P / f"clouds/{f:04d}.png")
    return max_(np.maximum(c_ - cv2.dilate(o_, k_), cv2.erode(o_, k_) - c_))


max_ = lambda a: a.max(-1)
with ThreadPoolExecutor(6) as ex:
    e_ = np.max(list(ex.map(seam, range(1, 151, 10))), 0)
big_ = cv2.connectedComponentsWithStats((e_ > .02).astype(np.uint8), connectivity=8)[2][1:, 4]
test(big_.max(initial=0) <= 6, "no seams open between layers as clouds drift", f"largest patch showing a tone not painted within 7 px: {big_.max(initial=0)} px (limit 6); {big_.sum()} stray px in all, largest excess {e_.max():.3f}, 15 frames")

# ---- shade of clouds, rays, fog: strength and calm
land = np.isin(seen, [I[n] for n in ("plateau", "castle_ruins", "mountain", "far_lands")])
SH = lums("shade")
lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
g = lin(cv2.GaussianBlur(np.moveaxis(SH, 0, -1)[..., ::3], (0, 0), 6)) / np.maximum(lin(cv2.GaussianBlur(np.moveaxis(OFF, 0, -1)[..., ::3], (0, 0), 6)), .004)
inner = cv2.erode(land.astype(np.uint8), np.ones((31, 31))) > 0
sw = np.abs(g[inner] - 1)
test(.008 < np.percentile(sw, 99) < .05, "cloud shade is faint", f"99% of it under {100 * np.percentile(sw, 99):.1f}%, largest {100 * sw.max():.1f}% of linear light")
del SH, g
RY = lums("rays") - OFF
m = RY.mean(0)
on = m > .012
v = np.moveaxis(RY, 0, -1)[on]
amp = (v.max(1) - v.min(1)) / 2 / np.maximum(v.mean(1), 1e-4)
test(on.sum() > 5000 and RY[:, yy > RAYS["floor"][1] + 4].max() < .3 and m[yy > RAYS["floor"][1] + 4].max() < 1 / 1020, "rays stay under the canopy", f"{int(on.sum())} px carry visible light, average {m[on].mean():.3f}, largest {m.max():.3f}; none reaches the pool")
test(np.median(amp) < .25, "rays breathe, they do not flash", f"typical change {100 * np.median(amp):.0f}% of a ray's own strength, on screen")
# rays must point at the sun: along a ray light changes slowly, across it fast
gb = cv2.GaussianBlur(m, (0, 0), 2)
gx, gy = cv2.Sobel(gb, cv2.CV_32F, 1, 0), cv2.Sobel(gb, cv2.CV_32F, 0, 1)
dx, dy = xx - SUN[0], yy - SUN[1]
r = np.hypot(dx, dy) + 1e-6
z = on & (r > 130) & (r < 420) & (yy > 330) & (yy < 540) & (xx < 330)
al, ac = np.abs((gx * dx + gy * dy) / r)[z].mean(), np.abs((gx * -dy + gy * dx) / r)[z].mean()
test(ac > 1.6 * al, "rays point to the painted sun", f"light changes {ac / al:.1f} times faster across the rays than along them")
AR = lums("air") - OFF
test(AR.mean(0).max() < .16 and AR.max() < .30, "fog and mist stay thin", f"largest lasting lift {AR.mean(0).max():.3f}, largest at any moment {AR.max():.3f}")
fog = [cv2.GaussianBlur(a[540:900, 830:1660], (0, 0), 3) for a in AR]
sh_ = []
for i_ in range(0, 75, 3):
    x_, y_ = fog[i_], fog[(i_ + 3) % 75]
    e_ = [((x_[:, 20:-20] - np.roll(y_, -q, 1)[:, 20:-20]) ** 2).mean() for q in range(-8, 13)]
    sh_.append(int(np.argmin(e_)) - 8)
test(1 <= np.median(sh_) <= 9, "valley fog drifts to the right", f"about {np.median(sh_) / .2:.0f} px per second, measured in the frames; a 4 m/s breeze at 386 m is 18")
near = np.isin(seen, [I[n] for n in ("pool_rim", "shrub", "tree_leaves", "tree_limbs", "near_flowers", "front_boulders", "castle_ruins")])
near = cv2.erode(near.astype(np.uint8), np.ones((5, 5))) > 0
test(np.abs(AR)[:, near].max() < .02, "foreground and castle stay clear of fog", f"largest change {np.abs(AR)[:, near].max():.4f}")
sd = lambda a, k: float(a[k].std())
b, a = OFF.mean(0), Y.mean(0)
ka = seen == I["castle_ruins"]
test(sd(a, ka) > .97 * sd(b, ka), "castle keeps its contrast", f"{100 * sd(a, ka) / sd(b, ka):.1f}% of Phase 6")
del RY, AR

# ---- whole picture and time
m = Y.mean((1, 2))
test((m.max() - m.min()) / m.mean() < .005, "steady whole-picture brightness", f"varies {100 * (m.max() - m.min()) / m.mean():.3f}% (limit 0.5%); average is {100 * (m.mean() / OFF.mean() - 1):+.2f}% against Phase 6")
c = np.abs(np.roll(m, -1) - 2 * m + np.roll(m, 1)).max()
test(c < 1e-4, "no flicker of the whole picture", f"largest jump {c:.6f}")
s = np.abs(np.roll(Y, -1, 0)[:, ::2, ::2] - Y[:, ::2, ::2]).mean((1, 2))
test(s[-1] <= s[:-1].max() * 1.05, "even motion through the loop point", f"ordinary step {np.median(s):.6f}, largest {s[:-1].max():.6f}, at the loop {s[-1]:.6f}")
air = np.isin(seen, [I[n] for n in ("sky", "cloud_mid", "cloud_sea", "cloud_front")]) & (yy > 0)
air = cv2.erode(air.astype(np.uint8), np.ones((9, 9))) > 0
q = np.stack([cv2.GaussianBlur(y, (0, 0), 1)[air] for y in Y[::3]])
ac = np.abs(np.roll(q, -1, 0) - 2 * q + np.roll(q, 1, 0))
test(np.percentile(ac, 99.9) < .02, "clouds neither boil nor flicker", f"roughness p99.9 {np.percentile(ac, 99.9):.4f}")
clear = lambda y: np.mean([np.abs(cv2.Laplacian(f, cv2.CV_32F))[air].mean() for f in y])
sh = np.array([np.abs(cv2.Laplacian(f, cv2.CV_32F))[air].mean() for f in Y[::6]])
test((sh.max() - sh.min()) / sh.mean() < .06, "cloud sharpness does not pulse", f"varies {100 * (sh.max() - sh.min()) / sh.mean():.1f}% over the loop; clouds keep {100 * sh.mean() / clear(OFF[::25]):.0f}% of the painting's fine grain")
sp = 0
for r0 in range(0, H, 100):
    v = Y[:, r0:r0 + 100]
    p, n = v - np.roll(v, 1, 0), v - np.roll(v, -1, 0)
    sp = sp + ((np.minimum(np.abs(p), np.abs(n)) > .10) & (p * n > 0)).reshape(150, -1).sum(1)
test(sp.max() <= 60, "no sparkle", f"at most {sp.max()} px flash for one frame (Phase 6: 35)")
wh = lambda q: int((q.max(0) > .995).sum())
test(wh(Y[::2]) < wh(OFF) * 1.35 + 100, "highlights not blown out", f"px ever white over the loop: {wh(OFF)} in Phase 6, {wh(Y[::2])} now")
hx = (V[40, 60:240, 560:1150].astype(np.float32) / U) @ L
step_ = np.unique(np.round(cv2.GaussianBlur(hx, (0, 0), 3) * 255)).size
test(step_ > 40, "sky holds smooth tones", f"{step_} separate levels in the open sky; frames are 16-bit")
json.dump(R, open(P / "parts/movement.json", "w"))
print("FAILED: " + str(bad) if bad else "ALL PASS")
sys.exit(bool(bad))
