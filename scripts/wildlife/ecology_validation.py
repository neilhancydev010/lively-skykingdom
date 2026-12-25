"""Phase 7.5 tests on rendered frames. .venv/bin/python scripts/wildlife/ecology_validation.py   Exit code 1 on any failure."""
import json
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/wildlife")]
from flight import bird, fly
from life_config import *

P, P7 = ROOT / "renders/preview/phase07_5", ROOT / "renders/preview/phase07"
L = np.array([.0722, .7152, .2126], np.float32)
OVER = {"passage": ("06_castle_ruins", "17_tree_leaves"), "kettle": ("17_tree_leaves",), "cliff": ("15_shrub", "14_pool_rim")}
bad = []


def test(ok, name, text):
    print(("PASS  " if ok else "FAIL  ") + name + ": " + text)
    if not ok:
        bad.append(name)


rd = lambda p: cv2.imread(str(p), -1)[..., :3]
F16 = lambda p: rd(p).astype(np.float32) / 65535
B = json.load(open(ROOT / "assets/wildlife/boxes.json"))
with ThreadPoolExecutor(6) as ex:
    V = np.stack(list(ex.map(lambda f: rd(P / f"frames/{f:04d}.png"), range(1, 152))))
    O = np.stack(list(ex.map(lambda f: rd(P / f"off/{f:04d}.png"), range(1, 151, 2))))
Q = np.stack(list(ThreadPoolExecutor(6).map(lambda f: rd(P7 / f"frames/{f:04d}.png"), range(1, 151, 2))))

# ---- loop
d = np.abs(V[150].astype(int) - V[0]).max() / 65535
test(d < 1 / 1020, "frame 151 equals frame 1", f"largest difference {d:.6f}")
V = V[:150]
t = np.arange(0, 3 * LOOP * FPS) / FPS
worst = jump = 0
for n, c in BIRDS.items():
    T = c["turns"] * LOOP
    for i in range(c["turns"]):
        s = bird(n, i, np.arange(0, T, 1 / FPS))
        e = bird(n, i, np.arange(0, T, 1 / FPS) + 1e-3)
        k = s["see"] > .002
        a = np.linalg.norm(np.diff(s["pos"], axis=0), axis=1)[k[1:] & k[:-1]]
        jump = max(jump, a.max() * FPS)
        x, y = bird(n, i, np.array([LOOP])), bird(n, (i + 1) % c["turns"], np.array([0.0]))
        worst = max([worst] + [np.abs(x[q] - y[q]).max() for q in ("pos", "fwd", "bank")] + [np.abs(np.sin(x[q] - y[q])).max() for q in ("inner", "outer", "hand")])
test(worst < 1e-6 and jump < 18, "birds pass the loop point", f"each takes over the next one's place to {worst:.1e} m and rad, turning and wings included; never faster than {jump:.1f} m/s")
worst = 0
for n in FLIES:
    e = 1e-3
    a, b = fly(n, np.array([LOOP - e, LOOP, LOOP + e])), fly(n, np.array([LOOP - e, 0, e]))
    va, vb = (np.diff(z["pos"], axis=0) / e for z in (a, b))
    worst = max(worst, np.abs(a["pos"] - b["pos"]).max(), np.abs(va[1] - vb[1]).max() * 1e-2, np.abs(a["wing"] - b["wing"]).max())
test(worst < 1e-5, "butterflies pass the loop point", f"place, speed and wings agree to {worst:.1e}")
Y = np.stack([(v[::2, ::2] @ L) for v in V]) / 65535
s = np.abs(np.roll(Y, -1, 0) - Y).mean((1, 2))
test(s[-1] <= s[:-1].max() * 1.05, "even motion through the loop point", f"ordinary step {np.median(s):.6f}, largest {s[:-1].max():.6f}, at the loop {s[-1]:.6f}")
S = np.stack([fly(n, np.arange(150) / FPS)["wing"] for n in FLIES])
S = (S - S.mean(1, keepdims=True)) / S.std(1, keepdims=True)
c = np.abs(S @ S.T / 150 - np.eye(len(S))).max()
test(c < .6, "butterflies do not beat together", f"closest pair {c:.2f} (1 is in step)")

# ---- nothing else changed
soft = cv2.imread(str(ROOT / "assets/pool_repair/pool_hold.png"), -1)[..., 0] / 65535
zone = np.zeros((H, W), bool)
zone[692:941, :1400] = soft < .999
diff = np.abs(O.astype(np.int32) - Q).max(-1) / 65535
out = diff[:, ~zone]
test(out.max() < 1 / 255, "with animals off, all outside the repair is Phase 7", f"largest difference {out.max():.6f} in 75 frames (one screen colour step is .0039)")
test(zone.mean() < .01, "the pool repair is small", f"{100 * zone.mean():.2f}% of the picture, {int((diff.max(0) > .004).sum())} px ever differ")
box = np.zeros((H, W), bool)
for x0, y0, x1, y1 in B.values():
    box[y0:y1, x0:x1] = True
da = np.abs(V[::2].astype(np.int32) - O).max(-1) / 65535
test(da[:, ~box].max() < 1 / 510, "animals change nothing outside their own places", f"largest {da[:, ~box].max():.6f}; on average {(da > .01).sum((1, 2)).mean():.0f} px of 1.57 million show an animal")

# ---- hidden behind what stands nearer: solid parts, away from edges that sway
def solid(n):
    a = cv2.imread(str(ROOT / f"assets/layers/{n}.png"), -1)[..., 3]
    return cv2.erode((a > 65000).astype(np.uint8), np.ones((9, 9))) > 0


hid, tried = 0, 0
for g, names in OVER.items():
    x0, y0, x1, y1 = B[g]
    A = np.load(ROOT / f"assets/wildlife/seq/{g}.npy", mmap_mode="r")[::2, ..., 3] > .2
    for n in names:
        m = solid(n)[y0:y1, x0:x1]
        tried += int((A & m).sum())
        hid = max(hid, float(da[:, y0:y1, x0:x1][:, m].max()) if m.any() else 0)
test(tried > 0 and hid < 1 / 510, "birds pass behind nearer things", f"{tried} bird px fall behind solid castle, tree or shrub; largest trace showing {hid:.6f}")

# ---- the dotted line: pixels unlike all their neighbours along the flowers' cut edge, that the painting does not have
nf = cv2.imread(str(ROOT / "assets/layers/19_near_flowers.png"), -1)[..., 3] / 65535
b = np.s_[750:900, :430]
band = cv2.dilate(((nf > .01) & (nf < .995))[b].astype(np.uint8), np.ones((3, 3))) > 0
sp = lambda y: np.abs(y - cv2.medianBlur(y, 3))
s0 = sp((cv2.imread(str(ROOT / "assets/source/source.png")).astype(np.float32) / 255 @ L).astype(np.float32)[b])
cnt = lambda A: (np.stack([sp((a[b] @ L).astype(np.float32) / 65535) for a in A]).max(0) - s0 > .10) & band
q0, q1 = cnt(Q), cnt(O)
line = np.s_[:, 200:260]
# five frames also rendered with the water still and with the plants still, to tell the two causes apart
F = (27, 53, 75, 101, 127)
k = [(f - 1) // 2 for f in F]
near = lambda m: cv2.dilate(m.astype(np.uint8), np.ones((3, 3))) > 0
wet, dry = cnt([rd(P / f"cause/WATER_{f}.png") for f in F]), cnt([rd(P / f"cause/VEG_{f}.png") for f in F])
a0, a1 = (cnt(A[k]) & ~near(wet) for A in (Q, O))
test(q1[line].sum() <= .1 * q0[line].sum(), "dotted line is gone", f"specks at the reported place over the loop: {q0[line].sum()} before, {q1[line].sum()} after")
test(a1.sum() <= 1, "ripples make no specks anywhere on the flowers' edge", f"{a0.sum()} before, {a1.sum()} after")
print(f"NOTE  the flowers' own sway (Phase 5, unchanged) moves {wet.sum()} small glints and leaf edges there; with plants still: {dry.sum()}")
sun = np.s_[:, 765:793, 215:330]
mv = lambda A: np.stack([a[sun[1:]] @ L for a in A]).std(0).mean() / 65535
test(abs(mv(O) / mv(Q) - 1) < .12, "sun reflection still ripples", f"movement in the sun's track {100 * mv(O) / mv(Q):.0f}% of Phase 7")

# ---- calm
m = Y.mean((1, 2))
test((m.max() - m.min()) / m.mean() < .005, "steady whole-picture brightness", f"varies {100 * (m.max() - m.min()) / m.mean():.3f}%")
g = lambda n, i, u: bird(n, i, u)
SEE = sum((bird(n, i, np.arange(150) / FPS)["see"] > .5).astype(int) for n, c in BIRDS.items() for i in range(c["turns"]))
test(SEE.max() <= 9, "few birds", f"{SEE.min()} to {SEE.max()} at once, hidden ones included; {len(FLIES)} butterflies")
print("FAILED: " + str(bad) if bad else "ALL PASS")
sys.exit(bool(bad))
