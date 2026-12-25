"""Phase 5 tests on the rendered frames. Run: .venv/bin/python scripts/vegetation/vegetation_loop_validation.py
Needs phase05 frames 0001..0151 with the stills of vegetation_all.sh, and the Phase 4 frames for comparison. Exit code 1 on any failure."""
import json
from concurrent.futures import ThreadPoolExecutor

import branch_hierarchy as bh
from plant_distribution import *
from phase01_common import lum

P4, P = ROOT / "renders/preview/phase04", ROOT / "renders/preview/phase05"
ids = json.load(open(MASKS / "semantic_ids.json"))
sem = cv2.imread(str(MASKS / "semantic_ids.png"), 0)
bad = []


def test(ok, name, text):
    print(("PASS  " if ok else "FAIL  ") + name + ": " + text)
    if not ok:
        bad.append(name)


read = lambda p: cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
still = lambda n: read(P / f"parts/{n}.png")[..., 2::-1].astype(np.int32)
U = 65535
TINY = 1 / 1020                 # a quarter of one screen colour step; the renderer's half-precision buffer itself rounds by about 0.0003

# ---- where plants may change the picture (matte plus room to move)
cover, reach = {}, {}
for n, c in PLANTS.items():
    _, a = layer(n)
    m = plant_mask(n) if n != "tree_leaves" else np.ones_like(a)      # branches carry the whole layer, painted bark included
    k = np.zeros((H, W), bool)
    x0, y0, x1, y1 = c["box"]
    k[y0:y1, x0:x1] = morph(a > 1e-3, 5)[y0:y1, x0:x1] & morph(m > 1e-3, 3)[y0:y1, x0:x1]
    reach[n] = k
reach["ruins_near"] |= morph(np.any([poly(v[2]) for v in VINES], 0), 6)                                    # hanging vines swing clear of the stone
reach["limbs"] = morph(load16(LAYERS / "16_tree_limbs.png")[..., 3] > 1e-3, 4)
fg = load16(OUT / "far_and_glow.png")
reach["far"] = fg[..., 0] > 1e-4
reach["glow"] = (fg[..., 1] > 1e-4) | (fg[..., 2] > 1e-4)
every = np.any(list(reach.values()), 0)

with ThreadPoolExecutor(6) as ex:
    V = np.stack(list(ex.map(lambda f: read(P / f"frames/{f:04d}.png"), range(1, 152))))
alpha, V = V[..., 3].min(), V[..., 2::-1]
last, V = V[150], V[:150]
test(alpha == U, "no transparent holes", f"lowest opacity {alpha / U:.4f}")
d = np.abs(last.astype(np.int32) - V[0]).max() / U
test(d < 1 / 1020, "frame 151 equals frame 1", f"largest difference {d:.6f}; a quarter of one screen colour step is {1 / 1020:.6f}")

# ---- Phase 4 untouched away from plants
worst = 0
for f in (1, 26, 51, 76, 101, 126, 150):
    w = read(P4 / f"frames/{f:04d}.png")[..., 2::-1].astype(np.int32)
    worst = max(worst, (np.abs(w - V[f - 1]).max(-1) / U)[~every].max())
test(worst < TINY, "water and everything else unchanged from Phase 4", f"largest difference {worst:.6f} over {int((~every).sum())} px in 7 frames")
off, p4 = still("veg_off_glow"), read(P4 / "frames/0040.png")[..., 2::-1].astype(np.int32)
d = np.abs(off - p4).max(-1) / U
test(d[~reach["glow"]].max() < .006, "plants at rest are the Phase 4 picture", f"largest difference from Phase 4 {d[~reach['glow']].max():.4f}; in the glowing patches {d.max():.4f}")
wide = (V.max(0).astype(np.int32) - V.min(0)).max(-1) / U
b4 = np.stack([read(P4 / f"frames/{f:04d}.png")[..., 2::-1] for f in range(1, 151, 10)])
still_water = (b4.max(0).astype(np.int32) - b4.min(0)).max(-1) / U < 1e-4

# ---- each system alone stays in its place
rest = still("veg_off")
for n, r in (("Branches", reach["tree_leaves"] | reach["limbs"]), ("Leaves", reach["tree_leaves"]), ("Shrub", reach["shrub"]), ("Flowers", reach["near_flowers"]), ("Slope", reach["bank"]),
             ("Ruins", reach["ruins_near"]), ("Rim", reach["pool_rim"]), ("Far_Shade", reach["far"])):
    e = np.abs(still(f"only_{n}") - rest).max(-1) / U
    test(e[~r].max() < TINY and e.max() > .003, f"alone: {n}", f"changes {int((e > .002).sum())} px, outside its place {e[~r].max():.6f}")
e = (still("veg_off_glow") - rest) / U
test(0 < e.max() < .03 and np.abs(e).max(-1)[~reach["glow"]].max() < TINY, "glow is faint and local", f"at most {100 * e.max():.2f}% brighter, over {int((e.max(-1) > .001).sum())} px; sunlit flowers get none")
a, b = still("noglow"), read(P / "frames/0040.png")[..., 2::-1].astype(np.int32)
light = np.abs(b - still("light_off")).max(-1) / U
test(light[reach["tree_leaves"]].max() < .16, "leaf light is gentle", f"99th percentile {np.percentile(light[reach['tree_leaves']], 99):.3f}, largest {light.max():.3f}")

# ---- movement, measured from the rendered frames themselves
L8 = [cv2.cvtColor((v / 257 + .5).astype(np.uint8), cv2.COLOR_RGB2GRAY) for v in V[::3]]


def track(box, z=4):
    """Movement of a window against its loop average, px, from the frames."""
    x0, y0, x1, y1 = box
    w = [cv2.resize(l[y0:y1, x0:x1], None, fx=z, fy=z, interpolation=cv2.INTER_CUBIC) for l in L8]
    ref = np.mean(w, 0).astype(np.uint8)
    di = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    gx = np.hypot(cv2.Sobel(ref, cv2.CV_32F, 1, 0), cv2.Sobel(ref, cv2.CV_32F, 0, 1))
    k = gx > np.percentile(gx, 75)
    return np.array([np.median(di.calc(ref, f, None)[k], 0) for f in w]) / z


SPOTS = {"trunk": (20, 150, 90, 215), "main limb": (140, 100, 200, 140), "limb, middle": (470, 70, 520, 105), "inner canopy": (520, 30, 600, 85), "branch tip, upper": (690, 40, 730, 85),
         "branch tip, right": (730, 92, 768, 134), "branch tip, lower": (725, 140, 755, 178), "low branch": (240, 185, 288, 214), "shrub top": (780, 630, 835, 675), "near flowers": (15, 780, 110, 830),
         "flower slope": (40, 510, 120, 560), "ivy bush": (20, 380, 120, 440), "arch stone": (105, 330, 130, 420), "castle": (1090, 210, 1170, 330), "plateau trees": (1480, 440, 1640, 520)}
with ThreadPoolExecutor(6) as ex:
    M = dict(zip(SPOTS, ex.map(track, SPOTS.values())))
R = {k: float(np.hypot(*(v - v.mean(0)).T).max()) for k, v in M.items()}
print("      measured movement, px: " + ", ".join(f"{k} {v:.2f}" for k, v in R.items()))
tips = [R[k] for k in R if k.startswith("branch tip")]
test(max(R["trunk"], R["main limb"]) < .08 and min(tips) > .6 and R["limb, middle"] < min(tips), "trunk still, limbs slight, tips lead", f"trunk {R['trunk']:.2f}, limb {R['limb, middle']:.2f}, tips {min(tips):.2f} to {max(tips):.2f} px")
test(max(R["arch stone"], R["castle"], R["plateau trees"]) < .06, "stone, castle and far outlines stay still", f"{R['arch stone']:.3f}, {R['castle']:.3f}, {R['plateau trees']:.3f} px")
test(max(tips) > max(R["flower slope"], R["ivy bush"]) > R["plateau trees"], "near moves more than far", f"tree {max(tips):.2f}, slope {R['flower slope']:.2f}, ivy {R['ivy bush']:.2f}, plateau {R['plateau trees']:.2f} px")
test(max(R.values()) < 3.4, "within the safe distance", f"largest measured {max(R.values()):.2f} px")
names = [k for k in R if R[k] > .25]
s = np.stack([(lambda q: q / np.linalg.norm(q))((M[k] - M[k].mean(0))[:, 0]) for k in names])
co = s @ s.T - np.eye(len(names))
test(co.max() < .995 and np.median(np.abs(co)) < .85, "plants do not move in step", f"typical likeness between two plants {np.median(np.abs(co)):.2f}, closest pair {co.max():.2f}")

# gust arrival: one travelling pattern, from the wind formula, seen in the simulated clumps
t = json.load(open(OUT / "tree.json"))
q = [float(bh.delay(x, 100, 8.3, 2.0)) for x in (100, 700)]
test(q[1] > q[0], "wind crosses from left to right", f"a gust needs {q[1] - q[0]:.1f} s to cross the tree")
limb = morph(load16(LAYERS / "16_tree_limbs.png")[..., 3] > .5, 2)
pos, par = np.array(t["pos"])[: t["traced"]], np.array(t["parent"])[: t["traced"]]
lay = cv2.distanceTransform((~limb).astype(np.uint8), cv2.DIST_L2, 5)
on = [i for i in range(len(pos)) if t["level"][i] <= 1 and 0 <= pos[i][1] < H and (pos[i][0] < 300 or 455 < pos[i][0] < 640) and pos[i][1] < 118 + 200 * (pos[i][0] < 200)]
off_by = np.array([lay[int(pos[i][1]), int(pos[i][0])] for i in on])
test(np.percentile(off_by, 95) <= 5, "skeleton lies on the painted limbs", f"95% within {np.percentile(off_by, 95):.1f} px")
g2 = bh.grow()
test(np.abs(np.round(g2["pos"], 3) - np.array(t["pos"])).max() < 1e-6, "same seed, same tree", f"{len(g2['pos'])} nodes")
pp = poisson(layer("tree_leaves")[1] > .5, 6.5, SEED + 3)
gap = cKDTree(pp).query(pp, 2)[0][:, 1].min()
test(gap >= 6.5, "Poisson spacing holds", f"{len(pp)} leaf seeds, closest pair {gap:.2f} px (least allowed 6.5)")

# ---- time: no jumps, no flicker, no exposed gaps
Y = lambda b: (V[(slice(None), *b)].astype(np.float32) / U) @ np.array([.2126, .7152, .0722], np.float32)
I = off / U
for n, c in PLANTS.items():
    x0, y0, x1, y1 = c["box"]
    m = (reach[n] & still_water)[y0:y1, x0:x1]
    v = Y(np.s_[y0:y1, x0:x1])[:, m]
    nx = np.roll(v, -1, 0)
    step, mean = np.abs(nx - v).mean(1), v.mean(1)
    j = np.abs(np.roll(mean, -1) - 2 * mean + np.roll(mean, 1)).max()
    test(step[-1] <= step[:-1].max() * 1.05 and step.min() > .3 * np.median(step), f"{n}: even motion through the loop point", f"ordinary step {np.median(step):.5f}, smallest {step.min():.5f}, largest {step.max():.5f}, at the loop {step[-1]:.5f}")
    acc = np.abs(nx - 2 * v + np.roll(v, 1, 0))
    test(j < .0015, f"{n}: no flicker", f"largest brightness jump {j:.5f}, whole plant varies {mean.max() - mean.min():.4f}; roughness p99.9 {np.percentile(acc, 99.9):.3f}")
    # gaps and fringes: every pixel must keep to colours the painting has within reach (moving water excluded)
    lo, hi = cv2.erode(I.astype(np.float32), np.ones((9, 9))), cv2.dilate(I.astype(np.float32), np.ones((9, 9)))
    w = V[:, y0:y1, x0:x1] / np.float32(U)
    ex_ = np.maximum(lo[y0:y1, x0:x1] - w, w - hi[y0:y1, x0:x1]).max(-1).max(0) * m
    if (ex_ > .10).any():
        yy, xx = np.where(ex_ > .10)
        print(f"      {n}: strays at x {xx.min() + x0}-{xx.max() + x0}, y {yy.min() + y0}-{yy.max() + y0}")
    test((ex_ > .10).sum() <= 12, f"{n}: no exposed gaps or fringes", f"{int((ex_ > .10).sum())} px ever leave the painting's local colours by over 0.10; largest {ex_.max():.3f}")
fl = np.zeros(150, int)
for r in range(0, H, 100):                                           # in strips, to spare memory
    v = Y(np.s_[r:r + 100, :])
    p, n_ = v - np.roll(v, 1, 0), v - np.roll(v, -1, 0)
    fl += ((np.minimum(np.abs(p), np.abs(n_)) > .10) & (p * n_ > 0)).reshape(150, -1).sum(1)
test(fl.max() <= 60, "no sparkle", f"at most {fl.max()} px in any frame flash for a single frame (Phase 4 water alone: up to 34)")
json.dump(R, open(P / "parts/movement.json", "w"))
np.savez_compressed(P / "parts/tracks.npz", **{k.replace(" ", "_").replace(",", ""): v for k, v in M.items()})
print("FAILED: " + str(bad) if bad else "ALL PASS")
sys.exit(bool(bad))
