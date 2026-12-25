"""Phase 4 tests on the rendered frames. Run: .venv/bin/python scripts/water/water_loop_validation.py loop|alone
Needs frames 0001..0151 and the stills listed in water_all.sh. Exit code 1 if any test fails."""
import json
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parents[1])]
from config import *
from phase01_common import MASKS, ROOT, blur, cv2, load16, lum, morph, np, save8, source

A = ROOT / "assets/water"
P = ROOT / "renders/preview/phase04"
PART = sys.argv[1] if len(sys.argv) > 1 else "loop"           # loop = the frame sequence, alone = each system by itself
FR = P / "frames"
info = json.load(open(A / "water.json"))
ids = json.load(open(MASKS / "semantic_ids.json"))
lab = cv2.imread(str(MASKS / "semantic_ids.png"), 0)
I = source()
bad = []


def test(ok, name, text):
    print(("PASS  " if ok else "FAIL  ") + name + ": " + text)
    if not ok:
        bad.append(name)


def read(p):
    a = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
    return a


# ---- where each system may act
allow = {}
for n in FALLS:
    allow[n] = morph(lab == ids[n], 1)
allow["river"] = morph(lab == ids["river_strip"], 1)
allow["pool"] = lab == ids["pool"]
c = np.zeros((H, W), bool)
x0, y0, x1, y1 = info["pool"]["box"]
c[y0:y1, x0:x1] = load16(A / "caustic_where.png")[..., 0] > 1e-3
allow["caustics"] = c
f = np.zeros((H, W), bool)
bx = info["pool"]["foot_box"]
f[bx[1]:bx[3], bx[0]:bx[2]] = load16(A / "foot_coords.png")[..., 2] > 2e-6
allow["foot foam"] = morph(f, 3)
import ast
src = (pathlib.Path(__file__).parent / "water_particles.py").read_text()
EMIT = eval(src[src.index("EMIT = {") + 7:src.index("\n}\n", src.index("EMIT = {")) + 2])
sp = np.zeros((H, W), bool)
for e in EMIT.values():
    a, b, c_, d = e["box"]
    r = e["size"][1] * 1.35 * 1.3 * (3.6 if e["kind"] == "Spray" else 1) + 1
    s = e["side"] * 1.15
    sp[int(max(b - e["rise"] - r, 0)):int(d + e["drop"] + r) + 1, int(max(a - s - r, 0)):int(c_ + s + e["wind"] + r) + 1] = True
allow["spray and mist"] = sp
every = np.any(list(allow.values()), 0)

if PART == "loop":
    files = [FR / f"{f:04d}.png" for f in range(1, 152)]
    miss = [f.name for f in files if not f.exists()]
    if miss:
        sys.exit(f"missing frames: {miss[:5]} ...")
    with ThreadPoolExecutor(6) as ex:
        raw = list(ex.map(read, files))
    alpha = min(int(a[..., 3].min()) for a in raw) if raw[0].shape[2] == 4 else 65535
    V = np.stack([a[..., 2::-1] for a in raw])                   # frames, h, w, rgb, 16 bit
    del raw
    last, V = V[150], V[:150]
    wide = V.max(0).astype(np.int32) - V.min(0)
    moved = wide.max(-1) / 65535

    test(alpha == 65535, "no transparent holes", f"lowest opacity {alpha / 65535:.4f}")
    o = moved[~every]
    test(o.max() < 1e-4, "nothing moves outside water", f"largest change {o.max():.6f} over {o.size} px")
    d = np.abs(last.astype(np.int32) - V[0]).max() / 65535
    test(d < 1 / 1020, "frame 151 equals frame 1", f"largest difference {d:.6f}; a quarter of one screen colour step is {1 / 1020:.6f}")

    # ---- loop seam, flicker and direction, for each water body on its own
    seq = {}
    for n in list(FALLS) + ["river_strip", "pool"]:
        m = lab == ids[n]
        ys, xs = np.where(m)
        b = np.s_[:, ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        v = (V[b].astype(np.float32) / 65535) @ np.array([.2126, .7152, .0722], np.float32)
        mm = m[b[1:]]
        seq[n] = (v, mm)
        nxt = np.roll(v, -1, 0)
        step = np.abs(nxt - v)[:, mm].mean(1)
        mean = v[:, mm].mean(1)
        jump = np.abs(np.roll(mean, -1) - 2 * mean + np.roll(mean, 1)).max()
        acc = np.abs(nxt - 2 * v + np.roll(v, 1, 0))[:, mm]
        test(step[-1] <= step[:-1].max() * 1.1 and step.max() < 1.6 * np.median(step) and step.min() > .5 * np.median(step), f"{n}: even motion through the loop point",
             f"ordinary step {np.median(step):.4f}, smallest {step.min():.4f}, largest {step.max():.4f}, at the loop {step[-1]:.4f}")
        test(jump < .002, f"{n}: no brightness flicker", f"largest frame-to-frame jump {jump:.5f}; overall brightness varies {mean.max() - mean.min():.4f}; roughness p99.9 {np.percentile(acc, 99.9):.3f}")


    def along_streams(n):
        """The fall unrolled so that every column follows one streamline (from the fall's own coordinate map)."""
        bx0, by0, bx1, by1 = info[n]["box"]
        co = load16(A / f"coords_{n}.png")
        m = lab == ids[n]
        rows = np.where(m.any(1))[0]
        x0, y0 = np.where(m)[1].min(), rows.min()
        us = np.linspace(.08, .92, 40)
        mx = np.stack([np.interp(us, co[y - by0, :, 0] * 1.1 - .05, np.arange(bx0, bx1)) - x0 for y in rows]).astype(np.float32)
        my = np.repeat((rows - y0)[:, None], 40, 1).astype(np.float32)
        v, mm = seq[n]
        return np.stack([cv2.remap(f, mx, my, cv2.INTER_LINEAR) for f in v]), cv2.remap(mm.astype(np.uint8), mx, my, cv2.INTER_NEAREST) > 0

    def fall_speed(v, mm, part, gap):
        """Shift, in px per frame, that best explains frame t+gap from frame t, using rows in `part` of the drop."""
        h = v.shape[1]
        a, b = int(h * part[0]), int(h * part[1])
        w = v - v.mean(0)                                        # moving part only
        best = {}
        for s in np.arange(-6, 34):
            lo, hi = max(a, a - s), min(b, b - s, h - max(s, 0))
            lo = max(lo, 0)
            if hi - lo < 4:
                continue
            p, q = w[:, lo:hi], np.roll(w, -gap, 0)[:, lo + s:hi + s]
            k = mm[lo:hi] & mm[lo + s:hi + s]
            p, q = p[:, k], q[:, k]
            best[s] = float((p * q).sum() / np.sqrt((p * p).sum() * (q * q).sum() + 1e-12))
        ks = sorted(best)
        s = max(best, key=best.get)
        if best.get(s - 1) is not None and best.get(s + 1) is not None:
            y0_, y1_, y2_ = best[s - 1], best[s], best[s + 1]
            s = s + .5 * (y0_ - y2_) / (y0_ - 2 * y1_ + y2_ - 1e-9)
        return s / gap, max(best.values()), best


    for n, c in FALLS.items():
        v, mm = along_streams(n)
        gap = 2 if n == "cascade" else 8 if n == "fall_far" else 4
        r = [fall_speed(v, mm, p, gap) for p in ((.12, .42), (.42, .80))]
        test(all(x[0] > 0 for x in r) and r[1][0] > r[0][0] * .95, f"{n}: falls, and gains speed", f"upper {r[0][0]:.2f}, lower {r[1][0]:.2f} px per frame (match {r[0][1]:.2f}, {r[1][1]:.2f})")

    # ---- likeness to the painting
    m = lab == ids["pool"]
    box = np.s_[692:941, 0:1400]
    low = lambda a: blur(a, 2.5)
    ref = low(lum(I)[box])[m[box]]
    co = [float(np.corrcoef(ref, low(lum(V[f][box].astype(np.float32) / 65535))[m[box]])[0, 1]) for f in range(0, 150, 10)]
    test(min(co) > .96, "pool reflections stay recognisable", f"likeness to the painting {min(co):.3f} to {max(co):.3f} (1 = identical)")
    avg = V[::5].astype(np.float32).mean(0) / 65535
    LA = lambda a: cv2.cvtColor(np.clip(a, 0, 1).astype(np.float32), cv2.COLOR_RGB2LAB)
    la, lb = LA(avg), LA(I)
    for n in list(FALLS) + ["river_strip", "pool"]:
        q = lab == ids[n]
        e = la[q].mean(0) - lb[q].mean(0)
        test(np.linalg.norm(e) < 3, f"{n}: colour identity", f"average colour shift {np.linalg.norm(e):.2f} (lightness {e[0]:+.2f}, red-green {e[1]:+.2f}, yellow-blue {e[2]:+.2f})")
    near_dark = cv2.erode(I.max(-1), np.ones((13, 5))) < .06              # painted shadow may move with the ripples
    dark = (V[::10].max(-1) < 655).any(0) & (I.max(-1) > .06) & ~near_dark
    test(dark.sum() == 0, "no black edges", f"{dark.sum()} px")
    top = lab == ids["river_strip"]
    rows = np.where((moved > .002) & morph(top, 3) & ~(lab == ids["fall_right"]))[0]
    test(rows.min() >= np.where(top)[0].min() - 1, "river keeps its thickness", f"moving rows {rows.min()} to {rows.max()}, painted rows {np.where(top)[0].min()} to {np.where(top)[0].max()}")
    # single-frame flashes: a pixel that jumps and returns at once
    sel = every
    fl = 0
    for f in range(150):
        a, b, c_ = (lum(V[(f + k) % 150].astype(np.float32) / 65535) for k in (-1, 0, 1))
        fl = max(fl, int(((np.minimum(np.abs(b - a), np.abs(b - c_)) > .10) & (np.sign(b - a) == np.sign(b - c_)) & sel).sum()))
    test(fl < 40, "no sparkle", f"at most {fl} px in any frame flash for a single frame")

    # ---- space-time slices: down = down the picture, right = time. Falling water draws slanted lines that steepen.
    tiles = []
    for n, x in (("fall_right", .45), ("fall_centre", .6), ("fall_left", .4), ("fall_broken", .5), ("fall_far", .3), ("cascade", .62)):
        v, mm = seq[n]
        col = V[:, np.where(lab == ids[n])[0].min():np.where(lab == ids[n])[0].max() + 1, np.where(lab == ids[n])[1].min() + int(x * mm.shape[1])]
        t = (np.concatenate([col, col]).transpose(1, 0, 2) >> 8).astype(np.uint8)
        t = cv2.resize(t, (600, 280), interpolation=cv2.INTER_LINEAR)
        cv2.putText(t, n, (8, 20), 0, .5, (255, 255, 0), 1, cv2.LINE_AA)
        tiles.append(t)
    save8(P / "parts/space-time.png", np.vstack([np.hstack(tiles[:3]), np.hstack(tiles[3:])]) / 255)

else:
    # ---- systems on their own
    S = P / "parts"
    off = S / "water_off.png"
    if off.exists():
        z = cv2.imread(str(off), -1)[..., 2::-1].astype(np.int32)
        waterpx = np.any([lab == ids[n] for n in list(FALLS) + ["river_strip", "pool"]], 0)
        e = np.abs(z / 65535 - I).max(-1)
        k = waterpx & ~morph(~waterpx, 2)
        test(e[k].max() < .012, "all water off gives the painting", f"largest difference {e[k].max():.4f}, average {e[k].mean():.5f} (the rest is Phase 3 shading of cloud in front)")
        only = dict(Fall_Right="fall_right", Fall_Centre="fall_centre", Fall_Left="fall_left", Fall_Broken="fall_broken", Fall_Far="fall_far", Cascade="cascade",
                    River="river", Pool_Ripples="pool", Foot_Foam="foot foam", Caustics="caustics", Spray="spray and mist", Mist="spray and mist")
        for k, n in only.items():
            q = np.abs(cv2.imread(str(S / f"only_{k}.png"), -1)[..., 2::-1].astype(np.int32) - z).max(-1) / 65535
            ok = allow[n] | (allow["pool"] if n == "cascade" else False)
            test(q[~ok].max() < 1e-4 and q.max() > .003, f"alone: {k.replace('_', ' ')}", f"changes {int((q > .002).sum())} px, strongest {q.max():.3f}, outside its area {q[~ok].max():.6f}")

print("ALL PASS" if not bad else f"FAILED: {bad}")
sys.exit(bool(bad))
