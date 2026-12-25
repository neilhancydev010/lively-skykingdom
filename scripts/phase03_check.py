#!/usr/bin/env python3
"""Phase 3 measurements and review sheets, from renders/preview/phase03/parts/. Exits 1 outside the limits."""
import json
import sys

from phase01_common import *

P = ROOT / "renders/preview/phase03"
get = lambda n: load16(P / "parts" / f"{n}.png")[..., :3]
I, on, off, strong, surf, noglow = source(), get("on"), get("off"), get("strong"), get("surfaces"), get("noglow")
lab = cv2.imread(str(MASKS / "semantic_ids.png"), 0)
ids = json.load(open(MASKS / "semantic_ids.json"))
bad = []


def check(n, ok, info):
    print("CHECK", "PASS" if ok else "FAIL", n, info)
    bad.extend([] if ok else [n])


e = np.abs(on - I).max(-1)
check("strength 0 gives the original", np.abs(off - I).max() < 1 / 255, f"max {np.abs(off - I).max():.5f}")
check("overall change small", e.mean() < .01 and np.percentile(e, 99) < .06, f"mean {e.mean():.4f} p99 {np.percentile(e, 99):.4f} max {e.max():.3f}")
lv = np.abs(on - get("live")).max(-1)
check("fast scene equals live materials", lv.max() < 2 / 255 and lv.mean() < 2e-4, f"mean {lv.mean():.6f} max {lv.max():.5f}")
la, lb = (cv2.cvtColor(z.astype(np.float32), cv2.COLOR_RGB2LAB) for z in (I, on))
reg = {n: (np.linalg.norm(lb[lab == v].mean(0) - la[lab == v].mean(0)), on[lab == v].mean() / I[lab == v].mean() - 1) for n, v in ids.items()}
w = max(reg, key=lambda k: reg[k][0])
check("colour identity per region", reg[w][0] < 1, f"largest mean colour shift dE {reg[w][0]:.2f} ({w}); 1 is about the smallest visible")
wb = max(reg, key=lambda k: abs(reg[k][1]))
check("brightness per region", abs(reg[wb][1]) < .02, f"largest {100 * reg[wb][1]:+.2f}% ({wb})")
hf = lambda z: lum(z) - blur(lum(z), 1.0)
r = {n: hf(on)[lab == v].std() / hf(I)[lab == v].std() - 1 for n, v in ids.items()}
w = max(r, key=r.get)
check("no added sharpening or fine noise", r[w] < .12, f"finest detail up {100 * np.mean(list(r.values())):+.1f}% on average, most {100 * r[w]:+.1f}% ({w})")
spark = (lum(on) - cv2.medianBlur(lum(on).astype(np.float32), 5)) - (lum(I) - cv2.medianBlur(lum(I).astype(np.float32), 5))
check("no new single-pixel sparkle", int((spark > .15).sum()) < 20, f"{int((spark > .15).sum())} pixels")
g = np.abs(on - noglow).max(-1)
check("flower glow under 3%", 0 < g.max() < .03, f"max {g.max():.4f}, pixels touched {int((g > .001).sum())}")
a, b = get("bench_a"), get("bench_b")
check("steady between frames", np.abs(a - b).max() < 1 / 255, f"max {np.abs(a - b).max():.5f}")
wt = sum(load16(ROOT / f"assets/materials/splat_{k}.png")[..., c] for k, cs in (("a", (0, 1, 2)), ("b", (0, 1, 2)), ("c", (0,))) for c in cs)
solid = ~np.isin(lab, [ids[n] for n in ("sky", "cloud_sea", "pool", "cascade", "river_strip", "fall_right", "fall_centre", "fall_left", "fall_broken", "fall_far")])
check("material weights sum to 1", np.abs(wt[solid] - 1).max() < .002, f"worst {np.abs(wt[solid] - 1).max():.5f}")


def tile(z, text, w):
    z = cv2.resize(z.astype(np.float32), (w, round(z.shape[0] * w / z.shape[1])), interpolation=cv2.INTER_CUBIC if w > z.shape[1] else cv2.INTER_AREA)
    z = (np.clip(z, 0, 1) * 255).astype(np.uint8).copy()
    for c, t in (((0, 0, 0), 5), ((255, 255, 255), 2)):
        cv2.putText(z, text, (12, 30), cv2.FONT_HERSHEY_SIMPLEX, .72, c, t, cv2.LINE_AA)
    return z


def sheet(name, rows):
    cv2.imwrite(str(P / name), np.vstack([np.hstack(r) for r in rows])[..., ::-1])


def closeups(name, boxes, w=240, h=160):
    sheet(name, [[tile(z[y:y + h, x:x + w], t if t != "original" else f"original: {n}", 720) for z, t in
                  ((I, "original"), (on, "with materials"), (strong, "same, 3x too strong (for judging)"), (surf, "material alone, hidden surface"))] for n, x, y in boxes])


sheet("01-material-overview.png", [[tile(on, "camera view with materials", 1200), tile(surf, "hidden light-receiving surfaces, own light", 1200)],
                                   [tile(get("splat"), "which material where (blue = wet)", 1200), tile((on - I) * 6 + .5, "change x6 (grey = none)", 1200)]])
closeups("02-stone-and-cliffs.png", [("cliff", 1400, 470), ("boulders", 235, 580), ("ledge", 250, 450), ("mountain", 1040, 130)])
closeups("03-wet-rock.png", [("beside the cascade", 340, 580), ("waterline", 780, 700), ("spray by the big fall", 1360, 560), ("front rock", 370, 780)])
closeups("04-vegetation.png", [("leaves by the sun", 170, 60), ("shrub", 700, 620), ("flowers", 0, 780), ("moss", 60, 650), ("bark", 20, 90)])
closeups("05-architecture.png", [("arches", 40, 230), ("castle", 1020, 215), ("lower arch", 130, 330), ("right ruins", 1430, 300)])
sheet("07-comparison.png", [[tile(I, "original", 1672)], [tile(on, "with materials", 1672)]])
sys.exit(bool(bad))
