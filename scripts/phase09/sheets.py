"""Evidence sheets 02 to 09 from the finished wallpaper file itself. .venv/bin/python scripts/phase09/sheets.py"""
import json, pathlib, subprocess, sys
import cv2
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/lib"))
from clips import label
O = ROOT / "renders/preview/phase09"
b = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(ROOT / "release/living-sky-kingdom-wallpaper.mp4"), "-vf", "scale=in_color_matrix=bt709:in_range=tv", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE, check=True).stdout
V = np.frombuffer(b, np.uint8).reshape(150, 1080, 1920, 3)
k = 1920 / 1672
def crop(f, x, y, w, h, W, t):
    x, y, w, h = [int(v * k) for v in (x, y, w, h)]
    x, y = max(0, min(x, 1920 - w)), max(0, min(y, 1080 - h))
    return label(cv2.resize(V[(f - 1) % 150][y:y + h, x:x + w], (W, int(W * h / w) // 2 * 2), interpolation=cv2.INTER_CUBIC if W > w else cv2.INTER_AREA), t)
def grid(rows): return np.vstack([np.hstack(r) for r in rows])
save = lambda n, a: cv2.imwrite(str(O / n), a)
FS = (1, 38, 75, 113, 150)
d = lambda i, j: cv2.applyColorMap(np.clip(np.abs(V[i - 1].astype(int) - V[j - 1]).mean(-1) * 8, 0, 255).astype(np.uint8), cv2.COLORMAP_INFERNO)
h = lambda a, t: label(cv2.resize(a, (960, 540), interpolation=cv2.INTER_AREA), t)
save("02-loop-boundary-inspection.png", grid([[h(V[149], "frame 150, last"), h(V[0], "frame 1, first after the restart")], [h(d(150, 1), "change at the restart, x8"), h(d(75, 76), "change at an ordinary step 75-76, x8")],
     [crop(150, 1200, 400, 320, 180, 960, "great fall, 150"), crop(1, 1200, 400, 320, 180, 960, "great fall, 1")]]))
save("03-start-middle-end.png", np.vstack([label(V[f - 1].copy(), f"frame {f}") for f in (1, 75, 150)]))
save("04-water-and-reflection-check.png", grid([[crop(f, *q, 480, f"{n} {f}") for f in (1, 38, 75, 113)] for n, q in (("great fall", (1240, 420, 180, 290)), ("cascade", (400, 600, 150, 120)), ("pool", (400, 740, 480, 180)), ("sun on pool", (180, 740, 200, 110)))]))
save("05-vegetation-and-wind-check.png", grid([[crop(f, *q, 480, f"{n} {f}") for f in (1, 38, 75, 113)] for n, q in (("tree", (420, 20, 360, 190)), ("near flowers", (0, 770, 300, 165)), ("shrub", (700, 620, 220, 130)), ("slope", (0, 480, 260, 150)))]))
def boxes(folder, n, W):
    B = json.load(open(ROOT / f"assets/{folder}/boxes.json")); R = []
    for g, (x0, y0, x1, y1) in B.items():
        c = cv2.resize(np.zeros((1, 1, 3), np.uint8), (W, 200)); al = np.load(ROOT / f"assets/{folder}/seq/{g}.npy", mmap_mode="r"); row = []
        for f in (20, 60, 100, 140):
            a = np.asarray(al[f - 1][..., 3], np.float32); ys, xs = np.nonzero(a > .3)
            cx, cy = (x0 + xs.mean(), y0 + ys.mean()) if len(xs) else ((x0 + x1) / 2, (y0 + y1) / 2)
            row.append(crop(f, cx - 48, cy - 24, 96, 48, W, f"{g} {f}"))
        R.append(row)
    save(n, grid(R))
boxes("world_balance", "06-wildlife-check.png", 480); boxes("inhabitants", "07-inhabitants-check.png", 480)
save("08-lighting-and-atmosphere-check.png", grid([[crop(f, *q, 640, f"{n} {f}") for f in (1, 50, 100)] for n, q in (("sun and rays", (0, 20, 640, 360)), ("castle", (900, 150, 480, 270)), ("clouds", (1200, 40, 470, 264)), ("mist", (1060, 600, 480, 270)))]))
save("09-native-resolution-quality.png", grid([[V[39][y:y + 540, x:x + 960] for x, y in q] for q in (((0, 0), (960, 200)), ((0, 540), (960, 540)))]))
P = V[39]
print("SHEETS", len(V))
