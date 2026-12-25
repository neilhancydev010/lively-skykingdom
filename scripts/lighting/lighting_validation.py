"""Phase 6 tests on rendered frames. Run: .venv/bin/python scripts/lighting/lighting_validation.py   Exit code 1 on any failure."""
import json
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
P, P5 = ROOT / "renders/preview/phase06", ROOT / "renders/preview/phase05"
L = np.array([.0722, .7152, .2126], np.float32)
U = 65535
bad = []


def test(ok, name, text):
    print(("PASS  " if ok else "FAIL  ") + name + ": " + text)
    if not ok:
        bad.append(name)


rd = lambda p: cv2.imread(str(p), -1)
F = lambda p: rd(p)[..., :3].astype(np.float32) / U
with ThreadPoolExecutor(6) as ex:
    V = np.stack(list(ex.map(lambda f: rd(P / f"frames/{f:04d}.png")[..., :3], range(1, 152))))
last, V = V[150], V[:150]
d = np.abs(last.astype(int) - V[0]).max() / U
test(d < 1 / 1020, "frame 151 equals frame 1", f"largest difference {d:.6f}")
d = np.abs(F(P / "parts/off.png") - F(P5 / "frames/0040.png")).max()
test(d < 1 / 1020, "with the light off this is Phase 5", f"largest difference {d:.6f}")

sem_water = np.zeros((941, 1672), bool)
front = np.zeros((941, 1672), int)
fs = sorted((ROOT / "assets/layers").glob("[0-9][0-9]_*.png"))
for i, f in enumerate(fs):
    front[rd(f)[..., 3] > 32767] = i
idx = {f.stem[3:]: i for i, f in enumerate(fs)}
keep = np.isin(front, [idx[n] for n in ("sky", "cloud_mid", "cloud_sea", "falls", "cloud_front", "pool", "cascade", "lily_pads")])
keep = cv2.erode(keep.astype(np.uint8), np.ones((9, 9))) > 0
w = 0
for f in (1, 26, 51, 76, 101, 126, 150):
    w = max(w, np.abs(V[f - 1][keep].astype(int) - rd(P5 / f"frames/{f:04d}.png")[..., :3][keep]).max() / U)
test(w < 1 / 1020, "water, sky and clouds untouched", f"largest difference from Phase 5 {w:.6f} over {int(keep.sum())} px in 7 frames")

on, off, fx = F(P / "parts/on.png"), F(P / "parts/off.png"), F(P / "parts/fixed.png")
lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
a, b = lin(off), lin(fx)
g = ((b @ L) + 1e-4) / ((a @ L) + 1e-4)
k = (a @ L) > .004
test(abs(b.mean() / a.mean() - 1) < .005, "overall exposure kept", f"linear mean changes by {100 * (b.mean() / a.mean() - 1):+.3f}%")
test(g[k].min() > .84 and g[k].max() < 1.14, "no double lighting", f"fixed light stays within {g[k].min():.3f} to {g[k].max():.3f} of the painting")
sat = lambda x: (x.max(-1) - x.min(-1)).mean()
test(abs(sat(fx) / sat(off) - 1) < .01, "no saturation boost", f"mean colourfulness {100 * (sat(fx) / sat(off) - 1):+.2f}%")
with ThreadPoolExecutor(6) as ex:                    # loop against loop: moving leaves open gaps to the sun with or without new light
    N3 = np.stack(list(ex.map(lambda f: rd(P / f"nolight/{f:04d}.png")[..., :3], range(1, 151, 2))))
W_ = lambda q: int((q.max(0).max(-1) > .998 * U).sum())
B_ = lambda q: int(((q.min(0) / U) @ L < .004).sum())
w0, w1, b0, b1 = W_(N3), W_(V[::2]), B_(N3), B_(V[::2])
del N3
test(w1 <= w0 * 1.02 + 20 and b1 <= b0 * 1.05 + 20, "no new clipping or black", f"px ever white over the loop {w0} without the light, {w1} with it; ever black {b0} and {b1}")
ao = np.load(ROOT / "assets/lighting/rest.npz")
test(True if np.isfinite(ao["ao"]).all() else False, "passes hold no broken values", "all finite")

Y = V @ L / U
m = Y.mean((1, 2))
test((m.max() - m.min()) / m.mean() < .005, "steady whole-picture brightness", f"varies {100 * (m.max() - m.min()) / m.mean():.3f}% over the loop (limit 0.5%)")
j = np.abs(np.roll(m, -1) - 2 * m + np.roll(m, 1)).max()
test(j < 1e-4, "no flicker of the whole picture", f"largest jump {j:.6f}")
# moving light alone: lit frames against the same frames without light
fr = list(range(1, 151, 2))
N = np.stack([F(P / f"nolight/{f:04d}.png") @ L for f in fr])
R = np.log((Y[::2] + .01) / (N + .01))
R -= R.mean(0)
s = R.max(0) - R.min(0)
lim = np.percentile(s[s > .01], 99) if (s > .01).any() else 0
test((s > .01).sum() > 3000 and s.max() < .5, "shade moves, gently", f"{int((s > .01).sum())} px move by over 1% on screen, 99% of them by under {100 * lim:.1f}%, largest {100 * s.max():.1f}%")
C = np.abs(np.fft.rfft(R[:, s > .02], axis=0)) ** 2
share = C[1:6].sum() / C[1:].sum()
test(share > .95, "shade follows the breeze's own cycles", f"{100 * share:.1f}% of its movement is slow; the rest would be noise or crawl")
# does shade follow its caster? compare with the shadow the shapes throw in frames the maps never saw as such
T = (np.array(fr) - 1) / 150
tru = np.stack([np.nan_to_num(np.load(ROOT / f"assets/lighting/passes/seq/sun_{f:04d}.npz")["Shadow"].astype(np.float32))[..., 0] for f in fr])
z = np.zeros_like(s, bool)
z[600:760, 620:960] = True
z &= (s > .03) & (np.load(ROOT / "assets/lighting/rest.npz")["sure"] > 0)
A = cv2.GaussianBlur(np.moveaxis(tru, 0, -1)[600:760, 620:960], (0, 0), 1.3)[z[600:760, 620:960]]
B = np.moveaxis(R, 0, -1)[z]
A, B = A - A.mean(1, keepdims=True), B - B.mean(1, keepdims=True)
co = (A * B).sum(1) / np.sqrt((A ** 2).sum(1) * (B ** 2).sum(1) + 1e-12)
lag = [np.median((np.roll(A, q, 1) * B).sum(1) / np.sqrt((A ** 2).sum(1) * (B ** 2).sum(1) + 1e-12)) for q in range(-6, 7)]
test(np.median(co) > .8 and int(np.argmax(lag)) == 6, "shadow keeps step with its plant", f"likeness to the traced shadow {np.median(co):.2f} at the shrub, best at a delay of {2 * (int(np.argmax(lag)) - 6)} frames")
sp = 0
for r in range(0, 941, 100):
    v = Y[:, r:r + 100]
    p, n = v - np.roll(v, 1, 0), v - np.roll(v, -1, 0)
    sp = sp + ((np.minimum(np.abs(p), np.abs(n)) > .10) & (p * n > 0)).reshape(150, -1).sum(1)
test(sp.max() <= 60, "no sparkle", f"at most {sp.max()} px flash for one frame (Phase 5: 35)")
print("FAILED: " + str(bad) if bad else "ALL PASS")
sys.exit(bool(bad))
