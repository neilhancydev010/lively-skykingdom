"""Tests of the cinematic stage on rendered frames. .venv/bin/python scripts/cinema_final/cinema_validation.py   Exit code 1 on any failure."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor

from look import *

P, P0 = ROOT / "renders/final", ROOT / "renders/preview/phase08"
bad = []


def test(ok, name, text):
    print(("PASS  " if ok else "FAIL  ") + name + ": " + text, flush=True)
    if not ok:
        bad.append(name)


rd = lambda p: cv2.imread(str(p), -1)[..., 2::-1]
with ThreadPoolExecutor(6) as ex:
    V = np.stack(list(ex.map(lambda f: rd(P / f"frames/{f:04d}.png"), range(1, 152))))
    Q = np.stack(list(ex.map(lambda f: rd(P0 / f"frames/{f:04d}.png"), range(1, 151, 10))))
    O = np.stack(list(ex.map(lambda f: rd(P / f"off/{f:04d}.png"), range(1, 151, 30))))
K = maps()
src = cv2.imread(str(ROOT / "assets/source/source.png"))[..., ::-1].astype(np.float32) / 255
d = np.abs(V[150].astype(int) - V[0]).max() / 65535
test(d < 1 / 510, "frame 151 equals frame 1", f"largest difference {d:.6f}")
V = V[:150]
d = np.abs(O.astype(np.int32) - Q[::3]).max() / 65535
test(d < 1 / 1020, "switched off, the picture is the accepted Phase 8", f"largest difference {d:.6f} in 5 frames")
e = [np.abs(srgb(look(lin(Q[i].astype(np.float32) / 65535), 1 + 10 * i, K)) - V[10 * i] / 65535.) for i in (0, 4, 9, 14)]
test(max(a.mean() for a in e) < .001 and max(np.percentile(a, 99.9) for a in e) < .03, "Blender and the plain sums agree", f"average {max(a.mean() for a in e):.5f}, 99.9% of the picture within {max(np.percentile(a, 99.9) for a in e):.3f}")

# ---- loop and steadiness
Y = np.stack(list(ThreadPoolExecutor(6).map(lambda v: v[::2, ::2] @ LW / 65535, V)))
s = np.abs(np.roll(Y, -1, 0) - Y).mean((1, 2))
test(s[-1] <= s[:-1].max() * 1.05, "even motion through the loop point", f"ordinary step {np.median(s):.6f}, largest {s[:-1].max():.6f}, at the loop {s[-1]:.6f}")
m = np.asarray(K["mov"], np.float32)
q = np.abs(np.roll(m, -1, 0) - m).mean((1, 2))
test((q[-1] <= q[:-1].max(0) * 1.05).all(), "the new light loops", "last step against the largest ordinary step: " + ", ".join(f"{n} {v:.2f}" for n, v in zip(("cloud light", "shafts (off)", "mist", "beams (off)"), q[-1] / np.maximum(q[:-1].max(0), 1e-9))))
peak = np.percentile(np.abs(np.roll(m[..., 0], -1, 0) - m[..., 0]), 99.9)
test(peak < .015, "light changes slowly", f"at most {100 * peak:.1f}% from one frame to the next")
f = np.abs(2 * Y - np.roll(Y, 1, 0) - np.roll(Y, -1, 0))[:, 75:165, 480:650].mean()
test(f < .001, "castle does not flicker", f"frame-to-frame jitter {255 * f:.3f} of 255")
b = Y.mean((1, 2))
test(np.ptp(b) / b.mean() < .02, "exposure holds", f"whole-picture brightness varies {100 * np.ptp(b) / b.mean():.2f}%")

# ---- picture
kp = K["keep"] > .9
e1 = np.abs(V[::10][:, kp] / 65535. - Q[:, kp] / 65535.).mean() * 255
old = np.stack([rd(ROOT / f"renders/preview/phase08_cinematic/frames/{f:04d}.png") for f in range(1, 151, 10)])
e0 = np.abs(old[:, kp] / 65535. - Q[:, kp] / 65535.).mean() * 255
test(e1 < 1.5, "sun and rays as in Phase 8 before the cinematic stage", f"average difference there {e1:.2f} of 255 (first cinematic version {e0:.2f}), over {100 * kp.mean():.1f}% of the picture")
far = K["keep"] < .001
e2 = np.abs(V[::10][:, far] / 65535. - old[:, far] / 65535.).mean() * 255
print(f"NOTE  away from the rays the picture differs from the accepted cinematic one by {e2:.2f} of 255 on average, over {100 * far.mean():.0f}% of the picture")
F, G = V[::10] / 65535., Q / 65535.
cl = lambda A: (100 * (A > .996).all(-1).mean(), 100 * (A @ LW < .012).mean())
(w1, k1), (w0, k0), (ws, ks) = cl(F), cl(G), cl(src[None])
test(w1 < .15 and k1 < 1.0, "nothing burnt out or crushed", f"pure white {w1:.3f}%, near black {k1:.3f}% (before {w0:.3f}% and {k0:.3f}%; painting {ws:.3f}% and {ks:.3f}%)")
R = {"castle": (960, 180, 350, 170), "islands": (310, 260, 180, 180), "left ruins": (40, 240, 230, 220), "great fall": (1270, 430, 130, 270), "clouds, right": (1300, 90, 370, 200), "far lands": (560, 340, 300, 90)}
M0, M1 = G.mean(0), F.mean(0)
con = {n: ((M1[y:y + h, x:x + w] @ LW).std() / (src[y:y + h, x:x + w] @ LW).std(), (M0[y:y + h, x:x + w] @ LW).std() / (src[y:y + h, x:x + w] @ LW).std()) for n, (x, y, w, h) in R.items()}
test(all(v[0] > min(v[1], 1) * .97 for v in con.values()), "no part is washed out", "contrast against the painting, before to now: " + ", ".join(f"{n} {v[1]:.2f} to {v[0]:.2f}" for n, v in con.items()))
sat = lambda A: cv2.cvtColor(A.astype(np.float32), cv2.COLOR_RGB2HSV)[..., 1].mean()
r = sat(M1) / sat(src)
test(.95 < r < 1.25, "rich, not oversaturated", f"{100 * r:.0f}% of the painting's colour strength (before {100 * sat(M0) / sat(src):.0f}%)")
hv = lambda A: cv2.cvtColor(cv2.GaussianBlur(A.astype(np.float32), (0, 0), 6), cv2.COLOR_RGB2HSV)
a, c = hv(src), hv(M1)
keep = (a[..., 1] > .25) & (a[..., 2] > .10)
h = np.abs((a[..., 0] - c[..., 0] + 180) % 360 - 180)[keep]
test(np.median(h) < 12, "the painting's colours are recognisable", f"typical change of hue {np.median(h):.1f} degrees")
sp = lambda y: np.abs(y - cv2.medianBlur(y.astype(np.float32), 3))
nf = cv2.imread(str(ROOT / "assets/layers/19_near_flowers.png"), -1)[750:900, 200:260, 3] / 65535
band = cv2.dilate(((nf > .01) & (nf < .995)).astype(np.uint8), np.ones((3, 3))) > 0
s0 = sp((src @ LW).astype(np.float32))[750:900, 200:260]
cnt = lambda A: int((((np.stack([sp(a @ LW)[750:900, 200:260] for a in A]).max(0) - s0) > .10) & band).sum())
n1, n0 = cnt(F), cnt(G)
test(n1 <= n0 + 2, "dotted line stays gone", f"{n1} specks at the repaired place, {n0} in the accepted picture")
gone = []
for d_, sub_ in (("world_balance", ("kettle", "cliff", "white_flower", "open_water", "slope_low")),):
    for g, (x0, y0, x1, y1) in json.load(open(ROOT / f"assets/{d_}/boxes.json")).items():
        if g in sub_:
            al = np.load(ROOT / f"assets/{d_}/seq/{g}.npy", mmap_mode="r")[::10, ..., 3] > .5
            edge = np.stack([cv2.dilate(a.astype(np.uint8), np.ones((7, 7))) > 0 for a in al]) & ~al
            dif = lambda A: abs((A[:, y0:y1, x0:x1] @ LW)[al].mean() - (A[:, y0:y1, x0:x1] @ LW)[edge].mean())
            gone.append((g, dif(G), dif(F)))
test(all(b > .75 * a for _, a, b in gone), "animals stay as visible", "contrast with what is round them, before to now: " + ", ".join(f"{g} {255 * a:.0f} to {255 * b:.0f}" for g, a, b in gone))
print("FAILED: " + str(bad) if bad else "ALL PASS")
sys.exit(bool(bad))
