"""Phase 7.75 tests on rendered frames. .venv/bin/python scripts/inhabitants/inhabitants_validation.py   Exit code 1 on any failure."""
import json
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts/inhabitants")]
from figure import HILL_STEPS, figure, hill
from people_config import *

P, P75 = ROOT / "renders/preview/phase07_75", ROOT / "renders/preview/phase07_5"
L = np.array([.0722, .7152, .2126], np.float32)
bad = []


def test(ok, name, text):
    print(("PASS  " if ok else "FAIL  ") + name + ": " + text)
    if not ok:
        bad.append(name)


def load(folder, frames):
    with ThreadPoolExecutor(6) as ex:
        return np.stack(list(ex.map(lambda f: cv2.imread(str(folder / f"{f:04d}.png"), -1)[..., :3], frames)))


B = json.load(open(ROOT / "assets/inhabitants/boxes.json"))
SEQ = {g: np.load(ROOT / f"assets/inhabitants/seq/{g}.npy").astype(np.float32) for g in GROUPS}
V, Q = load(P / "frames", range(1, 152)), load(P75 / "frames", range(1, 151))
O = load(P / "off", range(1, 151, 10))

d = np.abs(V[150].astype(int) - V[0]).max() / 65535
test(d < 1 / 1020, "frame 151 equals frame 1", f"largest difference {d:.6f}")
V = V[:150]
d = np.abs(O.astype(np.int32) - Q[::10]).max() / 65535
test(d < 1 / 510, "with people off, the picture is Phase 7.5", f"largest difference {d:.6f} in 15 frames")
box = np.zeros((H, W), bool)
for x0, y0, x1, y1 in B.values():
    box[y0:y1, x0:x1] = True
diff = np.stack([np.abs(a.astype(np.int32) - b).max(-1) for a, b in zip(V, Q)]) / 65535
test(diff[:, ~box].max() < 1 / 510, "people change nothing elsewhere", f"largest {diff[:, ~box].max():.6f}; on average {(diff > .01).sum((1, 2)).mean():.0f} px of 1.57 million show a person or a shadow")

# ---- the finished frame must show each person as drawn: Phase 7.5 behind, the person's own light and the painted air in front
lin = lambda v: np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
air = lin(cv2.resize(cv2.imread(str(ROOT / "assets/atmosphere/air.png"))[..., :3].astype(np.float32) / 255, (W, H)))
far = {}
for g, (x0, y0, x1, y1) in B.items():
    a = SEQ[g]
    al, c = a[..., 3:], GROUPS[g]["clear"]
    want = lin(Q[:, y0:y1, x0:x1] / 65535.) * (1 - al) + a[..., 2::-1] * c + air[y0:y1, x0:x1] * al * (1 - c)
    far[g] = float(np.percentile(np.abs(want - lin(V[:, y0:y1, x0:x1] / 65535.))[al[..., 0] > .3], 99))
test(max(far.values()) < .06, "people look as drawn", "difference from the expected picture: " + ", ".join(f"{k} {v:.3f}" for k, v in far.items()))

# ---- loop
worst = 0
for n, c in PEOPLE.items():
    a = figure(n, LOOP)[0]
    b = figure(n if c["do"] != "walk" else "carrier1", 0.0)[0] if n != "carrier1" else figure("carrier0", 0.0)[0]
    worst = max(worst, np.abs(a - b).max())
test(worst < 1e-9, "everyone meets the loop point", f"bodies agree to {worst:.1e} m; each carrier takes over the other's place")
for g, a in SEQ.items():
    s = np.abs(np.roll(a, -1, 0) - a).sum((1, 2, 3))
    test(s[-1] <= max(s[:-1].max() * 1.05, .02), f"{g}: no jump at the loop", f"largest ordinary step {s[:-1].max():.3f}, at the loop {s[-1]:.3f}")

# ---- standing on the ground
lo = {n: max((figure(n, t)[0][:, 2].min() - figure(n, t)[0][:, 2].min() * 0 - (CAM_Z + (HOR - figure(n, t)[3][1]) / F * c["d"])) for t in np.arange(0, 5, .1)) for n, c in PEOPLE.items()}
test(max(abs(v) for v in lo.values()) < .12, "feet on the ground", f"lowest point of every body stays within {max(abs(v) for v in lo.values()):.2f} m of its footing ({max(abs(v) for v in lo.values()) * F / 334:.2f} px at most)")
slip = []
for t in np.arange(150) / FPS:                                                       # a walking foot must stay where it lands
    a, b = figure("carrier0", t)[0], figure("carrier0", t + 1 / FPS)[0]
    if len(a) == len(b) and np.abs(b - a).max() < 1:
        g_ = a[:, 2] < a[:, 2].min() + .03
        slip.append(np.abs((b - a)[g_, 0]).min())
test(np.median(slip) < .012, "walking feet do not slide", f"typical slip of the standing foot {1000 * np.median(slip):.1f} mm a frame, body moves {1000 * hill(10.0)[1] / 300:.0f} mm")

# ---- size, light, restraint
h = {n: c["tall"] * F / c["d"] for n, c in PEOPLE.items()}
test(max(h.values()) < H * .0125, "tiny against the kingdom", f"{min(h.values()):.1f} to {max(h.values()):.1f} px tall in a {H} px picture")
con = {}
src = V.astype(np.float32) @ L / 65535
for g, (x0, y0, x1, y1) in B.items():
    m = SEQ[g][..., 3] > .55
    r = np.s_[max(0, y0 - 25):y1 + 25, max(0, x0 - 25):min(W, x1 + 25)]
    con[g] = float(src[:, y0:y1, x0:x1][m].max() / np.percentile(src[0][r], 99.5)) if m.any() else 0
test(max(con.values()) < 1.05, "nobody outshines their surroundings", "brightest point against the brightest stone nearby: " + ", ".join(f"{k} {v:.2f}" for k, v in con.items()))
mv = {g: float(np.abs(np.roll(a, -1, 0) - a).sum((1, 2, 3)).mean()) for g, a in SEQ.items()}
still = [g for g in mv if mv[g] < .25 * max(mv.values())]
test(len(still) >= 4, "most are still or nearly still", f"{len(still)} of {len(mv)} groups move less than a quarter as much as the carriers")
m = (src[:, ::2, ::2]).mean((1, 2))
test((m.max() - m.min()) / m.mean() < .005, "steady whole-picture brightness", f"varies {100 * (m.max() - m.min()) / m.mean():.3f}%")
print(f"NOTE  {len(PEOPLE)} people in {len(GROUPS)} places; walk {hill(10.0)[1] / 10:.2f} m/s")
print("FAILED: " + str(bad) if bad else "ALL PASS")
sys.exit(bool(bad))
