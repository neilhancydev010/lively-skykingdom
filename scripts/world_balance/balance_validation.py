"""Phase 8 tests on rendered frames. .venv/bin/python scripts/world_balance/balance_validation.py   Exit code 1 on any failure."""
import json
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/world_balance")]
from flight import bird, fly
from life_config import *

P, P0 = ROOT / "renders/preview/phase08", ROOT / "renders/preview/phase07_75"
L = np.array([.0722, .7152, .2126], np.float32)
bad = []


def test(ok, name, text):
    print(("PASS  " if ok else "FAIL  ") + name + ": " + text, flush=True)
    if not ok:
        bad.append(name)


def load(d, fr):
    with ThreadPoolExecutor(6) as ex:
        return np.stack(list(ex.map(lambda f: cv2.imread(str(d / f"{f:04d}.png"), -1)[..., :3], fr)))


TEN = range(1, 151, 10)
V, O, N = load(P / "frames", range(1, 152)), load(P / "off", TEN), load(P / "plain", TEN)
Q = load(P0 / "frames", TEN)
B, B0 = (json.load(open(ROOT / f"assets/{d}/boxes.json")) for d in ("world_balance", "wildlife"))


def area(b):
    m = np.zeros((H, W), bool)
    for x0, y0, x1, y1 in b.values():
        m[y0:y1, x0:x1] = True
    return m


# ---- loop
d = np.abs(V[150].astype(int) - V[0]).max() / 65535
test(d < 1 / 1020, "frame 151 equals frame 1", f"largest difference {d:.6f}")
V = V[:150]
worst = 0
for n, c in BIRDS.items():
    for i in range(c["turns"]):
        x, y = bird(n, i, np.array([LOOP])), bird(n, (i + 1) % c["turns"], np.array([0.0]))
        worst = max([worst] + [np.abs(x[q] - y[q]).max() for q in ("pos", "fwd", "bank")] + [np.abs(np.sin(x[q] - y[q])).max() for q in ("inner", "outer", "hand")])
test(worst < 1e-6, "birds pass the loop point", f"each takes over the next one's place to {worst:.1e}")
worst = 0
for n in FLIES:
    e = 1e-3
    a, b = fly(n, np.array([LOOP - e, LOOP, LOOP + e])), fly(n, np.array([LOOP - e, 0, e]))
    va, vb = (np.diff(z["pos"], axis=0) / e for z in (a, b))
    worst = max(worst, np.abs(a["pos"] - b["pos"]).max(), np.abs(va[1] - vb[1]).max() * 1e-2, np.abs(a["wing"] - b["wing"]).max())
test(worst < 1e-5, "butterflies pass the loop point", f"place, speed and wings agree to {worst:.1e}")
Y = np.stack(list(ThreadPoolExecutor(6).map(lambda v: v[::2, ::2] @ L / 65535, V)))
s = np.abs(np.roll(Y, -1, 0) - Y).mean((1, 2))
test(s[-1] <= s[:-1].max() * 1.05, "even motion through the loop point", f"ordinary step {np.median(s):.6f}, largest {s[:-1].max():.6f}, at the loop {s[-1]:.6f}")
A = np.stack([fly(n, np.arange(150) / FPS)["wing"] for n in FLIES])
A = (A - A.mean(1, keepdims=True)) / A.std(1, keepdims=True)
c = np.abs(A @ A.T / 150 - np.eye(len(A))).max()
test(c < .6, "butterflies do not beat together", f"closest pair {c:.2f} (1 is in step)")

# ---- only what was meant to change has changed
old = ~area(B0)
d = np.abs(N.astype(np.int32) - Q).max(-1)[:, old].max() / 65535
test(d < 1 / 510, "old balance restored and animals off: Phase 7.75, people included", f"largest difference {d:.6f} outside the old animals' places, 15 frames")
new = ~area(B)
d = np.abs(V[::10].astype(np.int32) - O).max(-1) / 65535
test(d[:, new].max() < 1 / 510, "animals change nothing elsewhere", f"largest {d[:, new].max():.6f}; on average {(d > .01).sum((1, 2)).mean():.0f} px of 1.57 million show an animal")

# ---- drawn, hidden, visible
lin = lambda v: np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
solid = lambda n: cv2.erode((cv2.imread(str(ROOT / f"assets/layers/{n}.png"), -1)[..., 3] > 65000).astype(np.uint8), np.ones((9, 9))) > 0
near = np.zeros((H, W), bool)
for n in ("17_tree_leaves", "15_shrub", "14_pool_rim", "06_castle_ruins"):
    near |= solid(n)
air = lin(cv2.resize(cv2.imread(str(ROOT / "assets/atmosphere/air.png"))[..., :3].astype(np.float32) / 255, (W, H)))
off, hid, tried = {}, 0, 0
for g, (x0, y0, x1, y1) in B.items():
    E = np.load(ROOT / f"assets/world_balance/seq/{g}.npy", mmap_mode="r")[::10].astype(np.float32)
    b, al, k = np.s_[:, y0:y1, x0:x1], E[..., 3:], {**BIRDS, **FLIES}[g]["clear"]
    want = lin(O[b] / 65535.) * (1 - al) + E[..., 2::-1] * k + air[y0:y1, x0:x1] * al * (1 - k)
    free = (al[..., 0] > .3) & ~cv2.dilate(near[y0:y1, x0:x1].astype(np.uint8), np.ones((25, 25))).astype(bool)
    off[g] = float(np.percentile(np.abs(want - lin(V[::10][b] / 65535.)).max(-1)[free], 95)) if free.any() else 0.
    if g in BIRDS:
        m = (solid("17_tree_leaves") | (solid("15_shrub") if g == "cliff" else solid("06_castle_ruins")))[y0:y1, x0:x1]
        h = (al[..., 0] > .2) & m
        tried += int(h.sum())
        hid = max(hid, float(d[b][h].max()) if h.any() else 0)
test(max(off.values()) < .08, "animals look as drawn", "difference from the expected picture: " + ", ".join(f"{k} {v:.3f}" for k, v in off.items()))
if tried:
    test(hid < 1 / 510, "birds pass behind nearer things", f"{tried} bird px behind solid tree, shrub or castle; largest trace {hid:.6f}")
else:
    print("NOTE  no bird was behind solid scenery in the 15 frames with an animal-free twin")

# ---- balance against the painting
src = cv2.imread(str(ROOT / "assets/source/source.png")).astype(np.float32) / 255
R = {"kingdom": (960, 120, 350, 250), "ruins, left": (40, 240, 230, 220), "islands": (310, 260, 180, 180), "slope": (0, 470, 380, 140), "foot of the fall": (1240, 660, 200, 100), "low mist": (1120, 660, 360, 160)}
Mn, Mo = O.mean(0) / 65535, N.mean(0) / 65535
veil = {}
for k, (x, y, w, h) in R.items():
    q = np.s_[y:y + h, x:x + w]
    p, a, b = src[q] @ L, Mo[q] @ L, Mn[q] @ L
    veil[k] = (255 * (a.mean() - p.mean()), 255 * (b.mean() - p.mean()), a.std() / p.std(), b.std() / p.std())
print("NOTE  light over the painting, levels of 255, and contrast: " + "; ".join(f"{k} {v[0]:+.1f} to {v[1]:+.1f}, {v[2]:.2f} to {v[3]:.2f}" for k, v in veil.items()))
test(all(abs(v[1]) <= abs(v[0]) + .3 and v[3] >= v[2] - .005 for v in veil.values()) and min(v[3] for v in veil.values()) > .92, "depth is nearer the painting everywhere", f"weakest contrast {min(v[2] for v in veil.values()):.2f} before, {min(v[3] for v in veil.values()):.2f} now")
F = V[::10] / 65535.
sat = lambda a: cv2.cvtColor(a.astype(np.float32), cv2.COLOR_BGR2HSV)[..., 1].mean()
white, black = 100 * (F > .996).all(-1).mean(), 100 * (F @ L < .012).mean()
w0, b0 = 100 * (src > .996).all(-1).mean(), 100 * (src @ L < .012).mean()
test(white <= w0 + .01 and black <= b0 + .05, "nothing burnt out or crushed", f"pure white {white:.3f}% (painting {w0:.3f}%), near black {black:.3f}% (painting {b0:.3f}%)")
sa = sat(Mn) / sat(src)
test(.93 < sa < 1.02, "colour strength kept", f"{100 * sa:.1f}% of the painting's (was {100 * sat(Mo) / sat(src):.1f}%)")

# ---- steadiness
m = Y.mean((1, 2))
test((m.max() - m.min()) / m.mean() < .005, "steady whole-picture brightness", f"varies {100 * (m.max() - m.min()) / m.mean():.3f}%")
still = np.zeros((H, W), bool)
still[150:330, 960:1300] = True                                                       # castle and mountain: nothing there should shimmer
f = np.abs(2 * Y - np.roll(Y, 1, 0) - np.roll(Y, -1, 0))[:, still[::2, ::2]].mean()
test(f < .001, "castle does not flicker", f"frame-to-frame jitter {255 * f:.3f} of 255")
sp = lambda y: np.abs(y - cv2.medianBlur(y, 3))
nf = cv2.imread(str(ROOT / "assets/layers/19_near_flowers.png"), -1)[..., 3] / 65535
b = np.s_[750:900, 200:260]
band = cv2.dilate(((nf > .01) & (nf < .995)).astype(np.uint8), np.ones((3, 3)))[b] > 0
s0 = sp((src @ L).astype(np.float32))[b]
dots = int(((np.stack([sp((a @ L).astype(np.float32) / 65535)[b] for a in O]).max(0) - s0 > .10) & band).sum())
d75 = int(((np.stack([sp((cv2.imread(str(ROOT / f"renders/preview/phase07_5/off/{f:04d}.png"), -1)[..., :3] @ L).astype(np.float32) / 65535)[b] for f in TEN]).max(0) - s0 > .10) & band).sum())
test(dots <= d75, "dotted line stays gone", f"{dots} specks at the repaired place, {d75} when it was accepted")
print("FAILED: " + str(bad) if bad else "ALL PASS")
sys.exit(bool(bad))
