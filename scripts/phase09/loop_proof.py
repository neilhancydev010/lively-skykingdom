"""Phase 9 loop proof on the finished frames. .venv/bin/python scripts/phase09/loop_proof.py   Exit code 1 on any failure.
For every system it asks four things where frame 150 meets frame 1, against the 149 ordinary steps:
step   does more change than between other frames?          jerk    does the change itself jump (speed, direction, light)?
flow   does anything move further or another way (optical flow)?   flash   does anything appear for a single frame?
A boundary that is ordinary ranks like any other frame. Limit: no more than 1.10 times the largest ordinary value."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
FR = ROOT / (__import__("sys").argv[1] if len(__import__("sys").argv) > 1 else "renders/final/frames")
W, H, N = 1672, 941, 150
cv2.setNumThreads(2)
LW = np.array([.0722, .7152, .2126], np.float32)
with ThreadPoolExecutor(6) as ex:
    Y = np.stack(list(ex.map(lambda f: cv2.imread(str(FR / f"{f:04d}.png"), -1)[..., :3] @ LW / 65535, range(1, N + 1)))).astype(np.float32)
a = lambda n: cv2.imread(str(ROOT / f"assets/layers/{n}.png"), -1)[..., 3] / 65535 > .5
box = lambda x, y, w, h: np.s_[y:y + h, x:x + w]
LB, FB = (json.load(open(ROOT / f"assets/{d}/boxes.json")) for d in ("world_balance", "inhabitants"))
bx = lambda b: box(b[0], b[1], b[2] - b[0], b[3] - b[1])
SYS = {"great fall": [box(1270, 430, 125, 260)], "centre fall": [box(870, 410, 45, 185)], "left falls": [box(700, 420, 80, 130)], "cascade": [box(448, 615, 48, 92)], "river": [box(1285, 424, 110, 14)],
       "pool ripples": [box(480, 760, 560, 130)], "sun on the pool": [box(215, 760, 120, 60)], "tree": [box(60, 0, 700, 240)], "shrub": [box(720, 625, 200, 130)], "near flowers": [box(0, 780, 400, 160)],
       "flower slope": [box(0, 460, 300, 180)], "birds": [bx(LB[k]) for k in ("kettle", "passage", "cliff")], "butterflies": [bx(LB[k]) for k in LB if k not in ("kettle", "passage", "cliff")],
       "people": [bx(b) for b in FB.values()], "clouds, right": [box(1330, 60, 340, 230)], "cloud sea": [box(520, 480, 260, 120)], "mist at the great fall": [box(1200, 640, 260, 110)],
       "beams by the islands": [box(300, 250, 260, 200)], "light on the plateau": [box(900, 380, 500, 60)], "castle": [box(960, 190, 340, 160)], "whole picture": [box(0, 0, W, H)]}
bad, out = [], {}


def system(it):
    n, R = it
    step, jerk, flash, fl, turn = (np.zeros(N) for _ in range(5))
    for r in R:
        v = Y[(slice(None),) + r]
        if n == "whole picture":
            v = v[:, ::2, ::2]
        d = np.roll(v, -1, 0) - v                                         # d[i]: frame i+1 to i+2; d[149] is the restart
        step += np.abs(d).mean((1, 2)) / len(R)
        j = np.abs(np.roll(d, -1, 0) - d)
        jerk += j.mean((1, 2)) / len(R)
        k = np.minimum(np.abs(d), np.abs(np.roll(d, 1, 0))) * (np.sign(d) != np.sign(np.roll(d, 1, 0)))
        flash = np.maximum(flash, np.percentile(k, 99.9, axis=(1, 2)))
        g = np.clip(v * 255, 0, 255).astype(np.uint8)
        if g.shape[1] < 24:
            g = np.stack([cv2.resize(q, None, fx=2, fy=2) for q in g])
        F = [cv2.calcOpticalFlowFarneback(g[i], g[(i + 1) % N], None, .5, 3, 15, 2, 5, 1.1, 0) for i in range(N)]
        fl += np.array([np.percentile(np.hypot(q[..., 0], q[..., 1]), 95) for q in F]) / len(R)
        turn = np.maximum(turn, np.array([np.percentile(np.hypot(*np.moveaxis(F[(i + 1) % N] - F[i], -1, 0)), 95) for i in range(N)]))
    r = {}
    for k, s, at in (("step", step, [149]), ("jerk", jerk, [148, 149]), ("flash", flash, [149, 0]), ("flow", fl, [149]), ("flow change", turn, [148, 149])):
        o = np.delete(s, at)
        r[k] = dict(typical=float(np.median(o)), largest=float(o.max()), restart=float(s[at].max()), ratio=float(s[at].max() / max(o.max(), 1e-9)), rank=float((o < s[at].max()).mean()))
    return n, r


with ThreadPoolExecutor(6) as ex:
    for n, r in ex.map(system, SYS.items()):
        out[n] = r
        ok = all(q["ratio"] <= 1.10 for q in r.values())
        bad += [] if ok else [n]
        print(("PASS  " if ok else "FAIL  ") + f"{n}: restart as share of the largest ordinary value: " + ", ".join(f"{k} {q['ratio']:.2f}" for k, q in r.items()), flush=True)
m = Y.mean((1, 2))
j = np.abs(np.roll(m, -1) - 2 * m + np.roll(m, 1))
print(f"NOTE  brightness varies {100 * np.ptp(m) / m.mean():.2f}% (project limit 0.5%); quickest change {100 * np.abs(np.diff(np.append(m, m[0]))).max() / m.mean():.3f}% per frame; largest jump {j.max():.6f}, at the restart {max(j[0], j[-1]):.6f}")
json.dump(out, open(ROOT / "docs/phase09/loop-proof.json", "w"), indent=1)
print("FAILED: " + str(bad) if bad else "ALL PASS")
sys.exit(bool(bad))
